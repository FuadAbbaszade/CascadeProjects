"""YouTube metadata retrieval helpers."""

from __future__ import annotations

from typing import List, Set, Tuple
from urllib.parse import urlparse, urlunparse

import yt_dlp

from .models import VideoEntry


def _ensure_videos_tab(channel_url: str) -> str:
    """Force channel URLs onto the /videos tab for comprehensive scraping."""

    parsed = urlparse(channel_url)
    if "youtube.com" not in                                               parsed.netloc.lower():
        return channel_url

    path = parsed.path.rstrip("/")
    if path.endswith("/featured"):
        path = path[: -len("/featured")]
    if any(
        path.startswith(prefix)
        for prefix in ("/channel/", "/c/", "/user/", "/@")
    ) and not path.endswith("/videos"):
        path = f"{path}/videos"

    return urlunparse(parsed._replace(path=path or "/", query=""))


def fetch_channel_videos_with_ydl(
    channel_url: str,
    progress_callback: callable | None = None,
) -> Tuple[str, List[VideoEntry]]:
    """Return channel title and discovered videos for the provided URL."""

    channel_url = _ensure_videos_tab(channel_url)

    options = {
        "ignoreerrors": True,
        "quiet": True,
        "skip_download": True,
        "extract_flat": True,
        "dump_single_json": False,
    }

    videos: List[VideoEntry] = []
    seen_ids: Set[str] = set()
    channel_title: str | None = None

    with yt_dlp.YoutubeDL(options) as ydl:
        info = ydl.extract_info(channel_url, download=False)

    channel_title = info.get("title") or info.get("uploader") or "youtube_channel"

    entries = info.get("entries") or []
    chunk: List[VideoEntry] = []

    for entry in entries:
        if not entry:
            continue
        video_id = entry.get("id")
        if not video_id or video_id in seen_ids:
            continue
        url = entry.get("url")
        if url and not url.startswith("http"):
            url = f"https://www.youtube.com/watch?v={video_id}"
        elif not url:
            url = f"https://www.youtube.com/watch?v={video_id}"

        video_entry = VideoEntry(
            video_id=video_id,
            url=url,
            title=entry.get("title"),
        )
        videos.append(video_entry)
        seen_ids.add(video_id)
        chunk.append(video_entry)

        if progress_callback and len(chunk) >= 10:
            try:
                progress_callback(chunk.copy())
            except Exception as exc:  # noqa: BLE001
                print(f"Progress callback failed: {exc}")
            chunk.clear()

    if progress_callback and chunk:
        try:
            progress_callback(chunk.copy())
        except Exception as exc:  # noqa: BLE001
            print(f"Progress callback failed: {exc}")

    if channel_title is None:
        channel_title = "youtube_channel"

    if not videos:
        return channel_title, videos

    return channel_title, videos
