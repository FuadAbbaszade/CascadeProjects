"""Command-line entry point."""

from __future__ import annotations

import yt_dlp

from .pipeline import process_channel


def run_cli() -> None:
    """Prompt the user for input and run the channel pipeline."""

    try:
        channel_input = input("Enter YouTube channel URL or handle: ").strip()
    except (EOFError, KeyboardInterrupt):
        print("Input cancelled.")
        return

    if not channel_input:
        print("No channel provided. Exiting.")
        return

    try:
        process_channel(channel_input)
        print("Processing complete.")
    except yt_dlp.utils.DownloadError as exc:
        print(f"A download error occurred: {exc}")
    except KeyboardInterrupt:
        print("Interrupted by user. Partial results preserved.")
    except Exception as exc:  # noqa: BLE001
        print(f"Unexpected error: {exc}")
        raise
