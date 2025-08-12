from __future__ import annotations
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QTableWidget, QTableWidgetItem, QHBoxLayout, QPushButton,
    QCheckBox, QLabel, QSpinBox, QLineEdit, QDialog, QFormLayout, QDialogButtonBox,
    QMessageBox, QMenu, QCheckBox as _QCheckBox
)
from PySide6.QtCore import Qt, QPoint
from rod_manager.infra.db import session_scope, get_app_uow
from rod_manager.domain.models import Dzialka
from rod_manager.services.plots import PlotsService


class PlotsView(QWidget):
    def __init__(self):
        super().__init__()
        self.current_page = 0
        layout = QVBoxLayout(self)
        top = QHBoxLayout()
        self.prev_btn = QPushButton("<"); self.next_btn = QPushButton(">"); self.page_label = QLabel("Page 1")
        self.archive_toggle = QCheckBox("Pokaż zarchiwizowane")
        self.filter_input = QLineEdit(); self.filter_input.setPlaceholderText("Filtr nr działki (LIKE %...%)")
        self.page_size_spin = QSpinBox(); self.page_size_spin.setRange(5, 500); self.page_size_spin.setValue(50)
        for w in [self.prev_btn, self.next_btn, self.page_label, self.archive_toggle, QLabel("|"), QLabel("Nr:"), self.filter_input, QLabel("Rozmiar strony:"), self.page_size_spin]: top.addWidget(w)
        top.addStretch(1); layout.addLayout(top)
        crud = QHBoxLayout(); self.add_btn = QPushButton("Dodaj"); self.edit_btn = QPushButton("Edytuj"); self.archive_btn = QPushButton("Archiwizuj"); self.refresh_btn = QPushButton("Odśwież")
        for b in [self.add_btn, self.edit_btn, self.archive_btn, self.refresh_btn]: crud.addWidget(b)
        crud.addStretch(1); layout.addLayout(crud)
        self.table = QTableWidget(); self.table.setSelectionBehavior(self.table.SelectionBehavior.SelectRows)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._open_ctx_menu)
        layout.addWidget(self.table)
        # Signals
        self.prev_btn.clicked.connect(self.prev_page); self.next_btn.clicked.connect(self.next_page)
        self.archive_toggle.stateChanged.connect(self.refresh)
        self.filter_input.returnPressed.connect(self.reset_and_refresh)
        self.page_size_spin.valueChanged.connect(self.reset_and_refresh)
        self.add_btn.clicked.connect(self.open_create_dialog)
        self.edit_btn.clicked.connect(self.open_edit_dialog)
        self.archive_btn.clicked.connect(self.archive_selected)
        self.refresh_btn.clicked.connect(self.refresh)
        self.table.itemDoubleClicked.connect(lambda *_: self.open_edit_dialog())
        self.refresh()

    # Helpers
    def page_size(self) -> int: return int(self.page_size_spin.value())
    def reset_and_refresh(self): self.current_page = 0; self.refresh()
    def prev_page(self):
        if self.current_page > 0: self.current_page -= 1; self.refresh()
    def next_page(self): self.current_page += 1; self.refresh()

    def refresh(self):
        app_uow = None
        try: app_uow = get_app_uow()
        except Exception: app_uow = None
        limit = self.page_size(); offset = self.current_page * limit
        nr_filter = self.filter_input.text().strip(); filters = {}
        if nr_filter: filters['numer'] = nr_filter
        if app_uow:
            svc = PlotsService(app_uow.session, Dzialka)
            rows = svc.list(limit=limit, offset=offset, filters=filters or None, include_archived=self.archive_toggle.isChecked())
        else:
            with session_scope() as session:
                svc = PlotsService(session, Dzialka)
                rows = svc.list(limit=limit, offset=offset, filters=filters or None, include_archived=self.archive_toggle.isChecked())
        self._populate(rows, limit)

    def _populate(self, rows, limit):
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["Nr", "Rozmiar", "Aleja", "Prąd", "Woda"])
        self.table.setRowCount(len(rows))
        for r, obj in enumerate(rows):
            self.table.setItem(r, 0, QTableWidgetItem(obj.numer))
            self.table.setItem(r, 1, QTableWidgetItem(str(obj.rozmiar)))
            self.table.setItem(r, 2, QTableWidgetItem(str(obj.aleja)))
            self.table.setItem(r, 3, QTableWidgetItem("✓" if obj.jest_prad else ""))
            self.table.setItem(r, 4, QTableWidgetItem("✓" if obj.jest_woda else ""))
        self.page_label.setText(f"Page {self.current_page + 1}")
        self.prev_btn.setEnabled(self.current_page > 0 and len(rows) > 0)
        self.next_btn.setEnabled(len(rows) == limit)

    # CRUD helpers
    def _selected_pk(self) -> str | None:
        ranges = self.table.selectedRanges()
        if not ranges: return None
        row = ranges[0].topRow(); item = self.table.item(row, 0)
        return item.text() if item else None

    def _open_ctx_menu(self, pos: QPoint):
        menu = QMenu(self)
        menu.addAction("Dodaj", self.open_create_dialog)
        menu.addAction("Edytuj", self.open_edit_dialog)
        menu.addAction("Archiwizuj", self.archive_selected)
        menu.addSeparator(); menu.addAction("Odśwież", self.refresh)
        menu.exec(self.table.viewport().mapToGlobal(pos))

    def open_create_dialog(self):
        dlg = _PlotDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            data = dlg.collect()
            try:
                app_uow = None
                try: app_uow = get_app_uow()
                except Exception: app_uow = None
                if app_uow:
                    svc = PlotsService(app_uow.session, Dzialka); svc.create(data)
                else:
                    with session_scope() as session:
                        svc = PlotsService(session, Dzialka); svc.create(data)
                self.refresh()
            except Exception as e:
                QMessageBox.critical(self, "Błąd", str(e))

    def open_edit_dialog(self):
        pk = self._selected_pk()
        if not pk:
            QMessageBox.information(self, "Info", "Wybierz działkę do edycji"); return
        app_uow = None
        try: app_uow = get_app_uow()
        except Exception: app_uow = None
        try:
            if app_uow:
                svc = PlotsService(app_uow.session, Dzialka); obj = svc.get(pk)
            else:
                with session_scope() as session:
                    svc = PlotsService(session, Dzialka); obj = svc.get(pk)
        except Exception as e:
            QMessageBox.critical(self, "Błąd", str(e)); return
        dlg = _PlotDialog(self, initial=obj)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            data = dlg.collect(update=True)
            try:
                if app_uow:
                    svc.update(pk, data)
                else:
                    with session_scope() as session:
                        svc2 = PlotsService(session, Dzialka); svc2.update(pk, data)
                self.refresh()
            except Exception as e:
                QMessageBox.critical(self, "Błąd", str(e))

    def archive_selected(self):
        pk = self._selected_pk()
        if not pk:
            QMessageBox.information(self, "Info", "Wybierz działkę"); return
        if QMessageBox.question(self, "Potwierdź", f"Archiwizować działkę {pk}?") != QMessageBox.StandardButton.Yes:
            return
        try:
            app_uow = None
            try: app_uow = get_app_uow()
            except Exception: app_uow = None
            if app_uow:
                svc = PlotsService(app_uow.session, Dzialka); svc.delete(pk, hard=False)
            else:
                with session_scope() as session:
                    svc = PlotsService(session, Dzialka); svc.delete(pk, hard=False)
            self.refresh()
        except Exception as e:
            QMessageBox.critical(self, "Błąd", str(e))


class _PlotDialog(QDialog):
    def __init__(self, parent=None, initial: Dzialka | None = None):
        super().__init__(parent)
        self.setWindowTitle("Działka")
        lay = QVBoxLayout()
        form = QFormLayout()
        from PySide6.QtWidgets import QSpinBox, QLineEdit, QCheckBox
        self.f_numer = QLineEdit(); self.f_rozmiar = QSpinBox(); self.f_rozmiar.setRange(1, 10000)
        self.f_aleja = QSpinBox(); self.f_aleja.setRange(0, 999)
        self.f_dzialkowiec = QLineEdit(); self.f_wspol = QLineEdit()
        self.f_pod_zarzadem = QCheckBox(); self.f_prad = QCheckBox(); self.f_woda = QCheckBox()
        form.addRow("Numer", self.f_numer)
        form.addRow("Rozmiar", self.f_rozmiar)
        form.addRow("Aleja", self.f_aleja)
        form.addRow("Działkowiec", self.f_dzialkowiec)
        form.addRow("Współdz.", self.f_wspol)
        form.addRow("Pod zarządem", self.f_pod_zarzadem)
        form.addRow("Prąd", self.f_prad)
        form.addRow("Woda", self.f_woda)
        lay.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.setLayout(lay)
        if initial: self._load_initial(initial)

    def _load_initial(self, obj: Dzialka):
        self.f_numer.setText(obj.numer); self.f_numer.setEnabled(False)
        self.f_rozmiar.setValue(int(obj.rozmiar))
        self.f_aleja.setValue(int(obj.aleja))
        if obj.dzialkowiec: self.f_dzialkowiec.setText(str(obj.dzialkowiec))
        if obj.wspoldzialkowiec: self.f_wspol.setText(str(obj.wspoldzialkowiec))
        self.f_pod_zarzadem.setChecked(bool(obj.pod_zarzadem))
        self.f_prad.setChecked(bool(obj.jest_prad))
        self.f_woda.setChecked(bool(obj.jest_woda))

    def collect(self, update: bool = False) -> dict:
        data = {
            'numer': self.f_numer.text().strip(),
            'rozmiar': int(self.f_rozmiar.value()),
            'aleja': int(self.f_aleja.value()),
            'dzialkowiec': int(self.f_dzialkowiec.text()) if self.f_dzialkowiec.text().strip() else None,
            'wspoldzialkowiec': int(self.f_wspol.text()) if self.f_wspol.text().strip() else None,
            'pod_zarzadem': self.f_pod_zarzadem.isChecked(),
            'jest_prad': self.f_prad.isChecked(),
            'jest_woda': self.f_woda.isChecked(),
        }
        if update:
            return {k: v for k, v in data.items() if v is not None or k in ('pod_zarzadem','jest_prad','jest_woda')}
        return data
