#!/usr/bin/env bash
# Install impulse-proton / wand-proton, patched Proton overlay, and Scale Control GUI.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WP_DIR="$HOME/.local/share/wand-proton"
BIN_DIR="$HOME/.local/bin"
APP_DIR="$HOME/.local/share/applications"
COMPAT_DIR="$HOME/.local/share/Steam/compatibilitytools.d"
BASE_PROTON="${BASE_PROTON:-$COMPAT_DIR/Proton-CachyOS Latest}"
PATCHED_PROTON="$COMPAT_DIR/Proton-CachyOS-Wand"
DIST_DIR="${DIST_DIR:-$REPO_ROOT/dist}"

if [ ! -f "$DIST_DIR/wine11/x86_64-windows/crypt32.dll" ]; then
  echo "Prebuilt open-source Wine DLLs not found in $DIST_DIR."
  echo "Either download the release tarball into $DIST_DIR or run:"
  echo "  ./scripts/build-wine-dlls.sh"
  exit 1
fi

mkdir -p "$WP_DIR/patches/wine11/x86_64-windows" "$WP_DIR/bin" "$WP_DIR/Wand" "$WP_DIR/roaming" "$WP_DIR/Impulse" "$BIN_DIR" "$APP_DIR"

cp "$DIST_DIR/wine11/x86_64-windows/"*.dll "$WP_DIR/patches/wine11/x86_64-windows/"
cp "$DIST_DIR/bin/wand_launch.exe" "$WP_DIR/bin/wand_launch.exe"
cp "$REPO_ROOT/bin/wand-proton" "$BIN_DIR/wand-proton"
chmod +x "$BIN_DIR/wand-proton"
ln -sf "$BIN_DIR/wand-proton" "$BIN_DIR/impulse-proton"

cp "$REPO_ROOT/gui/control.py" "$WP_DIR/control.py"
chmod +x "$WP_DIR/control.py"
cat > "$BIN_DIR/wand-proton-control" <<EOF
#!/usr/bin/env bash
exec python3 "$WP_DIR/control.py" "\$@"
EOF
chmod +x "$BIN_DIR/wand-proton-control"

cat > "$APP_DIR/wand-proton-control.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Impulse / Wand Proton Control
Comment=Configure UI scale, borderless dark mode, and client for Impulse & Wand on Steam Proton
Exec=$BIN_DIR/wand-proton-control
Icon=applications-games
Terminal=false
Categories=Game;Utility;
Keywords=Impulse;Wand;WeMod;Proton;Steam;Trainer;Scale;
EOF
update-desktop-database "$APP_DIR" 2>/dev/null || true

if [ -d "$BASE_PROTON" ]; then
  echo "Creating zero-copy hardlink overlay at $PATCHED_PROTON..."
  rm -rf "$PATCHED_PROTON"
  cp -al "$BASE_PROTON" "$PATCHED_PROTON"
  for dll in crypt32.dll dwrite.dll directmanipulation.dll dwmapi.dll uiautomationcore.dll; do
    rm -f "$PATCHED_PROTON/files/lib/wine/x86_64-windows/$dll"
    cp "$WP_DIR/patches/wine11/x86_64-windows/$dll" "$PATCHED_PROTON/files/lib/wine/x86_64-windows/$dll"
  done
  rm -f "$PATCHED_PROTON/compatibilitytool.vdf"
  cat > "$PATCHED_PROTON/compatibilitytool.vdf" <<'VDF'
"compatibilitytools"
{
  "compat_tools"
  {
    "Proton-CachyOS-Wand"
    {
      "install_path" "."
      "display_name" "Proton-CachyOS Latest (Wand/Impulse Patch)"
      "from_oslist"  "windows"
      "to_oslist"    "linux"
    }
  }
}
VDF
else
  echo "Note: Base Proton not found at '$BASE_PROTON'. Set BASE_PROTON=/path/to/Proton and re-run."
fi

echo ""
echo "Installed cleanly!"
echo "Steam Launch Options (any game): impulse-proton %command%"
echo "Scale & Client Control GUI:      wand-proton-control"
