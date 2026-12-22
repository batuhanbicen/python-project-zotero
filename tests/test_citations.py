import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from app.controller import AppController
from core.contracts import CitationFormatter
from core.demo_repository import FakeReferenceRepository
from core.exceptions import ValidationError
from core.models import Reference
from modules.citations.exporter import CitationExportError
from modules.citations.service import CitationService


class CitationTests(unittest.TestCase):
    def setUp(self):
        self.service = CitationService()
        self.book = Reference("Introduction to Artificial Intelligence", ["John Smith"],
                              2024, "book", publisher="Example Press")
        self.article = Reference("Network Security", ["Jane Brown"], 2023,
                                 journal="Science", volume="12", issue="2", pages="10-20")

    def test_t25_apa_book(self):
        self.assertEqual(self.service.generate(self.book, "apa"),
                         "Smith, J. (2024). Introduction to artificial intelligence. Example Press.")

    def test_t26_apa_article(self):
        self.assertEqual(self.service.generate(self.article, "apa"),
                         "Brown, J. (2023). Network security. Science, 12(2), 10-20.")

    def test_t27_mla_book(self):
        self.assertEqual(self.service.generate(self.book, "mla"),
                         "Smith, John. Introduction to Artificial Intelligence. Example Press, 2024.")

    def test_t28_mla_article(self):
        self.assertEqual(self.service.generate(self.article, "mla"),
                         "Brown, Jane. “Network Security.” Science, vol. 12, no. 2, 2023, pp. 10-20.")

    def test_t29_ieee_book(self):
        self.assertEqual(self.service.generate(self.book, "ieee"),
                         "J. Smith, Introduction to Artificial Intelligence. Example Press, 2024.")

    def test_t30_ieee_article(self):
        self.assertEqual(self.service.generate(self.article, "ieee"),
                         "J. Brown, “Network Security,” Science, vol. 12, no. 2, pp. 10-20, 2023.")

    def test_t31_missing_metadata(self):
        for kind in ("article", "book"):
            ref = Reference("Test", source_type=kind)
            self.assertEqual(self.service.generate(ref, "apa"), "Test. (n.d.).")
            for style in ("mla", "ieee"):
                expected = "Test." if kind == "book" else "“Test.”"
                self.assertEqual(self.service.generate(ref, style), expected)

    def test_t32_txt_utf8(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "kaynakça.txt"
            content = "Çığ, Ş. (2025). Öğrenme.\n\nİzmir."
            self.service.export_txt(content, path)
            self.assertEqual(path.read_text(encoding="utf-8"), content)

    def test_ieee_selection_order(self):
        output = self.service.generate_bibliography([self.book, self.article], "ieee")
        self.assertEqual(output, "[1] " + self.service.generate(self.book, "ieee")
                         + "\n\n[2] " + self.service.generate(self.article, "ieee"))

    def test_alphabetical_without_mutating_selection(self):
        refs = [self.book, self.article]
        for style in ("apa", "mla"):
            output = self.service.generate_bibliography(refs, style)
            self.assertTrue(output.startswith("Brown,"))
            self.assertIs(refs[0], self.book)

    def test_multiple_authors(self):
        self.article.authors = ["Brown, Jane Anne", "Alex Lee"]
        for style, prefix in [("apa", "Brown, J. A., & Lee, A."),
                              ("mla", "Brown, Jane Anne, and Alex Lee."),
                              ("ieee", "J. A. Brown and A. Lee,")]:
            self.assertTrue(self.service.generate(self.article, style).startswith(prefix))

    def test_doi_precedes_url(self):
        self.article.url = "https://example.org"
        self.article.doi = "doi:10.1234/demo"
        for style in self.service.formatters:
            text = self.service.generate(self.article, style)
            self.assertTrue(text.endswith("https://doi.org/10.1234/demo"))
            self.assertNotIn(self.article.url, text)

    def test_invalid_style(self):
        with self.assertRaises(ValidationError):
            self.service.generate(self.book, "other")

    def test_invalid_reference(self):
        for ref in [Reference(" "), Reference("Film", source_type="movie")]:
            with self.assertRaises(ValidationError):
                self.service.generate(ref, "apa")

    def test_empty_list(self):
        with self.assertRaises(ValidationError):
            self.service.generate_bibliography([], "ieee")

    def test_shared_abstract_class(self):
        for formatter in self.service.formatters.values():
            self.assertIsInstance(formatter, CitationFormatter)

    def test_apa_turkish_title_and_initials(self):
        ref = Reference("İleri Yazılım İçin API", ["İpek Çelik"], 2026)
        self.assertEqual(self.service.generate(ref, "apa"),
                         "Çelik, İ. (2026). İleri yazılım için API.")

    def test_ieee_question_title(self):
        ref = Reference("Is AI Safe?", ["Jane Brown"], 2024, journal="Science")
        self.assertEqual(self.service.generate(ref, "ieee"),
                         "J. Brown, “Is AI Safe?” Science, 2024.")

    def test_no_usable_author(self):
        ref = Reference("Testing", [" ", " , "], 2024)
        self.assertEqual(self.service.generate(ref, "apa"), "Testing. (2024).")

    def test_mla_three_authors_single_page(self):
        ref = Reference("Testing", ["Ana Fox", "Max Hill", "Eve Day"], 2024,
                        journal="Science", pages="9")
        self.assertEqual(self.service.generate(ref, "mla"),
                         "Fox, Ana, et al. “Testing.” Science, 2024, p. 9.")

    def test_url_fallback(self):
        self.article.url = "https://example.org/article"
        for style in self.service.formatters:
            self.assertTrue(self.service.generate(self.article, style).endswith(self.article.url))

    def test_invalid_bibliography_style(self):
        with self.assertRaises(ValidationError):
            self.service.generate_bibliography([self.book], "unknown")

    def test_export_rejects_wrong_extension_without_overwriting(self):
        with TemporaryDirectory() as folder:
            target = Path(folder) / "original.pdf"
            target.write_bytes(b"original")
            with self.assertRaises(ValidationError):
                self.service.export_txt("Bibliography", target)
            self.assertEqual(target.read_bytes(), b"original")

    def test_empty_export_creates_no_file(self):
        with TemporaryDirectory() as folder:
            target = Path(folder) / "empty.txt"
            with self.assertRaises(ValidationError):
                self.service.export_txt("  ", target)
            self.assertFalse(target.exists())

    def test_export_failure_is_logged(self):
        with TemporaryDirectory() as folder:
            target = Path(folder) / "missing" / "list.txt"
            with self.assertLogs("modules.citations.exporter", level="ERROR"):
                with self.assertRaises(CitationExportError):
                    self.service.export_txt("Bibliography", target)


class CitationIntegrationTests(unittest.TestCase):
    def test_it05_selected_reference_to_citation(self):
        repository = FakeReferenceRepository()
        controller = AppController(repository)
        service = CitationService()
        repository.add(Reference("Another book"))
        key = repository.add(Reference("Testing", ["John Smith"], 2024, "book"))
        controller.on_reference_selected(key)
        selected = controller.selected_reference()
        self.assertEqual(service.generate(selected, "apa"), "Smith, J. (2024). Testing.")
        selected.title = "Revised Book"
        repository.update(selected)
        controller.on_reference_changed()
        self.assertEqual(service.generate(controller.selected_reference(), "ieee"),
                         "J. Smith, Revised Book. 2024.")
        repository.delete(key)
        controller.on_reference_changed()
        self.assertIsNone(controller.selected_reference())
