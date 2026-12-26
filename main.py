"""Mini Zotero desktop application with a local SQLite library."""
import argparse

from core.config import ensure_directories, DATABASE_PATH
from core.logging_config import configure_logging
from modules.references.database import DatabaseManager


def main() -> None:
    parser = argparse.ArgumentParser(description="Mini Zotero")
    parser.add_argument("--init-db", action="store_true", help="Initialize the local database without launching the GUI")
    args = parser.parse_args()
    ensure_directories()
    configure_logging()
    db = DatabaseManager()
    db.initialize()
    if args.init_db:
        print(f"Database ready: {DATABASE_PATH}")
        return

    # GUI imports are deliberately delayed so headless tools and tests work.
    from app.application import Application
    from app.controller import AppController
    from modules.attachments.service import AttachmentService
    from modules.references.repository import ReferenceRepository
    from modules.references.service import ReferenceService

    attachments = AttachmentService(db)
    references = ReferenceService(ReferenceRepository(db), attachments=attachments)
    controller = AppController(references)
    controller.attachments = attachments
    Application(controller).mainloop()


if __name__ == "__main__":
    main()
