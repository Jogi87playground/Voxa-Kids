"""Zakładka „Poziomy i postępy”: terapeuta/opiekun zalicza słowa i odblokowuje kolejne poziomy."""
from datetime import datetime

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QCheckBox, QHBoxLayout, QHeaderView, QLabel, QListWidget,
                               QListWidgetItem, QMessageBox, QProgressBar, QPushButton,
                               QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget)

from ..vocabulary import LEVELS
from .exercise_levels import ExerciseLevels
from .theme import muted

ADVANCE_RATIO = 0.8  # sugerowany próg zaliczenia poziomu


class LevelsTab(QWidget):
    levelChanged = Signal()

    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.child_id = None
        self._rows = []

        outer = QVBoxLayout(self)
        self.inner = QTabWidget()
        outer.addWidget(self.inner)
        words_page = QWidget()
        self.inner.addTab(words_page, "Słownik (karty AAC)")
        self.exercises = ExerciseLevels(db)
        self.exercises.countChanged.connect(self._exercise_count)
        self.inner.addTab(self.exercises, "Ćwiczenia")
        root = QVBoxLayout(words_page)
        head = QHBoxLayout()
        self.h_level = QLabel()
        self.h_level.setStyleSheet("font-size:18px;")
        self.h_total = QLabel()
        self.h_total.setStyleSheet(f"font-size:15px; color:{muted(True)};")
        head.addWidget(self.h_level)
        head.addSpacing(20)
        head.addWidget(self.h_total, 1)
        self.b_down = QPushButton("⬇ Poziom niżej")
        self.b_down.clicked.connect(lambda: self._change_level(-1))
        self.b_up = QPushButton("⬆ Przejdź na poziom wyżej")
        self.b_up.setStyleSheet("font-weight:bold; padding:8px 14px;")
        self.b_up.clicked.connect(lambda: self._change_level(1))
        head.addWidget(self.b_down)
        head.addWidget(self.b_up)
        root.addLayout(head)

        body = QHBoxLayout()
        left = QVBoxLayout()
        left.addWidget(QLabel("<b>Poziomy</b>"))
        self.levels = QListWidget()
        self.levels.setMaximumWidth(330)
        self.levels.currentRowChanged.connect(lambda _: self._load_words())
        left.addWidget(self.levels, 1)
        self.l_desc = QLabel()
        self.l_desc.setWordWrap(True)
        self.l_desc.setMaximumWidth(330)
        self.l_desc.setStyleSheet("background:#FFF8EC; padding:10px; border-radius:8px; color:#444;")
        left.addWidget(self.l_desc)
        body.addLayout(left)

        right = QVBoxLayout()
        top = QHBoxLayout()
        self.w_title = QLabel()
        self.w_title.setStyleSheet("font-weight:bold;")
        self.w_bar = QProgressBar()
        self.w_bar.setFormat("%v / %m zaliczonych")
        top.addWidget(self.w_title)
        top.addWidget(self.w_bar, 1)
        b_all = QPushButton("Zalicz wszystkie")
        b_all.clicked.connect(lambda: self._mark_all(True))
        b_none = QPushButton("Odznacz wszystkie")
        b_none.clicked.connect(lambda: self._mark_all(False))
        top.addWidget(b_all)
        top.addWidget(b_none)
        right.addLayout(top)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Zaliczone", "Słowo", "Kategoria", "Ćwiczone (dotknięcia)",
                                              "Data zaliczenia"])
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionMode(QTableWidget.NoSelection)
        right.addWidget(self.table, 1)
        hint = QLabel("Zaznacz słowo jako zaliczone, gdy dziecko rozumie je i używa (wskazuje, wybiera "
                      "kartę albo mówi) w kilku różnych sytuacjach. Zaliczone słowa tworzą zasób dziecka. "
                      f"Po zaliczeniu ok. {int(ADVANCE_RATIO * 100)}% słów poziomu warto odblokować następny.")
        hint.setWordWrap(True)
        hint.setStyleSheet(f"color:{muted()};")
        right.addWidget(hint)
        body.addLayout(right, 1)
        root.addLayout(body, 1)

    # ---------- dane ----------
    def set_child(self, child_id):
        self.child_id = child_id
        self.refresh(select_current=True)

    def _exercise_count(self, n):
        self.inner.setTabText(1, f"Ćwiczenia (propozycje: {n})" if n else "Ćwiczenia")

    def _set_total(self, cur, summ):
        """Zasób słów i podpowiedź, że poziom słownika jest już opanowany (zatwierdza zawsze opiekun)."""
        done, total = summ.get(cur, (0, 0))
        ready = bool(total) and done / total >= ADVANCE_RATIO and cur < max(LEVELS)
        self.h_total.setText(
            f"Zasób słów dziecka: <b>{sum(d for d, _ in summ.values())}</b> zaliczonych z "
            f"{sum(t for _, t in summ.values())}" +
            (f" · <b>✅ Dziecko jest gotowe na poziom {cur + 1}</b>" if ready else ""))

    def refresh(self, select_current=False):
        if not self.child_id:
            return
        self.exercises.set_child(self.child_id)
        child = self.db.get_child(self.child_id)
        cur = int(child.get("current_level") or 1)
        summ = self.db.level_summary(self.child_id)
        row = self.levels.currentRow()
        self.levels.blockSignals(True)
        self.levels.clear()
        for lvl, (name, _) in LEVELS.items():
            done, total = summ.get(lvl, (0, 0))
            mark = "▶ " if lvl == cur else ("🔓 " if lvl < cur else "🔒 ")
            it = QListWidgetItem(f"{mark}Poziom {lvl} · {name}\n      {done}/{total} zaliczonych")
            if lvl == cur:
                f = it.font()
                f.setBold(True)
                it.setFont(f)
            self.levels.addItem(it)
        self.levels.blockSignals(False)
        self.levels.setCurrentRow(cur - 1 if select_current or row < 0 else row)
        self.h_level.setText(f"<b>{child['name']}</b> · poziom {cur}: {LEVELS[cur][0]}")
        self._set_total(cur, summ)
        self.b_up.setEnabled(cur < max(LEVELS))
        self.b_down.setEnabled(cur > 1)
        self._load_words()

    def _sel_level(self):
        return self.levels.currentRow() + 1

    def _load_words(self):
        if not self.child_id or self.levels.currentRow() < 0:
            return
        lvl = self._sel_level()
        self.l_desc.setText(f"<b>Poziom {lvl}: {LEVELS[lvl][0]}</b><br>{LEVELS[lvl][1]}")
        self._rows = self.db.level_words(self.child_id, lvl)
        self.w_title.setText(f"Słowa poziomu {lvl}")
        self.table.clearContents()
        self.table.setRowCount(len(self._rows))
        for r, w in enumerate(self._rows):
            cb = QCheckBox()
            cb.setChecked(bool(w["mastered"]))
            cb.toggled.connect(lambda on, cid=w["id"]: self._toggle(cid, on))
            host = QWidget()
            hl = QHBoxLayout(host)
            hl.setContentsMargins(0, 0, 0, 0)
            hl.setAlignment(Qt.AlignCenter)
            hl.addWidget(cb)
            self.table.setCellWidget(r, 0, host)
            vals = [f"{w.get('emoji') or '⬜'}  {w['label']}", w.get("category") or "",
                    str(w["practiced"] or 0), (w.get("mastered_at") or "").replace("T", " ")[:16]]
            for c, v in enumerate(vals, start=1):
                self.table.setItem(r, c, QTableWidgetItem(v))
        self._update_bar()

    def _update_bar(self):
        done = sum(1 for w in self._rows if w["mastered"])
        self.w_bar.setMaximum(max(1, len(self._rows)))
        self.w_bar.setValue(done)

    def _toggle(self, card_id, on):
        self.db.set_mastered(self.child_id, card_id, on)
        now_txt = datetime.now().strftime("%Y-%m-%d %H:%M") if on else ""
        for r, w in enumerate(self._rows):
            if w["id"] == card_id:
                w["mastered"] = int(on)
                w["mastered_at"] = now_txt
                item = self.table.item(r, 4)
                if item is not None:
                    item.setText(now_txt)
                break
        self._update_bar()
        self._update_summary_only()

    def _update_summary_only(self):
        """Aktualizuje liczniki na liście poziomów i nagłówek bez przebudowywania tabeli słów."""
        if not self.child_id:
            return
        child = self.db.get_child(self.child_id)
        cur = int(child.get("current_level") or 1)
        summ = self.db.level_summary(self.child_id)
        for i, (lvl, (name, _)) in enumerate(LEVELS.items()):
            it = self.levels.item(i)
            if it is not None:
                done, total = summ.get(lvl, (0, 0))
                mark = "▶ " if lvl == cur else ("🔓 " if lvl < cur else "🔒 ")
                it.setText(f"{mark}Poziom {lvl} · {name}\n      {done}/{total} zaliczonych")
        self._set_total(cur, summ)

    def _refresh_list_counts(self):
        row = self.levels.currentRow()
        self.refresh()
        self.levels.setCurrentRow(row)

    def _mark_all(self, on):
        changed = False
        for w in self._rows:
            if bool(w["mastered"]) != on:
                self.db.set_mastered(self.child_id, w["id"], on)
                changed = True
        if changed:
            self._refresh_list_counts()

    def _change_level(self, d):
        child = self.db.get_child(self.child_id)
        cur = int(child.get("current_level") or 1)
        new = max(1, min(max(LEVELS), cur + d))
        if new == cur:
            return
        if d > 0:
            done, total = self.db.level_summary(self.child_id).get(cur, (0, 0))
            ratio = done / total if total else 1.0
            if ratio < ADVANCE_RATIO:
                q = QMessageBox.question(
                    self, "Poziom wyżej",
                    f"Na poziomie {cur} zaliczono {done} z {total} słów ({ratio:.0%}). "
                    f"Zalecane jest ok. {int(ADVANCE_RATIO * 100)}%.\n\n"
                    f"Czy mimo to odblokować poziom {new}? Słowa z poprzednich poziomów zostają.")
                if q != QMessageBox.Yes:
                    return
        self.db.update_child(self.child_id, current_level=new)
        self.db.log(self.child_id, "level_changed", {"from": cur, "to": new, "label": f"{cur} → {new}"})
        self.refresh(select_current=True)
        self.levelChanged.emit()
