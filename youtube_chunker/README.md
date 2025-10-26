# YouTube Chunker

A command-line tool that downloads every video in a YouTube channel, splits them into fixed-duration audio chunks, and exports the matching transcript segments. The project is packaged for distribution (``pyproject.toml``) and ships with sensible defaults so it can be checked into GitHub without leaking secrets.

## Features

- Resolve channel handles or URLs.
- Download video media along with available subtitles.
- Parse WebVTT captions and split them into configurable chunks.
- Export audio chunks in WAV format alongside text transcripts.
- Track which videos have already been processed.

## Project Structure

```
youtube_chunker/
├── main.py
├── requirements.txt
├── data/
├── temp/
└── src/
    └── youtube_chunker/
        ├── __init__.py
        ├── cli.py
        ├── config.py
        ├── downloader.py
        ├── environment.py
        ├── metadata.py
        ├── models.py
        ├── pipeline.py
        ├── processing.py
        ├── storage.py
        └── subtitles.py
```

- `settings.py`: user-editable defaults (checked into source control).
- `config.py`: runtime configuration that merges `settings.py` with environment overrides.
- `environment.py`: ensures required directories and tracking files exist.
- `metadata.py`: resolves channel metadata with `yt_dlp` when scraping is used.
- `youtube_api.py`: resolves channel metadata with the YouTube Data API when an API key is provided.
- `downloader.py`: downloads video media and subtitles.
- `subtitles.py`: parses WebVTT files and chunks transcripts.
- `processing.py`: handles chunk exports for a single video.
- `storage.py`: writes summary files and tracks processed video IDs.
- `pipeline.py`: orchestrates the end-to-end channel processing workflow.
- `cli.py`: console entry point that prompts for input and triggers the pipeline.

## Installation

1. Create a virtual environment (optional but recommended):
   ```bash
   python -m venv .venv
   .venv\Scripts\activate  # Windows
   source .venv/bin/activate  # macOS/Linux
   ```

2. Install dependencies (either method works):
   ```bash
   # pip (requirements.txt)
   pip install -r requirements.txt

   # or from pyproject
   pip install .[extras]
   ```

3. (Optional) Set `YOUTUBE_API_KEY` to let the tool use the YouTube Data API v3 for the most recent uploads. The pipeline automatically merges those results with a full yt-dlp scrape to capture the entire back catalogue.

4. Ensure `ffmpeg`/`ffprobe` are installed and available on your PATH for `pydub` and `yt-dlp`. You can also point to specific binaries via the config settings.

## Usage

Run the CLI entry point:
```bash
python -m youtube_chunker
```

You will be prompted for a channel URL or handle. Processed audio chunks and transcripts are stored under `data/<channel-slug>/<video-id>/`.


### Configuration

Base defaults live in `src/youtube_chunker/settings.py`:

```python
AppSettings(
    discovery_method="auto",
    reuse_existing_videos=True,
    chunk_duration_seconds=25,
    subtitle_langs=("az", "az-Latn", "az-AZ", "azerbaijani"),
    duration_root=None,  # falls back to data/
    ffmpeg_binary=None,
    ffprobe_binary=None,
    cookies_file=None,
)
```

You can either edit that file (committed to your repo) or override individual fields with environment variables when running the CLI. Supported environment variables:

| Variable | Purpose |
| --- | --- |
| `YOUTUBE_API_KEY` | YouTube Data API key for hybrid discovery |
| `YOUTUBE_DISCOVERY_METHOD` | `api`, `ydl`, or `auto` |
| `YOUTUBE_REUSE_VIDEOS` | `true` to reuse cached `videos.txt` |
| `YOUTUBE_CHUNK_DURATION` | Chunk length in seconds |
| `YOUTUBE_SUBTITLE_LANGS` | Comma-separated subtitle language codes |
| `YOUTUBE_DURATION_ROOT` | Override root folder for audio duration stats |
| `FFMPEG_BINARY` / `FFPROBE_BINARY` | Explicit paths to ffmpeg/ffprobe |
| `YTDLP_COOKIES` | Path to cookies file for yt-dlp impersonation |

`config.py` automatically detects ffmpeg/ffprobe on `PATH` and merges these overrides with the defaults.

## Development

- Linting/type checking is not configured; add tools like `ruff` or `mypy` if desired.
- Tests are not included. Consider adding `pytest` suites for critical flows.

## License

This project is provided as-is without a specific license. Add one if needed.

## Discovery strategy

When `YOUTUBE_API_KEY` is set, discovery first pulls the most recent uploads via the YouTube Data API. It then performs a full yt-dlp scrape and merges any additional historical videos that the API did not return, deduplicating by video ID. If no API key is configured (or the API request fails), the pipeline simply relies on yt-dlp.

During discovery a temporary `<channel-handle>_discovery_progress.txt` file is written under `data/`, appending newly found video URLs in batches. This lets you tail progress on very large channels; the file is removed automatically once discovery completes.
