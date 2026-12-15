import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app.controller import AppController
from core.config import SAMPLE_DIR, ensure_directories
from core.demo_repository import FakeReferenceRepository
from core.doi import normalize_doi
from core.exceptions import DatabaseError, DuplicateReferenceError, ReferenceNotFoundError
from core.models import Reference
from core.sample_data import build_demo_repository
from modules.references.database import DatabaseManager


class ModelTests(unittest.TestCase):
    def test_authors_not_shared(self):
        a, b = Reference("A"), Reference("B")
        a.authors.append("Ada")
        self.assertEqual(b.authors, [])

    def test_doi_normalization(self):
        self.assertEqual(normalize_doi(" HTTPS://doi.org/10.1234/ABC "), "10.1234/abc")
        self.assertIsNone(normalize_doi(" "))
        self.assertIsNone(normalize_doi(None))

    def test_sample_data(self):
        self.assertEqual(len(build_demo_repository().get_all()), 3)
        data = json.loads((SAMPLE_DIR / "crossref_response.json").read_text(encoding="utf-8"))
        self.assertIn("DOI", data["message"])


class FakeTests(unittest.TestCase):
    def setUp(self):
        self.repo = FakeReferenceRepository()

    def test_create_and_read(self):
        ref = Reference("A")
        key = self.repo.add(ref)
        self.assertIsNone(ref.id)
        self.assertEqual(self.repo.get(key).title, "A")
        self.assertEqual(self.repo.get(key).id, key)

    def test_missing_returns_none(self):
        self.assertIsNone(self.repo.get(999))

    def test_copy_isolation(self):
        ref = Reference("A", ["Ada"])
        key = self.repo.add(ref)
        ref.authors.append("Bob")
        self.repo.get(key).authors.append("Eve")
        self.assertEqual(self.repo.get(key).authors, ["Ada"])

    def test_update(self):
        key = self.repo.add(Reference("A"))
        self.repo.update(Reference("B", id=key))
        self.assertEqual(self.repo.get(key).title, "B")

    def test_delete(self):
        key = self.repo.add(Reference("A"))
        self.repo.delete(key)
        self.assertEqual(self.repo.get_all(), [])

    def test_missing_update_and_delete(self):
        with self.assertRaises(ReferenceNotFoundError):
            self.repo.update(Reference("A", id=999))
        with self.assertRaises(ReferenceNotFoundError):
            self.repo.delete(999)

    def test_duplicate_doi(self):
        self.repo.add(Reference("A", doi="10.1234/A"))
        with self.assertRaises(DuplicateReferenceError):
            self.repo.add(Reference("B", doi="https://doi.org/10.1234/a"))

    def test_multiple_missing_dois(self):
        self.repo.add(Reference("A"))
        self.repo.add(Reference("B", doi=""))
        self.assertEqual(len(self.repo.get_all()), 2)

    def test_update_duplicate_doi(self):
        self.repo.add(Reference("A", doi="10.1234/a"))
        key = self.repo.add(Reference("B", doi="10.1234/b"))
        with self.assertRaises(DuplicateReferenceError):
            self.repo.update(Reference("B", doi="10.1234/a", id=key))
        self.repo.update(Reference("B updated", doi="10.1234/b", id=key))
        self.assertEqual(self.repo.get(key).title, "B updated")


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "test.db"
        self.db = DatabaseManager(self.path)
        self.db.initialize()

    def test_directories(self):
        root = Path(self.temp.name) / "data"
        ensure_directories(root)
        self.assertTrue((root / "attachments").is_dir())
        self.assertTrue((root / "logs").is_dir())

    def test_schema_idempotent(self):
        self.db.initialize()
        with self.db.connection() as conn:
            tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertEqual(tables, {"refs", "collections", "reference_collections", "attachments", "notes"})

    def test_foreign_keys_enabled(self):
        with self.db.connection() as conn:
            self.assertEqual(conn.execute("PRAGMA foreign_keys").fetchone()[0], 1)
        with self.assertRaises(DatabaseError):
            with self.db.connection() as conn:
                conn.execute("INSERT INTO notes(reference_id, content) VALUES(999, 'note')")

    def test_commit_and_rollback(self):
        with self.db.connection() as conn:
            conn.execute("INSERT INTO refs(title) VALUES(?)", ("A",))
        with self.assertRaises(RuntimeError):
            with self.db.connection() as conn:
                conn.execute("INSERT INTO refs(title) VALUES(?)", ("B",))
                raise RuntimeError("rollback")
        with self.db.connection() as conn:
            self.assertEqual([row[0] for row in conn.execute("SELECT title FROM refs")], ["A"])

    def test_integrity_error_rolls_back(self):
        with self.assertRaises(DatabaseError):
            with self.db.connection() as conn:
                conn.execute("INSERT INTO refs(title) VALUES('Valid')")
                conn.execute("INSERT INTO refs(title) VALUES('')")
        with self.db.connection() as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM refs").fetchone()[0], 0)

    def test_cascades(self):
        with self.db.connection() as conn:
            conn.execute("INSERT INTO refs(id,title) VALUES(1,'A')")
            conn.execute("INSERT INTO collections(id,name) VALUES(1,'C')")
            conn.execute("INSERT INTO reference_collections VALUES(1,1)")
            conn.execute("INSERT INTO notes(reference_id,content) VALUES(1,'N')")
            conn.execute("INSERT INTO attachments(reference_id,original_name,stored_path,file_size) VALUES(1,'a.pdf','1/a.pdf',100)")
            conn.execute("DELETE FROM refs WHERE id=1")
            for table in ("notes", "attachments", "reference_collections"):
                self.assertEqual(conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT count(*) FROM collections").fetchone()[0], 1)

    def test_delete_collection_keeps_reference(self):
        with self.db.connection() as conn:
            conn.execute("INSERT INTO refs(id,title) VALUES(1,'A')")
            conn.execute("INSERT INTO collections(id,name) VALUES(1,'C')")
            conn.execute("INSERT INTO reference_collections VALUES(1,1)")
            conn.execute("DELETE FROM collections WHERE id=1")
            self.assertEqual(conn.execute("SELECT count(*) FROM refs").fetchone()[0], 1)
            self.assertEqual(conn.execute("SELECT count(*) FROM reference_collections").fetchone()[0], 0)

    def test_doi_uniqueness_and_null(self):
        with self.db.connection() as conn:
            conn.executemany("INSERT INTO refs(title, doi) VALUES(?,?)", [("A", None), ("B", None), ("C", "10.1234/a")])
        with self.assertRaises(DatabaseError):
            with self.db.connection() as conn:
                conn.execute("INSERT INTO refs(title, doi) VALUES(?,?)", ("D", "10.1234/A"))

    def test_parameterized_insert(self):
        payload = "O'Reilly; DROP TABLE refs; --"
        with self.db.connection() as conn:
            conn.execute("INSERT INTO refs(title) VALUES(?)", (payload,))
            self.assertEqual(conn.execute("SELECT title FROM refs").fetchone()[0], payload)


class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.repo = build_demo_repository()
        self.controller = AppController(self.repo)

    def test_selection_propagation(self):
        observed = []
        self.controller.subscribe(lambda: observed.append(self.controller.selected_reference().id))
        self.controller.on_reference_selected(2)
        self.assertEqual(observed, [2])

    def test_unknown_selection_cleared(self):
        self.controller.on_reference_selected(999)
        self.assertIsNone(self.controller.state.selected_reference_id)

    def test_deleted_selection_cleared(self):
        self.controller.on_reference_selected(1)
        self.repo.delete(1)
        self.controller.on_reference_changed()
        self.assertIsNone(self.controller.state.selected_reference_id)

    def test_unsubscribe(self):
        observed = []
        unsubscribe = self.controller.subscribe(lambda: observed.append(True))
        unsubscribe()
        self.controller.on_library_changed()
        self.assertEqual(observed, [])


if __name__ == "__main__":
    unittest.main()
