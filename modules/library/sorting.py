"""Sorting logic for the library module."""
from __future__ import annotations

from core.exceptions import ValidationError
from core.models import Reference


class ReferenceSorter:
    """Sorts Reference objects by supported fields without mutating the input list."""

    SUPPORTED_FIELDS = frozenset({"title", "year", "author"})

    def sort(
        self,
        references: list[Reference],
        field: str = "title",
        descending: bool = False,
    ) -> list[Reference]:
        if not isinstance(field, str):
            raise ValidationError("Sıralama alanı metin olmalıdır.")

        normalized_field = field.strip().casefold()
        if normalized_field not in self.SUPPORTED_FIELDS:
            allowed = ", ".join(sorted(self.SUPPORTED_FIELDS))
            raise ValidationError(
                f"Geçersiz sıralama alanı: '{field}'. Desteklenen alanlar: {allowed}."
            )

        if normalized_field == "title":
            return sorted(
                references,
                key=lambda ref: (ref.title.casefold(), ref.id or 0),
                reverse=descending,
            )

        if normalized_field == "year":
            with_year = [ref for ref in references if ref.year is not None]
            without_year = [ref for ref in references if ref.year is None]

            with_year.sort(
                key=lambda ref: (ref.year, ref.title.casefold()),
                reverse=descending,
            )
            without_year.sort(key=lambda ref: ref.title.casefold())
            return with_year + without_year

        with_author = [ref for ref in references if ref.authors]
        without_author = [ref for ref in references if not ref.authors]

        with_author.sort(
            key=lambda ref: (ref.authors[0].casefold(), ref.title.casefold()),
            reverse=descending,
        )
        without_author.sort(key=lambda ref: ref.title.casefold())
        return with_author + without_author