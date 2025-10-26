"""Generic helper utilities for the youtube chunker package."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional


def normalize_channel_input(channel_input: str) -> str:
    """Ensure the provided channel input is a full YouTube channel URL."""

    channel_input = channel_input.strip()
    if channel_input.startswith(("http://", "https://")):
        return channel_input
    channel_input = channel_input.lstrip("@")
    return f"https://www.youtube.com/@{channel_input}"


def slugify(text: str) -> str:
    """Create a filesystem-friendly slug from the channel title."""

    text = text.strip().lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    text = re.sub(r"-+", "-", text)
    return text.strip("-") or "channel"


def cleanup_paths(*paths: Optional[Path]) -> None:
    """Attempt to remove temporary files if they exist."""

    for path in paths:
        if not path:
            continue
        try:
            if path.exists():
                path.unlink()
        except FileNotFoundError:
            continue
        except PermissionError:
            print(f"Permission denied removing {path}")
