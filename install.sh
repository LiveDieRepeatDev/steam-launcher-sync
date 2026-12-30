#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PREFIX="${PREFIX:-$HOME/.local}"
PACKAGE_DIR="$PREFIX/share/steam-launcher-sync"
BIN_DIR="$PREFIX/bin"

mkdir -p "$PACKAGE_DIR" "$BIN_DIR"
rm -rf "$PACKAGE_DIR/steam_launcher_sync"
cp -a "$ROOT/src/steam_launcher_sync" "$PACKAGE_DIR/steam_launcher_sync"

cat > "$BIN_DIR/steam-launcher-sync" <<EOF
#!/usr/bin/env bash
export PYTHONPATH="$PACKAGE_DIR\${PYTHONPATH:+:\$PYTHONPATH}"
exec python3 -m steam_launcher_sync "\$@"
EOF
chmod 755 "$BIN_DIR/steam-launcher-sync"

if ! python3 -c "import vdf, PIL, gi" >/dev/null 2>&1; then
  echo "steam-launcher-sync needs the Python modules vdf, Pillow, and PyGObject." >&2
  echo "On Arch/CachyOS: sudo pacman -S python-vdf python-pillow python-gobject gtk4 libadwaita" >&2
  exit 1
fi

APPLICATIONS_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
mkdir -p "$APPLICATIONS_DIR"
cat > "$APPLICATIONS_DIR/steam-launcher-sync.desktop" <<EOF
[Desktop Entry]
Name=Steam Launcher Sync
Comment=Sync Steam games into the application launcher
Exec=$BIN_DIR/steam-launcher-sync
Icon=steam
Terminal=false
Type=Application
Categories=Game;Utility;
EOF

"$BIN_DIR/steam-launcher-sync" enable
echo "Installed steam-launcher-sync to $BIN_DIR/steam-launcher-sync"
echo "Automatic sync is enabled."
