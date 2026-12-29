"""Okno wyboru symbolu z własnej, offline'owej biblioteki symboli AAC."""
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (QComboBox, QDialog, QFileDialog, QHBoxLayout, QLabel, QLineEdit,
                               QListWidget, QListWidgetItem, QMessageBox, QPushButton, QVBoxLayout)

from .. import APP_NAME, symbols
from ..vocabulary import LEVELS
from .theme import muted


class SymbolDialog(QDialog):
    """Wynik: self.picked = {'id', 'rel', 'path', 'label', 'category_id', 'level'}."""

    def __init__(self, term="", categories=None, category_id=None, level=1, quick_add=False, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Szybko dodaj słowo z biblioteki symboli" if quick_add else "Biblioteka symboli AAC")
        self.resize(820, 620)
        self.picked = None
        self.quick = quick_add

        lay = QVBoxLayout(self)
        row = QHBoxLayout()
        row.addWidget(QLabel("Szukaj symbolu:"))
        self.edit = QLineEdit(term)
        self.edit.setPlaceholderText("np. mama, pić, piłka, wesoły… (działa w 100% offline)")
        self.edit.setStyleSheet("font-size:18px; padding:4px;")
        self.edit.textChanged.connect(self.refresh)
        row.addWidget(self.edit, 1)
        b_imp = QPushButton("📥 Importuj paczkę (.zip)…")
        b_imp.setToolTip("Dodaj własne piktogramy SVG/PNG w pliku ZIP do biblioteki symboli.")
        b_imp.clicked.connect(self._import_pack)
        row.addWidget(b_imp)
        lay.addLayout(row)

        if quick_add:
            r2 = QHBoxLayout()
            r2.addWidget(QLabel("Kategoria:"))
            self.cat = QComboBox()
            for c in categories or []:
                self.cat.addItem(f"{c.get('emoji') or ''} {c['name']}", c["id"])
            self.cat.setCurrentIndex(max(0, self.cat.findData(category_id)))
            r2.addWidget(self.cat, 1)
            r2.addWidget(QLabel("Poziom:"))
            self.lvl = QComboBox()
            for k, (name, _) in LEVELS.items():
                self.lvl.addItem(f"{k} · {name}", k)
            self.lvl.setCurrentIndex(max(0, self.lvl.findData(level)))
            r2.addWidget(self.lvl)
            lay.addLayout(r2)

        self.status = QLabel()
        self.status.setStyleSheet(f"color:{muted()};")
        lay.addWidget(self.status)

        self.grid = QListWidget()
        self.grid.setViewMode(QListWidget.IconMode)
        self.grid.setIconSize(QSize(124, 124))
        self.grid.setGridSize(QSize(156, 172))
        self.grid.setResizeMode(QListWidget.Adjust)
        self.grid.setMovement(QListWidget.Static)
        self.grid.setWordWrap(True)
        self.grid.itemDoubleClicked.connect(lambda _: self.accept_pick())
        lay.addWidget(self.grid, 1)

        foot = QHBoxLayout()
        info = QLabel("Własna biblioteka symboli Aquarius Codex (100% offline, bez zewnętrznych licencji NC). "
                      "Możesz dodawać własne zestawy SVG/PNG w folderze media\\symbols.")
        info.setWordWrap(True)
        info.setStyleSheet(f"color:{muted()}; font-size:11px;")
        foot.addWidget(info, 1)
        self.b_ok = QPushButton("➕ Dodaj kartę" if quick_add else "✔ Użyj symbolu")
        self.b_ok.setStyleSheet("font-weight:bold; padding:8px 16px;")
        self.b_ok.clicked.connect(self.accept_pick)
        b_cancel = QPushButton("Anuluj")
        b_cancel.clicked.connect(self.reject)
        foot.addWidget(self.b_ok)
        foot.addWidget(b_cancel)
        lay.addLayout(foot)

        self.refresh()

    def refresh(self):
        term = self.edit.text().strip()
        results = symbols.search(term, limit=120)
        self.grid.clear()
        for entry in results:
            it = QListWidgetItem(entry["label"])
            pm = symbols.load_pixmap(entry["path"], size=128)
            if pm is not None:
                it.setIcon(QIcon(pm))
            it.setData(Qt.UserRole, entry)
            it.setSizeHint(QSize(150, 166))
            self.grid.addItem(it)
        if results:
            self.grid.setCurrentRow(0)
            self.status.setText(f"Dostępne symbole: {len(results)}. Kliknij symbol i „{self.b_ok.text()}” "
                                "(albo kliknij dwukrotnie).")
        else:
            self.status.setText("Brak pasujących symboli w bibliotece. Możesz użyć własnego zdjęcia albo "
                                "zaimportować paczkę symboli (.zip).")

    def _import_pack(self):
        path, _ = QFileDialog.getOpenFileName(self, "Importuj paczkę symboli", "", "Archiwum ZIP (*.zip)")
        if not path:
            return
        try:
            res = symbols.import_pack(path)
        except Exception as e:
            QMessageBox.warning(self, APP_NAME, str(e))
            return
        QMessageBox.information(self, APP_NAME, f"Zaimportowano symboli: {res['added']} "
                                f"(pominięto: {res['skipped']}).")
        self.refresh()

    def accept_pick(self):
        it = self.grid.currentItem()
        if not it:
            return
        entry = it.data(Qt.UserRole)
        label = self.edit.text().strip() or entry["label"]
        self.picked = {
            "id": entry["id"],
            "rel": entry["rel"],
            "path": entry["path"],
            "label": label,
            "category_id": self.cat.currentData() if self.quick else None,
            "level": self.lvl.currentData() if self.quick else None,
        }
        self.accept()
