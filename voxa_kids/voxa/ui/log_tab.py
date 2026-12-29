"""Zakładka „Dziennik postępów” w Panelu Opiekuna."""
import json

from PySide6.QtWidgets import QHBoxLayout, QHeaderView, QLabel, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

EVENT_NAMES = {
    "card_tap": "karta",
    "sentence_spoken": "zdanie",
    "session_start": "start sesji",
    "session_end": "koniec sesji",
    "bio_session": "gra głosowa",
    "word_mastered": "słowo zaliczone",
    "word_unmastered": "cofnięto zaliczenie",
    "level_changed": "zmiana poziomu",
    "step_changed": "zmiana poziomu ćwiczenia",
    "lesson_session": "lekcja sylabowa",
    "lesson_mastered": "lekcja zaliczona",
    "lesson_unmastered": "cofnięto zaliczenie lekcji",
    "comp_session": "rozumienie mowy",
    "reading_session": "litery i czytanie",
    "math_session": "matematyka i metody świata",
    "tracing_session": "pisanie po śladzie",
    "life_session": "zegar i sklepik",
    "logic_session": "szeregi i logika",
    "story_session": "historyjka społeczna",
    "exercise_restart": "od nowa (dziecko zaczęło ćwiczenie jeszcze raz)",
    "schedule_session": "plan dnia",
    "package_imported": "import zadania domowego",
    "ritual_start": "rytuał powitania",
    "session_calm_end": "ekran Cisza",
    "calm_need": "potrzeba (ekran Cisza)",
    "session_limit_set": "limit sesji",
}


class LogTab(QWidget):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.child_id = None

        lay = QHBoxLayout(self)
        lcol = QVBoxLayout()
        lcol.addWidget(QLabel("<b>Dni</b> (ostatnie 30)"))
        self.t_days = self._table(["Dzień", "Dotknięcia kart", "Wypowiedziane zdania"])
        lcol.addWidget(self.t_days, 2)
        lcol.addWidget(QLabel("<b>Najczęściej wybierane karty</b>"))
        self.t_top = self._table(["Karta", "Liczba"])
        lcol.addWidget(self.t_top, 1)
        lay.addLayout(lcol, 1)
        rcol = QVBoxLayout()
        rcol.addWidget(QLabel("<b>Ostatnie zdarzenia</b>"))
        self.t_events = self._table(["Czas", "Zdarzenie", "Szczegóły"])
        rcol.addWidget(self.t_events, 1)
        lay.addLayout(rcol, 2)

    @staticmethod
    def _table(headers):
        t = QTableWidget(0, len(headers))
        t.setHorizontalHeaderLabels(headers)
        t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        t.verticalHeader().setVisible(False)
        t.setEditTriggers(QTableWidget.NoEditTriggers)
        return t

    @staticmethod
    def _fill(t, rows):
        t.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, v in enumerate(row):
                t.setItem(r, c, QTableWidgetItem("" if v is None else str(v)))

    def set_child(self, child_id):
        self.child_id = child_id

    def refresh(self):
        if not self.child_id:
            return
        self._fill(self.t_days, [(d["day"], d["taps"], d["sentences"]) for d in self.db.stats(self.child_id)])
        self._fill(self.t_top, [(d["label"], d["n"]) for d in self.db.top_cards(self.child_id)])
        rows = []
        for e in self.db.list_events(self.child_id, 300):
            detail = ""
            if e["payload"]:
                p = json.loads(e["payload"])
                detail = p.get("label") or " ".join(p.get("labels", [])) or p.get("game", "")
                if e["type"] == "lesson_session":
                    detail += (f" · {p.get('reached', 0)}/{p.get('items', 0)} el. · gwiazdki {p.get('stars', 0)}"
                               f"{' · ukończona' if p.get('finished') else ''}")
                if e["type"] in ("comp_session", "reading_session", "math_session",
                                 "tracing_session", "life_session", "logic_session"):
                    detail += f" · {p.get('correct_first', 0)}/{p.get('trials', 0)} za pierwszym razem"
                if e["type"] in ("math_session", "tracing_session", "life_session", "logic_session") and p.get("level"):
                    detail += f" · P{p.get('level')}"
                if e["type"] == "story_session":
                    detail += (f" · slajdy {p.get('reached', 0)}/{p.get('slides', 0)}"
                               f"{' · ukończona' if p.get('finished') else ''}")
                if e["type"] == "schedule_session":
                    detail += f" · zrobione {p.get('done', 0)}/{p.get('steps', 0)}"
                if e["type"] == "bio_session":
                    detail += (f" · {p.get('seconds', 0):.0f} s · dźwięki {p.get('sounds', 0)}"
                               f" · sylaby {p.get('onsets', 0)} · nagrody {p.get('rewards', 0)}")
                if e["type"] == "exercise_restart":
                    if p.get("module") == "biofeedback":
                        detail += f" · nagrody przed restartem {p.get('done', 0)}"
                    else:
                        detail += f" · przerwane na {p.get('done', 0)}/{p.get('total', 0)}"
                        if p.get("mistakes"):
                            detail += f" · pomyłki przed restartem {p.get('mistakes')}"
                if p.get("restarts") and e["type"] != "exercise_restart":
                    detail += f" · od nowa {p['restarts']}×"
                if e["type"] == "session_calm_end":
                    detail = "limit czasu" if p.get("reason") == "limit" else "przycisk STOP"
                if e["type"] == "calm_need":
                    detail = p.get("need", "")
                if e["type"] == "session_limit_set":
                    detail = f"{p.get('minutes', 0)} min"
            rows.append((e["ts"].replace("T", " "), EVENT_NAMES.get(e["type"], e["type"]), detail))
        self._fill(self.t_events, rows)
