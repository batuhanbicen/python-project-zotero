"""Connection lifecycle and shared schema initialization (foundation)."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from collections.abc import Iterator

from core.config import BASE_DIR, DATABASE_PATH
from core.exceptions import DatabaseError

SCHEMA_FILES = tuple(
    BASE_DIR / "modules" / name / "schema.sql"
    for name in ("references", "library", "attachments")
)


class DatabaseManager:
    def __init__(self, path: Path | str = DATABASE_PATH):
        # Use a temporary file rather than :memory: for tests: each operation
        # opens its own connection.
        if str(path) == ":memory:":
            raise ValueError("Use a temporary database file, not :memory:.")
        self.path = Path(path)

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        conn = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(self.path, timeout=5)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            with conn:  # Commit on success; rollback if an exception escapes.
                yield conn
        except (sqlite3.Error, OSError) as exc:
            raise DatabaseError(str(exc)) from exc
        finally:
            if conn is not None:
                conn.close()

    def initialize(self) -> None:
        try:
            schema = "\n".join(path.read_text(encoding="utf-8") for path in SCHEMA_FILES)
        except OSError as exc:
            raise DatabaseError(str(exc)) from exc
        with self.connection() as conn:
            # executescript commits pending transactions, so explicitly wrap
            # the complete schema script in a new transaction.
            conn.executescript("BEGIN;\n" + schema + "\nCOMMIT;")
