"""Dataclasses and typed structures for the YouTube chunker."""

from dataclasses import dataclass
from typing import Optional


@dataclass(slots=True)
class VideoEntry:
    """Minimal information required to process a YouTube video."""

    video_id: str
    url: str
    title: Optional[str] = None


@dataclass(slots=True)
class ChunkMetadata:
    """Represents exported chunk timing and transcript details."""

    start: float
    end: float
    duration: float
    transcription: str
