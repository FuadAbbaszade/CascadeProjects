"""Utilities for tracking processed videos and persisting channel data."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, Optional, Sequence, Tuple

from .config import DATA_DIR, PROCESSED_FILE
from .models import VideoEntry
from .utils import normalize_channel_input, slugify


def load_processed_ids() -> set[str]:
    """Return the set of video IDs that have already been processed."""

    if not PROCESSED_FILE.exists():
        return set()
    content = PROCESSED_FILE.read_text(encoding="utf-8")
    return {line.strip() for line in content.splitlines() if line.strip()}


def append_processed_id(video_id: str) -> None:
    """Record a newly processed video ID."""

    with PROCESSED_FILE.open("a", encoding="utf-8") as file:
        file.write(f"{video_id}\n")


def write_channel_links(channel_slug: str, channel_title: str, videos: Sequence[VideoEntry]) -> Path:
    """Store channel overview information and discovered video links."""

    channel_dir = DATA_DIR / channel_slug
    channel_dir.mkdir(parents=True, exist_ok=True)
    links_file = channel_dir / "videos.txt"
    with links_file.open("w", encoding="utf-8") as file:
        file.write(f"Channel: {channel_title}\n")
        file.write(f"Total videos discovered: {len(videos)}\n\n")
        for entry in videos:
            file.write(f"{entry.url}\n")
    return channel_dir


def _parse_videos_file(links_file: Path) -> Optional[Tuple[str, list[VideoEntry]]]:
    if not links_file.exists():
        return None

    lines = [line.strip() for line in links_file.read_text(encoding="utf-8").splitlines()]
    if len(lines) < 3:
        return None

    channel_title = lines[0].removeprefix("Channel: ") if lines[0].startswith("Channel: ") else lines[0]
    videos: list[VideoEntry] = []
    for line in lines[2:]:
        if not line or line.startswith("Total videos"):
            continue
        video_id = line.split("v=")[-1]
        videos.append(VideoEntry(video_id=video_id, url=line))

    if not videos:
        return None

    return channel_title, videos


def load_existing_videos(channel_input: str) -> Optional[Tuple[str, list[VideoEntry]]]:
    """Return cached channel title and videos from disk if available."""

    channel_url = normalize_channel_input(channel_input)
    handle_slug = slugify(channel_input.lstrip("@"))
    slug_candidates = {
        slugify(channel_url.rstrip("/").split("/")[-1]),
        handle_slug,
        slugify(channel_input),
    }

    for slug in slug_candidates:
        channel_dir = DATA_DIR / slug
        links_file = channel_dir / "videos.txt"
        parsed = _parse_videos_file(links_file)
        if parsed:
            return parsed

    # Fallback: search directories for a channel whose title slug is contained within the handle slug.
    if not DATA_DIR.exists():
        return None

    for links_file in DATA_DIR.glob("*/videos.txt"):
        parsed = _parse_videos_file(links_file)
        if not parsed:
            continue
        channel_title, videos = parsed
        title_slug = slugify(channel_title)
        if title_slug and (title_slug in handle_slug or handle_slug in title_slug):
            return channel_title, videos

    return None
