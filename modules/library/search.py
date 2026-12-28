"""Search and filtering logic for the library module."""
from __future__ import annotations

from core.exceptions import ValidationError
from core.models import Reference


class SearchEngine:
    """Provides case-insensitive O(n) search and filtering over Reference lists."""

    @staticmethod
    def _normalize(text: str) -> str:
        return text.strip().casefold()

    def search(self, references: list[Reference], query: str) -> list[Reference]:
        if not isinstance(query, str):
            raise ValidationError("Arama sorgusu metin olmalıdır.")

        normalized_query = self._normalize(query)
        if not normalized_query:
            return list(references)

        results: list[Reference] = []
        for ref in references:
            title_match = normalized_query in ref.title.casefold()
            author_match = any(
                normalized_query in author.casefold()
                for author in ref.authors
            )
            if title_match or author_match:
                results.append(ref)
        return results

    def search_by_title(self, references: list[Reference], query: str) -> list[Reference]:
        if not isinstance(query, str):
            raise ValidationError("Arama sorgusu metin olmalıdır.")

        normalized_query = self._normalize(query)
        if not normalized_query:
            return list(references)

        return [
            ref for ref in references
            if normalized_query in ref.title.casefold()
        ]

    def search_by_author(self, references: list[Reference], query: str) -> list[Reference]:
        if not isinstance(query, str):
            raise ValidationError("Arama sorgusu metin olmalıdır.")

        normalized_query = self._normalize(query)
        if not normalized_query:
            return list(references)

        return [
            ref for ref in references
            if any(normalized_query in author.casefold() for author in ref.authors)
        ]

    def filter_by_year(self, references: list[Reference], year: int) -> list[Reference]:
        if isinstance(year, bool) or not isinstance(year, int) or year <= 0:
            raise ValidationError("Yayın yılı pozitif bir tam sayı olmalıdır.")

        return [ref for ref in references if ref.year == year]

    def filter_favorites(self, references: list[Reference]) -> list[Reference]:
        return [ref for ref in references if ref.is_favorite]