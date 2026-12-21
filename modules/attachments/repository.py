"""SQLite access for the attachments table (Person 3). No file or UI logic here."""
import sqlite3

from core.models import Attachment
from modules.references.database import DatabaseManager


def reference_exists(conn: sqlite3.Connection, reference_id: int) -> bool:
    """Read-only check on the refs table (owned by Person 1).

    The foreign key would also reject an unknown ID, but only with a generic
    DatabaseError; checking first lets the service give a clear message.
    """
    row = conn.execute("SELECT 1 FROM refs WHERE id = ?", (reference_id,)).fetchone()
    return row is not None


def _to_attachment(row: sqlite3.Row) -> Attachment:
    return Attachment(
        reference_id=row["reference_id"],
        original_name=row["original_name"],
        stored_path=row["stored_path"],
        file_size=row["file_size"],
        id=row["id"],
    )


class AttachmentRepository:
    _COLUMNS = "id, reference_id, original_name, stored_path, file_size"

    def __init__(self, db: DatabaseManager):
        self.db = db

    def reference_exists(self, reference_id: int) -> bool:
        with self.db.connection() as conn:
            return reference_exists(conn, reference_id)

    def add(self, attachment: Attachment) -> int:
        """Insert a row and return its ID. The input object is not changed."""
        with self.db.connection() as conn:
            cursor = conn.execute(
                "INSERT INTO attachments(reference_id, original_name, stored_path, file_size) "
                "VALUES(?, ?, ?, ?)",
                (attachment.reference_id, attachment.original_name,
                 attachment.stored_path, attachment.file_size),
            )
            return cursor.lastrowid

    def get(self, attachment_id: int) -> Attachment | None:
        with self.db.connection() as conn:
            row = conn.execute(
                f"SELECT {self._COLUMNS} FROM attachments WHERE id = ?", (attachment_id,)
            ).fetchone()
        return _to_attachment(row) if row else None

    def get_by_reference(self, reference_id: int) -> list[Attachment]:
        with self.db.connection() as conn:
            rows = conn.execute(
                f"SELECT {self._COLUMNS} FROM attachments WHERE reference_id = ? "
                "ORDER BY created_at, id",
                (reference_id,),
            ).fetchall()
        return [_to_attachment(row) for row in rows]

    def delete(self, attachment_id: int) -> bool:
        """Delete one row; return False if no such row existed."""
        with self.db.connection() as conn:
            cursor = conn.execute("DELETE FROM attachments WHERE id = ?", (attachment_id,))
            return cursor.rowcount > 0
