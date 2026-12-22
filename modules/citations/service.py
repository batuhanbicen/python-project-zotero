from pathlib import Path

from core.contracts import CitationFormatter
from core.exceptions import ValidationError
from core.models import Reference
from .apa import APAFormatter
from .base import clean, names
from .exporter import CitationExporter
from .ieee import IEEEFormatter
from .mla import MLAFormatter


class BibliographyManager:
    @staticmethod
    def sort_key(ref):
        family, given = next(names(ref), ("", ""))
        title = clean(ref.title).casefold()
        return (family.casefold() or title, given.casefold(), clean(ref.year), title)

    def build(self, references, formatter: CitationFormatter, numbered: bool) -> str:
        if not references:
            raise ValidationError("Select at least one reference.")
        if numbered:
            lines = [f"[{i}] {formatter.format(ref)}" for i, ref in enumerate(references, 1)]
        else:
            lines = [formatter.format(ref) for ref in sorted(references, key=self.sort_key)]
        return "\n\n".join(lines)


class CitationService:
    def __init__(self):
        self.formatters = {"apa": APAFormatter(), "mla": MLAFormatter(), "ieee": IEEEFormatter()}
        self.manager = BibliographyManager()

    def _formatter(self, style: str) -> CitationFormatter:
        if not isinstance(style, str) or style not in self.formatters:
            raise ValidationError("Invalid citation style.")
        return self.formatters[style]

    def generate(self, reference: Reference, style: str) -> str:
        return self._formatter(style).format(reference)

    def generate_bibliography(self, references: list[Reference], style: str) -> str:
        return self.manager.build(references, self._formatter(style), numbered=style == "ieee")

    def export_txt(self, content: str, path: Path) -> None:
        CitationExporter.export_txt(content, path)
