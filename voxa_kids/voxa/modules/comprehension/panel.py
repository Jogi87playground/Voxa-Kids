"""Zakładka „Rozumienie mowy”: ustawienia ćwiczeń, pary minimalne, historia wyników."""
import json

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFormLayout, QGroupBox, QHBoxLayout, QHeaderView,
                               QInputDialog, QLabel, QListWidget, QListWidgetItem, QMessageBox, QPushButton,
                               QSpinBox, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from .data import PROMPT_NAMES, all_pairs
from .screen import MODES, comp_settings
from ...progression import base_changed, track_note
from ...ui.theme import muted
from ...i18n import tr


class ComprehensionPanel(QWidget):
    startGame = Signal(str)

    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.child_id = None
        root = QHBoxLayout(self)
        left = QVBoxLayout()

        g = QGroupBox(tr("Uruchom w Trybie Dziecka"))
        gl = QVBoxLayout(g)
        for key, name in MODES.items():
            b = QPushButton(tr(name))
            b.setMinimumHeight(52)
            b.setStyleSheet("font-size:17px; font-weight:bold; text-align:left; padding-left:14px;")
            b.clicked.connect(lambda _=False, k=key: (self.save(), self.startGame.emit(k)))
            gl.addWidget(b)
        gl.addWidget(QLabel(tr("<span style='color:{x}'>Lektor mówi słowo, dziecko dotyka obrazka. Bez dźwięków błędu: po "
            "pomyłce polecenie jest powtarzane, po drugiej właściwa karta zostaje podświetlona.</span>", x=muted(True))))
        left.addWidget(g)

        s = QGroupBox(tr("Ustawienia dla tego dziecka"))
        f = QFormLayout(s)
        self.choices = QSpinBox()
        self.choices.setRange(2, 4)
        self.choices.setSuffix(tr(" karty do wyboru"))
        f.addRow(tr("„Pokaż, gdzie jest…”:"), self.choices)
        self.step_note = QLabel()
        self.step_note.setWordWrap(True)
        f.addRow("", self.step_note)
        self.trials = QSpinBox()
        self.trials.setRange(3, 30)
        self.trials.setSuffix(tr(" prób"))
        f.addRow(tr("Długość ćwiczenia:"), self.trials)
        self.prompt = QComboBox()
        for k, n in PROMPT_NAMES.items():
            self.prompt.addItem(tr(n), k)
        f.addRow(tr("Polecenie lektora:"), self.prompt)
        self.labels = QCheckBox(tr("Pokazuj podpisy pod obrazkami (ułatwienie dla czytających)"))
        f.addRow("", self.labels)
        self.only_img = QCheckBox(tr("Tylko karty ze zdjęciem lub piktogramem (bez emoji)"))
        f.addRow("", self.only_img)
        self.cats = QListWidget()
        self.cats.setMaximumHeight(150)
        f.addRow(tr("Kategorie słów:"), self.cats)
        b_save = QPushButton(tr("💾 Zapisz ustawienia"))
        b_save.clicked.connect(self.save)
        f.addRow("", b_save)
        left.addWidget(s)
        root.addLayout(left, 5)

        mid = QGroupBox(tr("Pary minimalne (słuch fonematyczny)"))
        ml = QVBoxLayout(mid)
        self.pairs = QListWidget()
        ml.addWidget(self.pairs, 1)
        row = QHBoxLayout()
        b_add = QPushButton(tr("+ Własna para"))
        b_add.clicked.connect(self._add_pair)
        b_del = QPushButton(tr("Usuń własną parę"))
        b_del.clicked.connect(self._del_pair)
        row.addWidget(b_add)
        row.addWidget(b_del)
        ml.addLayout(row)
        ml.addWidget(QLabel(tr("<span style='color:{muted}'>Zaznacz pary do ćwiczenia. Obrazek pochodzi z karty o tej samej "
            "nazwie (zdjęcie/symbol), a gdy jej brak – z emoji.</span>", muted=muted())))
        root.addWidget(mid, 4)

        right = QVBoxLayout()
        right.addWidget(QLabel(tr("<b>Historia</b> (za pierwszym razem / wszystkie próby)")))
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels([tr("Kiedy"), tr("Ćwiczenie"), tr("Wynik"), tr("Trudne słowa")])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        right.addWidget(self.table, 1)
        root.addLayout(right, 4)

    # ---------- dane ----------
    def set_child(self, child_id):
        self.child_id = child_id
        cfg = comp_settings(self.db, child_id)
        self.choices.setValue(int(cfg["choices"]))
        self.trials.setValue(int(cfg["trials"]))
        self.prompt.setCurrentIndex(max(0, self.prompt.findData(cfg["prompt"])))
        self.labels.setChecked(bool(cfg["show_labels"]))
        self.only_img.setChecked(bool(cfg["only_images"]))
        self.cats.clear()
        for c in self.db.list_categories():
            it = QListWidgetItem(f"{c.get('emoji') or ''} {tr(c['name'])}")
            it.setData(Qt.UserRole, c["name"])
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Checked if c["name"] in (cfg["categories"] or []) else Qt.Unchecked)
            self.cats.addItem(it)
        self._load_pairs(cfg)
        self.refresh_history()

    def _load_pairs(self, cfg=None):
        cfg = cfg or comp_settings(self.db, self.child_id)
        enabled = cfg.get("pairs")
        self.pairs.clear()
        for p in all_pairs(self.db.get_json("comp_pairs", [])):
            key = f"{p['a']['label']}|{p['b']['label']}"
            it = QListWidgetItem(f"{p['a']['emoji']} {p['a']['label']}  –  {p['b']['emoji']} {p['b']['label']}"
                                 f"   ({p.get('contrast') or tr('własna')})" + ("  ✎" if p["custom"] else ""))
            it.setData(Qt.UserRole, key)
            it.setData(Qt.UserRole + 1, p["custom"])
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Checked if (enabled is None or key in enabled) else Qt.Unchecked)
            self.pairs.addItem(it)

    def save(self):
        if self.child_id is None:
            return
        cats = [self.cats.item(i).data(Qt.UserRole) for i in range(self.cats.count())
                if self.cats.item(i).checkState() == Qt.Checked]
        pairs = [self.pairs.item(i).data(Qt.UserRole) for i in range(self.pairs.count())
                 if self.pairs.item(i).checkState() == Qt.Checked]
        base_changed(self.db, self.child_id, "comp", self.choices.value())
        self.db.set_json(f"comp:{self.child_id}", {
            "choices": self.choices.value(), "trials": self.trials.value(),
            "prompt": self.prompt.currentData(), "categories": cats, "pairs": pairs,
            "show_labels": self.labels.isChecked(), "only_images": self.only_img.isChecked()})

    def _add_pair(self):
        a, ok = QInputDialog.getText(self, tr("Własna para"), tr("Pierwsze słowo (np. „koza”):"))
        if not ok or not a.strip():
            return
        b, ok = QInputDialog.getText(self, tr("Własna para"), tr("Drugie słowo (np. „kosa”):"))
        if not ok or not b.strip():
            return
        ea, _ = QInputDialog.getText(self, tr("Własna para"), tr("Emoji dla „{x}” (opcjonalnie):", x=a.strip()))
        eb, _ = QInputDialog.getText(self, tr("Własna para"), tr("Emoji dla „{x}” (opcjonalnie):", x=b.strip()))
        con, _ = QInputDialog.getText(self, tr("Własna para"), tr("Kontrast głosek (np. „z – s”, opcjonalnie):"))
        custom = self.db.get_json("comp_pairs", []) or []
        custom.append({"contrast": con.strip(), "a": {"label": a.strip(), "emoji": ea.strip() or "⬜"},
                       "b": {"label": b.strip(), "emoji": eb.strip() or "⬜"}})
        self.db.set_json("comp_pairs", custom)
        self.save()
        self._load_pairs()

    def _del_pair(self):
        it = self.pairs.currentItem()
        if not it or not it.data(Qt.UserRole + 1):
            QMessageBox.information(self, tr("Pary minimalne"), tr("Zaznacz własną parę (oznaczoną ✎)."))
            return
        key = it.data(Qt.UserRole)
        existing = self.db.get_json("comp_pairs", []) or []
        removed_media = set()
        custom = []
        for p in existing:
            if f"{p['a']['label']}|{p['b']['label']}" == key:
                for side in (p.get("a") or {}, p.get("b") or {}):
                    if side.get("image_path"):
                        removed_media.add(side["image_path"])
            else:
                custom.append(p)
        self.db.set_json("comp_pairs", custom)
        if removed_media:
            self.db.purge_media(removed_media)
        self._load_pairs()

    def refresh_history(self):
        note = track_note(self.db, self.child_id, "comp") if self.child_id else ""
        self.step_note.setText(note)
        self.step_note.setVisible(bool(note))
        rows = self.db.conn.execute(
            "SELECT ts, payload FROM events WHERE child_id=? AND type='comp_session' ORDER BY id DESC LIMIT 50",
            (self.child_id,)).fetchall() if self.child_id else []
        self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            p = json.loads(row["payload"])
            hard = sorted({i["target"] for i in p.get("items", []) if not i.get("ok")})
            vals = [row["ts"].replace("T", " ")[:16], tr(p.get("label", "")),
                    f"{p.get('correct_first', 0)} / {p.get('trials', 0)}", ", ".join(tr(h) for h in hard[:6]) or "–"]
            for c, v in enumerate(vals):
                self.table.setItem(r, c, QTableWidgetItem(str(v)))
