# Hyprland Settings

A native desktop app for configuring [Hyprland](https://hyprland.org) on its modern Lua configuration. It edits live compositor options, previews them before applying, writes a generated override file, and reloads Hyprland safely — rolling back automatically if the new config has errors.

Built with Python and PySide6 (Qt 6 Widgets), with a custom dark crimson interface drawn to match the desktop.

![Hyprland Settings — Appearance page](docs/screenshot.png)

## Features

- **Appearance** — border size, corner rounding, active/inactive opacity, dim inactive, blur, and shadow, with a live mock desktop.
- **Layout** — inner/outer/floating gaps, dwindle vs. master, resize on border, focus behavior, tearing, and compositor details, with a gap preview.
- **Input** — keyboard layouts, variants, XKB options, repeat rate/delay, pointer profile and sensitivity, natural scroll, touchpad behavior.
- **Animations** — master switches plus all 9 animation leaves (enabled, speed, style, curve) and a motion preview that replays the Windows animation.
- **Monitors** — read-only details for each output (resolution, refresh, scale, rotation, VRR, DPMS, active workspace) and active workspaces.
- **Keybinds** — read-only list of active binds with a filter box. Keybinds declared in `keybinds.lua` get readable descriptions.
- **Config** — config health and errors, file list with sizes/dates, reload, open the config folder or any file, and reset all GUI overrides.
- Dirty tracking with header **Apply / Revert**, `Ctrl+Enter` to apply, `Ctrl+R` to reload.
- Frameless custom window with custom-painted switches, sliders, selects, line icons, and a low-key red/black palette.

## Requirements

- Hyprland with Lua configuration support (`hl.config`, `hl.animation`) — developed on Hyprland **0.56.2**.
- Python 3.10+ with **PySide6** (Qt 6 Widgets and QtSvg), PySide6 **6.11.2** tested.
- `hyprctl` in `PATH`, and a running Wayland session (X11 works too).

## Install

```sh
git clone https://github.com/bug0rig/hypr-settings.git
cd hypr-settings
./install.sh
```

`install.sh` does three things:

1. Symlinks `hyprland-settings` into `~/.local/bin` and installs a desktop entry to `~/.local/share/applications`.
2. Creates `~/.config/hypr/config/gui.lua` if it doesn't exist (`hl.config({})`).
3. Adds `require("config/gui")` at the end of `~/.config/hypr/hyprland.lua` once, so the generated file is loaded last.

Then launch **Hyprland Settings** from your app launcher or run:

```sh
hyprland-settings
```

Useful flags: `--page appearance|layout|input|animations|monitors|keybinds|config` to open a page directly.

If you keep your Python packages in `~/.local/lib`, the launcher clears `LD_LIBRARY_PATH` before starting so user-local libraries can't clash with the system Qt Wayland plugin.

## How settings are stored

Hyprland Settings never edits `settings.lua`, `monitors.lua`, `keybinds.lua`, `switcher.lua`, or any other hand-written file.

- Every **Apply** rewrites `~/.config/hypr/config/gui.lua` with a full snapshot of the options managed by the app (40 options plus 9 animation leaves), then reloads Hyprland.
- `gui.lua` is loaded after `settings.lua`, so those values override the matching keys in `settings.lua` from the first Apply onward.
- **Config → Reset all overrides** writes `hl.config({})` back to `gui.lua` and reloads; your `settings.lua` values take effect again.

## Safety and rollback

Every apply and override reset follows the same sequence:

1. Write the new `gui.lua` atomically (temp file + rename).
2. `hyprctl reload`.
3. Read `hyprctl configerrors`.
4. If there are any errors, restore the previous `gui.lua` byte-for-byte and reload again, so a failed edit never leaves the compositor on a broken config.

When a write is rolled back, the app keeps your unsaved edits, shows the Hyprland error in a toast, and lists the rolled-back error on the Config page until the next reload, apply, or revert.

## Notes

- Monitors and keybinds are read-only views; edit `monitors.lua` / `keybinds.lua` for those.
- Keybind descriptions are parsed from declarative `hl.bind(...)` lines in `keybinds.lua`; anything else shows as "Lua action".
- To uninstall: remove `~/.local/bin/hyprland-settings`, `~/.local/share/applications/hyprland-settings.desktop`, the `require("config/gui")` line in `hyprland.lua`, and `~/.config/hypr/config/gui.lua` if you don't want the overrides anymore.

## Companion project

[hypr-mru-switcher](https://github.com/bug0rig/hypr-mru-switcher) — a KDE-style Alt+Tab MRU window switcher for Hyprland with a matching dark red overlay.

## License

MIT — see [LICENSE](LICENSE).
