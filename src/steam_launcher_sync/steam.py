"""Discover Steam installs, libraries, and installed apps."""

from __future__ import annotations

import os
from pathlib import Path

import vdf


def steam_roots(home: Path | None = None) -> list[Path]:
    home = home or Path.home()
    candidates = []
    env_root = os.environ.get("STEAM_DIR")
    if env_root:
        candidates.append(Path(env_root))
    candidates.extend(
        [
            home / ".steam" / "steam",
            home / ".steam" / "root",
            home / ".local" / "share" / "Steam",
            home / ".var" / "app" / "com.valvesoftware.Steam" / ".local" / "share" / "Steam",
        ]
    )
    xdg_data = os.environ.get("XDG_DATA_HOME")
    if xdg_data:
        candidates.append(Path(xdg_data) / "Steam")

    roots: list[Path] = []
    seen: set[Path] = set()
    for candidate in candidates:
        try:
            resolved = candidate.expanduser().resolve()
        except OSError:
            continue
        if resolved in seen or not resolved.is_dir():
            continue
        if (resolved / "steamapps").is_dir() or (resolved / "appcache").is_dir():
            seen.add(resolved)
            roots.append(resolved)
    return roots


def library_paths(steam_root: Path) -> list[Path]:
    paths: list[Path] = []
    library_vdf = steam_root / "steamapps" / "libraryfolders.vdf"
    if library_vdf.is_file():
        try:
            with library_vdf.open(encoding="utf-8", errors="replace") as handle:
                data = vdf.load(handle)
        except Exception:
            data = {}
        folders = data.get("libraryfolders", {})
        if isinstance(folders, dict):
            for entry in folders.values():
                if isinstance(entry, dict) and entry.get("path"):
                    paths.append(Path(str(entry["path"])))
    if steam_root not in paths:
        paths.insert(0, steam_root)

    unique: list[Path] = []
    seen: set[Path] = set()
    for path in paths:
        try:
            resolved = path.expanduser().resolve()
        except OSError:
            resolved = path
        if resolved not in seen:
            seen.add(resolved)
            unique.append(resolved)
    return unique


def installed_apps(steam_root: Path) -> dict[str, dict[str, str]]:
    apps: dict[str, dict[str, str]] = {}
    for library in library_paths(steam_root):
        steamapps = library / "steamapps"
        if not steamapps.is_dir():
            continue
        for manifest in steamapps.glob("appmanifest_*.acf"):
            try:
                with manifest.open(encoding="utf-8", errors="replace") as handle:
                    parsed = vdf.load(handle)
            except Exception:
                continue
            state = parsed.get("AppState", {})
            if not isinstance(state, dict):
                continue
            appid = str(state.get("appid") or manifest.stem.split("_", 1)[-1])
            name = str(state.get("name") or "").strip()
            installdir = str(state.get("installdir") or "").strip()
            if not appid or not name or not installdir:
                continue
            if not (steamapps / "common" / installdir).exists():
                continue
            apps[appid] = {"name": name, "installdir": installdir}
    return apps


def watch_paths(steam_root: Path) -> list[Path]:
    paths = [
        steam_root / "steamapps",
        steam_root / "steamapps" / "libraryfolders.vdf",
    ]
    for library in library_paths(steam_root):
        paths.append(library / "steamapps")
    existing: list[Path] = []
    seen: set[Path] = set()
    for path in paths:
        if path.exists() and path not in seen:
            seen.add(path)
            existing.append(path)
    return existing
