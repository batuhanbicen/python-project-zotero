"""Feature tests for the attachments module (Person 3). No GUI, no real data/ folder."""
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from core.contracts import AttachmentServiceInterface
from core.exceptions import (
    AttachmentError, DatabaseError, ReferenceNotFoundError, ValidationError,
)
from core.models import Note
from modules.attachments.formatting import format_file_size, note_preview
from modules.attachments.pdf_manager import PDFManager
from modules.attachments.repository import AttachmentRepository
from modules.attachments.service import AttachmentService
from modules.attachments.validator import FileValidator
from modules.references.database import DatabaseManager

PDF_BYTES = b"%PDF-1.4\n1 0 obj << /Type /Catalog >> endobj\ntrailer << /Root 1 0 R >>\n%%EOF\n"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class AttachmentTestCase(unittest.TestCase):
    """Temporary database with references #1 and #2, plus temporary storage and source folders."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)
        self.db = DatabaseManager(self.tmp / "test.db")
        self.db.initialize()
        with self.db.connection() as conn:
            conn.executemany("INSERT INTO refs(id, title) VALUES(?, ?)", [(1, "First"), (2, "Second")])
        self.storage = self.tmp / "attachments"
        self.source = self.tmp / "user_files"
        self.source.mkdir()
        self.opened: list[Path] = []
        self.service = AttachmentService(self.db, self.storage, opener=self.opened.append)

    def make_file(self, name: str, content: bytes = PDF_BYTES) -> Path:
        path = self.source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return path

    def stored_files(self) -> list[Path]:
        return sorted(p for p in self.storage.rglob("*") if p.is_file()) if self.storage.exists() else []

    def row_count(self, table: str) -> int:
        with self.db.connection() as conn:
            return conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]


class FileValidatorTests(AttachmentTestCase):
    def test_valid_pdf_accepted(self):
        result = FileValidator().validate_pdf(self.make_file("Paper.PDF"))
        self.assertEqual(result.original_name, "Paper.PDF")
        self.assertEqual(result.size, len(PDF_BYTES))

    def test_missing_file_rejected(self):  # T19
        with self.assertRaisesRegex(AttachmentError, "not found"):
            FileValidator().validate_pdf(self.source / "missing.pdf")

    def test_wrong_extension_rejected(self):  # T18
        with self.assertRaisesRegex(AttachmentError, r"\.pdf"):
            FileValidator().validate_pdf(self.make_file("paper.txt"))

    def test_wrong_header_rejected(self):
        with self.assertRaisesRegex(AttachmentError, "%PDF-"):
            FileValidator().validate_pdf(self.make_file("fake.pdf", b"hello, not a pdf"))

    def test_empty_file_and_folder_rejected(self):
        with self.assertRaisesRegex(AttachmentError, "empty"):
            FileValidator().validate_pdf(self.make_file("empty.pdf", b""))
        (self.source / "folder.pdf").mkdir()
        with self.assertRaisesRegex(AttachmentError, "regular file"):
            FileValidator().validate_pdf(self.source / "folder.pdf")
        with self.assertRaises(AttachmentError):
            FileValidator().validate_pdf("")


class PDFManagerTests(AttachmentTestCase):
    def test_paths_outside_storage_rejected(self):
        manager = PDFManager(self.storage)
        for bad in ("../outside.pdf", "1/../../outside.pdf", str(self.tmp / "outside.pdf"), ""):
            with self.subTest(path=bad), self.assertRaises(AttachmentError):
                manager.resolve(bad)

    def test_failed_copy_leaves_no_partial_file(self):
        manager = PDFManager(self.storage)
        with mock.patch("modules.attachments.pdf_manager.shutil.copyfile", side_effect=OSError("disk full")):
            with self.assertRaises(AttachmentError):
                manager.store(self.make_file("a.pdf"), 1)
        self.assertEqual(self.stored_files(), [])


class AttachPdfTests(AttachmentTestCase):
    def test_attach_copies_file_into_reference_folder(self):  # T17
        source = self.make_file("article.pdf")
        attachment = self.service.attach_pdf(1, source)
        stored = self.storage / attachment.stored_path
        self.assertIsNotNone(attachment.id)
        self.assertEqual(attachment.original_name, "article.pdf")
        self.assertEqual(attachment.file_size, len(PDF_BYTES))
        self.assertEqual(stored.parent.name, "1")
        self.assertRegex(stored.name, r"^[0-9a-f]{32}\.pdf$")
        self.assertEqual(stored.read_bytes(), PDF_BYTES)
        self.assertEqual(self.service.get_attachments(1), [attachment])

    def test_original_file_is_not_changed(self):
        source = self.make_file("article.pdf")
        before = (sha256(source), source.stat().st_mtime_ns)
        attachment = self.service.attach_pdf(1, source)
        self.service.remove_attachment(attachment.id)
        self.assertTrue(source.exists())
        self.assertEqual((sha256(source), source.stat().st_mtime_ns), before)

    def test_same_file_names_do_not_collide(self):  # T20
        first = self.service.attach_pdf(1, self.make_file("a/paper.pdf", PDF_BYTES + b"A"))
        second = self.service.attach_pdf(1, self.make_file("b/paper.pdf", PDF_BYTES + b"B"))
        self.assertNotEqual(first.stored_path, second.stored_path)
        self.assertEqual(len(self.stored_files()), 2)
        self.assertTrue((self.storage / first.stored_path).read_bytes().endswith(b"A"))
        self.assertTrue((self.storage / second.stored_path).read_bytes().endswith(b"B"))

    def test_invalid_file_creates_no_record_and_no_copy(self):
        with self.assertRaises(AttachmentError):
            self.service.attach_pdf(1, self.make_file("fake.pdf", b"plain text"))
        self.assertEqual(self.row_count("attachments"), 0)
        self.assertEqual(self.stored_files(), [])

    def test_unknown_or_invalid_reference_rejected_before_copy(self):
        with self.assertRaises(ReferenceNotFoundError):
            self.service.attach_pdf(99, self.make_file("a.pdf"))
        for bad_id in (0, -1, True, "1"):
            with self.subTest(reference_id=bad_id), self.assertRaises(ValidationError):
                self.service.attach_pdf(bad_id, self.make_file("a.pdf"))
        self.assertEqual(self.stored_files(), [])

    def test_database_failure_removes_copied_file(self):
        class FailingRepository(AttachmentRepository):
            def add(self, attachment):
                raise DatabaseError("simulated failure")

        service = AttachmentService(self.db, self.storage, attachment_repository=FailingRepository(self.db))
        with self.assertRaises(DatabaseError):
            service.attach_pdf(1, self.make_file("a.pdf"))
        self.assertEqual(self.stored_files(), [])
        self.assertEqual(self.row_count("attachments"), 0)

    def test_attachments_persist_and_stay_per_reference(self):
        a = self.service.attach_pdf(1, self.make_file("a.pdf"))
        b = self.service.attach_pdf(2, self.make_file("b.pdf"))
        reopened = AttachmentService(self.db, self.storage)  # like restarting the app
        self.assertEqual(reopened.get_attachments(1), [a])
        self.assertEqual(reopened.get_attachments(2), [b])
        self.assertEqual(reopened.get_attachments(99), [])


class OpenAndRemoveTests(AttachmentTestCase):
    def test_open_passes_managed_copy_to_opener(self):
        attachment = self.service.attach_pdf(1, self.make_file("a.pdf"))
        self.service.open_attachment(attachment.id)
        self.assertEqual(self.opened, [(self.storage / attachment.stored_path).resolve()])

    def test_open_errors(self):
        attachment = self.service.attach_pdf(1, self.make_file("a.pdf"))
        (self.storage / attachment.stored_path).unlink()
        with self.assertRaisesRegex(AttachmentError, "missing"):
            self.service.open_attachment(attachment.id)
        with self.assertRaises(AttachmentError):
            self.service.open_attachment(999)
        self.assertEqual(self.opened, [])

    def test_remove_deletes_record_and_managed_copy(self):  # T21
        keep = self.service.attach_pdf(1, self.make_file("keep.pdf"))
        gone = self.service.attach_pdf(1, self.make_file("gone.pdf"))
        self.service.remove_attachment(gone.id)
        self.assertEqual(self.service.get_attachments(1), [keep])
        self.assertFalse((self.storage / gone.stored_path).exists())
        self.assertTrue((self.storage / keep.stored_path).exists())
        with self.assertRaises(AttachmentError):
            self.service.remove_attachment(gone.id)

    def test_remove_when_copy_already_missing(self):
        attachment = self.service.attach_pdf(1, self.make_file("a.pdf"))
        (self.storage / attachment.stored_path).unlink()
        with self.assertLogs("modules.attachments.pdf_manager", "WARNING"):
            self.service.remove_attachment(attachment.id)  # no error: the goal state is reached
        self.assertEqual(self.service.get_attachments(1), [])

    def test_tampered_path_never_touches_files_outside_storage(self):
        outside = self.make_file("outside.pdf")
        with self.db.connection() as conn:
            cursor = conn.execute(
                "INSERT INTO attachments(reference_id, original_name, stored_path, file_size) "
                "VALUES(1, 'x.pdf', ?, 10)", ("../user_files/outside.pdf",))
            attachment_id = cursor.lastrowid
        with self.assertRaises(AttachmentError):
            self.service.open_attachment(attachment_id)
        with self.assertRaises(AttachmentError):
            self.service.remove_attachment(attachment_id)
        self.assertTrue(outside.exists())
        self.assertEqual(self.opened, [])


class NoteTests(AttachmentTestCase):
    def test_add_note(self):  # T22
        note = self.service.add_note(1, "  Important result in Table 2.\n")
        self.assertIsNotNone(note.id)
        self.assertEqual(note.content, "Important result in Table 2.")
        self.assertEqual(self.service.get_notes(1), [note])

    def test_update_note(self):  # T23
        note = self.service.add_note(1, "Draft")
        self.service.update_note(Note(1, "Final text", id=note.id))
        self.assertEqual(self.service.get_note(note.id).content, "Final text")

    def test_delete_note(self):  # T24
        note = self.service.add_note(1, "Temporary")
        self.service.delete_note(note.id)
        self.assertEqual(self.service.get_notes(1), [])
        with self.assertRaises(AttachmentError):
            self.service.delete_note(note.id)

    def test_invalid_note_content_rejected(self):
        for content in ("", "   \n\t", None, "x" * 50_001):
            with self.subTest(content=str(content)[:10]), self.assertRaises(ValidationError):
                self.service.add_note(1, content)
        note = self.service.add_note(1, "Keep me")
        with self.assertRaises(ValidationError):
            self.service.update_note(Note(1, "  ", id=note.id))
        self.assertEqual(self.service.get_note(note.id).content, "Keep me")

    def test_note_errors_for_unknown_ids(self):
        with self.assertRaises(ReferenceNotFoundError):
            self.service.add_note(99, "Text")
        with self.assertRaises(AttachmentError):
            self.service.update_note(Note(1, "Text", id=999))
        with self.assertRaises(ValidationError):
            self.service.update_note(Note(1, "Text"))

    def test_notes_are_ordered_and_separate_per_reference(self):
        first = self.service.add_note(1, "First")
        second = self.service.add_note(1, "Second")
        other = self.service.add_note(2, "Other reference")
        self.assertEqual(self.service.get_notes(1), [first, second])
        self.assertEqual(self.service.get_notes(2), [other])

    def test_sql_special_characters_stored_safely(self):
        text = "O'Reilly said: '); DROP TABLE notes; --"
        note = self.service.add_note(1, text)
        self.assertEqual(self.service.get_note(note.id).content, text)
        self.assertEqual(self.row_count("notes"), 1)


class ReferenceDeletionTests(AttachmentTestCase):
    def delete_reference(self, reference_id: int) -> None:
        """Stands in for Person 1's ReferenceService.delete."""
        with self.db.connection() as conn:
            conn.execute("DELETE FROM refs WHERE id = ?", (reference_id,))

    def test_files_removed_after_reference_deleted(self):
        a = self.service.attach_pdf(1, self.make_file("a.pdf"))
        self.service.attach_pdf(1, self.make_file("b.pdf"))
        other = self.service.attach_pdf(2, self.make_file("c.pdf"))
        self.service.add_note(1, "Note")
        failed = self.service.delete_reference_with_files(1, self.delete_reference)
        self.assertEqual(failed, [])
        self.assertFalse((self.storage / "1").exists())
        self.assertEqual(self.stored_files(), [(self.storage / other.stored_path)])
        self.assertEqual(self.service.get_notes(1), [])
        self.assertIsNone(self.service.get_attachment(a.id))

    def test_files_kept_when_reference_deletion_fails(self):
        attachment = self.service.attach_pdf(1, self.make_file("a.pdf"))

        def failing_delete(_reference_id):
            raise DatabaseError("simulated failure")

        with self.assertRaises(DatabaseError):
            self.service.delete_reference_with_files(1, failing_delete)
        self.assertTrue((self.storage / attachment.stored_path).exists())
        self.assertEqual(self.service.get_attachments(1), [attachment])


class ContractAndFormattingTests(unittest.TestCase):
    def test_service_implements_shared_contract(self):
        required = {name for name in vars(AttachmentServiceInterface) if not name.startswith("_")}
        missing = {name for name in required if not callable(getattr(AttachmentService, name, None))}
        self.assertEqual(missing, set())

    def test_display_helpers(self):
        self.assertEqual(format_file_size(512), "512 B")
        self.assertEqual(format_file_size(1536), "1.5 KB")
        self.assertEqual(format_file_size(5 * 1024 * 1024), "5.0 MB")
        self.assertEqual(note_preview("\n  Title line  \nbody"), "Title line")
        self.assertEqual(len(note_preview("x" * 100, limit=20)), 20)


if __name__ == "__main__":
    unittest.main()
