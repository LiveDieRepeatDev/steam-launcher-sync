"""Read and write Steam launcher desktop entries."""

from __future__ import annotations

import re
from pathlib import Path

SYNC_KEY = "X-Steam-Launcher-Sync"
APPID_KEY = "X-Steam-AppId"
RUNGAME_RE = re.compile(r"steam://rungameid/(\d+)")


def escape_desktop_value(value: str) -> str:
    return (
        value.replace("\\", "\\\\")
        .replace("\n", "\\n")
        .replace("\t", "\\t")
        .replace("\r", "\\r")
    )


def sanitize_filename(name: str) -> str:
    cleaned = name.replace("/", "-").replace("\0", "").strip()
    return cleaned or "Steam Game"


def desktop_files(applications_dir: Path) -> list[Path]:
    if not applications_dir.is_dir():
        return []
    return sorted(applications_dir.glob("*.desktop"))


def appids_with_desktop_files(applications_dir: Path) -> dict[str, Path]:
    mapping: dict[str, Path] = {}
    for path in desktop_files(applications_dir):
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        match = RUNGAME_RE.search(text)
        if match:
            mapping.setdefault(match.group(1), path)
    return mapping


def desktop_path_for(applications_dir: Path, name: str, appid: str) -> Path:
    candidate = applications_dir / f"{sanitize_filename(name)}.desktop"
    if not candidate.exists():
        return candidate
    existing = candidate.read_text(encoding="utf-8", errors="replace")
    if f"rungameid/{appid}" in existing or f"{APPID_KEY}={appid}" in existing:
        return candidate
    return applications_dir / f"{sanitize_filename(name)} ({appid}).desktop"


def write_desktop_file(path: Path, name: str, appid: str, icon_name: str) -> None:
    contents = "\n".join(
        [
            "[Desktop Entry]",
            f"Name={escape_desktop_value(name)}",
            "Comment=Play this game on Steam",
            f"Exec=steam steam://rungameid/{appid}",
            f"Icon={icon_name}",
            "Terminal=false",
            "Type=Application",
            "Categories=Game;",
            "Keywords=steam;game;",
            f"StartupWMClass=steam_app_{appid}",
            f"{APPID_KEY}={appid}",
            f"{SYNC_KEY}=true",
            "",
        ]
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".desktop.tmp")
    tmp.write_text(contents, encoding="utf-8")
    tmp.chmod(0o755)
    tmp.replace(path)


def is_generated(text: str) -> bool:
    return f"{SYNC_KEY}=true" in text


def generated_appid(text: str) -> str | None:
    match = re.search(rf"^{APPID_KEY}=(\d+)\s*$", text, re.MULTILINE)
    if match:
        return match.group(1)
    match = RUNGAME_RE.search(text)
    return match.group(1) if match else None
