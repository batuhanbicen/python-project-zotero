"""Entry point. The default window is a scaffold, not a finished Zotero clone."""
import argparse

from core.config import ensure_directories, DATABASE_PATH
from core.logging_config import configure_logging
from modules.references.database import DatabaseManager


def main() -> None:
    parser = argparse.ArgumentParser(description="Mini Zotero foundation")
    parser.add_argument("--init-db", action="store_true", help="Initialize the local database without launching the GUI")
    args = parser.parse_args()
    ensure_directories()
    configure_logging()
    DatabaseManager().initialize()
    if args.init_db:
        print(f"Database ready: {DATABASE_PATH}")
        return

    # GUI imports are deliberately delayed so headless tools and tests work.
    from app.application import Application
    from app.controller import AppController
    from core.sample_data import build_demo_repository

    controller = AppController(build_demo_repository())
    Application(controller).mainloop()


if __name__ == "__main__":
    main()
