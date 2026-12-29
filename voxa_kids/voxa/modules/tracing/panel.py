"""Zakładka „Pisanie po śladzie” w Panelu Opiekuna."""
import json

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFormLayout, QFrame, QGroupBox, QHBoxLayout,
                               QHeaderView, QLabel, QPushButton, QScrollArea, QSpinBox, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QWidget)

from ...i18n import tr
from ...progression import base_changed, track_note
from ...ui.theme import muted
from .data import MODE_HELP, MODES, TRACING_LEVELS
from .screen import tracing_settings


class TracingPanel(QWidget):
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
        for key, label in MODES.items():
            b = QPushButton(tr(label))
            b.setMinimumHeight(46)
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
        self.level = QComboBox()
        for lvl, (name, _) in TRACING_LEVELS.items():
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

        self.trials = QSpinBox()
        self.trials.setRange(3, 20)
        self.trials.setSuffix(tr(" prób"))
        f.addRow(tr("Długość ćwiczenia:"), self.trials)

        self.wide_track = QCheckBox(tr("Bardzo szeroki ślad (ułatwienie dla małej rączki lub słabszej motoryki)"))
        f.addRow("", self.wide_track)

        b_save = QPushButton(tr("💾 Zapisz ustawienia"))
        b_save.clicked.connect(self.save)
        f.addRow("", b_save)

        note = QLabel(
            tr("<span style='color:{x}'>Dziecko może rysować palcem po ekranie dotykowym albo myszą. "
                "Wyjechanie poza linię nigdy nie daje błędu – liczy się dotarcie od kropki startowej ● do "
                "gwiazdki ★. Karty do pisania ołówkiem na papierze wydrukujesz w zakładce „Gabinet ↔ "
                "Dom”.</span>", x=muted(True))
        )
        note.setWordWrap(True)
        f.addRow(note)
        mid.addWidget(s)
        mid.addStretch(1)
        root.addLayout(mid, 4)

        right = QVBoxLayout()
        right.addWidget(QLabel(tr("<b>Historia</b> (samodzielnie / wszystkie próby)")))
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels([tr("Kiedy"), tr("Ćwiczenie"), tr("Poziom"), tr("Wynik")])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        right.addWidget(self.table, 1)
        root.addLayout(right, 4)

        self._update_desc()

    def _update_desc(self, *_):
        lvl = self.level.currentData() or 1
        self.level_desc.setText(tr(TRACING_LEVELS.get(lvl, ("", ""))[1]))

    def set_child(self, child_id):
        self.child_id = child_id
        child = self.db.get_child(child_id) if child_id else None
        raw = self.db.get_json(f"tracing:{child_id}", None) if child_id else None
        cfg = tracing_settings(self.db, child_id)
        if raw is None and child:
            # Domyślne dopasowanie do profilu dziecka: spokojny/ASD zaczyna od Poziomu 1 i szerokiego śladu
            cfg["level"] = 1 if child.get("profile") in ("spokojny", "asd") else min(3, max(1, int(child.get("current_level") or 1)))
            cfg["wide_track"] = child.get("profile") in ("spokojny", "afazja")
        self.level.setCurrentIndex(max(0, self.level.findData(int(cfg.get("level") or 1))))
        self.trials.setValue(int(cfg.get("trials") or 6))
        self.wide_track.setChecked(bool(cfg.get("wide_track", False)))
        self._update_desc()
        self.refresh_history()

    def save(self):
        if self.child_id is None:
            return
        base_changed(self.db, self.child_id, "tracing", self.level.currentData())
        self.db.set_json(f"tracing:{self.child_id}", {
            "level": self.level.currentData(),
            "trials": self.trials.value(),
            "wide_track": self.wide_track.isChecked(),
        })

    def refresh_history(self):
        note = track_note(self.db, self.child_id, "tracing") if self.child_id else ""
        self.step_note.setText(note)
        self.step_note.setVisible(bool(note))
        rows = self.db.conn.execute(
            "SELECT ts, payload FROM events WHERE child_id=? AND type='tracing_session' ORDER BY id DESC LIMIT 50",
            (self.child_id,)).fetchall() if self.child_id else []
        self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            p = json.loads(row["payload"])
            vals = [row["ts"].replace("T", " ")[:16], tr(p.get("label", "")),
                    f"P{p.get('level', '?')}", f"{p.get('correct_first', 0)} / {p.get('trials', 0)}"]
            for c, v in enumerate(vals):
                self.table.setItem(r, c, QTableWidgetItem(str(v)))
