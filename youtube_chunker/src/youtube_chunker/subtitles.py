"""Subtitle parsing and transcript chunking helpers."""

from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Iterable, List, Tuple

from webvtt import WebVTT

from .config import CHUNK_DURATION_SECONDS
from .models import ChunkMetadata

Caption = Tuple[float, float, str]


def time_to_seconds(timestamp: str) -> float:
    """Convert a VTT timestamp to seconds."""

    hours, minutes, seconds = timestamp.replace(",", ".").split(":")
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def _parse_vtt(subtitle_path: str) -> List[Caption]:
    captions: List[Caption] = []
    for caption in WebVTT().read(subtitle_path):
        start = time_to_seconds(caption.start)
        end = time_to_seconds(caption.end)
        text = " ".join(caption.text.strip().split())
        if text:
            captions.append((start, end, text))
    return captions


SRT_TIMESTAMP_RE = re.compile(
    r"(?P<start>\d{2}:\d{2}:\d{2},\d{3})\s+-->\s+(?P<end>\d{2}:\d{2}:\d{2},\d{3})"
)


def _parse_srt(subtitle_path: str) -> List[Caption]:
    captions: List[Caption] = []
    content = Path(subtitle_path).read_text(encoding="utf-8", errors="ignore")
    blocks = re.split(r"\n\s*\n", content.strip())
    for block in blocks:
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if not lines:
            continue
        # Skip leading index if present
        if lines[0].isdigit():
            lines = lines[1:]
            if not lines:
                continue
        match = SRT_TIMESTAMP_RE.match(lines[0])
        if not match:
            continue
        start = time_to_seconds(match.group("start"))
        end = time_to_seconds(match.group("end"))
        text = " ".join(lines[1:]).strip()
        if text:
            captions.append((start, end, text))
    return captions


def parse_transcript(subtitle_path: str) -> List[Caption]:
    """Return a sequence of (start, end, text) captions from a subtitle file path."""

    suffix = subtitle_path.lower().rsplit(".", 1)[-1]
    try:
        if suffix == "srt":
            return _parse_srt(subtitle_path)
        return _parse_vtt(subtitle_path)
    except Exception as exc:  # noqa: BLE001
        print(f"Could not parse subtitles from {subtitle_path}: {exc}")
        return []


def chunk_transcript(
    captions: Iterable[Caption],
    total_duration: float,
    chunk_duration: int = CHUNK_DURATION_SECONDS,
) -> List[ChunkMetadata]:
    """Split captions into fixed-duration chunks and compute timing metadata."""

    if total_duration <= 0:
        return []

    caption_list = list(captions)
    chunk_count = math.ceil(total_duration / chunk_duration)
    chunks: List[ChunkMetadata] = []

    for index in range(chunk_count):
        chunk_start = index * chunk_duration
        chunk_end = min(total_duration, (index + 1) * chunk_duration)

        overlapping: List[Caption] = [
            (start, end, text)
            for start, end, text in caption_list
            if end > chunk_start and start < chunk_end
        ]

        texts: List[str] = []
        last_text: str | None = None
        for start, end, text in overlapping:
            cleaned = text.strip()
            if not cleaned:
                continue
            if cleaned == last_text:
                continue
            texts.append(cleaned)
            last_text = cleaned

        if overlapping:
            start_time = max(chunk_start, min(start for start, _, _ in overlapping))
            end_time = min(chunk_end, max(end for _, end, _ in overlapping))
        else:
            start_time = chunk_start
            end_time = chunk_end

        duration = max(end_time - start_time, 0.0)
        if duration <= 0:
            duration = chunk_end - chunk_start

        chunks.append(
            ChunkMetadata(
                start=start_time,
                end=end_time,
                duration=duration,
                transcription=" ".join(texts).strip(),
            )
        )

    return chunks
