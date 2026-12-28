"""SQLite repository for collections and reference-collection relations."""
from __future__ import annotations

from contextlib import closing
from pathlib import Path
import sqlite3

from core.config import DATABASE_PATH
from core.exceptions import DatabaseError, ValidationError
from core.models import Collection

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


class CollectionRepository:
    """Handles SQLite persistence for collections and reference_collections."""

    def __init__(self, db_path: Path | str = DATABASE_PATH) -> None:
        self.db_path = Path(db_path)

    def _connect(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def init_schema(self) -> None:
        """Create collections and reference_collections tables if missing."""
        if not SCHEMA_PATH.exists():
            raise DatabaseError(f"Şema dosyası bulunamadı: {SCHEMA_PATH}")
        sql = SCHEMA_PATH.read_text(encoding="utf-8")
        try:
            with closing(self._connect()) as conn, conn:
                conn.executescript(sql)
        except sqlite3.Error as exc:
            raise DatabaseError(f"Koleksiyon tabloları oluşturulamadı: {exc}") from exc

    def create(self, name: str) -> int:
        clean_name = name.strip()
        if not clean_name:
            raise ValidationError("Koleksiyon adı boş olamaz.")

        try:
            with closing(self._connect()) as conn, conn:
                cursor = conn.execute(
                    "INSERT INTO collections (name) VALUES (?)",
                    (clean_name,),
                )
                return int(cursor.lastrowid)
        except sqlite3.IntegrityError as exc:
            raise ValidationError(
                f"'{clean_name}' adında bir koleksiyon zaten var."
            ) from exc
        except sqlite3.Error as exc:
            raise DatabaseError(f"Koleksiyon eklenemedi: {exc}") from exc

    def get(self, collection_id: int) -> Collection | None:
        try:
            with closing(self._connect()) as conn, conn:
                row = conn.execute(
                    "SELECT id, name FROM collections WHERE id = ?",
                    (collection_id,),
                ).fetchone()
            if row is None:
                return None
            return Collection(id=row["id"], name=row["name"])
        except sqlite3.Error as exc:
            raise DatabaseError(f"Koleksiyon getirilemedi: {exc}") from exc

    def get_all(self) -> list[Collection]:
        try:
            with closing(self._connect()) as conn, conn:
                rows = conn.execute(
                    "SELECT id, name FROM collections ORDER BY name COLLATE NOCASE ASC"
                ).fetchall()
            return [Collection(id=row["id"], name=row["name"]) for row in rows]
        except sqlite3.Error as exc:
            raise DatabaseError(f"Koleksiyonlar listelenemedi: {exc}") from exc

    def rename(self, collection_id: int, new_name: str) -> None:
        clean_name = new_name.strip()
        if not clean_name:
            raise ValidationError("Koleksiyon adı boş olamaz.")

        try:
            with closing(self._connect()) as conn, conn:
                cursor = conn.execute(
                    "UPDATE collections SET name = ? WHERE id = ?",
                    (clean_name, collection_id),
                )
                if cursor.rowcount == 0:
                    raise ValidationError(f"Koleksiyon bulunamadı (ID: {collection_id}).")
        except sqlite3.IntegrityError as exc:
            raise ValidationError(
                f"'{clean_name}' adında başka bir koleksiyon zaten var."
            ) from exc
        except sqlite3.Error as exc:
            raise DatabaseError(f"Koleksiyon adı güncellenemedi: {exc}") from exc

    def delete(self, collection_id: int) -> None:
        """Delete a collection; ON DELETE CASCADE removes only relations, not references."""
        try:
            with closing(self._connect()) as conn, conn:
                cursor = conn.execute(
                    "DELETE FROM collections WHERE id = ?",
                    (collection_id,),
                )
                if cursor.rowcount == 0:
                    raise ValidationError(f"Koleksiyon bulunamadı (ID: {collection_id}).")
        except sqlite3.Error as exc:
            raise DatabaseError(f"Koleksiyon silinemedi: {exc}") from exc

    def add_reference(self, reference_id: int, collection_id: int) -> None:
        try:
            with closing(self._connect()) as conn, conn:
                conn.execute(
                    "INSERT OR IGNORE INTO reference_collections (reference_id, collection_id) "
                    "VALUES (?, ?)",
                    (reference_id, collection_id),
                )
        except sqlite3.IntegrityError as exc:
            raise ValidationError(
                "Geçersiz kaynak veya koleksiyon ID'si."
            ) from exc
        except sqlite3.Error as exc:
            raise DatabaseError(f"Kaynak koleksiyona eklenemedi: {exc}") from exc

    def remove_reference(self, reference_id: int, collection_id: int) -> None:
        try:
            with closing(self._connect()) as conn, conn:
                conn.execute(
                    "DELETE FROM reference_collections "
                    "WHERE reference_id = ? AND collection_id = ?",
                    (reference_id, collection_id),
                )
        except sqlite3.Error as exc:
            raise DatabaseError(f"Kaynak koleksiyondan çıkarılamadı: {exc}") from exc

    def get_reference_ids(self, collection_id: int) -> list[int]:
        try:
            with closing(self._connect()) as conn, conn:
                rows = conn.execute(
                    "SELECT reference_id FROM reference_collections WHERE collection_id = ?",
                    (collection_id,),
                ).fetchall()
            return [int(row["reference_id"]) for row in rows]
        except sqlite3.Error as exc:
            raise DatabaseError(f"Koleksiyon kaynakları getirilemedi: {exc}") from exc

    def get_collection_ids_for_reference(self, reference_id: int) -> list[int]:
        try:
            with closing(self._connect()) as conn, conn:
                rows = conn.execute(
                    "SELECT collection_id FROM reference_collections WHERE reference_id = ?",
                    (reference_id,),
                ).fetchall()
            return [int(row["collection_id"]) for row in rows]
        except sqlite3.Error as exc:
            raise DatabaseError(f"Kaynağın koleksiyonları getirilemedi: {exc}") from exc