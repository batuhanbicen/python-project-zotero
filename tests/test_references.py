"""Kişi 1 • Kaynak yönetimi ve SQLite bütünlüğü. Grafik ekran gerektirmez."""
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from app.controller import AppController
from core.exceptions import DatabaseError, DuplicateReferenceError, ReferenceNotFoundError, ValidationError
from core.models import Reference
from modules.attachments.service import AttachmentService
from modules.references.database import DatabaseManager
from modules.references.repository import ReferenceRepository
from modules.references.service import CleanupWarning, ReferenceService


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.db = DatabaseManager(self.root / "test.db")
        self.db.initialize()
        self.repo = ReferenceRepository(self.db)
        self.files = AttachmentService(self.db, self.root / "copies")
        self.service = ReferenceService(self.repo, attachments=self.files)

    def test_t01_add_round_trip_and_input_isolation(self):
        ref = Reference("  İçerik  ", ["Şule Ünsal ", "", "Kaya, Ali"], 2026,
                        doi=" HTTPS://doi.org/10.1234/ABC ", journal="Test", volume="2",
                        issue="4", pages="1–9", url="https://example.org", abstract="Özet",
                        is_favorite=True)
        key = self.service.add(ref)
        self.assertIsNone(ref.id)
        self.assertEqual(ref.authors[0], "Şule Ünsal ")
        saved = replace(ref, id=key, title="İçerik", authors=["Şule Ünsal", "Kaya, Ali"],
                        doi="10.1234/abc")
        self.assertEqual(self.service.get(key), saved)
        self.assertEqual(self.service.get_all(), [saved])

    def test_t02_reject_empty_title(self):
        with self.assertRaises(ValidationError):
            self.service.add(Reference(" \t\n "))

    def test_t03_reject_invalid_year(self):
        for year in (0, -4, True, "2024", 3.14, 2**63):
            with self.subTest(year=year), self.assertRaises(ValidationError):
                self.service.add(Reference("Test", year=year))

    def test_t04_duplicate_normalized_doi(self):
        self.service.add(Reference("A", doi="10.1111/x"))
        with self.assertRaises(DuplicateReferenceError):
            self.service.add(Reference("B", doi="DOI: 10.1111/X"))
        self.assertEqual(len(self.service.get_all()), 1)

    def test_t05_update_book_and_timestamp(self):
        key = self.service.add(Reference("A", doi="10.1111/x"))
        with self.db.connection() as conn:
            conn.execute("UPDATE refs SET updated_at='old' WHERE id=?", (key,))
        book = Reference("B", ["Ada"], 2024, "book", "10.1111/x", publisher="İz", id=key)
        self.service.update(book)
        self.assertEqual(self.service.get(key), book)
        with self.db.connection() as conn:
            row = conn.execute("SELECT updated_at FROM refs WHERE id=?", (key,)).fetchone()
            self.assertNotEqual(row[0], "old")

    def test_t06_delete_clears_selection(self):
        controller = AppController(self.service)
        key = self.service.add(Reference("A"))
        controller.on_reference_selected(key)
        self.service.delete(key)
        controller.on_reference_changed()
        self.assertIsNone(controller.state.selected_reference_id)
        self.assertIsNone(self.service.get(key))
        self.assertEqual(self.service.get_all(), [])

    def test_t07_multiple_missing_dois_are_null(self):
        for doi in ("", " ", None):
            self.service.add(Reference("A", doi=doi))
        with self.db.connection() as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM refs WHERE doi IS NULL").fetchone()[0], 3)

    def test_t08_sql_characters_stay_text(self):
        title = "O'Reilly'); DROP TABLE refs; --"
        key = self.service.add(Reference(title))
        self.assertEqual(self.service.get(key).title, title)
        self.service.update(Reference(title, abstract=title, id=key))
        self.assertEqual(self.service.get_all()[0].abstract, title)

    def test_invalid_doi_type_or_authors(self):
        for fields in (dict(doi="doi:"), dict(doi="abc"), dict(doi="10.1234/a b"),
                       dict(source_type="video"), dict(authors="Ada"), dict(authors=[42])):
            with self.subTest(fields=fields), self.assertRaises(ValidationError):
                self.service.add(Reference("A", **fields))
        self.assertEqual(self.service.get_all(), [])

    def test_failed_update_preserves_original(self):
        self.service.add(Reference("A", doi="10.1000/a"))
        key = self.service.add(Reference("B"))
        before = self.service.get(key)
        with self.assertRaises(DuplicateReferenceError):
            self.service.update(Reference("C", doi="https://doi.org/10.1000/A", id=key))
        with self.assertRaises(ValidationError):
            self.service.update(Reference("  ", id=key))
        self.assertEqual(self.service.get(key), before)

    def test_invalid_ids_never_modify_first_row(self):
        self.service.add(Reference("A"))
        for key in (None, True, 0, 999):
            with self.subTest(key=key):
                with self.assertRaises(ReferenceNotFoundError):
                    self.service.update(Reference("B", id=key))
                with self.assertRaises(ReferenceNotFoundError):
                    self.service.delete(key)
        self.assertEqual(self.service.get(1).title, "A")

    def test_reopen_database(self):
        key = self.service.add(Reference("Kalıcı kayıt"))
        other = DatabaseManager(self.db.path)
        other.initialize()
        self.assertEqual(ReferenceRepository(other).get(key).title, "Kalıcı kayıt")

    def test_other_integrity_errors_are_not_duplicate_dois(self):
        with self.assertRaises(DatabaseError):
            self.repo.add(Reference(""))

    def _attach(self, key):
        source = self.root / "source.pdf"
        source.write_bytes(b"%PDF-1.4\n%%EOF")
        copy = self.files.attach_pdf(key, source)
        return self.files.pdf_manager.resolve(copy.stored_path)

    def test_delete_cascades_and_keeps_original_and_collection(self):
        key = self.service.add(Reference("A"))
        copy = self._attach(key)
        self.files.add_note(key, "Not")
        with self.db.connection() as conn:
            conn.execute("INSERT INTO collections(id,name) VALUES(1,'C')")
            conn.execute("INSERT INTO reference_collections VALUES(?,1)", (key,))
        self.service.delete(key)
        self.assertFalse(copy.exists())
        self.assertTrue((self.root / "source.pdf").exists())
        self.assertEqual(self.files.get_notes(key), [])
        self.assertEqual(self.files.get_attachments(key), [])
        with self.db.connection() as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM reference_collections").fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT count(*) FROM collections").fetchone()[0], 1)

    def test_rollback_does_not_delete_pdf(self):
        key = self.service.add(Reference("A"))
        copy = self._attach(key)
        with self.db.connection() as conn:
            conn.execute("""CREATE TRIGGER stop_delete BEFORE DELETE ON refs
                            BEGIN SELECT RAISE(ABORT,'test'); END""")
        with self.assertRaises(DatabaseError):
            self.service.delete(key)
        self.assertTrue(copy.exists())
        self.assertIsNotNone(self.service.get(key))
        self.assertEqual(len(self.files.get_attachments(key)), 1)

    def test_unsafe_file_path_warns_after_commit(self):
        key = self.service.add(Reference("A"))
        outside = self.root / "outside.pdf"
        outside.write_bytes(b"original")
        with self.db.connection() as conn:
            conn.execute("""INSERT INTO attachments(reference_id,original_name,stored_path,file_size)
                            VALUES(?, 'x.pdf', '../outside.pdf', 8)""", (key,))
        with self.assertLogs("modules.attachments.service", level="ERROR"), self.assertRaises(CleanupWarning):
            self.service.delete(key)
        self.assertIsNone(self.service.get(key))
        self.assertEqual(outside.read_bytes(), b"original")


if __name__ == "__main__":
    unittest.main()
