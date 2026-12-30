"""Create and refresh launcher entries for installed Steam games."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from steam_launcher_sync.appinfo import load_appinfo
from steam_launcher_sync.desktop import (
    appids_with_desktop_files,
    desktop_files,
    desktop_path_for,
    generated_appid,
    is_generated,
    write_desktop_file,
)
from steam_launcher_sync.icons import icon_installed, icon_source_bytes, install_icons
from steam_launcher_sync.steam import installed_apps, steam_roots

LAUNCHABLE_TYPES = {"game", "demo", "application"}


@dataclass
class SyncResult:
    created: list[str] = field(default_factory=list)
    icons: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    skipped_tools: int = 0
    launchable: set[str] = field(default_factory=set)

    @property
    def changed(self) -> bool:
        return bool(self.created or self.icons or self.removed)


def _is_tool_name(name: str) -> bool:
    lowered = name.lower()
    return (
        lowered.startswith("proton")
        or lowered.startswith("steam linux runtime")
        or "redistributable" in lowered
    )


def refresh_desktop_caches(applications_dir: Path, icon_root: Path) -> None:
    commands = [
        ["update-desktop-database", str(applications_dir)],
        ["gtk-update-icon-cache", "-f", "-t", str(icon_root)],
    ]
    for command in commands:
        try:
            subprocess.run(
                command,
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except FileNotFoundError:
            continue


def sync_steam_root(
    steam_root: Path,
    applications_dir: Path,
    icon_root: Path,
    dry_run: bool = False,
) -> SyncResult:
    result = SyncResult()
    applications_dir.mkdir(parents=True, exist_ok=True)
    installed = installed_apps(steam_root)
    appinfo = load_appinfo(steam_root, set(installed))
    existing = appids_with_desktop_files(applications_dir)
    launchable: set[str] = set()

    for appid, meta in sorted(installed.items(), key=lambda item: item[1]["name"].lower()):
        info = appinfo.get(appid, {})
        common = info.get("common", {}) if isinstance(info, dict) else {}
        if not isinstance(common, dict):
            common = {}
        app_type = str(common.get("type") or "").strip().lower()
        if app_type and app_type not in LAUNCHABLE_TYPES:
            result.skipped_tools += 1
            continue
        if not app_type and _is_tool_name(meta["name"]):
            result.skipped_tools += 1
            continue

        launchable.add(appid)
        name = str(common.get("name") or meta["name"]).strip()

        if not icon_installed(icon_root, appid):
            payload = icon_source_bytes(steam_root, appid, common)
            if payload and not dry_run and install_icons(icon_root, appid, payload):
                result.icons.append(name)
            elif payload and dry_run:
                result.icons.append(name)

        icon_name = f"steam_icon_{appid}" if icon_installed(icon_root, appid) or dry_run else "steam"

        if appid in existing:
            path = existing[appid]
            if path.is_file():
                text = path.read_text(encoding="utf-8", errors="replace")
                if (
                    is_generated(text)
                    and icon_installed(icon_root, appid)
                    and f"Icon=steam_icon_{appid}" not in text
                    and not dry_run
                ):
                    write_desktop_file(path, name, appid, f"steam_icon_{appid}")
            continue

        path = desktop_path_for(applications_dir, name, appid)
        if not dry_run:
            write_desktop_file(path, name, appid, icon_name)
        result.created.append(name)

    result.launchable = launchable
    if result.changed and not dry_run:
        refresh_desktop_caches(applications_dir, icon_root)
    return result


def remove_stale_entries(
    applications_dir: Path,
    launchable: set[str],
    dry_run: bool = False,
) -> list[str]:
    removed: list[str] = []
    for path in desktop_files(applications_dir):
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if not is_generated(text):
            continue
        appid = generated_appid(text)
        if appid and appid not in launchable:
            if not dry_run:
                path.unlink(missing_ok=True)
            removed.append(path.name)
    return removed


def sync_all(
    applications_dir: Path | None = None,
    icon_root: Path | None = None,
    dry_run: bool = False,
) -> SyncResult:
    home = Path.home()
    applications_dir = applications_dir or home / ".local" / "share" / "applications"
    icon_root = icon_root or home / ".local" / "share" / "icons" / "hicolor"
    combined = SyncResult()
    roots = steam_roots(home)
    if not roots:
        return combined
    for root in roots:
        result = sync_steam_root(root, applications_dir, icon_root, dry_run=dry_run)
        combined.created.extend(result.created)
        combined.icons.extend(result.icons)
        combined.skipped_tools += result.skipped_tools
        combined.launchable.update(result.launchable)
    combined.removed = remove_stale_entries(
        applications_dir, combined.launchable, dry_run=dry_run
    )
    if combined.removed and not dry_run:
        refresh_desktop_caches(applications_dir, icon_root)
    return combined
