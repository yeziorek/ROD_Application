from __future__ import annotations
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QTableWidget, QTableWidgetItem, QHBoxLayout, QPushButton,
    QCheckBox, QLabel, QLineEdit, QSpinBox, QDialog, QFormLayout, QDialogButtonBox,
    QMessageBox, QDateEdit, QMenu
)
from PySide6.QtCore import Qt, QDate, QPoint
import datetime as _dt
from rod_manager.infra.db import session_scope, get_app_uow
from rod_manager.domain.models import Dzialkowiec
from rod_manager.services.gardeners import GardenersService


class GardenersView(QWidget):
    def __init__(self):
        super().__init__()
        self.current_page = 0
        layout = QVBoxLayout(self)
        # Controls
        top = QHBoxLayout()
        self.prev_btn = QPushButton("<"); self.next_btn = QPushButton(">"); self.page_label = QLabel("Page 1")
        self.archive_toggle = QCheckBox("Pokaż zarchiwizowane")
        self.filter_input = QLineEdit(); self.filter_input.setPlaceholderText("Filtr imię (LIKE %...%)")
        self.page_size_spin = QSpinBox(); self.page_size_spin.setRange(5, 500); self.page_size_spin.setValue(50)
        for w in [self.prev_btn, self.next_btn, self.page_label, self.archive_toggle, QLabel("|"), QLabel("Imię:"), self.filter_input, QLabel("Rozmiar strony:"), self.page_size_spin]:
            top.addWidget(w)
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
        name_filter = self.filter_input.text().strip(); filters = {}
        if name_filter: filters['imie'] = name_filter if '%' in name_filter else name_filter
        if app_uow:
            svc = GardenersService(app_uow.session, Dzialkowiec)
            rows = svc.list(limit=limit, offset=offset, filters=filters or None, include_archived=self.archive_toggle.isChecked())
        else:
            with session_scope() as session:
                svc = GardenersService(session, Dzialkowiec)
                rows = svc.list(limit=limit, offset=offset, filters=filters or None, include_archived=self.archive_toggle.isChecked())
        self._populate(rows, limit)

    def _populate(self, rows, limit):
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Numer", "Imię", "Nazwisko", "Miasto"])
        self.table.setRowCount(len(rows))
        for r, obj in enumerate(rows):
            self.table.setItem(r, 0, QTableWidgetItem(str(obj.numer)))
            self.table.setItem(r, 1, QTableWidgetItem(obj.imie))
            self.table.setItem(r, 2, QTableWidgetItem(obj.nazwisko))
            self.table.setItem(r, 3, QTableWidgetItem(obj.miasto))
        self.page_label.setText(f"Page {self.current_page + 1}")
        self.prev_btn.setEnabled(self.current_page > 0 and len(rows) > 0)
        self.next_btn.setEnabled(len(rows) == limit)

    # CRUD helpers
    def _selected_pk(self) -> int | None:
        ranges = self.table.selectedRanges()
        if not ranges: return None
        row = ranges[0].topRow(); item = self.table.item(row, 0)
        try: return int(item.text()) if item else None
        except Exception: return None

    def _open_ctx_menu(self, pos: QPoint):
        menu = QMenu(self)
        menu.addAction("Dodaj", self.open_create_dialog)
        menu.addAction("Edytuj", self.open_edit_dialog)
        menu.addAction("Archiwizuj", self.archive_selected)
        menu.addSeparator(); menu.addAction("Odśwież", self.refresh)
        menu.exec(self.table.viewport().mapToGlobal(pos))

    def open_create_dialog(self):
        dlg = _GardenerDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            data = dlg.collect()
            try:
                app_uow = None
                try: app_uow = get_app_uow()
                except Exception: app_uow = None
                if app_uow:
                    svc = GardenersService(app_uow.session, Dzialkowiec); svc.create(data)
                else:
                    with session_scope() as session:
                        svc = GardenersService(session, Dzialkowiec); svc.create(data)
                self.refresh()
            except Exception as e:
                QMessageBox.critical(self, "Błąd", str(e))

    def open_edit_dialog(self):
        pk = self._selected_pk()
        if pk is None:
            QMessageBox.information(self, "Info", "Wybierz rekord do edycji"); return
        app_uow = None
        try: app_uow = get_app_uow()
        except Exception: app_uow = None
        try:
            if app_uow:
                svc = GardenersService(app_uow.session, Dzialkowiec); obj = svc.get(pk)
            else:
                with session_scope() as session:
                    svc = GardenersService(session, Dzialkowiec); obj = svc.get(pk)
        except Exception as e:
            QMessageBox.critical(self, "Błąd", str(e)); return
        dlg = _GardenerDialog(self, initial=obj)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            data = dlg.collect(update=True)
            try:
                if app_uow:
                    svc.update(pk, data)
                else:
                    with session_scope() as session:
                        svc2 = GardenersService(session, Dzialkowiec); svc2.update(pk, data)
                self.refresh()
            except Exception as e:
                QMessageBox.critical(self, "Błąd", str(e))

    def archive_selected(self):
        pk = self._selected_pk()
        if pk is None:
            QMessageBox.information(self, "Info", "Wybierz rekord do archiwizacji"); return
        if QMessageBox.question(self, "Potwierdź", f"Archiwizować działkowca {pk}?") != QMessageBox.StandardButton.Yes:
            return
        try:
            app_uow = None
            try: app_uow = get_app_uow()
            except Exception: app_uow = None
            if app_uow:
                svc = GardenersService(app_uow.session, Dzialkowiec); svc.delete(pk, hard=False)
            else:
                with session_scope() as session:
                    svc = GardenersService(session, Dzialkowiec); svc.delete(pk, hard=False)
            self.refresh()
        except Exception as e:
            QMessageBox.critical(self, "Błąd", str(e))


class _GardenerDialog(QDialog):
    def __init__(self, parent=None, initial: Dzialkowiec | None = None):
        super().__init__(parent)
        self.setWindowTitle("Działkowiec")
        self.resize(700, 500)
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.f_numer = QSpinBox(); self.f_numer.setRange(1, 999999)
        self.f_imie = QLineEdit(); self.f_drugieimie = QLineEdit(); self.f_nazwisko = QLineEdit()
        self.f_adres = QLineEdit(); self.f_kod = QLineEdit(); self.f_miasto = QLineEdit(); self.f_woj = QLineEdit()
        self.f_pesel = QLineEdit(); self.f_data = QDateEdit(); self.f_data.setCalendarPopup(True)
        self.f_tel = QLineEdit(); self.f_email = QLineEdit(); self.f_wpzd = QCheckBox()
        form.addRow("Numer", self.f_numer)
        form.addRow("Imię", self.f_imie); form.addRow("Drugie imię", self.f_drugieimie); form.addRow("Nazwisko", self.f_nazwisko)
        form.addRow("Adres", self.f_adres); form.addRow("Kod pocztowy", self.f_kod); form.addRow("Miasto", self.f_miasto); form.addRow("Województwo", self.f_woj)
        form.addRow("PESEL", self.f_pesel); form.addRow("Data ur.", self.f_data)
        form.addRow("Telefon", self.f_tel); form.addRow("Email", self.f_email); form.addRow("WPZD", self.f_wpzd)
        lay.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        if initial: self._load_initial(initial)
        else: self.f_data.setDate(QDate.currentDate())

    def _load_initial(self, o: Dzialkowiec):
        self.f_numer.setValue(int(o.numer)); self.f_numer.setEnabled(False)
        self.f_imie.setText(o.imie); self.f_drugieimie.setText(o.drugieimie or ""); self.f_nazwisko.setText(o.nazwisko)
        self.f_adres.setText(o.adres); self.f_kod.setText(o.kod_pocztowy); self.f_miasto.setText(o.miasto); self.f_woj.setText(o.wojewodztwo)
        self.f_pesel.setText(o.pesel)
        qd = QDate.fromString(str(o.dataurodzenia), 'yyyy-MM-dd')
        if qd.isValid(): self.f_data.setDate(qd)
        self.f_tel.setText(o.telefon); self.f_email.setText(o.email or ""); self.f_wpzd.setChecked(bool(o.wpzd))

    def collect(self, update: bool = False) -> dict:
        data = {
            'numer': int(self.f_numer.value()),
            'imie': self.f_imie.text().strip(),
            'drugieimie': self.f_drugieimie.text().strip() or None,
            'nazwisko': self.f_nazwisko.text().strip(),
            'adres': self.f_adres.text().strip(),
            'kod_pocztowy': self.f_kod.text().strip(),
            'miasto': self.f_miasto.text().strip(),
            'wojewodztwo': self.f_woj.text().strip(),
            'pesel': self.f_pesel.text().strip(),
            'dataurodzenia': _dt.date.fromisoformat(self.f_data.date().toString('yyyy-MM-dd')),
            'telefon': self.f_tel.text().strip(),
            'email': self.f_email.text().strip() or None,
            'wpzd': self.f_wpzd.isChecked(),
        }
        if update:
            return {k: v for k, v in data.items() if v is not None}
        return data
