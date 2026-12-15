"""Paths are relative to the project, never to an individual computer."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATABASE_PATH = DATA_DIR / "zotero.db"
ATTACHMENTS_DIR = DATA_DIR / "attachments"
LOG_DIR = DATA_DIR / "logs"
SAMPLE_DIR = BASE_DIR / "sample_data"


def ensure_directories(data_dir: Path = DATA_DIR) -> None:
    for path in (data_dir, data_dir / "attachments", data_dir / "logs"):
        path.mkdir(parents=True, exist_ok=True)
