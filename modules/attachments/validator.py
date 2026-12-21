"""Basic PDF checks before a file is copied into managed storage (Person 3).

The checks are intentionally simple: the file must exist, be a regular file,
have a .pdf extension, not be empty and start with the "%PDF-" signature.
They catch user mistakes; they do not prove that a PDF is safe or undamaged.
"""
from dataclasses import dataclass
from pathlib import Path

from core.exceptions import AttachmentError

PDF_SIGNATURE = b"%PDF-"
PDF_SUFFIX = ".pdf"


@dataclass(frozen=True)
class ValidatedPDF:
    """Result of a successful check, used by the service to build an Attachment."""
    path: Path
    original_name: str
    size: int


class FileValidator:
    def validate_pdf(self, path: Path | str | None) -> ValidatedPDF:
        if path is None or not str(path).strip():
            raise AttachmentError("No file was selected.")
        file_path = Path(path).expanduser()
        name = file_path.name

        try:
            if not file_path.exists():
                raise AttachmentError(f"File not found: {name}")
            if not file_path.is_file():
                raise AttachmentError(f"Not a regular file: {name}")
            if file_path.suffix.lower() != PDF_SUFFIX:
                raise AttachmentError(f"Only .pdf files can be attached: {name}")
            size = file_path.stat().st_size
            if size == 0:
                raise AttachmentError(f"The file is empty: {name}")
            # Binary mode: a PDF is not a text file. Only the first bytes are read.
            with file_path.open("rb") as file:
                header = file.read(len(PDF_SIGNATURE))
        except OSError as exc:
            raise AttachmentError(f"The file cannot be read: {name}") from exc

        if header != PDF_SIGNATURE:
            raise AttachmentError(f"The file is not a valid PDF (missing %PDF- header): {name}")
        return ValidatedPDF(path=file_path.resolve(), original_name=name, size=size)
