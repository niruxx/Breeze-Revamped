#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Installing Veggero and Veggero Dark themes for KDE Plasma 6..."

# Color schemes
mkdir -p "$HOME/.local/share/color-schemes"
cp -f "$SCRIPT_DIR/color-schemes/Veggero.colors" "$HOME/.local/share/color-schemes/"
cp -f "$SCRIPT_DIR/color-schemes/VeggeroDark.colors" "$HOME/.local/share/color-schemes/"

# Plasma 6 Desktop Styles
mkdir -p "$HOME/.local/share/plasma/desktoptheme"
for theme in Veggero VeggeroDark; do
    rm -rf "$HOME/.local/share/plasma/desktoptheme/$theme"
    cp -r "$SCRIPT_DIR/plasma/desktoptheme/$theme" "$HOME/.local/share/plasma/desktoptheme/"
done

# Aurorae Window Decorations
mkdir -p "$HOME/.local/share/aurorae/themes"
for theme in Veggero VeggeroDark; do
    rm -rf "$HOME/.local/share/aurorae/themes/$theme"
    cp -r "$SCRIPT_DIR/aurorae/themes/$theme" "$HOME/.local/share/aurorae/themes/"
done

# Global Themes (Look and Feel)
mkdir -p "$HOME/.local/share/plasma/look-and-feel"
for theme in Veggero VeggeroDark; do
    rm -rf "$HOME/.local/share/plasma/look-and-feel/$theme"
    cp -r "$SCRIPT_DIR/plasma/look-and-feel/$theme" "$HOME/.local/share/plasma/look-and-feel/"
done

# Cursor Theme (Adwaita-inspired)
mkdir -p "$HOME/.local/share/icons"
rm -rf "$HOME/.local/share/icons/VeggeroCursor"
cp -r "$SCRIPT_DIR/icons/VeggeroCursor" "$HOME/.local/share/icons/"

echo "Done! You can now select 'Veggero' or 'Veggero Dark' in:"
echo "  - System Settings -> Colors & Themes -> Global Theme"
echo "  - System Settings -> Colors & Themes -> Colors"
echo "  - System Settings -> Colors & Themes -> Plasma Style"
echo "  - System Settings -> Colors & Themes -> Window Decorations"
echo "  - System Settings -> Colors & Themes -> Cursors (Veggero Cursor)"
