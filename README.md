# Hypr Settings

A native Rust desktop app for configuring Hyprland. Adjust common window,
appearance, and input settings through a GUI, with native support for
Hyprland's Lua configuration and module system.

## Features

- General: gaps, border size, layout, and resize-on-border behavior.
- Appearance: rounding, opacity, and blur.
- Input: keyboard layout, pointer sensitivity, focus behavior, and Num Lock.
- Browse and edit multiple `.lua` modules under `~/.config/hypr`.
- Stores GUI-managed settings in `hypr-settings.lua`, loaded through
  `require("hypr-settings")` from `hyprland.lua`.
- Saves modules atomically and leaves your existing Lua setup intact.

## Run

Install the system libraries required by `eframe` for your Linux distribution,
then run:

```sh
cargo run --release
```

Prebuilt Linux x86_64 archives are published on the
[GitHub Releases page](https://github.com/bug0rig/hypr-settings/releases). Extract
the archive and run `./hypr-settings`. The binary uses your system's Wayland/X11
and OpenGL libraries.

Save changes, then reload Hyprland for them to take effect. Newly created Lua
modules need a `require("module-name")` in `hyprland.lua` to be loaded.

## Tests

```sh
cargo test
```
