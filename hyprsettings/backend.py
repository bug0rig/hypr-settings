"""Hyprland backend: reads live options and writes the generated gui.lua."""

from __future__ import annotations

import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

from .schema import FIELDS, LEAVES, Field, Leaf, default_animations, default_values


class HyprError(RuntimeError):
    """Raised when hyprctl fails or the compositor reports config errors."""


def _config_home() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config")).expanduser()


HYPR_DIR = _config_home() / "hypr"
CONFIG_DIR = HYPR_DIR / "config"
GUI_LUA = CONFIG_DIR / "gui.lua"

EMPTY_SENTINEL = "[[EMPTY]]"
MOD_BITS: tuple[tuple[int, str], ...] = (
    (64, "SUPER"),
    (4, "CTRL"),
    (8, "ALT"),
    (1, "SHIFT"),
    (2, "CAPS"),
    (16, "MOD2"),
    (32, "MOD3"),
    (128, "MOD5"),
)
TRANSFORM_NAMES = {
    0: "Normal",
    1: "90°",
    2: "180°",
    3: "270°",
    4: "Flipped",
    5: "Flipped 90°",
    6: "Flipped 180°",
    7: "Flipped 270°",
}


# --------------------------------------------------------------------------- hyprctl


def run_hyprctl(*args: str, timeout: float = 5.0) -> str:
    exe = shutil.which("hyprctl")
    if not exe:
        raise HyprError("hyprctl was not found in PATH")
    try:
        proc = subprocess.run(
            [exe, *args],
            capture_output=True,
            text=True,
            timeout=timeout,
            env=os.environ.copy(),
        )
    except subprocess.TimeoutExpired as exc:
        raise HyprError(f"hyprctl {' '.join(args)} timed out") from exc
    except OSError as exc:
        raise HyprError(f"Could not run hyprctl: {exc}") from exc
    if proc.returncode != 0:
        message = (proc.stderr or proc.stdout).strip() or f"exit code {proc.returncode}"
        raise HyprError(message)
    return proc.stdout


def hyprctl_json(*args: str) -> Any:
    out = run_hyprctl(*args)
    try:
        return json.loads(out)
    except json.JSONDecodeError as exc:
        raise HyprError(f"hyprctl {' '.join(args)} returned invalid JSON") from exc


def get_option(opt: str) -> Any:
    data = hyprctl_json("-j", "getoption", opt)
    if not isinstance(data, dict):
        raise HyprError(f"Unexpected answer for {opt}")
    if "int" in data:
        return int(data["int"])
    if "float" in data:
        return float(data["float"])
    if "bool" in data:
        return bool(data["bool"])
    if "str" in data:
        value = str(data["str"])
        return "" if value == EMPTY_SENTINEL else value
    if "css" in data:
        nums = [int(n) for n in re.findall(r"-?\d+", str(data["css"]))]
        if nums:
            return nums[0]
        return 0
    if "gradient" in data:
        return str(data["gradient"])
    if "color" in data:
        return str(data["color"])
    raise HyprError(f"Unsupported option value for {opt}")


def _coerce(field: Field, value: Any) -> Any:
    try:
        if field.kind == "int":
            return int(round(float(value)))
        if field.kind == "float":
            return float(value)
        if field.kind == "bool":
            return bool(value)
        return str(value)
    except (TypeError, ValueError):
        return field.default


def read_options() -> dict[str, Any]:
    values = default_values()

    def read_one(field: Field) -> tuple[str, Any]:
        try:
            return field.key, _coerce(field, get_option(field.opt))
        except HyprError:
            return field.key, field.default

    # getoption is a tiny round-trip; a handful of workers keeps startup quick.
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for key, value in pool.map(read_one, FIELDS):
            values[key] = value
    return values


def _parse_animations_text(text: str) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    current: dict[str, Any] | None = None
    name: str | None = None
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("name:"):
            name = line.split(":", 1)[1].strip()
            current = {}
            result[name] = current
        elif current is not None and ":" in line:
            key, value = line.split(":", 1)
            current[key.strip()] = value.strip()
    parsed: dict[str, dict[str, Any]] = {}
    for leaf_name, raw in result.items():
        try:
            enabled_raw = int(float(raw.get("enabled", "1")))
        except ValueError:
            enabled_raw = 1
        try:
            speed = float(raw.get("speed", "5"))
        except ValueError:
            speed = 5.0
        parsed[leaf_name] = {
            "enabled": enabled_raw != 0,
            "speed": speed,
            "bezier": raw.get("bezier", "") or "default",
            "style": raw.get("style", ""),
        }
    return parsed


def read_animations() -> dict[str, dict[str, Any]]:
    live = _parse_animations_text(run_hyprctl("animations"))
    result = default_animations()
    for leaf in LEAVES:
        data = live.get(leaf.name)
        if not data:
            continue
        result[leaf.name] = {
            "enabled": bool(data["enabled"]),
            "speed": float(data["speed"]),
            "style": str(data["style"]) if leaf.styles else "",
            "bezier": str(data["bezier"] or "default"),
        }
    return result


def available_curves() -> list[str]:
    names: list[str] = []
    if CONFIG_DIR.is_dir():
        for path in sorted(CONFIG_DIR.rglob("*.lua")):
            if path == GUI_LUA:
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            for match in re.finditer(r"hl\.curve\(\s*[\"']([^\"']+)[\"']", text):
                if match.group(1) not in names:
                    names.append(match.group(1))
    return ["default", *[n for n in names if n != "default"]]


# --------------------------------------------------------------------------- status


def read_monitors() -> list[dict[str, Any]]:
    try:
        monitors = hyprctl_json("-j", "monitors")
    except HyprError:
        return []
    out: list[dict[str, Any]] = []
    if not isinstance(monitors, list):
        return out
    for m in monitors:
        if not isinstance(m, dict):
            continue
        transform = int(m.get("transform", 0) or 0)
        active_ws = m.get("activeWorkspace") or {}
        special_ws = m.get("specialWorkspace") or {}
        out.append(
            {
                "name": str(m.get("name", "?")),
                "description": str(m.get("description", "") or ""),
                "make": str(m.get("make", "") or ""),
                "model": str(m.get("model", "") or ""),
                "width": int(m.get("width", 0) or 0),
                "height": int(m.get("height", 0) or 0),
                "refresh": float(m.get("refreshRate", 0) or 0),
                "scale": float(m.get("scale", 1) or 1),
                "x": int(m.get("x", 0) or 0),
                "y": int(m.get("y", 0) or 0),
                "transform": transform,
                "transform_name": TRANSFORM_NAMES.get(transform, str(transform)),
                "focused": bool(m.get("focused", False)),
                "dpms": bool(m.get("dpmsStatus", True)),
                "vrr": bool(m.get("vrr", False)),
                "active_workspace": str(active_ws.get("name", "—")),
                "special_workspace": str(special_ws.get("name", "") or ""),
            }
        )
    return out


def read_workspaces() -> list[dict[str, Any]]:
    try:
        spaces = hyprctl_json("-j", "workspaces")
    except HyprError:
        return []
    out: list[dict[str, Any]] = []
    if isinstance(spaces, list):
        for ws in spaces:
            if isinstance(ws, dict):
                out.append(
                    {
                        "id": ws.get("id"),
                        "name": str(ws.get("name", "?")),
                        "windows": int(ws.get("windows", 0) or 0),
                        "monitor": str(ws.get("monitor", "")),
                        "last_window": str(ws.get("lastwindow", "") or ""),
                    }
                )
    out.sort(key=lambda w: (w["id"] is None, w["id"] if isinstance(w["id"], int) else 0, w["name"]))
    return out


def _format_key(key: str) -> str:
    mapping = {
        "mouse:272": "Mouse left",
        "mouse:273": "Mouse right",
        "mouse:274": "Mouse middle",
        "mouse:275": "Mouse back",
        "mouse:276": "Mouse forward",
    }
    if key in mapping:
        return mapping[key]
    if key.startswith("mouse:"):
        return key.replace("mouse:", "Mouse ")
    if len(key) == 1:
        return key.upper()
    return key


def _mods_from_mask(modmask: int) -> list[str]:
    mods: list[str] = []
    remaining = modmask
    for bit, name in MOD_BITS:
        if remaining & bit:
            mods.append(name)
            remaining &= ~bit
    if remaining:
        mods.append(f"MOD{remaining}")
    return mods


def _canonical_combo(mods: list[str], key: str) -> str:
    order = ("SUPER", "CTRL", "ALT", "SHIFT", "CAPS", "MOD2", "MOD3", "MOD5")
    ordered = [m for m in order if m in mods] + [m for m in mods if m not in order]
    k = key.upper() if len(key) == 1 else key
    return " + ".join([*ordered, k])


def _describe_command(cmd: str) -> str:
    cmd = cmd.strip()
    if cmd in ("kitty", "alacritty", "foot", "terminal"):
        return "Open terminal"
    if cmd in ("firefox", "chromium", "google-chrome-stable"):
        return "Open " + {"firefox": "Firefox", "chromium": "Chromium", "google-chrome-stable": "Chrome"}[cmd]
    if cmd == "ski":
        return "Open ski"
    if cmd == "playerctl play-pause":
        return "Play or pause media"
    if cmd == "playerctl next":
        return "Next track"
    if cmd == "playerctl previous":
        return "Previous track"
    if cmd.startswith("serpantinum msg toggle "):
        return "Toggle " + cmd[len("serpantinum msg toggle "):]
    if cmd.startswith("serpantinum msg workspace "):
        rest = cmd[len("serpantinum msg workspace "):].split()
        if rest:
            return f"Move window to workspace {rest[0]}" if "move" in rest[1:] else f"Switch to workspace {rest[0]}"
    if cmd == "serpantinum reload":
        return "Reload serpantinum"
    if cmd == "serpantinum lock":
        return "Lock screen"
    if cmd.startswith("serpantinum screenshot"):
        if "--full" in cmd and "--edit" in cmd:
            return "Full screenshot and edit"
        if "--full" in cmd:
            return "Full screenshot"
        if "--edit" in cmd:
            return "Screenshot and edit"
        return "Screenshot"
    if cmd.startswith("serpantinum volume "):
        action = cmd[len("serpantinum volume "):]
        return {"mute-toggle": "Mute or unmute", "mic-toggle": "Mute or unmute microphone",
                "lower": "Volume down", "raise": "Volume up"}.get(action, "Volume " + action)
    if cmd.startswith("serpantinum brightness "):
        action = cmd[len("serpantinum brightness "):]
        return "Brightness up" if action == "raise" else "Brightness down"
    return "Run " + cmd


def _eval_string_expr(expr: str, env: dict[str, str]) -> str | None:
    out: list[str] = []
    for part in [p.strip() for p in expr.split("..")]:
        if len(part) >= 2 and part[0] in ("'", '"') and part[-1] == part[0]:
            out.append(part[1:-1])
        elif part == "terminal":
            out.append("kitty")
        elif part in env:
            out.append(env[part])
        else:
            return None
    return "".join(out)


def _eval_combo_expr(expr: str, env: dict[str, str]) -> str | None:
    tokens: list[str] = []
    for part in [p.strip() for p in expr.split("..")]:
        if part == "mainMod":
            tokens.append("SUPER")
        elif len(part) >= 2 and part[0] in ("'", '"') and part[-1] == part[0]:
            tokens.append(part[1:-1])
        elif part in env:
            tokens.append(env[part])
        else:
            return None
    combo = "".join(tokens)
    pieces = [p.strip() for p in combo.split("+") if p.strip()]
    if not pieces:
        return None
    mods: list[str] = []
    keys: list[str] = []
    for piece in pieces:
        upper = piece.upper()
        if upper in ("SUPER", "SHIFT", "CTRL", "CONTROL", "ALT", "CAPS", "MOD2", "MOD3", "MOD5"):
            mods.append("CTRL" if upper == "CONTROL" else upper)
        else:
            keys.append(piece)
    if len(keys) != 1:
        return None
    return _canonical_combo(mods, keys[0])


def _describe_rhs(rhs: str, env: dict[str, str]) -> str | None:
    if "exec_cmd(" in rhs:
        start = rhs.find("exec_cmd(") + len("exec_cmd(")
        depth = 1
        i = start
        while i < len(rhs) and depth > 0:
            if rhs[i] == "(":
                depth += 1
            elif rhs[i] == ")":
                depth -= 1
            i += 1
        arg = rhs[start:i - 1].strip()
        cmd = _eval_string_expr(arg, env)
        return _describe_command(cmd) if cmd is not None else None
    if "window.drag()" in rhs:
        return "Drag window"
    if "window.resize()" in rhs:
        return "Resize window"
    if "window.resize({" in rhs:
        mx = re.search(r"x\s*=\s*(-?\d+)", rhs)
        my = re.search(r"y\s*=\s*(-?\d+)", rhs)
        x = int(mx.group(1)) if mx else 0
        y = int(my.group(1)) if my else 0
        if x < 0:
            return "Resize window left"
        if x > 0:
            return "Resize window right"
        if y < 0:
            return "Resize window up"
        if y > 0:
            return "Resize window down"
        return "Resize window"
    if "window.close()" in rhs:
        return "Close active window"
    if "window.fullscreen(" in rhs:
        return "Toggle maximized" if "maximized" in rhs else "Toggle fullscreen"
    if "window.float(" in rhs:
        return "Toggle floating"
    if "window.move({" in rhs:
        match = re.search(r'direction\s*=\s*"(\w+)"', rhs)
        if match:
            direction = {"l": "left", "r": "right", "u": "up", "d": "down"}.get(match.group(1), match.group(1))
            return f"Move window {direction}"
        return "Move window"
    if "focus({" in rhs:
        match = re.search(r'direction\s*=\s*"(\w+)"', rhs)
        if match:
            direction = {"l": "left", "r": "right", "u": "up", "d": "down"}.get(match.group(1), match.group(1))
            return f"Focus {direction}"
        return "Focus window"
    return None


def parse_keybind_descriptions() -> dict[str, str]:
    """Read keybinds.lua for readable descriptions of Lua bindings.

    hyprctl only reports internal function ids for Lua binds, so this small
    reader fills the gaps for the common declarative hl.bind(...) forms. Any
    bind it cannot describe stays as "Lua action".
    """
    path = CONFIG_DIR / "keybinds.lua"
    if not path.is_file():
        return {}
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {}
    descriptions: dict[str, str] = {}
    bind_re = re.compile(r"hl\.bind\(\s*(.*?),\s*(hl\.dsp\..*|function\(.*)\s*$")
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line.startswith("hl.bind("):
            continue
        match = bind_re.match(line)
        if not match:
            continue
        combo_expr, rhs = match.group(1), match.group(2)
        loop_vars = [i for i in range(1, 11)] if ".. key" in combo_expr or ".. ws" in rhs else [None]
        for i in loop_vars:
            env: dict[str, str] = {}
            if i is not None:
                env = {"ws": str(i), "key": str(i % 10)}
            combo = _eval_combo_expr(combo_expr, env)
            if not combo:
                continue
            desc = _describe_rhs(rhs, env)
            if desc and combo not in descriptions:
                descriptions[combo] = desc
    return descriptions


def format_bind(bind: dict[str, Any], fallback_action: str | None = None) -> dict[str, Any]:
    modmask = int(bind.get("modmask", 0) or 0)
    mods = _mods_from_mask(modmask)
    key = _format_key(str(bind.get("key", "")))
    keys = [*mods, key]
    description = str(bind.get("description", "") or "").strip()
    dispatcher = str(bind.get("dispatcher", "") or "")
    arg = str(bind.get("arg", "") or "").strip()
    friendly = bool(description)
    if description:
        action = description
    elif fallback_action:
        action = fallback_action
        friendly = True
    elif dispatcher == "__lua":
        action = "Lua action"
    elif dispatcher in ("exec", "execr"):
        action = f"Run {arg}" if arg else "Run command"
    elif dispatcher == "killactive":
        action = "Close active window"
    elif dispatcher == "fullscreen":
        action = "Toggle fullscreen"
    elif dispatcher == "togglefloating":
        action = "Toggle floating"
    elif dispatcher == "workspace":
        action = f"Workspace {arg}" if arg else "Switch workspace"
    elif dispatcher == "movetoworkspace":
        action = f"Move to workspace {arg}" if arg else "Move to workspace"
    elif dispatcher == "movefocus":
        action = f"Focus {arg}" if arg else "Move focus"
    elif dispatcher == "movewindow":
        action = f"Move window {arg}" if arg else "Move window"
    elif dispatcher == "resizeactive":
        action = "Resize window"
    elif dispatcher in ("global", "pass", "submap", "layoutmsg"):
        action = f"{dispatcher} {arg}".strip()
    else:
        action = f"{dispatcher} {arg}".strip() or "Action"
    return {
        "keys": keys,
        "key": key,
        "mods": mods,
        "action": action,
        "description": description,
        "dispatcher": dispatcher,
        "arg": arg,
        "repeat": bool(bind.get("repeat", False)),
        "locked": bool(bind.get("locked", False)),
        "has_description": friendly,
    }


def read_binds() -> list[dict[str, Any]]:
    try:
        binds = hyprctl_json("-j", "binds")
    except HyprError:
        return []
    fallback = parse_keybind_descriptions()
    out: list[dict[str, Any]] = []
    for b in binds:
        if not isinstance(b, dict):
            continue
        mods = _mods_from_mask(int(b.get("modmask", 0) or 0))
        combo = _canonical_combo(mods, str(b.get("key", "")))
        out.append(format_bind(b, fallback.get(combo)))
    out.sort(key=_bind_sort_key)
    return out


def _bind_sort_key(bind: dict[str, Any]) -> tuple[Any, ...]:
    mods = bind["mods"]
    if mods[:1] == ["SUPER"]:
        rank = 0
    elif "SUPER" in mods:
        rank = 1
    elif mods:
        rank = 2
    else:
        rank = 3
    return (rank, mods, bind["key"].lower(), bind["action"].lower())


def read_version() -> str:
    try:
        first = run_hyprctl("version").splitlines()[0].strip()
    except (HyprError, IndexError):
        return "Hyprland"
    match = re.search(r"Hyprland\s+(\S+)", first)
    return f"Hyprland {match.group(1)}" if match else "Hyprland"


def config_errors() -> str:
    try:
        return run_hyprctl("configerrors").strip()
    except HyprError as exc:
        return str(exc)


def read_config_files() -> list[dict[str, Any]]:
    files: list[dict[str, Any]] = []
    if not HYPR_DIR.is_dir():
        return files
    candidates = [HYPR_DIR / "hyprland.lua", *sorted(CONFIG_DIR.glob("*.lua"))]
    seen: set[Path] = set()
    for path in candidates:
        if path in seen or not path.is_file():
            continue
        seen.add(path)
        try:
            stat = path.stat()
        except OSError:
            continue
        files.append(
            {
                "name": path.name,
                "path": str(path),
                "relative": str(path.relative_to(HYPR_DIR)),
                "size": stat.st_size,
                "mtime": stat.st_mtime,
                "generated": path == GUI_LUA,
            }
        )
    return files


def read_snapshot() -> dict[str, Any]:
    """Everything the UI needs on startup or after an external reload."""
    # Fail loudly if Hyprland is unreachable so the app can show a clear error.
    version = read_version()
    values = read_options()
    animations = read_animations()
    return {
        "values": values,
        "animations": animations,
        "curves": available_curves(),
        "monitors": read_monitors(),
        "workspaces": read_workspaces(),
        "binds": read_binds(),
        "version": version,
        "errors": config_errors(),
        "files": read_config_files(),
    }


# --------------------------------------------------------------------------- writing


def _lua_string(value: str) -> str:
    escaped = (
        value.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\r", "\\r")
        .replace("\t", "\\t")
    )
    return f'"{escaped}"'


def _lua_scalar(value: Any, kind: str) -> str:
    if kind == "bool":
        return "true" if value else "false"
    if kind == "int":
        return str(int(round(float(value))))
    if kind == "float":
        num = float(value)
        text = f"{num:.4f}".rstrip("0")
        if text.endswith("."):
            text += "0"
        return text
    return _lua_string(str(value))


def _lua_key(key: str) -> str:
    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
        return key
    return f"[{_lua_string(key)}]"


def _render_table(tree: dict[str, Any], indent: int = 0) -> list[str]:
    pad = " " * indent
    inner = " " * (indent + 2)
    lines: list[str] = []
    for key, value in tree.items():
        if isinstance(value, dict):
            lines.append(f"{inner}{_lua_key(key)} = {{")
            lines.extend(_render_table(value, indent + 2))
            lines.append(f"{inner}}},")
        else:
            rendered, kind = value
            lines.append(f"{inner}{_lua_key(key)} = {_lua_scalar(rendered, kind)},")
    return lines


def render_gui_lua(values: dict[str, Any], animations: dict[str, dict[str, Any]]) -> str:
    """Build the complete generated override file.

    Every managed key is written explicitly, so the file is a self-contained
    snapshot of what the GUI shows. It is loaded after settings.lua.
    """
    tree: dict[str, Any] = {}
    for field in FIELDS:
        value = values.get(field.key, field.default)
        parts = field.key.split(".")
        node = tree
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        node[parts[-1]] = (value, field.kind)

    lines: list[str] = [
        "-- Generated by Hyprland Settings.",
        "-- Loaded after settings.lua, so these values win over the hand-written defaults.",
        "-- Edit values in the app; this file is rewritten on every Apply.",
        "",
        "hl.config({",
    ]
    lines.extend(_render_table(tree, 0))
    lines.append("})")
    lines.append("")
    lines.append("-- Animation leaves")
    for leaf in LEAVES:
        state = animations.get(leaf.name, {})
        enabled = bool(state.get("enabled", leaf.default_enabled))
        speed = float(state.get("speed", leaf.default_speed))
        bezier = str(state.get("bezier", leaf.default_bezier) or "default")
        style = str(state.get("style", leaf.default_style) or "")
        speed_text = f"{speed:.2f}".rstrip("0").rstrip(".") if "." in f"{speed:.2f}" else str(speed)
        if "." not in speed_text:
            speed_text = speed_text
        pieces = [
            f'leaf = "{leaf.name}"',
            f"enabled = {'true' if enabled else 'false'}",
            f"speed = {speed_text}",
            f"bezier = {_lua_string(bezier)}",
        ]
        if leaf.styles:
            pieces.append(f"style = {_lua_string(style)}")
        lines.append(f"hl.animation({{ {', '.join(pieces)} }})")
    lines.append("")
    return "\n".join(lines)


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp-{os.getpid()}")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _reload_and_check() -> str:
    run_hyprctl("reload")
    time.sleep(0.35)
    return config_errors()


def apply_gui_lua(values: dict[str, Any], animations: dict[str, dict[str, Any]]) -> str:
    """Write gui.lua, reload, and roll back automatically if the config breaks."""
    previous = GUI_LUA.read_text(encoding="utf-8") if GUI_LUA.is_file() else None
    text = render_gui_lua(values, animations)
    _atomic_write(GUI_LUA, text)
    try:
        errors = _reload_and_check()
    except HyprError as exc:
        errors = str(exc)
    if errors:
        # Put the last known-good file back so a bad edit never leaves Hyprland broken.
        try:
            if previous is None:
                GUI_LUA.unlink(missing_ok=True)
            else:
                _atomic_write(GUI_LUA, previous)
            _reload_and_check()
        except HyprError:
            pass
        raise HyprError(errors)
    return text


def reset_gui_lua() -> None:
    """Drop every GUI override and return to the hand-written config."""
    previous = GUI_LUA.read_text(encoding="utf-8") if GUI_LUA.is_file() else None
    _atomic_write(GUI_LUA, "hl.config({})\n")
    try:
        errors = _reload_and_check()
    except HyprError as exc:
        errors = str(exc)
    if errors:
        try:
            if previous is None:
                GUI_LUA.unlink(missing_ok=True)
            else:
                _atomic_write(GUI_LUA, previous)
            _reload_and_check()
        except HyprError:
            pass
        raise HyprError(errors)


def reload_hyprland() -> str:
    return _reload_and_check()


def gui_lua_text() -> str:
    if not GUI_LUA.is_file():
        return ""
    return GUI_LUA.read_text(encoding="utf-8")
