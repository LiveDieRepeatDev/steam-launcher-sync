"""Parse Steam appinfo caches for game type and icon hashes."""

from __future__ import annotations

import struct
from pathlib import Path

import vdf

APPINFO_V40_SECTION = struct.Struct("<LLLLQ20sL20s")
APPINFO_V41_SECTION = struct.Struct("<LLLLQ20sL20s")


def _lower_app(parsed: dict) -> dict:
    app = parsed.get("appinfo", parsed)
    if not isinstance(app, dict):
        return {}
    lowered = {str(key).lower(): value for key, value in app.items()}
    common = lowered.get("common")
    if isinstance(common, dict):
        lowered["common"] = {str(key).lower(): value for key, value in common.items()}
    return lowered


def _read_key_table(data: bytes, offset: int, key_count: int) -> tuple[list[str], int]:
    keys: list[str] = []
    for _ in range(key_count):
        end = data.index(b"\x00", offset)
        keys.append(data[offset:end].decode("utf-8", errors="replace"))
        offset = end + 1
    return keys, offset


def parse_appinfo_v42_file(path: Path) -> dict[str, dict]:
    data = path.read_bytes()
    magic, _universe = struct.unpack_from("<4sI", data, 0)
    if magic != b"*DV\x07":
        raise SyntaxError(f"unsupported appinfo magic in {path}: {magic!r}")

    offset = 8
    segment_count, key_count = struct.unpack_from("<4x4xi4xi4x12x", data, offset)
    offset += 36

    segment_sizes: list[int] = []
    for _ in range(segment_count):
        segment_size, remainder = struct.unpack_from("<4x4xLL", data, offset)
        segment_sizes.append(segment_size)
        offset += 16 + remainder

    key_table, offset = _read_key_table(data, offset, key_count)
    apps: dict[str, dict] = {}
    for segment_size in segment_sizes:
        offset += 20
        payload_size = segment_size - 20
        payload = data[offset : offset + payload_size]
        offset += payload_size
        app = _lower_app(vdf.binary_loads(payload, key_table=key_table))
        appid = str(app.get("appid") or "")
        if appid:
            apps[appid] = app
    return apps


def _iter_classic_appinfo(path: Path) -> dict[str, dict]:
    data = path.read_bytes()
    magic, _universe = struct.unpack_from("<4sI", data, 0)
    offset = 8
    key_table = None
    stop_at = len(data) - 4

    if magic == b")DV\x07":
        key_table_offset = struct.unpack_from("<q", data, offset)[0]
        key_count = struct.unpack_from("<i", data, key_table_offset)[0]
        key_table, _ = _read_key_table(data, key_table_offset + 4, key_count)
        offset += 8
        stop_at = key_table_offset - 4
        section = APPINFO_V41_SECTION
    elif magic == b"(DV\x07":
        section = APPINFO_V40_SECTION
    else:
        raise SyntaxError(f"unsupported appinfo magic in {path}: {magic!r}")

    apps: dict[str, dict] = {}
    while offset < stop_at:
        fields = section.unpack_from(data, offset)
        entry_size = fields[1]
        payload_size = entry_size - (section.size - 8)
        offset += section.size
        payload = data[offset : offset + payload_size]
        offset += payload_size
        if key_table is None:
            parsed = vdf.binary_loads(payload)
        else:
            parsed = vdf.binary_loads(payload, key_table=key_table)
        app = _lower_app(parsed)
        appid = str(app.get("appid") or fields[0])
        if appid:
            apps[appid] = app
    return apps


def load_appinfo(steam_root: Path, wanted: set[str]) -> dict[str, dict]:
    found: dict[str, dict] = {}
    appinfo_dir = steam_root / "appcache" / "appinfo"
    appinfo_file = steam_root / "appcache" / "appinfo.vdf"

    paths: list[Path] = []
    if appinfo_dir.is_dir():
        paths.extend(sorted(appinfo_dir.glob("appinfo_*.vdf")))
    elif appinfo_file.is_file():
        paths.append(appinfo_file)

    for path in paths:
        try:
            if path.parent.name == "appinfo":
                parsed = parse_appinfo_v42_file(path)
            else:
                parsed = _iter_classic_appinfo(path)
        except Exception:
            continue
        for appid, app in parsed.items():
            if not wanted or appid in wanted:
                found[appid] = app
        if wanted and wanted.issubset(found):
            break
    return found
