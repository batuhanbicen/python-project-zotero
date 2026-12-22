"""Integration modülünün testleri (Kişi 5). İnternet ve arayüz kullanmaz."""
import unittest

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


if __name__ == "__main__":
    unittest.main()