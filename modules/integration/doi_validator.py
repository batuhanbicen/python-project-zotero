"""DOI biçimini kontrol eder."""
import re

from core.doi import normalize_doi

# 10. + 4-9 rakam + / + boşluksuz devamı
DOI_PATTERN = re.compile(r"10\.\d{4,9}/\S+")


class DOIValidator:
    def validate(self, doi: str | None) -> bool:
        normalized = normalize_doi(doi)
        if normalized is None:
            return False
        return DOI_PATTERN.fullmatch(normalized) is not None