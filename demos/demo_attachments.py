"""Independent demo for the attachments module (Person 3).

GUI window:                  python -m demos.demo_attachments
Console walkthrough, no GUI: python -m demos.demo_attachments --cli
Keep the demo data:          python -m demos.demo_attachments --data-dir demo_data

By default a temporary database and attachment folder are used and deleted on
exit, so data/zotero.db is never touched. The sample references are also
written to the temporary refs table with the same IDs as the in-memory sample
list, because attachments and notes have a foreign key to refs(id).
"""
import argparse
import json
import shutil
import tempfile
from pathlib import Path

from core.exceptions import ZoteroError
from core.models import Note, Reference
from core.sample_data import build_demo_repository
from modules.attachments.service import AttachmentService
from modules.references.database import DatabaseManager

TITLE = "Attachments & notes | Person 3"


def build_sample_pdf(text: str) -> bytes:
    """A tiny but complete one-page PDF that any reader can open."""
    safe = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    content = f"BT /F1 24 Tf 72 760 Td ({safe}) Tj ET".encode("latin-1", "replace")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
        b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    xref_offset = len(pdf)
    pdf += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    for offset in offsets:
        pdf += b"%010d 00000 n \n" % offset
    pdf += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref_offset)
    return bytes(pdf)


def seed_references(db: DatabaseManager, references: list[Reference]) -> None:
    with db.connection() as conn:
        conn.executemany(
            "INSERT OR IGNORE INTO refs(id, title, authors, year, source_type) VALUES(?, ?, ?, ?, ?)",
            [(ref.id, ref.title, json.dumps(ref.authors, ensure_ascii=False), ref.year, ref.source_type)
             for ref in references],
        )


def create_sample_files(folder: Path) -> dict[str, Path]:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "second").mkdir(exist_ok=True)
    files = {
        "article": folder / "paper.pdf",
        "same_name": folder / "second" / "paper.pdf",
        "book": folder / "sample_book.pdf",
        "fake": folder / "not_really_a.pdf",
        "text": folder / "notes.txt",
    }
    files["article"].write_bytes(build_sample_pdf("Mini Zotero sample article"))
    files["same_name"].write_bytes(build_sample_pdf("Another file called paper.pdf"))
    files["book"].write_bytes(build_sample_pdf("Mini Zotero sample book"))
    files["fake"].write_text("This is plain text with a .pdf extension.", encoding="utf-8")
    files["text"].write_text("Not a PDF.", encoding="utf-8")
    return files


def prepare(data_dir: Path) -> tuple[AttachmentService, DatabaseManager, dict[str, Path]]:
    db = DatabaseManager(data_dir / "demo.db")
    db.initialize()
    seed_references(db, build_demo_repository().get_all())
    service = AttachmentService(db, data_dir / "attachments")
    files = create_sample_files(data_dir / "sample_files")
    return service, db, files


def run_cli(data_dir: Path) -> None:
    service, db, files = prepare(data_dir)
    storage = data_dir / "attachments"

    def step(text: str) -> None:
        print(f"\n== {text}")

    def expect_error(action, *args) -> None:
        try:
            action(*args)
        except ZoteroError as exc:
            print(f"   refused ({type(exc).__name__}): {exc}")
        else:
            print("   UNEXPECTED: no error")

    step("Attach two different files that are both named paper.pdf to reference #1")
    first = service.attach_pdf(1, files["article"])
    second = service.attach_pdf(1, files["same_name"])
    for item in (first, second):
        print(f"   #{item.id} {item.original_name} -> {item.stored_path} ({item.file_size} bytes)")

    step("Invalid inputs")
    expect_error(service.attach_pdf, 1, files["text"])
    expect_error(service.attach_pdf, 1, files["fake"])
    expect_error(service.attach_pdf, 1, data_dir / "does_not_exist.pdf")
    expect_error(service.attach_pdf, 99, files["book"])
    print(f"   files in storage: {sum(1 for p in storage.rglob('*.pdf'))} (still 2)")

    step("Notes on reference #1")
    note = service.add_note(1, "  Read section 3 again.  ")
    print(f"   added #{note.id}: {note.content!r}")
    service.update_note(Note(1, "Read section 3 and 4 again.", id=note.id))
    print(f"   updated: {[n.content for n in service.get_notes(1)]}")
    expect_error(service.add_note, 1, "   ")
    extra = service.add_note(1, "Temporary note")
    service.delete_note(extra.id)
    print(f"   after delete: {[n.content for n in service.get_notes(1)]}")

    step("Remove attachment #%d" % second.id)
    managed = storage / second.stored_path
    service.remove_attachment(second.id)
    print(f"   managed copy exists: {managed.exists()} | original exists: {files['same_name'].exists()}")

    step("Delete reference #1 together with its PDF copies")

    def delete_reference(reference_id: int) -> None:  # stands in for ReferenceService.delete
        with db.connection() as conn:
            conn.execute("DELETE FROM refs WHERE id = ?", (reference_id,))

    failed = service.delete_reference_with_files(1, delete_reference)
    print(f"   failed deletions: {failed} | folder 1 exists: {(storage / '1').exists()} "
          f"| notes left: {len(service.get_notes(1))}")
    print("\nDone.")


def run_gui(data_dir: Path) -> None:
    from demos.runner import run_demo
    from modules.attachments.ui import AttachmentFrame

    service, _db, files = prepare(data_dir)
    if not service.get_attachments(1):  # give reference #1 something to show
        service.attach_pdf(1, files["article"])
        service.add_note(1, "Example note. Select it, edit the text and press Save.")
    print(f"Demo data folder: {data_dir}")
    print(f"Sample files to attach: {files['article'].parent}")
    print("  not_really_a.pdf and notes.txt show the validation errors.")
    run_demo(lambda parent, controller: AttachmentFrame(parent, controller, service=service), TITLE)


def main() -> None:
    parser = argparse.ArgumentParser(description=TITLE)
    parser.add_argument("--cli", action="store_true", help="run a console walkthrough without a window")
    parser.add_argument("--data-dir", type=Path, help="keep demo data in this folder instead of a temporary one")
    args = parser.parse_args()

    temporary = args.data_dir is None
    data_dir = Path(tempfile.mkdtemp(prefix="mini_zotero_attachments_")) if temporary else args.data_dir
    try:
        if args.cli:
            run_cli(data_dir)
        else:
            run_gui(data_dir)
    finally:
        if temporary:
            shutil.rmtree(data_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
