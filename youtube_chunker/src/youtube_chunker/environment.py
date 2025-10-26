"""Environment preparation utilities."""

from .config import DATA_DIR, PROCESSED_FILE, TEMP_DIR


def ensure_environment() -> None:
    """Create required directories and marker files if missing."""

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    TEMP_DIR.mkdir(parents=True, exist_ok=True)
    if not PROCESSED_FILE.exists():
        PROCESSED_FILE.write_text("", encoding="utf-8")
