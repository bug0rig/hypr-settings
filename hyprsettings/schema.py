"""Declarative description of everything the settings app can edit.

Each field knows its Lua path (what we write to gui.lua) and its hyprctl option
path (what we read back from the running compositor).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Field:
    key: str
    opt: str
    label: str
    description: str
    kind: str  # int | float | bool | str | choice
    default: Any
    page: str
    section: str
    minimum: float | None = None
    maximum: float | None = None
    step: float | None = None
    choices: tuple[tuple[str, str], ...] = ()
    suffix: str = ""
    display: str = ""  # "" | "percent" | "signed" | "x"
    placeholder: str = ""


@dataclass(frozen=True)
class Leaf:
    name: str
    label: str
    description: str
    styles: tuple[str, ...]
    default_style: str
    default_speed: float = 5.0
    default_enabled: bool = True
    default_bezier: str = "default"


@dataclass(frozen=True)
class Page:
    id: str
    title: str
    subtitle: str
    icon: str


PAGES: tuple[Page, ...] = (
    Page("appearance", "Appearance", "Window shape, transparency and effects", "appearance"),
    Page("layout", "Layout", "Gaps, tiling behaviour and compositor details", "layout"),
    Page("input", "Input", "Keyboard, pointer and touchpad", "keyboard"),
    Page("animations", "Animations", "Timing, motion style and curves", "motion"),
    Page("monitors", "Monitors", "Connected displays and workspaces", "monitor"),
    Page("keybinds", "Keybinds", "Active bindings in the running compositor", "command"),
    Page("config", "Config", "Files, reload and override controls", "file"),
)


FIELDS: tuple[Field, ...] = (
    # ---------------------------------------------------------------- Appearance
    Field(
        "general.border_size", "general:border_size", "Border size",
        "Outline drawn around the active window", "int", 2,
        "appearance", "Window shape", 0, 10, 1, suffix="px",
    ),
    Field(
        "decoration.rounding", "decoration:rounding", "Corner rounding",
        "Corner radius for windows and panels", "int", 8,
        "appearance", "Window shape", 0, 30, 1, suffix="px",
    ),
    Field(
        "decoration.active_opacity", "decoration:active_opacity", "Active opacity",
        "Opacity of the focused window", "float", 1.0,
        "appearance", "Window shape", 0.4, 1.0, 0.01, display="percent",
    ),
    Field(
        "decoration.inactive_opacity", "decoration:inactive_opacity", "Inactive opacity",
        "Opacity of unfocused windows", "float", 1.0,
        "appearance", "Window shape", 0.4, 1.0, 0.01, display="percent",
    ),
    Field(
        "decoration.dim_inactive", "decoration:dim_inactive", "Dim inactive windows",
        "Darken unfocused windows to push them back", "bool", False,
        "appearance", "Window shape",
    ),
    Field(
        "decoration.dim_strength", "decoration:dim_strength", "Dim strength",
        "How strongly unfocused windows are darkened", "float", 0.5,
        "appearance", "Window shape", 0.0, 1.0, 0.05, display="percent",
    ),
    Field(
        "decoration.blur.enabled", "decoration:blur:enabled", "Blur",
        "Blur whatever sits behind translucent surfaces", "bool", True,
        "appearance", "Effects",
    ),
    Field(
        "decoration.blur.size", "decoration:blur:size", "Blur size",
        "Radius of the blur kernel", "int", 8,
        "appearance", "Effects", 1, 16, 1, suffix="px",
    ),
    Field(
        "decoration.blur.passes", "decoration:blur:passes", "Blur passes",
        "More passes give a smoother, softer blur", "int", 3,
        "appearance", "Effects", 1, 6, 1,
    ),
    Field(
        "decoration.blur.new_optimizations", "decoration:blur:new_optimizations", "Fast blur path",
        "Use Hyprland's optimised blur implementation", "bool", True,
        "appearance", "Effects",
    ),
    Field(
        "decoration.shadow.enabled", "decoration:shadow:enabled", "Window shadows",
        "Draw a soft shadow behind windows", "bool", True,
        "appearance", "Effects",
    ),
    Field(
        "decoration.shadow.range", "decoration:shadow:range", "Shadow range",
        "How far the shadow reaches from the window", "int", 4,
        "appearance", "Effects", 0, 40, 1, suffix="px",
    ),
    Field(
        "decoration.shadow.scale", "decoration:shadow:scale", "Shadow scale",
        "Size of the shadow relative to the window", "float", 1.0,
        "appearance", "Effects", 0.0, 2.0, 0.05, display="x",
    ),

    # -------------------------------------------------------------------- Layout
    Field(
        "general.gaps_in", "general:gaps_in", "Inner gaps",
        "Space between tiled windows", "int", 5,
        "layout", "Gaps", 0, 30, 1, suffix="px",
    ),
    Field(
        "general.gaps_out", "general:gaps_out", "Outer gaps",
        "Space between windows and the screen edge", "int", 20,
        "layout", "Gaps", 0, 60, 1, suffix="px",
    ),
    Field(
        "general.float_gaps", "general:float_gaps", "Floating gaps",
        "Gap between a floating window and the tile beneath", "int", 0,
        "layout", "Gaps", 0, 60, 1, suffix="px",
    ),
    Field(
        "general.layout", "general:layout", "Tiling layout",
        "How new windows are placed on screen", "choice", "dwindle",
        "layout", "Window behaviour",
        choices=(("dwindle", "Dwindle"), ("master", "Master")),
    ),
    Field(
        "general.resize_on_border", "general:resize_on_border", "Resize on border",
        "Drag the outer edge of a window to resize it", "bool", False,
        "layout", "Window behaviour",
    ),
    Field(
        "general.extend_border_grab_area", "general:extend_border_grab_area", "Border grab area",
        "Extra hit area around the resize border", "int", 15,
        "layout", "Window behaviour", 0, 60, 1, suffix="px",
    ),
    Field(
        "general.no_focus_fallback", "general:no_focus_fallback", "No focus fallback",
        "Keep focus in place when the focused window disappears", "bool", False,
        "layout", "Window behaviour",
    ),
    Field(
        "general.allow_tearing", "general:allow_tearing", "Allow tearing",
        "Let windows opt into immediate presentation for games", "bool", False,
        "layout", "Window behaviour",
    ),
    Field(
        "misc.focus_on_activate", "misc:focus_on_activate", "Focus on activate",
        "Focus a window when an app requests activation", "bool", True,
        "layout", "Compositor details",
    ),
    Field(
        "binds.workspace_back_and_forth", "binds:workspace_back_and_forth", "Workspace back and forth",
        "Re-selecting the active workspace jumps to the previous one", "bool", False,
        "layout", "Compositor details",
    ),
    Field(
        "misc.font_family", "misc:font_family", "Font family",
        "Font used by Hyprland's own tooltips and notifications", "str", "Sans",
        "layout", "Compositor details", placeholder="Noto Sans",
    ),
    Field(
        "misc.disable_hyprland_logo", "misc:disable_hyprland_logo", "Hide Hyprland logo",
        "Do not draw the logo on an empty desktop", "bool", False,
        "layout", "Compositor details",
    ),
    Field(
        "misc.disable_splash_rendering", "misc:disable_splash_rendering", "Disable splash text",
        "Hide the small startup splash text", "bool", False,
        "layout", "Compositor details",
    ),

    # --------------------------------------------------------------------- Input
    Field(
        "input.kb_layout", "input:kb_layout", "Layouts",
        "Comma-separated XKB layouts, for example us,ru", "str", "us",
        "input", "Keyboard", placeholder="us,ru",
    ),
    Field(
        "input.kb_variant", "input:kb_variant", "Variants",
        "Optional XKB variant for each layout", "str", "",
        "input", "Keyboard", placeholder="dvorak",
    ),
    Field(
        "input.kb_options", "input:kb_options", "Options",
        "XKB options such as grp:alt_shift_toggle", "str", "",
        "input", "Keyboard", placeholder="grp:alt_shift_toggle",
    ),
    Field(
        "input.repeat_rate", "input:repeat_rate", "Repeat rate",
        "Key repeats per second while held", "int", 25,
        "input", "Keyboard", 10, 100, 1, suffix="/s",
    ),
    Field(
        "input.repeat_delay", "input:repeat_delay", "Repeat delay",
        "Wait before a held key starts repeating", "int", 600,
        "input", "Keyboard", 100, 1000, 25, suffix="ms",
    ),
    Field(
        "input.accel_profile", "input:accel_profile", "Pointer acceleration",
        "Curve applied to pointer movement", "choice", "adaptive",
        "input", "Pointer and touchpad",
        choices=(("adaptive", "Adaptive"), ("flat", "Flat"), ("", "System default")),
    ),
    Field(
        "input.sensitivity", "input:sensitivity", "Pointer sensitivity",
        "Shift pointer speed; 0 keeps the device default", "float", 0.0,
        "input", "Pointer and touchpad", -1.0, 1.0, 0.05, display="signed",
    ),
    Field(
        "input.touchpad.natural_scroll", "input:touchpad:natural_scroll", "Natural scroll",
        "Content follows your fingers", "bool", True,
        "input", "Pointer and touchpad",
    ),
    Field(
        "input.touchpad.disable_while_typing", "input:touchpad:disable_while_typing",
        "Disable while typing",
        "Ignore touchpad input shortly after a key press", "bool", True,
        "input", "Pointer and touchpad",
    ),
    Field(
        "input.touchpad.tap_to_click", "input:touchpad:tap-to-click", "Tap to click",
        "A quick tap acts as a click", "bool", True,
        "input", "Pointer and touchpad",
    ),
    Field(
        "input.touchpad.clickfinger_behavior", "input:touchpad:clickfinger_behavior",
        "Clickfinger behaviour",
        "One, two or three fingers map to left, right and middle click", "bool", False,
        "input", "Pointer and touchpad",
    ),
    Field(
        "input.touchpad.scroll_factor", "input:touchpad:scroll_factor", "Scroll factor",
        "Multiplier for touchpad scrolling speed", "float", 1.0,
        "input", "Pointer and touchpad", 0.25, 2.0, 0.05, display="x",
    ),

    # ---------------------------------------------------------------- Animations
    Field(
        "animations.enabled", "animations:enabled", "Animations",
        "Master switch for every animation below", "bool", True,
        "animations", "Master",
    ),
    Field(
        "animations.workspace_wraparound", "animations:workspace_wraparound",
        "Workspace wraparound",
        "Animate across the wrap point when switching workspaces", "bool", False,
        "animations", "Master",
    ),
)


LEAVES: tuple[Leaf, ...] = (
    Leaf(
        "windows", "Windows", "Open and close", (
            "popin 80%", "popin 60%", "popin 90%", "slide", "slidefade 20%", "fade",
        ), default_style="popin 80%",
    ),
    Leaf(
        "windowsOut", "Windows out", "Close animation", (
            "popin 80%", "popin 60%", "popin 90%", "slide", "slidefade 20%", "fade",
        ), default_style="popin 80%",
    ),
    Leaf(
        "layers", "Layers", "Shell panels and overlays", (
            "fade", "slide", "slidefade 20%", "popin 80%",
        ), default_style="fade",
    ),
    Leaf(
        "layersIn", "Layers in", "Panel open", (
            "fade", "slide", "slidefade 20%", "popin 80%",
        ), default_style="fade",
    ),
    Leaf(
        "layersOut", "Layers out", "Panel close", (
            "fade", "slide", "slidefade 20%", "popin 80%",
        ), default_style="fade",
    ),
    Leaf(
        "fade", "Fade", "Generic opacity fade", (),
        default_style="",
    ),
    Leaf(
        "workspaces", "Workspaces", "Workspace switch", (
            "slide", "slidevert", "slidefade 20%", "slidefadevert 20%", "fade",
        ), default_style="slide",
    ),
    Leaf(
        "specialWorkspaceIn", "Special in", "Scratchpad open", (
            "fade", "slide", "slidevert", "slidefade 20%",
        ), default_style="fade",
    ),
    Leaf(
        "specialWorkspaceOut", "Special out", "Scratchpad close", (
            "fade", "slide", "slidevert", "slidefade 20%",
        ), default_style="fade",
    ),
)

FIELDS_BY_KEY: dict[str, Field] = {f.key: f for f in FIELDS}
LEAVES_BY_NAME: dict[str, Leaf] = {leaf.name: leaf for leaf in LEAVES}


def fields_for(page: str) -> tuple[Field, ...]:
    return tuple(f for f in FIELDS if f.page == page)


def fields_for_section(page: str, section: str) -> tuple[Field, ...]:
    return tuple(f for f in FIELDS if f.page == page and f.section == section)


def sections_for(page: str) -> tuple[str, ...]:
    seen: list[str] = []
    for f in FIELDS:
        if f.page == page and f.section not in seen:
            seen.append(f.section)
    return tuple(seen)


def default_values() -> dict[str, Any]:
    return {f.key: f.default for f in FIELDS}


def default_animations() -> dict[str, dict[str, Any]]:
    return {
        leaf.name: {
            "enabled": leaf.default_enabled,
            "speed": leaf.default_speed,
            "style": leaf.default_style,
            "bezier": leaf.default_bezier,
        }
        for leaf in LEAVES
    }
