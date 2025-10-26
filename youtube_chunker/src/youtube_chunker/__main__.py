"""Executable module for `python -m youtube_chunker`."""

from .cli import run_cli


def main() -> None:  # pragma: no cover - thin wrapper
    run_cli()


if __name__ == "__main__":
    main()
