"""SQLite ile Reference modeli arasındaki dönüşümler ve CRUD işlemleri."""
import json
import sqlite3

from core.contracts import ReferenceRepositoryInterface
from core.doi import normalize_doi
from core.exceptions import DatabaseError, DuplicateReferenceError, ReferenceNotFoundError
from core.models import Reference
from modules.references.database import DatabaseManager


def _values(ref: Reference) -> tuple:
    return (ref.title, json.dumps(ref.authors, ensure_ascii=False), ref.year,
            ref.source_type, normalize_doi(ref.doi), ref.journal, ref.publisher,
            ref.volume, ref.issue, ref.pages, ref.url, ref.abstract, int(ref.is_favorite))


def _reference(row: sqlite3.Row) -> Reference:
    try:
        authors = json.loads(row["authors"])
        if not isinstance(authors, list) or not all(isinstance(s, str) for s in authors):
            raise ValueError("Invalid author list")
    except (ValueError, TypeError) as exc:
        raise DatabaseError(f"{row['id']} numaralı kaynağın yazarları okunamadı.") from exc
    return Reference(
        id=row["id"], title=row["title"], authors=authors, year=row["year"],
        source_type=row["source_type"], doi=row["doi"], journal=row["journal"],
        publisher=row["publisher"], volume=row["volume"], issue=row["issue"],
        pages=row["pages"], url=row["url"], abstract=row["abstract"],
        is_favorite=bool(row["is_favorite"]),
    )


class ReferenceRepository(ReferenceRepositoryInterface):
    def __init__(self, db: DatabaseManager):
        self.db = db

    def _write(self, sql: str, params: tuple) -> int:
        with self.db.connection() as conn:
            try:
                cursor = conn.execute(sql, params)
            except sqlite3.IntegrityError as exc:
                # refs tablosundaki tek UNIQUE alan DOI. CHECK ihlalleri farklıdır.
                if exc.sqlite_errorcode == sqlite3.SQLITE_CONSTRAINT_UNIQUE and "refs.doi" in str(exc):
                    raise DuplicateReferenceError("Bu DOI ile bir kaynak zaten kayıtlı.") from exc
                raise
            if cursor.rowcount == 0:
                raise ReferenceNotFoundError("Kaynak bulunamadı.")
            return cursor.lastrowid

    def add(self, reference: Reference) -> int:
        return self._write(
            """INSERT INTO refs (title, authors, year, source_type, doi, journal,
                   publisher, volume, issue, pages, url, abstract, is_favorite)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            _values(reference),
        )

    def get(self, reference_id: int) -> Reference | None:
        with self.db.connection() as conn:
            row = conn.execute("SELECT * FROM refs WHERE id = ?", (reference_id,)).fetchone()
            return _reference(row) if row is not None else None

    def get_all(self) -> list[Reference]:
        with self.db.connection() as conn:
            return [_reference(row) for row in conn.execute("SELECT * FROM refs ORDER BY id")]

    def update(self, reference: Reference) -> None:
        self._write(
            """UPDATE refs SET title=?, authors=?, year=?, source_type=?, doi=?,
                   journal=?, publisher=?, volume=?, issue=?, pages=?, url=?, abstract=?,
                   is_favorite=?, updated_at=CURRENT_TIMESTAMP WHERE id=?""",
            _values(reference) + (reference.id,),
        )

    def delete(self, reference_id: int) -> None:
        self._write("DELETE FROM refs WHERE id = ?", (reference_id,))
