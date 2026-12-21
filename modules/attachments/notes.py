"""Notes attached to a reference: SQLite repository and business rules (Person 3)."""
import logging
import sqlite3
from dataclasses import replace

from core.exceptions import AttachmentError, ReferenceNotFoundError, ValidationError
from core.models import Note
from modules.attachments.pdf_manager import check_reference_id
from modules.attachments.repository import reference_exists
from modules.references.database import DatabaseManager

logger = logging.getLogger(__name__)

MAX_NOTE_LENGTH = 50_000


def _to_note(row: sqlite3.Row) -> Note:
    return Note(reference_id=row["reference_id"], content=row["content"], id=row["id"])


class NoteRepository:
    def __init__(self, db: DatabaseManager):
        self.db = db

    def reference_exists(self, reference_id: int) -> bool:
        with self.db.connection() as conn:
            return reference_exists(conn, reference_id)

    def add(self, note: Note) -> int:
        with self.db.connection() as conn:
            cursor = conn.execute(
                "INSERT INTO notes(reference_id, content) VALUES(?, ?)",
                (note.reference_id, note.content),
            )
            return cursor.lastrowid

    def get(self, note_id: int) -> Note | None:
        with self.db.connection() as conn:
            row = conn.execute(
                "SELECT id, reference_id, content FROM notes WHERE id = ?", (note_id,)
            ).fetchone()
        return _to_note(row) if row else None

    def get_by_reference(self, reference_id: int) -> list[Note]:
        with self.db.connection() as conn:
            rows = conn.execute(
                "SELECT id, reference_id, content FROM notes WHERE reference_id = ? "
                "ORDER BY created_at, id",
                (reference_id,),
            ).fetchall()
        return [_to_note(row) for row in rows]

    def update(self, note: Note) -> bool:
        """Only the content changes; the note stays attached to its reference."""
        with self.db.connection() as conn:
            cursor = conn.execute(
                "UPDATE notes SET content = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (note.content, note.id),
            )
            return cursor.rowcount > 0

    def delete(self, note_id: int) -> bool:
        with self.db.connection() as conn:
            cursor = conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
            return cursor.rowcount > 0


def clean_note_content(content: object) -> str:
    if not isinstance(content, str):
        raise ValidationError("Note content must be text.")
    text = content.strip()
    if not text:
        raise ValidationError("A note cannot be empty.")
    if len(text) > MAX_NOTE_LENGTH:
        raise ValidationError(f"A note can be at most {MAX_NOTE_LENGTH} characters long.")
    return text


class NoteService:
    def __init__(self, repository: NoteRepository):
        self.repository = repository

    def add_note(self, reference_id: int, content: str) -> Note:
        check_reference_id(reference_id)
        text = clean_note_content(content)
        if not self.repository.reference_exists(reference_id):
            raise ReferenceNotFoundError(f"Reference #{reference_id} does not exist.")
        note = Note(reference_id=reference_id, content=text)
        note_id = self.repository.add(note)
        logger.info("Added note #%s to reference #%s", note_id, reference_id)
        return replace(note, id=note_id)

    def get_note(self, note_id: int) -> Note | None:
        return self.repository.get(note_id)

    def get_notes(self, reference_id: int) -> list[Note]:
        return self.repository.get_by_reference(reference_id)

    def update_note(self, note: Note) -> None:
        if note.id is None:
            raise ValidationError("Only a saved note can be updated.")
        text = clean_note_content(note.content)
        if not self.repository.update(replace(note, content=text)):
            raise AttachmentError(f"Note #{note.id} does not exist.")

    def delete_note(self, note_id: int) -> None:
        if not self.repository.delete(note_id):
            raise AttachmentError(f"Note #{note_id} does not exist.")
        logger.info("Deleted note #%s", note_id)
