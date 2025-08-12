"""PySide6 application entry point (placeholder UI)."""
from __future__ import annotations
import sys
from PySide6.QtWidgets import QApplication
from rod_manager.infra.db import get_app_uow, shutdown_app_uow
from .main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    # Initialize global UnitOfWork (creates session)
    uow = get_app_uow()
    win = MainWindow()
    win.resize(1024, 720)
    win.show()
    try:
        return app.exec()
    finally:
        shutdown_app_uow()

if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
