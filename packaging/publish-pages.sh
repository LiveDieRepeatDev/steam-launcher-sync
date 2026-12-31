#!/usr/bin/env bash
# Assemble the GitHub Pages package repositories.
# Expects built artifacts in the directories named by the environment:
#   ARCH_DIR, FEDORA_DIR, and optionally an existing Pages checkout in PAGES_DIR.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PAGES_DIR="${PAGES_DIR:-$ROOT/dist/pages}"
ARCH_DIR="${ARCH_DIR:-$ROOT/dist/arch}"
FEDORA_DIR="${FEDORA_DIR:-$ROOT/dist/fedora}"

mkdir -p "$PAGES_DIR/x86_64" "$PAGES_DIR/fedora"
touch "$PAGES_DIR/.nojekyll"

if compgen -G "$ARCH_DIR/*.pkg.tar.zst" >/dev/null; then
  cp -f "$ARCH_DIR"/*.pkg.tar.zst "$PAGES_DIR/x86_64/"
  (
    cd "$PAGES_DIR/x86_64"
    repo-add steam-launcher-sync.db.tar.gz ./*.pkg.tar.zst
    for name in steam-launcher-sync.db steam-launcher-sync.files; do
      if [ -L "$name" ]; then
        target="$(readlink "$name")"
        rm -f "$name"
        cp "$target" "$name"
      fi
    done
  )
fi

if compgen -G "$FEDORA_DIR/*.rpm" >/dev/null; then
  find "$PAGES_DIR/fedora" -maxdepth 1 -name '*.rpm' -delete
  cp -f "$FEDORA_DIR"/*.rpm "$PAGES_DIR/fedora/"
  cp -f "$ROOT/packaging/fedora/steam-launcher-sync.repo" "$PAGES_DIR/fedora/"
  createrepo_c --update "$PAGES_DIR/fedora"
fi

cat > "$PAGES_DIR/index.html" <<'EOF'
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>steam-launcher-sync packages</title>
</head>
<body>
  <h1>steam-launcher-sync packages</h1>
  <p>Install instructions are in the
    <a href="https://github.com/LiveDieRepeatDev/steam-launcher-sync">GitHub README</a>.</p>
  <ul>
    <li>Arch Linux / CachyOS: <code>https://livedierepeatdev.github.io/steam-launcher-sync/$arch</code></li>
    <li>Fedora: <code>https://livedierepeatdev.github.io/steam-launcher-sync/fedora</code></li>
    <li>NixOS: <code>github:LiveDieRepeatDev/steam-launcher-sync</code></li>
  </ul>
</body>
</html>
EOF
