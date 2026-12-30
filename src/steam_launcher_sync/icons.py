"""Install Steam game icons into the user hicolor theme."""

from __future__ import annotations

import urllib.error
import urllib.request
from io import BytesIO
from pathlib import Path

ICON_SIZES = (16, 24, 32, 48, 64, 96, 128, 256)
CDN_BASE = "https://cdn.cloudflare.steamstatic.com/steamcommunity/public/images/apps"


def icon_installed(icon_root: Path, appid: str) -> bool:
    return any(
        (icon_root / f"{size}x{size}" / "apps" / f"steam_icon_{appid}.png").is_file()
        for size in ICON_SIZES
    )


def download(url: str) -> bytes | None:
    request = urllib.request.Request(url, headers={"User-Agent": "steam-launcher-sync"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            if response.status != 200:
                return None
            return response.read()
    except (urllib.error.URLError, TimeoutError, ValueError):
        return None


def icon_source_bytes(steam_root: Path, appid: str, common: dict) -> bytes | None:
    clienticon = str(common.get("clienticon") or "").strip()
    icon_hash = str(common.get("icon") or "").strip()
    games_dir = steam_root / "steam" / "games"
    cache_dir = steam_root / "appcache" / "librarycache" / appid

    if clienticon:
        local_ico = games_dir / f"{clienticon}.ico"
        if local_ico.is_file():
            return local_ico.read_bytes()
        for suffix in (".ico", ".jpg", ".png"):
            payload = download(f"{CDN_BASE}/{appid}/{clienticon}{suffix}")
            if payload:
                return payload

    if icon_hash and cache_dir.is_dir():
        cached = cache_dir / f"{icon_hash}.jpg"
        if cached.is_file():
            return cached.read_bytes()
        for suffix in (".jpg", ".png", ".ico"):
            payload = download(f"{CDN_BASE}/{appid}/{icon_hash}{suffix}")
            if payload:
                return payload

    if cache_dir.is_dir():
        for candidate in cache_dir.glob("*.jpg"):
            try:
                if candidate.stat().st_size < 20000:
                    return candidate.read_bytes()
            except OSError:
                continue
    return None


def install_icons(icon_root: Path, appid: str, payload: bytes) -> bool:
    from PIL import Image

    try:
        image = Image.open(BytesIO(payload))
        image.load()
    except Exception:
        return False

    if image.mode != "RGBA":
        image = image.convert("RGBA")

    if getattr(image, "n_frames", 1) > 1:
        best = image
        best_area = image.size[0] * image.size[1]
        for frame in range(image.n_frames):
            image.seek(frame)
            area = image.size[0] * image.size[1]
            if area >= best_area:
                best = image.copy()
                best_area = area
        image = best

    wrote = False
    for size in ICON_SIZES:
        target_dir = icon_root / f"{size}x{size}" / "apps"
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / f"steam_icon_{appid}.png"
        if target.is_file():
            wrote = True
            continue
        resized = image.resize((size, size), Image.Resampling.LANCZOS)
        resized.save(target, format="PNG")
        wrote = True
    return wrote
