"""Runtime configuration derived from defaults and optional environment overrides."""

from __future__ import annotations

import os
from dataclasses import replace
from pathlib import Path
from shutil import which
from typing import Optional

from .settings import AppSettings, DEFAULT_SETTINGS

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"
TEMP_DIR = BASE_DIR / "temp"
PROCESSED_FILE = BASE_DIR / "processed.txt"


def _env_truthy(name: str) -> Optional[bool]:
    value = os.getenv(name)
    if value is None:
        return None
    return value.lower() in {"1", "true", "yes", "on"}


def _env_int(name: str) -> Optional[int]:
    value = os.getenv(name)
    if value is None:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def _env_langs(name: str) -> Optional[tuple[str, ...]]:
    value = os.getenv(name)
    if not value:
        return None
    langs = tuple(part.strip() for part in value.split(",") if part.strip())
    return langs or None


def _env_path(name: str) -> Optional[Path]:
    value = os.getenv(name)
    return Path(value).expanduser() if value else None


def _detect_binary(preferred: Optional[str], *candidates: str) -> Optional[str]:
    if preferred:
        return preferred
    for candidate in candidates:
        located = which(candidate)
        if located:
            return located
    return None


def _apply_overrides(defaults: AppSettings) -> AppSettings:
    overrides: dict[str, object] = {}

    if (method := os.getenv("YOUTUBE_DISCOVERY_METHOD")):
        overrides["discovery_method"] = method.lower()
    if (reuse := _env_truthy("YOUTUBE_REUSE_VIDEOS")) is not None:
        overrides["reuse_existing_videos"] = reuse
    if api_key := os.getenv("YOUTUBE_API_KEY"):
        overrides["youtube_api_key"] = api_key
    if (chunk := _env_int("YOUTUBE_CHUNK_DURATION")) is not None:
        overrides["chunk_duration_seconds"] = chunk
    if (langs := _env_langs("YOUTUBE_SUBTITLE_LANGS")) is not None:
        overrides["subtitle_langs"] = langs
    if (duration_root := _env_path("YOUTUBE_DURATION_ROOT")) is not None:
        overrides["duration_root"] = duration_root
    if ffmpeg := os.getenv("FFMPEG_BINARY"):
        overrides["ffmpeg_binary"] = ffmpeg
    if ffprobe := os.getenv("FFPROBE_BINARY"):
        overrides["ffprobe_binary"] = ffprobe
    if cookies := _env_path("YTDLP_COOKIES"):
        overrides["cookies_file"] = cookies

    return replace(defaults, **overrides) if overrides else defaults


SETTINGS = _apply_overrides(DEFAULT_SETTINGS)

CHUNK_DURATION_SECONDS = SETTINGS.chunk_duration_seconds
SUBTITLE_LANGS = list(SETTINGS.subtitle_langs)
DISCOVERY_METHOD = SETTINGS.discovery_method
REUSE_EXISTING_VIDEOS = SETTINGS.reuse_existing_videos
YOUTUBE_API_KEY = SETTINGS.youtube_api_key

duration_root = SETTINGS.duration_root or DATA_DIR
DURATION_ROOT = Path(duration_root)

FFMPEG_BINARY = _detect_binary(SETTINGS.ffmpeg_binary, "ffmpeg", "ffmpeg.exe")
FFPROBE_BINARY = _detect_binary(SETTINGS.ffprobe_binary, "ffprobe", "ffprobe.exe")

if FFMPEG_BINARY:
    os.environ.setdefault("FFMPEG_BINARY", FFMPEG_BINARY)
if FFPROBE_BINARY:
    os.environ.setdefault("FFPROBE_BINARY", FFPROBE_BINARY)

YTDLP_COOKIES = SETTINGS.cookies_file
