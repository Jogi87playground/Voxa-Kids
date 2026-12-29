"""Zakładka „Matematyka i metody świata” w Panelu Opiekuna."""
import json

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFormLayout, QFrame, QGroupBox, QHBoxLayout,
                               QHeaderView, QLabel, QMessageBox, QPushButton, QScrollArea, QSpinBox,
                               QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from ... import APP_NAME
from ...i18n import tr
from ...progression import base_changed, track_note
from ...ui.theme import muted
from .data import MATH_LEVELS, METHOD_META, MODE_HELP, MODES, WORLD_METHODS
from .screen import math_settings


class MathPanel(QWidget):
    startGame = Signal(str)

    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.child_id = None
        root = QHBoxLayout(self)

        # --- Kolumna 1: warianty ćwiczeń ---
        left_host = QWidget()
        left = QVBoxLayout(left_host)
        left.setContentsMargins(0, 0, 6, 0)
        g = QGroupBox(tr("Uruchom w Trybie Dziecka"))
        gl = QVBoxLayout(g)
        for key, label in MODES.items():
            b = QPushButton(tr(label))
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

        # --- Kolumna 2: poziom i metody ze świata ---
        mid = QVBoxLayout()
        s = QGroupBox(tr("Poziom i metoda liczenia ze świata"))
        f = QFormLayout(s)

        self.level = QComboBox()
        for lvl, (name, _) in MATH_LEVELS.items():
            self.level.addItem(tr(name), lvl)
        self.level.currentIndexChanged.connect(self._update_desc)
        f.addRow(tr("Poziom trudności:"), self.level)
        self.level_desc = QLabel()
        self.level_desc.setWordWrap(True)
        self.level_desc.setStyleSheet(f"color:{muted(True)};")
        f.addRow("", self.level_desc)
        self.step_note = QLabel()
        self.step_note.setWordWrap(True)
        f.addRow("", self.step_note)

        self.method = QComboBox()
        for key, (name, _) in WORLD_METHODS.items():
            self.method.addItem(tr(name), key)
        self.method.currentIndexChanged.connect(self._update_desc)
        f.addRow(tr("Metoda ze świata:"), self.method)
        self.method_desc = QLabel()
        self.method_desc.setWordWrap(True)
        self.method_desc.setStyleSheet(f"color:{muted(True)};")
        f.addRow("", self.method_desc)

        b_atlas = QPushButton("🌍 " + tr("Przewodnik po 9 metodach ze świata…"))
        b_atlas.clicked.connect(self._show_atlas)
        f.addRow("", b_atlas)

        self.choices = QSpinBox()
        self.choices.setRange(2, 4)
        self.choices.setSuffix(tr(" do wyboru"))
        f.addRow(tr("Liczba odpowiedzi:"), self.choices)

        self.trials = QSpinBox()
        self.trials.setRange(3, 30)
        self.trials.setSuffix(tr(" prób"))
        f.addRow(tr("Długość ćwiczenia:"), self.trials)

        self.show_visual = QCheckBox(tr("Od razu pokazuj rysunek metody (odznacz = rysunek dopiero jako podpowiedź)"))
        f.addRow("", self.show_visual)

        self.adaptive = QCheckBox(tr("Automatycznie dopasuj liczbę wyborów do ostatnich postępów dziecka"))
        f.addRow("", self.adaptive)

        b_save = QPushButton(tr("💾 Zapisz ustawienia"))
        b_save.clicked.connect(self.save)
        f.addRow("", b_save)

        note = QLabel(
            tr("<span style='color:{x}'>Dlaczego metody z różnych kultur? Dziecko, któremu nie pasuje "
                "szkolny słupek, często od razu rozumie japońskie linie, singapurską ramkę dziesiątkową, "
                "kropki i kreski Majów albo austriackie dopełnianie „jak w sklepie”. Trzy odległe kultury "
                "(Majowie, Japonia – Soroban, Korea – Chisanbop) niezależnie odkryły grupowanie po 5, które "
                "chroni dziecko przed przeciążeniem pamięci roboczej.</span>", x=muted(True))
        )
        note.setWordWrap(True)
        f.addRow(note)
        mid.addWidget(s)
        mid.addStretch(1)
        root.addLayout(mid, 4)

        # --- Kolumna 3: historia sesji matematycznych ---
        right = QVBoxLayout()
        right.addWidget(QLabel(tr("<b>Historia</b> (za pierwszym razem / wszystkie próby)")))
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels([tr("Kiedy"), tr("Ćwiczenie"), tr("Poziom"), tr("Wynik"), tr("Metody")])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        right.addWidget(self.table, 1)
        root.addLayout(right, 4)

        self._update_desc()

    def _update_desc(self, *_):
        lvl = self.level.currentData() or 2
        self.level_desc.setText(tr(MATH_LEVELS.get(lvl, ("", ""))[1]))
        mkey = self.method.currentData() or "auto"
        self.method_desc.setText(tr(WORLD_METHODS.get(mkey, ("", ""))[1]))

    def _show_atlas(self):
        items = []
        for k, (name, desc) in WORLD_METHODS.items():
            if k == "auto":
                continue
            meta = METHOD_META.get(k, {})
            items.append(f"<p><b>{tr(name)}</b><br>{tr(desc)}<br>"
                         f"<span style='color:#666'><i>{tr(meta.get('culture', ''))}</i></span></p>")
        box = QMessageBox(self)
        box.setWindowTitle(f"{APP_NAME} · " + tr("Metody liczenia ze świata"))
        box.setTextFormat(Qt.RichText)
        box.setText("<h3>🌍 " + tr("Jak liczą dzieci w różnych krajach i kulturach?") + "</h3>" + "".join(items))
        box.exec()

    def set_child(self, child_id):
        self.child_id = child_id
        cfg = math_settings(self.db, child_id)
        self.level.setCurrentIndex(max(0, self.level.findData(int(cfg.get("level") or 2))))
        self.method.setCurrentIndex(max(0, self.method.findData(cfg.get("method") or "auto")))
        self.choices.setValue(int(cfg.get("choices") or 3))
        self.trials.setValue(int(cfg.get("trials") or 8))
        self.show_visual.setChecked(bool(cfg.get("show_visual", True)))
        self.adaptive.setChecked(bool(cfg.get("adaptive", False)))
        self._update_desc()
        self.refresh_history()

    def save(self):
        if self.child_id is None:
            return
        base_changed(self.db, self.child_id, "math", self.level.currentData())
        self.db.set_json(f"math:{self.child_id}", {
            "level": self.level.currentData(),
            "method": self.method.currentData(),
            "choices": self.choices.value(),
            "trials": self.trials.value(),
            "show_visual": self.show_visual.isChecked(),
            "adaptive": self.adaptive.isChecked(),
        })

    def refresh_history(self):
        note = track_note(self.db, self.child_id, "math") if self.child_id else ""
        self.step_note.setText(note)
        self.step_note.setVisible(bool(note))
        rows = self.db.conn.execute(
            "SELECT ts, payload FROM events WHERE child_id=? AND type='math_session' ORDER BY id DESC LIMIT 50",
            (self.child_id,)).fetchall() if self.child_id else []
        self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            p = json.loads(row["payload"])
            m_used = [METHOD_META.get(m, {}).get("flag", m) + " " + METHOD_META.get(m, {}).get("country", m)
                      for m in (p.get("methods_used") or [])]
            vals = [
                row["ts"].replace("T", " ")[:16],
                tr(p.get("label", "")),
                f"P{p.get('level', '?')}",
                f"{p.get('correct_first', 0)} / {p.get('trials', 0)}",
                ", ".join(m_used[:3]) or "–",
            ]
            for c, v in enumerate(vals):
                self.table.setItem(r, c, QTableWidgetItem(str(v)))
