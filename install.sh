#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="${HOME}/.local/bin"
APP_DIR="${HOME}/.local/share/applications"
HYPR_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/hypr"
CONFIG_DIR="$HYPR_DIR/config"
GUI_LUA="$CONFIG_DIR/gui.lua"

mkdir -p "$BIN_DIR" "$APP_DIR" "$CONFIG_DIR"

chmod +x "$REPO_DIR/hyprland-settings" "$REPO_DIR/app.py"
ln -sfn "$REPO_DIR/hyprland-settings" "$BIN_DIR/hyprland-settings"
echo "Linked $BIN_DIR/hyprland-settings"

cat > "$APP_DIR/hyprland-settings.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Hyprland Settings
Comment=Configure Hyprland: appearance, layout, input, animations and keybinds
Exec=$REPO_DIR/hyprland-settings
Icon=$REPO_DIR/assets/hyprland-settings.svg
Terminal=false
Categories=Settings;System;
Keywords=hyprland;compositor;settings;config;animations;keybinds;
StartupNotify=true
StartupWMClass=hyprland-settings
EOF
echo "Installed desktop entry"

if [ ! -f "$GUI_LUA" ]; then
  printf 'hl.config({})\n' > "$GUI_LUA"
  echo "Created $GUI_LUA"
fi

if [ -f "$HYPR_DIR/hyprland.lua" ]; then
  if ! grep -q 'require("config/gui")' "$HYPR_DIR/hyprland.lua"; then
    printf '\nrequire("config/gui")\n' >> "$HYPR_DIR/hyprland.lua"
    echo "Added require(\"config/gui\") to hyprland.lua"
    if command -v hyprctl >/dev/null 2>&1 && [ -n "${WAYLAND_DISPLAY:-}" ]; then
      hyprctl reload >/dev/null 2>&1 || true
    fi
  fi
else
  echo "Warning: $HYPR_DIR/hyprland.lua not found; add require(\"config/gui\") at the end of your config."
fi

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$APP_DIR" >/dev/null 2>&1 || true
fi

echo "Done. Launch with: hyprland-settings"
