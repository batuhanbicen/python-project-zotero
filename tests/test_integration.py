"""Integration modülünün testleri (Kişi 5). İnternet ve arayüz kullanmaz."""
import unittest
from unittest.mock import Mock, patch

import requests

from core.exceptions import APIError
from modules.integration.crossref_client import CrossrefClient
from modules.integration.doi_validator import DOIValidator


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


if __name__ == "__main__":
    unittest.main()