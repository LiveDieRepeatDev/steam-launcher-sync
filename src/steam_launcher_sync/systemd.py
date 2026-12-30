"""Install and manage the automatic Steam launcher sync units."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from steam_launcher_sync.steam import steam_roots, watch_paths

UNIT_DIR = Path.home() / ".config" / "systemd" / "user"
SERVICE_NAME = "steam-launcher-sync.service"
PATH_NAME = "steam-launcher-sync.path"
TIMER_NAME = "steam-launcher-sync.timer"


def executable_path() -> str:
    found = shutil.which("steam-launcher-sync")
    if found:
        return found
    local_bin = Path.home() / ".local" / "bin" / "steam-launcher-sync"
    if local_bin.is_file():
        return str(local_bin)
    argv0 = Path(sys.argv[0]).resolve()
    if argv0.name == "steam-launcher-sync" and argv0.is_file():
        return str(argv0)
    return f"{sys.executable} -m steam_launcher_sync"


def _systemctl(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["systemctl", "--user", *args],
        check=False,
        text=True,
        capture_output=True,
    )


def _write_if_changed(path: Path, contents: str) -> None:
    if path.exists() and path.read_text(encoding="utf-8") == contents:
        return
    path.write_text(contents, encoding="utf-8")


def write_units(executable: str | None = None) -> list[Path]:
    executable = executable or executable_path()
    UNIT_DIR.mkdir(parents=True, exist_ok=True)

    service = UNIT_DIR / SERVICE_NAME
    _write_if_changed(
        service,
        "\n".join(
            [
                "[Unit]",
                "Description=Sync installed Steam games into the application launcher",
                "After=network-online.target",
                "",
                "[Service]",
                "Type=oneshot",
                f"ExecStart={executable} sync",
                "",
            ]
        ),
    )

    watches: list[str] = []
    for root in steam_roots():
        for path in watch_paths(root):
            line = (
                f"PathModified={path}"
                if path.is_file()
                else f"PathChanged={path}"
            )
            if line not in watches:
                watches.append(line)
    if not watches:
        watches.append(f"PathChanged={Path.home() / '.local/share/Steam/steamapps'}")

    path_unit = UNIT_DIR / PATH_NAME
    _write_if_changed(
        path_unit,
        "\n".join(
            [
                "[Unit]",
                "Description=Watch Steam libraries for newly installed games",
                "",
                "[Path]",
                *watches,
                "",
                "[Install]",
                "WantedBy=default.target",
                "",
            ]
        ),
    )

    timer = UNIT_DIR / TIMER_NAME
    _write_if_changed(
        timer,
        "\n".join(
            [
                "[Unit]",
                "Description=Periodically sync Steam games into the application launcher",
                "",
                "[Timer]",
                "OnStartupSec=30s",
                "OnUnitActiveSec=10min",
                "Persistent=true",
                "",
                "[Install]",
                "WantedBy=timers.target",
                "",
            ]
        ),
    )
    return [service, path_unit, timer]


def enable() -> None:
    write_units()
    _systemctl("daemon-reload")
    path_result = _systemctl("enable", "--now", PATH_NAME)
    timer_result = _systemctl("enable", "--now", TIMER_NAME)
    sync_result = _systemctl("start", SERVICE_NAME)
    for result in (path_result, timer_result, sync_result):
        if result.returncode != 0:
            message = (result.stderr or result.stdout).strip()
            raise RuntimeError(message or "systemctl --user failed")


def disable() -> None:
    _systemctl("disable", "--now", PATH_NAME, TIMER_NAME)
    _systemctl("stop", SERVICE_NAME)
    for name in (SERVICE_NAME, PATH_NAME, TIMER_NAME):
        target = UNIT_DIR / name
        if target.exists():
            target.unlink()
    _systemctl("daemon-reload")


def unit_state(name: str) -> dict[str, str]:
    enabled = _systemctl("is-enabled", name).stdout.strip() or "unknown"
    active = _systemctl("is-active", name).stdout.strip() or "unknown"
    return {"name": name, "enabled": enabled, "active": active}


def status_snapshot() -> dict[str, object]:
    units = [unit_state(name) for name in (PATH_NAME, TIMER_NAME, SERVICE_NAME)]
    path_enabled = units[0]["enabled"] == "enabled"
    timer_enabled = units[1]["enabled"] == "enabled"
    return {
        "available": user_systemd_available(),
        "automatic_enabled": path_enabled and timer_enabled,
        "units": units,
    }


def status() -> str:
    snapshot = status_snapshot()
    lines = [
        "automatic sync: "
        + ("enabled" if snapshot["automatic_enabled"] else "disabled")
    ]
    for unit in snapshot["units"]:
        lines.append(
            f"{unit['name']}: enabled={unit['enabled']} active={unit['active']}"
        )
    return "\n".join(lines)


def refresh_watches_if_enabled() -> None:
    path_unit = UNIT_DIR / PATH_NAME
    if not path_unit.exists():
        return
    before = path_unit.read_text(encoding="utf-8")
    write_units()
    after = path_unit.read_text(encoding="utf-8")
    if before != after:
        _systemctl("daemon-reload")
        _systemctl("restart", PATH_NAME)


def user_systemd_available() -> bool:
    if not shutil.which("systemctl"):
        return False
    runtime = os.environ.get("XDG_RUNTIME_DIR")
    return bool(runtime)
