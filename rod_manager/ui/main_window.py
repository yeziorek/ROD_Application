from __future__ import annotations
from PySide6.QtWidgets import QMainWindow, QTabWidget, QLabel
from rod_manager.infra.db import get_app_uow
from .views.gardeners import GardenersView
from .views.plots import PlotsView

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ROD Manager")
        tabs = QTabWidget()
        tabs.addTab(GardenersView(), "Działkowcy")
        tabs.addTab(PlotsView(), "Działki")
        self.setCentralWidget(tabs)
        self.status_label = QLabel("Initializing...")
        self.statusBar().addPermanentWidget(self.status_label)
        # Register for UnitOfWork state changes
        try:
            self._uow = get_app_uow()
            self._uow.register(self._on_uow_state)
        except Exception:
            self.status_label.setText("No UoW")

    def _on_uow_state(self, state: str):
        if state == 'dirty':
            self.status_label.setText("Pending changes")
        else:
            self.status_label.setText("All changes committed")

    def closeEvent(self, event):  # noqa: D401
        # Unregister observer to avoid callbacks after window closed
        if hasattr(self, '_uow'):
            try:
                self._uow.unregister(self._on_uow_state)
            except Exception:
                pass
        super().closeEvent(event)
