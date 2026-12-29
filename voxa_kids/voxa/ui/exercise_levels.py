"""Poziomy ćwiczeń w zakładce „Poziomy i postępy”: gdzie dziecko jest teraz i co dalej."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QComboBox, QHBoxLayout, QHeaderView, QLabel, QPushButton, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QWidget)

from .. import progression as pg
from .theme import muted
from ..i18n import tr


def status_text(ev):
    if ev["decision"] == "base":
        return tr("Zbieram wyniki: {runs} z {level_runs} rund na tym poziomie", runs=ev['runs'], level_runs=pg.LEVEL_RUNS)
    if ev["decision"] == "up":
        return tr("⬆ Gotowe na: {x}", x=pg.step_text(ev['track'], ev['target']))
    if ev["decision"] == "down":
        return tr("⬇ Na razie za trudne, lepiej: {x}", x=pg.step_text(ev['track'], ev['target']))
    if ev["decision"] == "top":
        return tr("⭐ Najwyższy poziom opanowany")
    if ev["accuracy"] <= pg.LEVEL_DOWN:
        return tr("Jeszcze trudne, a to najłatwiejszy poziom: ćwiczcie razem")
    return tr("Poziom w sam raz")


class ExerciseLevels(QWidget):
    countChanged = Signal(int)          # ile propozycji czeka na opiekuna

    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.child_id = None
        self.rows = []
        root = QVBoxLayout(self)
        head = QHBoxLayout()
        head.addWidget(QLabel(tr("<b>Jak zmienia się poziom:</b>")))
        self.mode = QComboBox()
        for key, name in pg.STEP_MODES.items():
            self.mode.addItem(tr(name), key)
        self.mode.activated.connect(self._mode_picked)
        head.addWidget(self.mode)
        head.addStretch(1)
        root.addLayout(head)
        hint = QLabel(
            tr("Każde ćwiczenie ma własny poziom. Po {level_runs} ukończonych rundach program sprawdza "
                "odpowiedzi dobre za pierwszym razem: od {level_up} dziecko jest gotowe na poziom wyżej, a "
                "przy {level_down} i mniej lepszy będzie poziom niżej. Sam program nie schodzi poniżej "
                "poziomu ustawionego w zakładce ćwiczenia. Przyciskami ➖ ➕ zmienisz poziom ręcznie.", level_runs=pg.LEVEL_RUNS, level_up=f"{pg.LEVEL_UP:.0%}", level_down=f"{pg.LEVEL_DOWN:.0%}"))
        hint.setWordWrap(True)
        hint.setStyleSheet(f"color:{muted(True)};")
        root.addWidget(hint)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels([tr("Ćwiczenie"), tr("Teraz"), tr("Ostatnie rundy"), tr("Co dalej"), tr("Zmień")])
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(3, QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(42)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionMode(QTableWidget.NoSelection)
        root.addWidget(self.table, 1)
        self.empty = QLabel(tr("Tu pojawią się ćwiczenia, gdy dziecko ukończy pierwszą rundę."))
        self.empty.setAlignment(Qt.AlignCenter)
        root.addWidget(self.empty, 1)

    def set_child(self, child_id):
        self.child_id = child_id
        self.refresh()

    def refresh(self):
        if not self.child_id:
            return
        mode = pg.step_mode(self.db, self.child_id)
        self.mode.setCurrentIndex(self.mode.findData(mode))
        self.rows = pg.overview(self.db, self.child_id)
        waiting = 0
        self.table.setRowCount(0)
        self.table.setRowCount(len(self.rows))
        for r, ev in enumerate(self.rows):
            proposal = mode != pg.FIXED and ev["decision"] in ("up", "down")
            waiting += proposal
            acc = tr("{runs} × · {accuracy} dobrze", runs=ev['runs'], accuracy=f"{ev['accuracy']:.0%}") if ev["runs"] else "–"
            status = tr("Stały poziom") if mode == pg.FIXED else status_text(ev)
            name = f"{tr(pg.TRACKS[ev['track']].title)} · {pg.mode_label(ev['track'], ev['mode'])}"
            for c, v in enumerate((name, pg.step_text(ev["track"], ev["step"]), acc, status)):
                self.table.setItem(r, c, QTableWidgetItem(v))
            self.table.setCellWidget(r, 4, self._buttons(ev, proposal))
        self.table.setVisible(bool(self.rows))
        self.empty.setVisible(not self.rows)
        self.countChanged.emit(waiting)

    def _buttons(self, ev, proposal):
        host = QWidget()
        lay = QHBoxLayout(host)
        lay.setContentsMargins(4, 2, 4, 2)
        for text, target, tip in (("➖", ev["lower"], tr("Poziom niżej")), ("➕", ev["higher"], tr("Poziom wyżej"))):
            b = QPushButton(text)
            b.setFixedWidth(44)
            b.setToolTip(tip)
            b.setEnabled(target is not None)
            b.clicked.connect(lambda _=False, e=ev, t=target: self._set(e, t))
            lay.addWidget(b)
        if proposal:
            b = QPushButton(tr("✔ Zatwierdź"))
            b.setStyleSheet("font-weight:bold;")
            b.clicked.connect(lambda _=False, e=ev: self._set(e, e["target"]))
            lay.addWidget(b)
        return host

    def _set(self, ev, target):
        pg.set_step(self.db, self.child_id, ev["track"], ev["mode"], target)
        self.refresh()

    def _mode_picked(self, _):
        pg.set_step_mode(self.db, self.child_id, self.mode.currentData())
        self.refresh()
