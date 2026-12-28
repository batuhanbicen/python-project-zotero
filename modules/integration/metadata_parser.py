"""Crossref'ten gelen JSON cevabını Reference nesnesine çevirir."""
import html
import re

from core.doi import normalize_doi
from core.exceptions import APIError
from core.models import Reference

BOOK_TYPES = {"book", "monograph", "edited-book", "reference-book"}


class MetadataParser:
    def parse(self, data: dict) -> Reference:
        message = data.get("message") if isinstance(data, dict) else None
        if not isinstance(message, dict):
            raise APIError("Crossref'ten beklenmeyen bir cevap geldi.")

        title = self._clean_text(self._first(message.get("title")))
        if not title:
            raise APIError("Bu kaynağın başlık bilgisi yok.")

        return Reference(
            title=title,
            authors=self._get_authors(message),
            year=self._get_year(message),
            source_type="book" if message.get("type") in BOOK_TYPES else "article",
            doi=normalize_doi(message.get("DOI")),
            journal=self._clean_text(self._first(message.get("container-title"))),
            publisher=message.get("publisher") or "",
            volume=message.get("volume") or "",
            issue=message.get("issue") or "",
            pages=message.get("page") or "",
            url=message.get("URL") or "",
            abstract=self._clean_text(message.get("abstract")),
        )

    def _first(self, values: list | None) -> str:
        """Listenin ilk elemanını, liste boşsa boş metin döndürür."""
        return values[0] if values else ""

    def _clean_text(self, text: str | None) -> str:
        """<jats:p> gibi etiketleri ve fazla boşlukları siler."""
        text = re.sub(r"</(jats:)?(p|title)>", " ", text or "")
        text = re.sub(r"<[^>]+>", "", text)
        return " ".join(html.unescape(text).split())

    def _get_authors(self, message: dict) -> list[str]:
        authors = []
        for author in message.get("author") or []:
            parts = [author.get("given"), author.get("family")]
            name = " ".join(part for part in parts if part) or author.get("name")
            if name:
                authors.append(name)
        return authors

    def _get_year(self, message: dict) -> int | None:
        for key in ("published", "issued"):
            date_parts = (message.get(key) or {}).get("date-parts")
            if date_parts and date_parts[0] and date_parts[0][0]:
                return date_parts[0][0]
        return None