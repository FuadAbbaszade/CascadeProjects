"""Utility functions for reporting dataset statistics."""

from __future__ import annotations

import contextlib
import wave
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, Tuple

from .config import DURATION_ROOT


def _duration_from_wav(path: Path) -> float:
    """Return the duration in seconds for a WAV file."""

    with contextlib.closing(wave.open(str(path), "rb")) as wav_file:
        frames = wav_file.getnframes()
        framerate = wav_file.getframerate()
        if framerate == 0:
            return 0.0
        return frames / float(framerate)


def calculate_audio_durations(root: Path = DURATION_ROOT) -> Tuple[float, Dict[str, float]]:
    """Aggregate total WAV duration for the dataset grouped by channel slug."""

    if not root.exists():
        return 0.0, {}

    totals: Dict[str, float] = defaultdict(float)
    total_seconds = 0.0

    for wav_path in root.rglob("*.wav"):
        if not wav_path.is_file():
            continue
        try:
            duration = _duration_from_wav(wav_path)
        except wave.Error:
            continue
        channel_slug = wav_path.relative_to(root).parts[0] if wav_path.relative_to(root).parts else "unknown"
        totals[channel_slug] += duration
        total_seconds += duration

    return total_seconds, dict(sorted(totals.items()))


def channel_audio_duration(channel_dir: Path) -> float:
    """Return the total WAV duration (in seconds) for a specific channel directory."""

    if not channel_dir.exists():
        return 0.0

    total_seconds = 0.0

    for wav_path in channel_dir.rglob("*.wav"):
        if not wav_path.is_file():
            continue
        try:
            total_seconds += _duration_from_wav(wav_path)
        except wave.Error:
            continue

    return total_seconds


def format_duration(seconds: float) -> str:
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60
    return f"{hours:02d}:{minutes:02d}:{secs:06.3f}"


def print_duration_report(root: Path = DURATION_ROOT) -> None:
    total_seconds, per_channel = calculate_audio_durations(root)
    print(f"Scanning audio under: {root.resolve()}")
    print("\nPer-channel totals:")
    for channel, seconds in per_channel.items():
        print(f"  {channel}: {format_duration(seconds)} ({seconds:.2f} s)")
    print("\nOverall total:")
    print(f"  {format_duration(total_seconds)} ({total_seconds:.2f} s)")


if __name__ == "__main__":
    print_duration_report()
