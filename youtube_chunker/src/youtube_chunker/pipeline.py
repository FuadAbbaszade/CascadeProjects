"""High-level orchestration for channel processing."""

from __future__ import annotations

import random
import time
from pathlib import Path
from typing import Callable, List, Tuple

import yt_dlp

from .config import (
    DATA_DIR,
    DISCOVERY_METHOD,
    REUSE_EXISTING_VIDEOS,
    YOUTUBE_API_KEY,
)
from .environment import ensure_environment
from .metadata import fetch_channel_videos_with_ydl
from .models import VideoEntry
from .processing import process_video
from .stats import channel_audio_duration, format_duration
from .storage import (
    append_processed_id,
    load_existing_videos,
    load_processed_ids,
    write_channel_links,
)
from .utils import normalize_channel_input, slugify
from .youtube_api import YouTubeApiError, fetch_channel_videos_with_api


def _merge_video_lists(
    primary: List[VideoEntry], secondary: List[VideoEntry]
) -> List[VideoEntry]:
    merged: List[VideoEntry] = []
    seen: set[str] = set()

    for video in primary:
        if video.video_id:
            seen.add(video.video_id)
        merged.append(video)

    for video in secondary:
        if not video.video_id or video.video_id in seen:
            continue
        seen.add(video.video_id)
        merged.append(video)

    return merged


def _progress_writer_factory(
    progress_file: Path, initial_ids: set[str] | None = None
) -> Callable[[List[VideoEntry]], None]:
    progress_file.parent.mkdir(parents=True, exist_ok=True)
    try:
        progress_file.unlink()
    except FileNotFoundError:
        pass

    seen: set[str] = set(initial_ids or [])

    def write_chunk(entries: List[VideoEntry]) -> None:
        new_lines: list[str] = []
        for entry in entries:
            if not entry.video_id or entry.video_id in seen:
                continue
            seen.add(entry.video_id)
            new_lines.append(entry.url)

        if not new_lines:
            return

        with progress_file.open("a", encoding="utf-8") as file:
            for url in new_lines:
                file.write(f"{url}\n")

    return write_chunk


def _discover_videos(
    channel_input: str,
    progress_file: Path,
) -> Tuple[str, List[VideoEntry]]:
    method = DISCOVERY_METHOD

    if method not in {"auto", "api", "ydl"}:
        print(f"Unknown discovery method '{method}', falling back to 'auto'.")
        method = "auto"

    if method in {"api", "auto"}:
        if not YOUTUBE_API_KEY:
            if method == "api":
                print("YOUTUBE_API_KEY not set; cannot use API discovery. Falling back to yt_dlp.")
            else:
                print("YOUTUBE_API_KEY not set; falling back to yt_dlp discovery.")
        else:
            try:
                print("Discovering videos via YouTube Data API...")
                channel_title, api_videos = fetch_channel_videos_with_api(
                    channel_input, YOUTUBE_API_KEY
                )

                channel_url = normalize_channel_input(channel_input)
                progress_writer = _progress_writer_factory(
                    progress_file, {v.video_id for v in api_videos if v.video_id}
                )
                try:
                    print("Merging API results with yt-dlp for full history...")
                    ydl_title, ydl_videos = fetch_channel_videos_with_ydl(
                        channel_url, progress_callback=progress_writer
                    )
                    merged_videos = _merge_video_lists(api_videos, ydl_videos)
                    if len(merged_videos) > len(api_videos):
                        added = len(merged_videos) - len(api_videos)
                        print(f"Added {added} videos discovered via yt-dlp scraping.")
                    else:
                        print("yt-dlp did not find additional videos beyond the API results.")
                    return channel_title or ydl_title, merged_videos
                except Exception as merge_exc:  # noqa: BLE001
                    print(f"yt-dlp merge failed ({merge_exc}). Using API results only.")
                return channel_title, api_videos
            except YouTubeApiError as exc:
                print(f"API discovery failed: {exc}. Falling back to yt_dlp.")

    print("Discovering videos via yt_dlp (web scraping)...")
    channel_url = normalize_channel_input(channel_input)
    progress_writer = _progress_writer_factory(progress_file)
    return fetch_channel_videos_with_ydl(
        channel_url, progress_callback=progress_writer
    )


def process_channel(channel_input: str) -> None:
    """Fetch and process every video for the provided channel input."""

    ensure_environment()
    channel_title: str
    videos: List[VideoEntry]

    progress_file = DATA_DIR / f"{slugify(channel_input)}_discovery_progress.txt"

    if REUSE_EXISTING_VIDEOS:
        existing = load_existing_videos(channel_input)
        if existing:
            channel_title, videos = existing
        else:
            channel_title, videos = _discover_videos(channel_input, progress_file)
    else:
        channel_title, videos = _discover_videos(channel_input, progress_file)
    if not videos:
        print("No videos found for this channel.")
        return

    videos_list: List[VideoEntry] = list(videos)
    channel_slug = slugify(channel_title)
    channel_dir = write_channel_links(channel_slug, channel_title, videos_list)

    duration_report = channel_dir / "duration.txt"

    try:
        progress_file.unlink()
    except FileNotFoundError:
        pass

    processed_ids = load_processed_ids()

    total_videos = len(videos_list)
    processed_duration: float = 0.0
    for index, video in enumerate(videos_list, start=1):
        if video.video_id in processed_ids:
            print(f"Skipping already processed video {video.video_id}")
            continue

        duration = process_video(video, channel_dir)
        if duration is not None:
            append_processed_id(video.video_id)
            processed_ids.add(video.video_id)
            processed_duration += duration
            cumulative_ms = int(processed_duration * 1000)
            duration_report.write_text(
                "\n".join(
                    [
                        f"Processed videos: {index}/{total_videos}",
                        f"Total processed duration: {format_duration(processed_duration)} ({processed_duration:.2f} s)",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            print(f"Finished {video.video_id} ({index}/{total_videos})")
        else:
            print(f"Failed processing {video.video_id}")

        sleep_seconds = random.uniform(3, 6)
        print(f"Sleeping for {sleep_seconds:.1f} seconds before next video...")
        time.sleep(sleep_seconds)
