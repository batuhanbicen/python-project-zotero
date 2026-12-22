import logging
from pathlib import Path

from core.exceptions import ValidationError, ZoteroError

logger = logging.getLogger(__name__)


class CitationExportError(ZoteroError):
    """A valid bibliography could not be written to disk."""


class CitationExporter:
    @staticmethod
    def export_txt(content: str, path: Path) -> None:
        if not content.strip():
            raise ValidationError("There is no text to export.")
        target = Path(path)
        if target.suffix.lower() != ".txt":
            raise ValidationError("The file name must end in .txt.")
        try:
            target.write_text(content, encoding="utf-8")
        except OSError as error:
            logger.exception("TXT export failed")
            raise CitationExportError(
                "Could not save the file. Check the folder and write permissions."
            ) from error
