"""Core media processing routines."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Iterable, Optional

from pydub import AudioSegment

from .config import CHUNK_DURATION_SECONDS, FFMPEG_BINARY, FFPROBE_BINARY
from .downloader import download_video_and_subtitles
from .models import ChunkMetadata, VideoEntry
from .subtitles import chunk_transcript, parse_transcript
from .utils import cleanup_paths

if FFMPEG_BINARY:
    AudioSegment.converter = FFMPEG_BINARY
if FFPROBE_BINARY:
    AudioSegment.ffprobe = FFPROBE_BINARY


def _format_timestamp(seconds: float) -> str:
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60
    return f"{hours:02d}:{minutes:02d}:{secs:06.3f}"


def export_chunks(
    video: VideoEntry,
    channel_dir: Path,
    audio: AudioSegment,
    transcript_chunks: Iterable[ChunkMetadata],
    chunk_duration: int = CHUNK_DURATION_SECONDS,
) -> None:
    """Export chunked audio and transcript metadata for a video."""

    transcript_chunks = list(transcript_chunks)
    video_dir = channel_dir / video.video_id
    video_dir.mkdir(parents=True, exist_ok=True)
    chunk_ms = chunk_duration * 1000
    total_chunks = max(len(transcript_chunks), math.ceil(len(audio) / chunk_ms)) or 1

    json_lines: list[str] = []

    for index in range(total_chunks):
        start_ms = index * chunk_ms
        end_ms = min(len(audio), start_ms + chunk_ms)
        audio_chunk = audio[start_ms:end_ms]
        chunk_suffix = f"{index:04d}"
        audio_path = video_dir / f"{video.video_id}_chunk_{chunk_suffix}.wav"
        audio_chunk.export(audio_path, format="wav")

        if index < len(transcript_chunks):
            metadata = transcript_chunks[index]
        else:
            metadata = ChunkMetadata(
                start=start_ms / 1000,
                end=end_ms / 1000,
                duration=(end_ms - start_ms) / 1000 if end_ms > start_ms else 0.0,
                transcription="",
            )

        try:
            relative_audio = audio_path.relative_to(channel_dir.parent)
            audio_reference = str(Path("data") / relative_audio)
        except ValueError:
            audio_reference = str(audio_path)

        record = {
            "audio_path": audio_reference,
            "start": _format_timestamp(metadata.start),
            "end": _format_timestamp(metadata.end),
            "duration": metadata.duration,
            "transcription": metadata.transcription,
        }
        json_lines.append(json.dumps(record, ensure_ascii=False))

    manifest_path = video_dir / f"{video.video_id}_chunks.jsonl"
    manifest_path.write_text("\n".join(json_lines) + "\n", encoding="utf-8")


def process_video(video: VideoEntry, channel_dir: Path) -> Optional[float]:
    """Download and chunk a single video.

    Returns the total audio duration in seconds if processing succeeded, otherwise ``None``.
    """

    print(f"Processing {video.url}")
    video_path, subtitle_path = download_video_and_subtitles(video.video_id, video.url)
    if not video_path:
        print(f"Skipping {video.video_id}: video download failed")
        cleanup_paths(video_path, subtitle_path)
        return None

    try:
        audio = AudioSegment.from_file(video_path)
    except Exception as exc:  # noqa: BLE001
        print(f"Failed to load audio from {video_path}: {exc}")
        cleanup_paths(video_path, subtitle_path)
        return None

    transcript = parse_transcript(str(subtitle_path)) if subtitle_path else []
    total_duration_seconds = audio.duration_seconds
    transcript_chunks = chunk_transcript(transcript, total_duration_seconds)

    export_chunks(video, channel_dir, audio, transcript_chunks)

    cleanup_paths(video_path, subtitle_path)

    return total_duration_seconds
