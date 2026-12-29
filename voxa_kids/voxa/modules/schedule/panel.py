"""Zakładka „Plan dnia”: plany i tablice „Najpierw – Potem” dla wybranego dziecka."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QComboBox, QDoubleSpinBox, QFormLayout, QGroupBox, QHBoxLayout, QInputDialog,
                               QLabel, QLineEdit, QListWidget, QMessageBox, QPushButton, QSplitter, QVBoxLayout,
                               QWidget)

from ...config import game_allowed
from ...i18n import tr
from ..biofeedback.catalog import GAMES
from ..comprehension.screen import MODES as COMP_MODES
from ..lifeskills.data import MODES as LIFE_MODES
from ..logic.data import MODES as LOGIC_MODES
from ..math.data import MODES as MATH_MODES
from ..reading.data import MODES as READING_MODES
from ..tracing.data import MODES as TRACING_MODES
from ...ui.theme import muted

KINDS = {"first_then": "Najpierw – Potem (2 kroki)", "day": "Plan dnia (2–6 kroków)"}
MAX_STEPS = 6


def _emoji_of(name):
    first = name.split(" ", 1)[0]
    return first if first and not first[0].isalnum() else "⭐"


class SchedulePanel(QWidget):
    startPlan = Signal(int)

    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.child_id = None
        self.sch = None
        root = QHBoxLayout(self)
        split = QSplitter()
        root.addWidget(split)

        left = QWidget()
        ll = QVBoxLayout(left)
        ll.addWidget(QLabel("<b>Plany tego dziecka</b>"))
        self.list = QListWidget()
        self.list.currentRowChanged.connect(self._selected)
        ll.addWidget(self.list, 1)
        self.b_run = QPushButton("▶  Uruchom plan w Trybie Dziecka")
        self.b_run.setStyleSheet("background:#F28C38; color:white; font-weight:bold; padding:10px; "
                                 "border-radius:8px; font-size:14px;")
        self.b_run.clicked.connect(self._run)
        ll.addWidget(self.b_run)
        r = QHBoxLayout()
        b_new = QPushButton("+ Nowy plan")
        b_new.clicked.connect(self._new)
        b_preset = QPushButton("Szablon: lekcja → żabka")
        b_preset.clicked.connect(self._preset)
        r.addWidget(b_new)
        r.addWidget(b_preset)
        ll.addLayout(r)
        split.addWidget(left)

        right = QGroupBox("Edycja planu")
        f = QFormLayout(right)
        self.e_name = QLineEdit()
        f.addRow("Nazwa:", self.e_name)
        self.e_kind = QComboBox()
        for k, n in KINDS.items():
            self.e_kind.addItem(n, k)
        f.addRow("Rodzaj:", self.e_kind)
        sl = QHBoxLayout()
        self.steps = QListWidget()
        self.steps.setMinimumHeight(170)
        self.steps.currentRowChanged.connect(self._step_selected)
        sl.addWidget(self.steps, 1)
        side = QVBoxLayout()
        for text, fn in (("+ Karta AAC…", self._add_card), ("+ Lekcja sylabowa…", self._add_lesson),
                         ("+ Gra głosowa…", self._add_game), ("+ Rozumienie mowy…", self._add_comp),
                         ("+ Litery i czytanie…", self._add_reading), ("+ Matematyka…", self._add_math),
                         ("+ Pisanie po śladzie…", self._add_tracing), ("+ Zegar i sklepik…", self._add_life),
                         ("+ Szeregi i logika…", self._add_logic), ("+ Historyjka społeczna…", self._add_story),
                         ("+ Tablica AAC", self._add_aac), ("+ Własny krok…", self._add_custom)):
            b = QPushButton(text)
            b.clicked.connect(fn)
            side.addWidget(b)
        side.addSpacing(8)
        for text, fn in (("▲", lambda: self._move(-1)), ("▼", lambda: self._move(1)), ("Usuń krok", self._remove)):
            b = QPushButton(text)
            b.clicked.connect(fn)
            side.addWidget(b)
        side.addStretch(1)
        sl.addLayout(side)
        f.addRow("Kroki:", sl)
        self.e_min = QDoubleSpinBox()
        self.e_min.setRange(0, 60)
        self.e_min.setSingleStep(1)
        self.e_min.setSuffix(" min")
        self.e_min.setSpecialValueText("bez timera")
        self.e_min.valueChanged.connect(self._minutes_changed)
        f.addRow("Cichy timer kroku:", self.e_min)
        f.addRow("", QLabel(f"<span style='color:{muted()}'>Timer to znikający kolorowy pasek – bez dźwięku i "
                            "bez alarmu. Krok z aktywnością ma w Trybie Dziecka przycisk „▶ Zacznij”; po "
                            "powrocie przyciskiem „📋 Wróć do planu” odhacza się sam.</span>"))
        bb = QHBoxLayout()
        b_save = QPushButton("💾 Zapisz plan")
        b_save.clicked.connect(self._save)
        b_del = QPushButton("Usuń plan")
        b_del.clicked.connect(self._delete)
        bb.addWidget(b_save)
        bb.addStretch(1)
        bb.addWidget(b_del)
        f.addRow(bb)
        split.addWidget(right)
        split.setSizes([280, 640])

    # ---------- dane ----------
    def set_child(self, child_id):
        self.child_id = child_id
        self.reload()

    def reload(self, select_id=None):
        self._plans = self.db.list_schedules(self.child_id) if self.child_id else []
        self.list.blockSignals(True)
        self.list.clear()
        for s in self._plans:
            self.list.addItem(("➜ " if s["kind"] == "first_then" else "📋 ") + s["name"] +
                              f"  ({len(s['steps'])} kr.)")
        self.list.blockSignals(False)
        idx = next((i for i, s in enumerate(self._plans) if s["id"] == select_id), 0)
        if self._plans:
            self.list.setCurrentRow(idx)
            self._selected(idx)
        else:
            self._new()

    def _selected(self, i):
        if 0 <= i < len(self._plans):
            self.sch = {**self._plans[i], "steps": [dict(s) for s in self._plans[i]["steps"]]}
            self._fill()

    def _fill(self):
        self.e_name.setText(self.sch.get("name", ""))
        self.e_kind.setCurrentIndex(max(0, self.e_kind.findData(self.sch.get("kind", "first_then"))))
        self._refresh_steps()

    def _refresh_steps(self, row=None):
        self.steps.blockSignals(True)
        self.steps.clear()
        for s in self.sch["steps"]:
            t = f" · ⏱ {s['minutes']:g} min" if s.get("minutes") else ""
            a = " · ▶" if s.get("action") else ""
            self.steps.addItem(f"{s.get('emoji') or '⬜'}  {s['label']}{a}{t}")
        self.steps.blockSignals(False)
        if self.sch["steps"]:
            self.steps.setCurrentRow(row if row is not None and 0 <= row < len(self.sch["steps"])
                                     else len(self.sch["steps"]) - 1)
            self._step_selected(self.steps.currentRow())

    def _step_selected(self, r):
        if 0 <= r < len(self.sch["steps"]):
            self.e_min.blockSignals(True)
            self.e_min.setValue(float(self.sch["steps"][r].get("minutes") or 0))
            self.e_min.blockSignals(False)

    def _minutes_changed(self, v):
        r = self.steps.currentRow()
        if self.sch and 0 <= r < len(self.sch["steps"]):
            self.sch["steps"][r]["minutes"] = v
            self._refresh_steps(r)

    def _new(self):
        self.list.clearSelection()
        self.sch = {"id": None, "child_id": self.child_id, "name": "Najpierw – Potem", "kind": "first_then",
                    "steps": []}
        self._fill()

    def _preset(self):
        lessons = self.db.list_lessons()
        les = lessons[0] if lessons else None
        child = self.db.get_child(self.child_id) if self.child_id else None
        steps = []
        if les:
            steps.append({"label": "lekcja", "emoji": "🔤", "action": {"type": "lesson", "id": les["id"]}})
        if game_allowed(child, "frog"):
            steps.append({"label": "żabka", "emoji": "🐸", "action": {"type": "game", "key": "frog"}})
            name = "Najpierw lekcja, potem żabka"
        else:
            steps.append({"label": "odpoczynek", "emoji": "🌿"})
            name = "Najpierw lekcja, potem odpoczynek"
        self.sch = {"id": None, "child_id": self.child_id, "name": name,
                    "kind": "first_then", "steps": steps}
        self._fill()

    def _append(self, step):
        limit = 2 if self.e_kind.currentData() == "first_then" else MAX_STEPS
        if len(self.sch["steps"]) >= limit:
            QMessageBox.information(self, "Plan", f"Ten rodzaj planu ma najwyżej {limit} kroki. "
                                    "Zmień rodzaj na „Plan dnia”, aby dodać więcej.")
            return
        self.sch["steps"].append(step)
        self._refresh_steps()

    def _add_card(self):
        cards = self.db.list_cards(child_id=self.child_id)
        labels = [f"{c.get('emoji') or ''} {c['label']}" for c in cards]
        it, ok = QInputDialog.getItem(self, "Karta AAC", "Wybierz kartę (możesz pisać, by szukać):", labels, 0, True)
        if ok and it in labels:
            c = cards[labels.index(it)]
            self._append({"label": c["label"], "emoji": c.get("emoji"), "image_path": c.get("image_path"),
                          "audio_path": c.get("audio_path")})

    def _add_lesson(self):
        lessons = self.db.list_lessons()
        names = [f"{l['stage']} · {l['name']}" for l in lessons]
        it, ok = QInputDialog.getItem(self, "Lekcja sylabowa", "Lekcja:", names, 0, False)
        if ok and it in names:
            l = lessons[names.index(it)]
            self._append({"label": l["name"], "emoji": "🔤", "action": {"type": "lesson", "id": l["id"]}})

    def _add_game(self):
        child = self.db.get_child(self.child_id) if self.child_id else None
        keys = [k for k in GAMES if game_allowed(child, k)]
        if not keys:
            QMessageBox.information(
                self, "Gra głosowa",
                "Gry głosowe są zablokowane w profilu tego dziecka.\n"
                "Możesz je odblokować w zakładce „Dziecko i profil”.",
            )
            return
        names = [GAMES[k][0] for k in keys]
        it, ok = QInputDialog.getItem(self, "Gra głosowa", "Gra:", names, 0, False)
        if ok and it in names:
            k = keys[names.index(it)]
            label = it.split(" ", 1)[1] if " " in it else it
            self._append({"label": label.lower(), "emoji": _emoji_of(it), "action": {"type": "game", "key": k}})

    def _add_comp(self):
        keys = list(COMP_MODES)
        names = [COMP_MODES[k] for k in keys]
        it, ok = QInputDialog.getItem(self, "Rozumienie mowy", "Ćwiczenie:", names, 0, False)
        if ok and it in names:
            k = keys[names.index(it)]
            self._append({"label": "słuchanie", "emoji": _emoji_of(it), "action": {"type": "comp", "mode": k}})

    def _add_reading(self):
        keys = list(READING_MODES)
        names = [READING_MODES[k] for k in keys]
        it, ok = QInputDialog.getItem(self, "Litery i czytanie", "Ćwiczenie:", names, 0, False)
        if ok and it in names:
            k = keys[names.index(it)]
            self._append({"label": "litery", "emoji": _emoji_of(it), "action": {"type": "reading", "mode": k}})

    def _add_math(self):
        keys = list(MATH_MODES)
        names = [MATH_MODES[k] for k in keys]
        it, ok = QInputDialog.getItem(self, "Matematyka i metody świata", "Ćwiczenie:", names, 0, False)
        if ok and it in names:
            k = keys[names.index(it)]
            self._append({"label": "matematyka", "emoji": _emoji_of(it), "action": {"type": "math", "mode": k}})

    def _add_tracing(self):
        keys = list(TRACING_MODES)
        names = [TRACING_MODES[k] for k in keys]
        it, ok = QInputDialog.getItem(self, "Pisanie po śladzie", "Ćwiczenie:", names, 0, False)
        if ok and it in names:
            k = keys[names.index(it)]
            self._append({"label": "pisanie", "emoji": _emoji_of(it), "action": {"type": "tracing", "mode": k}})

    def _add_life(self):
        keys = list(LIFE_MODES)
        names = [LIFE_MODES[k] for k in keys]
        it, ok = QInputDialog.getItem(self, "Zegar i sklepik", "Ćwiczenie:", names, 0, False)
        if ok and it in names:
            k = keys[names.index(it)]
            self._append({"label": "zegar i sklepik", "emoji": _emoji_of(it), "action": {"type": "lifeskills", "mode": k}})

    def _add_logic(self):
        keys = list(LOGIC_MODES)
        names = [LOGIC_MODES[k] for k in keys]
        it, ok = QInputDialog.getItem(self, "Szeregi i logika", "Ćwiczenie:", names, 0, False)
        if ok and it in names:
            k = keys[names.index(it)]
            self._append({"label": "logika", "emoji": _emoji_of(it), "action": {"type": "logic", "mode": k}})

    def _add_story(self):
        stories = self.db.list_stories()
        if not stories:
            return
        names = [f"P{s.get('level', 1)} · {s.get('emoji') or '📖'} {tr(s['title']) if s.get('builtin') else s['title']}"
                 for s in stories]
        it, ok = QInputDialog.getItem(self, "Historyjka społeczna", "Historyjka:", names, 0, False)
        if ok and it in names:
            s = stories[names.index(it)]
            self._append({"label": "historyjka", "emoji": s.get("emoji") or "📖",
                          "action": {"type": "story", "id": s["id"]}})

    def _add_aac(self):
        self._append({"label": "rozmowa", "emoji": "💬", "action": {"type": "aac"}})

    def _add_custom(self):
        label, ok = QInputDialog.getText(self, "Własny krok", "Nazwa kroku (np. „mycie zębów”):")
        if ok and label.strip():
            emoji, _ = QInputDialog.getText(self, "Własny krok", "Emoji (opcjonalnie):")
            self._append({"label": label.strip(), "emoji": emoji.strip() or "⭐"})

    def _move(self, d):
        r = self.steps.currentRow()
        st = self.sch["steps"]
        if 0 <= r < len(st) and 0 <= r + d < len(st):
            st[r], st[r + d] = st[r + d], st[r]
            self._refresh_steps(r + d)

    def _remove(self):
        r = self.steps.currentRow()
        if 0 <= r < len(self.sch["steps"]):
            del self.sch["steps"][r]
            self._refresh_steps(r - 1)

    def _save(self):
        name = self.e_name.text().strip()
        kind = self.e_kind.currentData()
        n = len(self.sch["steps"])
        if not name or n < (2 if kind == "first_then" else 1):
            QMessageBox.information(self, "Plan", "Plan musi mieć nazwę i kroki "
                                    "(„Najpierw – Potem”: dokładnie 2).")
            return None
        if kind == "first_then" and n > 2:
            QMessageBox.information(self, "Plan", "„Najpierw – Potem” ma 2 kroki. Zmień rodzaj na „Plan dnia”.")
            return None
        self.sch.update(name=name, kind=kind, child_id=self.child_id)
        sid = self.db.save_schedule(self.sch)
        self.reload(select_id=sid)
        return sid

    def _delete(self):
        if self.sch and self.sch.get("id") and QMessageBox.question(
                self, "Plan", f"Usunąć plan „{self.sch['name']}”?") == QMessageBox.Yes:
            self.db.delete_schedule(self.sch["id"])
            self.reload()

    def _run(self):
        sid = self._save()
        if sid:
            self.startPlan.emit(sid)
