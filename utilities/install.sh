#!/bin/sh
# Install Veyrion Utilities for the current user (no root needed).
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PREFIX=${PREFIX:-"$HOME/.local"}
mkdir -p "$PREFIX/bin" "$PREFIX/share/applications" "$PREFIX/share/icons/hicolor/scalable/apps"
for app in "$ROOT"/apps/veyrion-*.py; do
  name=$(basename "$app" .py)
  cp "$app" "$PREFIX/bin/$name"
  chmod +x "$PREFIX/bin/$name"
done
cp "$ROOT"/desktop/*.desktop "$PREFIX/share/applications/"
cp "$ROOT"/icons/*.svg "$PREFIX/share/icons/hicolor/scalable/apps/"
echo "Veyrion Utilities installed to $PREFIX"
echo "Make sure $PREFIX/bin is on PATH. Arabic UI: VEYRION_LANG=ar veyrion-calculator"
