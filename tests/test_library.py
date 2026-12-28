"""Unit tests for the Library module (T09-T16 and extra edge cases)."""
from __future__ import annotations

from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from core.demo_repository import FakeReferenceRepository
from core.exceptions import ReferenceNotFoundError, ValidationError
from core.models import Reference
from modules.library.collections import CollectionService
from modules.library.repository import CollectionRepository
from modules.library.service import LibraryService


class LibraryModuleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_zotero.db"

        # Foreign key ilişkilerinin çalışması için geçici refs tablosu oluştur
        with closing(sqlite3.connect(self.db_path)) as conn, conn:
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS refs (
                    id INTEGER PRIMARY KEY,
                    title TEXT NOT NULL
                )
                """
            )

        self.col_repo = CollectionRepository(self.db_path)
        self.col_repo.init_schema()
        self.col_service = CollectionService(self.col_repo)

        self.ref_repo = FakeReferenceRepository()
        self.ref_ids: list[int] = []
        samples = [
            Reference(
                title="Introduction to Machine Learning",
                authors=["John Smith"],
                year=2024,
                is_favorite=False,
            ),
            Reference(
                title="Computer Network Security",
                authors=["Jane Brown", "Alex Lee"],
                year=2023,
                is_favorite=False,
            ),
            Reference(
                title="Yazılım Testi Temelleri",
                authors=["Deniz Kaya"],
                year=2025,
                is_favorite=True,
            ),
            Reference(
                title="Undated Research Notes",
                authors=["Alice Doe"],
                year=None,
                is_favorite=False,
            ),
        ]
        for ref in samples:
            rid = self.ref_repo.add(ref)
            self.ref_ids.append(rid)
            with closing(sqlite3.connect(self.db_path)) as conn, conn:
                conn.execute("INSERT INTO refs (id, title) VALUES (?, ?)", (rid, ref.title))

        self.service = LibraryService(self.ref_repo, self.col_service)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    # T09: Başlığa göre arama
    def test_search_by_title(self) -> None:
        all_refs = self.ref_repo.get_all()
        results = self.service.search_by_title(all_refs, "Machine Learning")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].title, "Introduction to Machine Learning")

    # T10: Yazara göre arama
    def test_search_by_author(self) -> None:
        all_refs = self.ref_repo.get_all()
        results = self.service.search_by_author(all_refs, "Alex Lee")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].title, "Computer Network Security")

    # T11: Büyük-küçük harf duyarsız arama
    def test_search_case_insensitive(self) -> None:
        all_refs = self.ref_repo.get_all()
        results = self.service.search(all_refs, "network security")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].title, "Computer Network Security")

    # T12: Sonuç bulunamaması
    def test_search_no_results(self) -> None:
        all_refs = self.ref_repo.get_all()
        results = self.service.search(all_refs, "olmayan bir kaynak xyz")
        self.assertEqual(results, [])

    # T13: Koleksiyon oluşturma ve boş/tekrarlı isim doğrulaması
    def test_create_collection_and_validation(self) -> None:
        cid = self.service.create_collection("Yapay Zeka")
        self.assertIsInstance(cid, int)
        names = [c.name for c in self.service.get_collections()]
        self.assertIn("Yapay Zeka", names)

        with self.assertRaises(ValidationError):
            self.service.create_collection("   ")

        with self.assertRaises(ValidationError):
            self.service.create_collection("yapay zeka")

    # Koleksiyon adını değiştirme
    def test_rename_collection(self) -> None:
        cid = self.service.create_collection("Eski Ad")
        self.service.rename_collection(cid, "Yeni Ad")
        col = self.col_repo.get(cid)
        self.assertIsNotNone(col)
        self.assertEqual(col.name, "Yeni Ad")

    # T14: Çoklu koleksiyon ilişkisi (Many-to-Many)
    def test_multiple_collections_relation(self) -> None:
        c1 = self.service.create_collection("AI")
        c2 = self.service.create_collection("Bitirme Projesi")
        rid = self.ref_ids[0]

        self.service.add_to_collection(rid, c1)
        self.service.add_to_collection(rid, c2)

        self.assertEqual([r.id for r in self.service.get_collection_references(c1)], [rid])
        self.assertEqual([r.id for r in self.service.get_collection_references(c2)], [rid])

        self.service.remove_from_collection(rid, c1)
        self.assertEqual(self.service.get_collection_references(c1), [])
        self.assertEqual([r.id for r in self.service.get_collection_references(c2)], [rid])

    # T15: Koleksiyon silindiğinde kaynak ana kütüphanede kalmalı
    def test_delete_collection_keeps_references(self) -> None:
        cid = self.service.create_collection("Silinecek Koleksiyon")
        rid = self.ref_ids[0]
        self.service.add_to_collection(rid, cid)

        self.service.delete_collection(cid)

        self.assertEqual(self.service.get_collections(), [])
        self.assertIsNotNone(self.ref_repo.get(rid))

    # T16: Favori değiştirme
    def test_toggle_favorite(self) -> None:
        rid = self.ref_ids[0]
        new_state = self.service.toggle_favorite(rid)
        self.assertTrue(new_state)
        self.assertTrue(self.ref_repo.get(rid).is_favorite)

        new_state = self.service.toggle_favorite(rid)
        self.assertFalse(new_state)

        with self.assertRaises(ReferenceNotFoundError):
            self.service.toggle_favorite(99999)

    # Ek: Sıralama (başlık ve yıl, None değerler en sonda)
    def test_sorting_title_and_year(self) -> None:
        all_refs = self.ref_repo.get_all()
        by_title = self.service.sort_references(all_refs, field="title")
        self.assertEqual(by_title[0].title, "Computer Network Security")

        by_year_desc = self.service.sort_references(all_refs, field="year", descending=True)
        self.assertEqual(by_year_desc[0].year, 2025)
        self.assertIsNone(by_year_desc[-1].year)

    # Ek: Yıl filtresi
    def test_filter_by_year(self) -> None:
        all_refs = self.ref_repo.get_all()
        filtered = self.service.filter_by_year(all_refs, 2024)
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0].year, 2024)


if __name__ == "__main__":
    unittest.main()