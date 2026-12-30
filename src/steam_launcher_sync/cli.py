"""Command-line interface for steam-launcher-sync."""

from __future__ import annotations

import argparse
import sys

from steam_launcher_sync import __version__
from steam_launcher_sync.sync import sync_all
from steam_launcher_sync import systemd as systemd_units


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="steam-launcher-sync",
        description=(
            "Create launcher entries for installed Steam games and keep them "
            "in sync automatically."
        ),
    )
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command")

    sync_parser = sub.add_parser("sync", help="sync launcher entries now")
    sync_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="show what would change without writing files",
    )

    sub.add_parser("enable", help="install and start automatic sync")
    sub.add_parser("disable", help="stop and remove automatic sync")
    sub.add_parser("status", help="show automatic sync status")
    sub.add_parser("gui", help="open the graphical interface")
    return parser


def _print_sync(result, dry_run: bool) -> None:
    prefix = "would " if dry_run else ""
    for name in result.created:
        print(f"{prefix}create launcher entry for {name}")
    for name in result.icons:
        print(f"{prefix}install icon for {name}")
    for name in result.removed:
        print(f"{prefix}remove stale entry {name}")
    print(
        f"sync complete: {len(result.created)} created, "
        f"{len(result.icons)} icons installed, {len(result.removed)} removed"
    )


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    command = args.command

    if command is None:
        command = "gui"

    try:
        if command == "gui":
            from steam_launcher_sync.gui import run_gui

            return run_gui()
        if command == "sync":
            dry_run = bool(getattr(args, "dry_run", False))
            result = sync_all(dry_run=dry_run)
            _print_sync(result, dry_run)
            if not dry_run:
                systemd_units.refresh_watches_if_enabled()
            return 0
        if command == "enable":
            systemd_units.enable()
            print("automatic sync enabled")
            print(systemd_units.status())
            return 0
        if command == "disable":
            systemd_units.disable()
            print("automatic sync disabled")
            return 0
        if command == "status":
            print(systemd_units.status())
            return 0
    except Exception as exc:  # noqa: BLE001
        print(f"error: {exc}", file=sys.stderr)
        return 1

    parser.print_help()
    return 1
