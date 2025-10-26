"""Video and subtitle download helpers."""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Tuple

import yt_dlp

from .config import (
    FFMPEG_BINARY,
    FFPROBE_BINARY,
    SUBTITLE_LANGS,
    TEMP_DIR,
    YTDLP_COOKIES,
)


def download_video_and_subtitles(video_id: str, url: str) -> Tuple[Optional[Path], Optional[Path]]:
    """Download the video media and subtitles for the provided video."""

    outtmpl = str(TEMP_DIR / f"{video_id}.%(ext)s")
    ydl_opts = {
        "format": "bv*[ext=mp4]+ba[ext=mp4]/best[ext=mp4]",
        "outtmpl": outtmpl,
        "merge_output_format": "mp4",
        "paths": {"home": str(TEMP_DIR)},
        "writethumbnail": False,
        "writesubtitles": True,
        "writeautomaticsub": True,
        "subtitleslangs": SUBTITLE_LANGS,
        "subtitlesformat": "srt/vtt/best",
        "quiet": True,
        "skip_download": False,
        "noplaylist": True,
        "retries": 3,
        "sleep_interval_requests": 2,
        "sleep_interval": 2,
        "max_sleep_interval": 4,
        "nooverwrites": False,
        "geo_bypass": True,
        "concurrent_fragment_downloads": 3,
        "http_headers": {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36",
        },
        "progress_hooks": [],
    }

    if FFMPEG_BINARY:
        ffmpeg_path = Path(FFMPEG_BINARY)
        ydl_opts["ffmpeg_location"] = str(ffmpeg_path.parent)
        ydl_opts["prefer_ffmpeg"] = True
    if FFPROBE_BINARY and "ffmpeg_location" not in ydl_opts:
        ydl_opts["ffmpeg_location"] = str(Path(FFPROBE_BINARY).parent)

    def _on_progress(status: dict) -> None:
        if status.get("status") == "error":
            print(f"Download error for {url}: {status.get('error', 'unknown error')}")

    ydl_opts["progress_hooks"].append(_on_progress)

    if YTDLP_COOKIES:
        ydl_opts["cookiefile"] = str(YTDLP_COOKIES)

    video_path: Optional[Path] = None
    subtitle_path: Optional[Path] = None

    def _run_download(options: dict) -> bool:
        try:
            with yt_dlp.YoutubeDL(options) as ydl:
                ydl.extract_info(url, download=True)
            return True
        except yt_dlp.utils.DownloadError as exc:
            raise exc

    try:
        _run_download(ydl_opts)
    except yt_dlp.utils.DownloadError as exc:
        message = str(exc).lower()
        subtitle_issue = "subtitles" in message or "429" in message
        if subtitle_issue:
            print(
                f"Warning: subtitle download failed for {url} ({exc}). Retrying without subtitles."
            )
            fallback_opts = {
                **ydl_opts,
                "writesubtitles": False,
                "writeautomaticsub": False,
            }
            try:
                _run_download(fallback_opts)
            except yt_dlp.utils.DownloadError as second_exc:
                print(f"Failed to download {url}: {second_exc}")
                return None, None
        else:
            print(f"Failed to download {url}: {exc}")
            return None, None

    potential_videos = sorted(
        [
            p
            for p in TEMP_DIR.glob(f"{video_id}.*")
            if p.suffix not in {".vtt", ".srt", ".tmp"}
        ],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if potential_videos:
        video_path = potential_videos[0]

    potential_subs = []
    for ext in (".srt", ".vtt"):
        matches = sorted(
            [
                p
                for p in TEMP_DIR.glob(f"{video_id}*{ext}")
                if any(lang in p.stem for lang in SUBTITLE_LANGS)
            ],
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        potential_subs.extend(matches)

    if potential_subs:
        subtitle_path = potential_subs[0]

    return video_path, subtitle_path
