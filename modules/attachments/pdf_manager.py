"""Physical PDF storage: copy, locate, open and delete managed copies (Person 3).

Layout: <storage_root>/<reference_id>/<uuid>.pdf
The database stores the path relative to storage_root, e.g. "3/9f1c...e2.pdf".
The user's original file is only read, never moved, changed or deleted.
"""
import logging
import os
import shutil
import subprocess
import sys
import uuid
from collections.abc import Callable
from pathlib import Path

from core.config import ATTACHMENTS_DIR
from core.exceptions import AttachmentError, ValidationError

logger = logging.getLogger(__name__)

Opener = Callable[[Path], None]


def open_with_default_app(path: Path) -> None:
    """Open a file with the operating system's default program (PDF reader)."""
    if sys.platform.startswith("win"):
        os.startfile(path)  # type: ignore[attr-defined]  # Windows only
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


def check_reference_id(reference_id: object) -> int:
    # bool is a subclass of int, so True would otherwise be accepted as 1.
    if isinstance(reference_id, bool) or not isinstance(reference_id, int) or reference_id <= 0:
        raise ValidationError(f"Invalid reference ID: {reference_id!r}")
    return reference_id


class PDFManager:
    def __init__(self, storage_root: Path | str = ATTACHMENTS_DIR, opener: Opener | None = None):
        self.root = Path(storage_root)
        self._opener = opener or open_with_default_app

    def store(self, source: Path, reference_id: int) -> str:
        """Copy source into the reference folder under a unique name; return the relative path."""
        check_reference_id(reference_id)
        folder = self.root / str(reference_id)
        target = folder / f"{uuid.uuid4().hex}.pdf"
        try:
            folder.mkdir(parents=True, exist_ok=True)
            while target.exists():  # practically impossible, but never overwrite a file
                target = folder / f"{uuid.uuid4().hex}.pdf"
            shutil.copyfile(source, target)
        except OSError as exc:
            target.unlink(missing_ok=True)  # do not leave a half-copied file behind
            raise AttachmentError(f"The PDF could not be copied into storage: {exc}") from exc
        logger.info("Stored PDF %s as %s", source.name, target)
        return target.relative_to(self.root).as_posix()

    def resolve(self, stored_path: str) -> Path:
        """Return the absolute path of a managed file; refuse anything outside storage_root."""
        root = self.root.resolve()
        candidate = (root / stored_path).resolve()
        if candidate == root or not candidate.is_relative_to(root):
            raise AttachmentError(f"Stored path is outside the attachment folder: {stored_path}")
        return candidate

    def exists(self, stored_path: str) -> bool:
        return self.resolve(stored_path).is_file()

    def delete(self, stored_path: str) -> bool:
        """Delete a managed copy. Return False if it was already missing."""
        path = self.resolve(stored_path)
        try:
            path.unlink()
        except FileNotFoundError:
            logger.warning("Managed PDF was already missing: %s", path)
            return False
        except OSError as exc:
            logger.error("Could not delete managed PDF %s: %s", path, exc)
            raise AttachmentError(f"The stored PDF could not be deleted: {exc}") from exc
        self._remove_empty_folder(path.parent)
        return True

    def open(self, stored_path: str) -> None:
        path = self.resolve(stored_path)
        if not path.is_file():
            raise AttachmentError("The stored PDF file is missing. Remove the attachment and add it again.")
        try:
            self._opener(path)
        except OSError as exc:
            logger.error("Could not open PDF %s: %s", path, exc)
            raise AttachmentError(f"No program could open the PDF: {exc}") from exc

    def _remove_empty_folder(self, folder: Path) -> None:
        root = self.root.resolve()
        if folder != root and folder.is_relative_to(root):
            try:
                folder.rmdir()  # only succeeds when the folder is empty
            except OSError:
                pass
