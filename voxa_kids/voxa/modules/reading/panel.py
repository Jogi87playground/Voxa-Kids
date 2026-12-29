"""v0.8 / v1.1: zakładka „Litery i czytanie” w Panelu Opiekuna."""
import json

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFormLayout, QFrame, QGroupBox, QHBoxLayout,
                               QHeaderView, QLabel, QPushButton, QScrollArea, QSpinBox, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QWidget)

from ...i18n import tr
from .data import CASES, MODE_HELP, MODES, available_modes, letter_sets
from .screen import reading_settings
from ...progression import base_changed, track_note
from ...ui.theme import muted


class ReadingPanel(QWidget):
    startGame = Signal(str)

    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.child_id = None
        root = QHBoxLayout(self)
        left_host = QWidget()
        left = QVBoxLayout(left_host)
        left.setContentsMargins(0, 0, 6, 0)
        g = QGroupBox(tr("Uruchom w Trybie Dziecka"))
        gl = QVBoxLayout(g)
        for key in available_modes():
            name = tr(MODES[key])
            b = QPushButton(name)
            b.setMinimumHeight(44)
            b.setToolTip(tr(MODE_HELP[key]))
            b.setStyleSheet("font-size:16px; font-weight:bold; text-align:left; padding-left:14px;")
            b.clicked.connect(lambda _=False, k=key: (self.save(), self.startGame.emit(k)))
            gl.addWidget(b)
            hint = QLabel(f"<span style='color:{muted(True)}'>{tr(MODE_HELP[key])}</span>")
            hint.setWordWrap(True)
            gl.addWidget(hint)
        left.addWidget(g)
        left.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setWidget(left_host)
        root.addWidget(scroll, 5)

        mid = QVBoxLayout()
        s = QGroupBox(tr("Ustawienia dla tego dziecka"))
        f = QFormLayout(s)
        self.letters = QComboBox()
        for k, (name, _) in letter_sets().items():
            self.letters.addItem(name, k)
        f.addRow(tr("Litery:"), self.letters)
        self.case = QComboBox()
        for k, name in CASES.items():
            self.case.addItem(tr(name), k)
        f.addRow(tr("Wygląd liter:"), self.case)
        self.choices = QSpinBox()
        self.choices.setRange(2, 4)
        self.choices.setSuffix(tr(" do wyboru"))
        f.addRow(tr("Liczba odpowiedzi:"), self.choices)
        self.step_note = QLabel()
        self.step_note.setWordWrap(True)
        f.addRow("", self.step_note)
        self.trials = QSpinBox()
        self.trials.setRange(3, 30)
        self.trials.setSuffix(tr(" prób"))
        f.addRow(tr("Długość ćwiczenia:"), self.trials)
        self.say_word = QCheckBox(tr("W „Poznaj literę” lektor mówi też słowo (A… auto)"))
        f.addRow("", self.say_word)
        b_save = QPushButton(tr("💾 Zapisz ustawienia"))
        b_save.clicked.connect(self.save)
        f.addRow("", b_save)
        note = QLabel(tr("<span style='color:{x}'>Litery idą w kolejności jak w elementarzu: najpierw samogłoski i "
            "łatwe spółgłoski. Możesz też ćwiczyć osobno polskie znaki (ą, ć, ę, ł, ń, ó, ś, ź, ż) oraz "
            "litery wizualnie podobne (b–d–p–g, m–n, l–ł). Lektor czyta nazwę litery; głoskę najlepiej "
            "pokazać dziecku samemu.</span>", x=muted(True)))
        note.setWordWrap(True)
        f.addRow(note)
        mid.addWidget(s)
        mid.addStretch(1)
        root.addLayout(mid, 4)

        right = QVBoxLayout()
        right.addWidget(QLabel(tr("<b>Historia</b> (za pierwszym razem / wszystkie próby)")))
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels([tr("Kiedy"), tr("Ćwiczenie"), tr("Wynik"), tr("Trudne")])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        right.addWidget(self.table, 1)
        root.addLayout(right, 4)

    def set_child(self, child_id):
        self.child_id = child_id
        cfg = reading_settings(self.db, child_id)
        self.letters.setCurrentIndex(max(0, self.letters.findData(cfg["letters"])))
        self.case.setCurrentIndex(max(0, self.case.findData(cfg["case"])))
        self.choices.setValue(int(cfg["choices"]))
        self.trials.setValue(int(cfg["trials"]))
        self.say_word.setChecked(bool(cfg.get("say_word", True)))
        self.refresh_history()

    def save(self):
        if self.child_id is None:
            return
        base_changed(self.db, self.child_id, "reading", self.choices.value())
        self.db.set_json(f"reading:{self.child_id}", {
            "letters": self.letters.currentData(), "case": self.case.currentData(),
            "choices": self.choices.value(), "trials": self.trials.value(),
            "say_word": self.say_word.isChecked()})

    def refresh_history(self):
        note = track_note(self.db, self.child_id, "reading") if self.child_id else ""
        self.step_note.setText(note)
        self.step_note.setVisible(bool(note))
        rows = self.db.conn.execute(
            "SELECT ts, payload FROM events WHERE child_id=? AND type='reading_session' ORDER BY id DESC LIMIT 50",
            (self.child_id,)).fetchall() if self.child_id else []
        self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            p = json.loads(row["payload"])
            hard = sorted({str(i["target"]) for i in p.get("items", []) if not i.get("ok")})
            vals = [row["ts"].replace("T", " ")[:16], tr(p.get("label", "")),
                    f"{p.get('correct_first', 0)} / {p.get('trials', 0)}", ", ".join(hard[:6]) or "–"]
            for c, v in enumerate(vals):
                self.table.setItem(r, c, QTableWidgetItem(str(v)))
