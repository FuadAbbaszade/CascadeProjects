"""Top-level entry point for the youtube_chunker package."""

from youtube_chunker.cli import run_cli


def main() -> None:
    """Execute the command-line interface."""

    run_cli()


if __name__ == "__main__":
    main()
