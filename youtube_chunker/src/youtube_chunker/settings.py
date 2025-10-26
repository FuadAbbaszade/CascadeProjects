"""Application-level defaults for the YouTube chunker.

Edit the values in :class:`AppSettings` if you prefer to configure the
application via source control rather than environment variables.
Environment variables with matching names still take precedence at
runtime (see :mod:`youtube_chunker.config`).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path
from typing import Optional, Tuple


@dataclass
class AppSettings:
    """Domain-specific defaults for the pipeline."""

    discovery_method: str = "auto"
    reuse_existing_videos: bool = True
    youtube_api_key: Optional[str] = None
    chunk_duration_seconds: int = 25
    subtitle_langs: Tuple[str, ...] = (
        "az",
        "az-Latn",
        "az-AZ",
        "azerbaijani",
    )
    duration_root: Optional[Path] = None
    ffmpeg_binary: Optional[str] = None
    ffprobe_binary: Optional[str] = None
    cookies_file: Optional[Path] = None


DEFAULT_SETTINGS = AppSettings()


def override_settings(**kwargs) -> AppSettings:
    """Return a new :class:`AppSettings` with fields overridden."""

    return replace(DEFAULT_SETTINGS, **kwargs)
