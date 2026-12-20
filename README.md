# Hypr Settings

A native Rust desktop app for configuring Hyprland. Adjust common window,
appearance, and input settings through a GUI, or edit `hyprland.conf` directly.
Saving updates the directives managed by the GUI while preserving other
configuration lines and custom binds.

## Features

- General: gaps, border size, layout, and resize-on-border behavior.
- Appearance: rounding, opacity, and blur.
- Input: keyboard layout, pointer sensitivity, focus behavior, and Num Lock.
- Config editor for custom Hyprland directives.
- Saves atomically to `~/.config/hypr/hyprland.conf`.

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

The app does not restart or reload Hyprland automatically. Apply saved changes
using your normal Hyprland reload workflow.

## Tests

```sh
cargo test
```
