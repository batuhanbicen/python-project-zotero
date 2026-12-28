"""Kaynağı değiştirmeden temizle ve kayıt kurallarını denetle."""
import re
from dataclasses import replace

from core.doi import normalize_doi
from core.exceptions import ValidationError
from core.models import Reference

DOI_PATTERN = re.compile(r"10\.[0-9]{4,9}/\S+")
MAX_INTEGER = 2**63 - 1  # SQLite INTEGER


class ReferenceValidator:
    @staticmethod
    def validate(reference: Reference) -> Reference:
        if not isinstance(reference, Reference):
            raise ValidationError("Geçerli bir kaynak girin.")

        fields = {}
        for name in ("title", "source_type", "journal", "publisher", "volume", "issue",
                     "pages", "url", "abstract"):
            value = getattr(reference, name)
            if not isinstance(value, str):
                raise ValidationError(f"{name} alanı metin olmalıdır.")
            fields[name] = value.strip()
        if not fields["title"]:
            raise ValidationError("Başlık boş bırakılamaz.")
        if fields["source_type"] not in ("article", "book"):
            raise ValidationError("Kaynak türü makale veya kitap olmalıdır.")
        if not isinstance(reference.authors, list) or not all(
            isinstance(author, str) for author in reference.authors
        ):
            raise ValidationError("Yazarlar bir ad listesi olmalıdır.")
        authors = [name.strip() for name in reference.authors if name.strip()]
        year = reference.year
        if year is not None and (type(year) is not int or not 0 < year <= MAX_INTEGER):
            raise ValidationError("Yayın yılı pozitif bir tam sayı olmalıdır.")
        if not isinstance(reference.is_favorite, bool):
            raise ValidationError("Favori bilgisi geçersiz.")

        raw = reference.doi
        if raw is not None and not isinstance(raw, str):
            raise ValidationError("DOI metin olmalıdır.")
        doi = normalize_doi(raw)
        if raw and raw.strip() and not DOI_PATTERN.fullmatch(doi or ""):
            raise ValidationError("DOI biçimi geçersiz. Örnek DOI 10.1234/abc")
        return replace(reference, authors=authors, doi=doi, **fields)
