"""Integration modülünün testleri (Kişi 5). İnternet ve arayüz kullanmaz."""
import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import requests

from core.exceptions import APIError, ValidationError, ZoteroError
from core.models import Reference
from modules.integration.crossref_client import CrossrefClient
from modules.integration.doi_validator import DOIValidator
from modules.integration.metadata_parser import MetadataParser
from modules.integration.service import IntegrationService

SAMPLE_FILE = Path(__file__).parent.parent / "sample_data" / "crossref_response.json"


class DOIValidatorTests(unittest.TestCase):
    def setUp(self):
        self.validator = DOIValidator()

    def test_valid_doi(self):
        self.assertTrue(self.validator.validate("10.1038/nature12373"))

    def test_doi_link_is_accepted(self):
        self.assertTrue(
            self.validator.validate("https://doi.org/10.1038/nature12373")
        )

    def test_invalid_doi(self):
        for doi in [None, "", "   ", "merhaba", "10.1038", "10.1038/", "11.1038/abc"]:
            with self.subTest(doi=doi):
                self.assertFalse(self.validator.validate(doi))


@patch("modules.integration.crossref_client.logger", Mock())
@patch("modules.integration.crossref_client.requests.get")
class CrossrefClientTests(unittest.TestCase):
    """requests.get yerine sahtesi (mock_get) çalışır, internete çıkılmaz."""

    def setUp(self):
        self.client = CrossrefClient()

    def test_success_returns_json(self, mock_get):
        mock_get.return_value = Mock(status_code=200)
        mock_get.return_value.json.return_value = {"status": "ok"}

        self.assertEqual(self.client.get_work("10.1234/demo"), {"status": "ok"})

        url = mock_get.call_args.args[0]
        self.assertEqual(url, "https://api.crossref.org/works/10.1234%2Fdemo")
        self.assertEqual(mock_get.call_args.kwargs["timeout"], 10)

    def test_http_errors(self, mock_get):
        cases = {404: "bulunamadı", 429: "fazla istek", 500: "sunucusunda", 400: "HTTP 400"}
        for status, message in cases.items():
            with self.subTest(status=status):
                mock_get.return_value = Mock(status_code=status)
                with self.assertRaisesRegex(APIError, message):
                    self.client.get_work("10.1234/demo")

    def test_timeout(self, mock_get):
        mock_get.side_effect = requests.Timeout()
        with self.assertRaisesRegex(APIError, "zamanında"):
            self.client.get_work("10.1234/demo")

    def test_connection_error(self, mock_get):
        mock_get.side_effect = requests.ConnectionError()
        with self.assertRaisesRegex(APIError, "İnternetinizi"):
            self.client.get_work("10.1234/demo")

    def test_bad_json(self, mock_get):
        mock_get.return_value = Mock(status_code=200)
        mock_get.return_value.json.side_effect = ValueError()
        with self.assertRaisesRegex(APIError, "okunamadı"):
            self.client.get_work("10.1234/demo")


class MetadataParserTests(unittest.TestCase):
    def setUp(self):
        self.parser = MetadataParser()

    def parse(self, **fields):
        """Verilen alanlarla küçük bir Crossref cevabı hazırlayıp çevirir."""
        return self.parser.parse({"message": {"title": ["Test"], **fields}})

    def test_sample_response(self):
        data = json.loads(SAMPLE_FILE.read_text(encoding="utf-8"))
        reference = self.parser.parse(data)

        self.assertEqual(reference.title, "Computer Network Security")
        self.assertEqual(reference.authors, ["Jane Brown", "Alex Lee"])
        self.assertEqual(reference.year, 2023)
        self.assertEqual(reference.source_type, "article")
        self.assertEqual(reference.doi, "10.1234/demo.network")
        self.assertEqual(reference.journal, "Example Computer Science Journal")
        self.assertEqual(reference.pages, "10-20")

    def test_missing_fields_use_defaults(self):
        reference = self.parse()
        self.assertEqual(reference.authors, [])
        self.assertIsNone(reference.year)
        self.assertIsNone(reference.doi)
        self.assertEqual(reference.journal, "")
        self.assertEqual(reference.abstract, "")

    def test_missing_title_raises_error(self):
        for data in [{}, [], {"message": {}}, {"message": {"title": []}}]:
            with self.subTest(data=data):
                with self.assertRaises(APIError):
                    self.parser.parse(data)

    def test_book_types(self):
        for book_type in ["book", "monograph", "edited-book", "reference-book"]:
            with self.subTest(book_type=book_type):
                self.assertEqual(self.parse(type=book_type).source_type, "book")

    def test_year(self):
        empty = {"date-parts": [[None]]}
        issued = {"date-parts": [[2020, 3]]}
        self.assertIsNone(self.parse(issued=empty).year)
        self.assertEqual(self.parse(published=empty, issued=issued).year, 2020)

    def test_organization_and_single_name_authors(self):
        authors = [{"name": "Dünya Sağlık Örgütü"}, {"family": "Yılmaz"}, {}]
        self.assertEqual(
            self.parse(author=authors).authors, ["Dünya Sağlık Örgütü", "Yılmaz"]
        )

    def test_abstract_tags_are_removed(self):
        abstract = "<jats:title>Özet</jats:title><jats:p>H<jats:sub>2</jats:sub>O &amp; tuz</jats:p>"
        self.assertEqual(self.parse(abstract=abstract).abstract, "Özet H2O & tuz")


class IntegrationServiceTests(unittest.TestCase):
    def setUp(self):
        self.client = Mock()
        self.service = IntegrationService(self.client)

    def test_fetch_metadata_returns_reference(self):
        self.client.get_work.return_value = json.loads(
            SAMPLE_FILE.read_text(encoding="utf-8")
        )

        reference = self.service.fetch_metadata("https://doi.org/10.1234/DEMO.network")

        self.assertEqual(reference.title, "Computer Network Security")
        self.assertIsNone(reference.id)
        self.client.get_work.assert_called_once_with("10.1234/demo.network")

    def test_invalid_doi_does_not_send_request(self):
        with self.assertRaises(ValidationError):
            self.service.fetch_metadata("merhaba")
        self.client.get_work.assert_not_called()

    def test_api_error_reaches_caller(self):
        self.client.get_work.side_effect = APIError("Bu DOI için kaynak bulunamadı.")
        with self.assertRaisesRegex(APIError, "bulunamadı"):
            self.service.fetch_metadata("10.1234/yok")


class ExportTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.service = IntegrationService(Mock())
        self.references = [
            Reference(title="Yazılım, Şema", authors=["Çağla Öz", "Işık Gül"], year=2024, id=7),
            Reference(title="Yılsız Kaynak"),
        ]

    def test_export_csv(self):
        path = self.folder / "kaynaklar.csv"
        self.service.export_csv(self.references, path)

        with open(path, encoding="utf-8-sig", newline="") as file:
            rows = list(csv.DictReader(file))

        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["title"], "Yazılım, Şema")
        self.assertEqual(json.loads(rows[0]["authors"]), ["Çağla Öz", "Işık Gül"])
        self.assertEqual(rows[1]["year"], "")
        self.assertNotIn("id", rows[0])

    def test_export_json(self):
        path = self.folder / "kaynaklar.json"
        self.service.export_json(self.references, path)

        text = path.read_text(encoding="utf-8")
        data = json.loads(text)

        self.assertIn("Çağla Öz", text)
        self.assertEqual(data[0]["authors"], ["Çağla Öz", "Işık Gül"])
        self.assertIsNone(data[1]["year"])
        self.assertNotIn("id", data[0])

    @patch("modules.integration.service.logger", Mock())
    def test_file_error_has_clear_message(self):
        path = self.folder / "olmayan_klasor" / "kaynaklar.csv"
        with self.assertRaisesRegex(ZoteroError, "kaydedilemedi"):
            self.service.export_csv(self.references, path)


if __name__ == "__main__":
    unittest.main()