"""AttachmentService: PDF and note business logic (Person 3).

Implements core.contracts.AttachmentServiceInterface. The service does not
import any GUI code, so it can be tested without opening a window.

Consistency rule between disk and database:
- attach: copy first, then insert; if the insert fails the copy is deleted.
- remove: delete the row first, then the file; a leftover file is only wasted
  space, while a row without a file would be a broken link in the UI.
"""
import logging
from collections.abc import Callable, Iterable
from dataclasses import replace
from pathlib import Path

from core.config import ATTACHMENTS_DIR
from core.exceptions import AttachmentError, ReferenceNotFoundError
from core.models import Attachment, Note
from modules.attachments.notes import NoteRepository, NoteService
from modules.attachments.pdf_manager import Opener, PDFManager, check_reference_id
from modules.attachments.repository import AttachmentRepository
from modules.attachments.validator import FileValidator
from modules.references.database import DatabaseManager

logger = logging.getLogger(__name__)


class AttachmentService:
    def __init__(
        self,
        db: DatabaseManager,
        storage_root: Path | str = ATTACHMENTS_DIR,
        *,
        opener: Opener | None = None,
        validator: FileValidator | None = None,
        pdf_manager: PDFManager | None = None,
        attachment_repository: AttachmentRepository | None = None,
        note_service: NoteService | None = None,
    ):
        # Every collaborator can be replaced in tests (dependency injection).
        self.validator = validator or FileValidator()
        self.pdf_manager = pdf_manager or PDFManager(storage_root, opener)
        self.attachments = attachment_repository or AttachmentRepository(db)
        self.notes = note_service or NoteService(NoteRepository(db))

    # ---- PDF attachments -------------------------------------------------

    def attach_pdf(self, reference_id: int, path: Path | str) -> Attachment:
        check_reference_id(reference_id)
        pdf = self.validator.validate_pdf(path)
        if not self.attachments.reference_exists(reference_id):
            raise ReferenceNotFoundError(f"Reference #{reference_id} does not exist in the database.")

        stored_path = self.pdf_manager.store(pdf.path, reference_id)
        attachment = Attachment(
            reference_id=reference_id,
            original_name=pdf.original_name,
            stored_path=stored_path,
            file_size=pdf.size,
        )
        try:
            attachment_id = self.attachments.add(attachment)
        except Exception:
            # The database refused the record: remove the copy so no orphan file remains.
            self._discard_file(stored_path)
            raise
        logger.info("Attached %s to reference #%s", pdf.original_name, reference_id)
        return replace(attachment, id=attachment_id)

    def get_attachments(self, reference_id: int) -> list[Attachment]:
        return self.attachments.get_by_reference(reference_id)

    def get_attachment(self, attachment_id: int) -> Attachment | None:
        return self.attachments.get(attachment_id)

    def file_exists(self, attachment: Attachment) -> bool:
        """True if the managed copy is still on disk (used by the UI to flag missing files)."""
        try:
            return self.pdf_manager.exists(attachment.stored_path)
        except AttachmentError:
            return False

    def open_attachment(self, attachment_id: int) -> None:
        attachment = self._require_attachment(attachment_id)
        self.pdf_manager.open(attachment.stored_path)

    def remove_attachment(self, attachment_id: int) -> None:
        attachment = self._require_attachment(attachment_id)
        if not self.attachments.delete(attachment_id):
            raise AttachmentError(f"Attachment #{attachment_id} does not exist.")
        try:
            self.pdf_manager.delete(attachment.stored_path)
        except AttachmentError as exc:
            raise AttachmentError(
                f"The attachment link was removed, but its stored copy could not be deleted. {exc}"
            ) from exc
        logger.info("Removed attachment #%s (%s)", attachment_id, attachment.original_name)

    # ---- Notes (delegated to NoteService) --------------------------------

    def add_note(self, reference_id: int, content: str) -> Note:
        return self.notes.add_note(reference_id, content)

    def update_note(self, note: Note) -> None:
        self.notes.update_note(note)

    def delete_note(self, note_id: int) -> None:
        self.notes.delete_note(note_id)

    def get_notes(self, reference_id: int) -> list[Note]:
        return self.notes.get_notes(reference_id)

    def get_note(self, note_id: int) -> Note | None:
        return self.notes.get_note(note_id)

    # ---- Reference deletion (integration with Person 1) ------------------

    def list_reference_files(self, reference_id: int) -> list[str]:
        """Stored paths of a reference's PDFs. Call this BEFORE the reference row is deleted."""
        return [item.stored_path for item in self.attachments.get_by_reference(reference_id)]

    def delete_stored_files(self, stored_paths: Iterable[str]) -> list[str]:
        """Delete managed copies AFTER their rows are gone; return the paths that failed."""
        failed = []
        for stored_path in stored_paths:
            try:
                self.pdf_manager.delete(stored_path)
            except AttachmentError as exc:
                logger.error("Leftover PDF after reference deletion: %s (%s)", stored_path, exc)
                failed.append(stored_path)
        return failed

    def delete_reference_with_files(
        self, reference_id: int, delete_reference: Callable[[int], None]
    ) -> list[str]:
        """Delete a reference and then its PDF copies.

        delete_reference is e.g. ReferenceService.delete. SQLite CASCADE removes the
        attachment and note rows; this method removes the files the cascade cannot.
        If delete_reference raises, no file is touched.
        """
        stored_paths = self.list_reference_files(reference_id)
        delete_reference(reference_id)
        return self.delete_stored_files(stored_paths)

    # ---- helpers -----------------------------------------------------------

    def _require_attachment(self, attachment_id: int) -> Attachment:
        attachment = self.attachments.get(attachment_id)
        if attachment is None:
            raise AttachmentError(f"Attachment #{attachment_id} does not exist.")
        return attachment

    def _discard_file(self, stored_path: str) -> None:
        try:
            self.pdf_manager.delete(stored_path)
        except AttachmentError:
            logger.exception("Could not clean up copied PDF %s", stored_path)
