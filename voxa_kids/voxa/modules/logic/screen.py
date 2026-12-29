"""Ekran „Szeregi i logika” w Trybie Dziecka (uczenie bezbłędne, czytelny układ od lewej do prawej)."""
import random
import time

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ...config import is_low_stim, pace_params, palette_for
from ...exercise_log import log_screen
from ...progression import after_run, apply_step
from ... import polish
from ...i18n import current, tr
from ...ui.auto_next import AutoNext
from ...ui.pacing import SpeechWaiter
from ...ui.restart import MIN_GAP_S, RESTART_EVENT, restart_button, restart_payload, style_restart
from ...ui.widgets import close_button
from .data import DEFAULT_LOGIC, MODES, make_trials


def logic_settings(db, child_id):
    data = dict(DEFAULT_LOGIC)
    data.update(db.get_json(f"logic:{child_id}", {}) or {})
    return data


class LogicScreen(QWidget):
    exitRequested = Signal()
    finished = Signal()

    def __init__(self, db, speaker, parent=None):
        super().__init__(parent)
        self.db = db
        self.speaker = speaker
        self.child = None
        self.trials = []
        self.buttons = []
        self._built = []

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 10, 16, 14)
        head = QHBoxLayout()
        self.title = QLabel()
        self.title.setStyleSheet("font-size:22px; font-weight:bold;")
        self.dots = QLabel()
        self.dots.setStyleSheet("font-size:22px;")
        self.btn_close = close_button()
        self.btn_close.clicked.connect(self.exitRequested.emit)
        head.addWidget(self.title)
        head.addSpacing(18)
        head.addWidget(self.dots, 1)
        self.extra_head = QHBoxLayout()
        head.addLayout(self.extra_head)
        head.addWidget(self.btn_close)
        root.addLayout(head)

        self.prompt = QLabel()
        self.prompt.setAlignment(Qt.AlignCenter)
        self.prompt.setWordWrap(True)
        self.prompt.setStyleSheet("font-size:30px; font-weight:bold;")
        root.addWidget(self.prompt)

        self.board = QLabel()
        self.board.setAlignment(Qt.AlignCenter)
        self.board.setWordWrap(True)
        root.addWidget(self.board, 3)

        self.hint_lbl = QLabel()
        self.hint_lbl.setAlignment(Qt.AlignCenter)
        self.hint_lbl.setWordWrap(True)
        self.hint_lbl.setStyleSheet("font-size:20px;")
        root.addWidget(self.hint_lbl)

        self.grid_host = QWidget()
        self.grid = QGridLayout(self.grid_host)
        self.grid.setSpacing(18)
        root.addWidget(self.grid_host, 2)

        bottom = QHBoxLayout()
        self.b_again = QPushButton(tr("🔊  Posłuchaj jeszcze raz"))
        self.b_again.setFocusPolicy(Qt.NoFocus)
        self.b_again.setMinimumHeight(68)
        self.b_again.clicked.connect(self.say_prompt)
        self.b_restart = restart_button(height=68)
        self.b_restart.clicked.connect(self.restart_exercise)
        bottom.addWidget(self.b_again, 3)
        bottom.addWidget(self.b_restart, 1)
        root.addLayout(bottom)

        self._next_timer = QTimer(self)
        self._next_timer.setSingleShot(True)
        self._next_timer.timeout.connect(self._next)
        self._wait = SpeechWaiter(self, speaker)
        self._wait.auto = AutoNext(self, db, head, bottom, self.btn_close)
        QShortcut(QKeySequence("Ctrl+Shift+Q"), self, activated=self.exitRequested.emit)

    @property
    def rate(self):
        return float((self.child or {}).get("speech_rate") or 1.0)

    def start(self, child_id, mode="patterns", rng=random):
        self._next_timer.stop()
        self._wait.cancel()
        self.child = self.db.get_child(child_id)
        self.pace = pace_params(self.child)
        self._wait.auto.load(self.child)
        self.mode = mode if mode in MODES else "patterns"
        self.cfg = apply_step(self.db, child_id, "logic", self.mode, logic_settings(self.db, child_id))
        self.pal = p = palette_for(self.child)
        low = is_low_stim(self.child)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            LogicScreen {{ background:{p['bg']}; }}
            QLabel {{ color:{p['text']}; }}
            QPushButton {{ background:{p['tile']}; color:{p['text']}; border:3px solid {p['tile_border']};
                           border-radius:18px; font-size:28px; font-weight:bold; padding:8px 14px; }}""")
        self.btn_close.setStyleSheet(close_button(p).styleSheet())
        style_restart(self.b_restart, p, low)
        self.title.setText(tr(MODES[self.mode]))
        self._rng = rng
        self.trials = make_trials(self.mode, self.cfg, self._rng)
        self.idx = 0
        self.results = []
        self._wrong = 0
        self.restarts = 0
        self._logged_runs = 0
        self._last_restart = 0.0
        self._started = time.monotonic()
        self.db.log(child_id, "session_start", {"module": "logic", "mode": self.mode})
        self._show_trial()

    def stop(self):
        self._next_timer.stop()
        self._wait.cancel()
        self.speaker.player.stop()
        if self.child and self.trials:
            if self.results or not self._logged_runs:
                self._log_run()
            self.db.log(self.child["id"], "session_end", {"module": "logic"})
        self.trials = []

    def _log_run(self):
        ok = sum(1 for r in self.results if r["ok"])
        self.db.log(self.child["id"], "logic_session", {
            "mode": self.mode, "label": MODES.get(self.mode, self.mode),
            "level": int(self.cfg.get("level") or 1),
            "trials": len(self.results), "correct_first": ok,
            "seconds": round(time.monotonic() - self._started, 1),
            "items": self.results, "restarts": self.restarts,
        })
        self._logged_runs += 1
        self.restarts = 0

    def restart_exercise(self):
        if not self.child or not self.trials:
            return
        now = time.monotonic()
        if now - self._last_restart < MIN_GAP_S:
            return
        done = self.idx >= len(self.trials)
        if not done and not self.results and not self._wrong and not self._built:
            self.say_prompt()
            return
        self._last_restart = now
        self._next_timer.stop()
        self._wait.cancel()
        self.speaker.player.stop()
        if done:
            self._log_run()
            # nowa runda = nowe zadania, od razu na poziomie, na którym dziecko jest teraz
            self.cfg = apply_step(self.db, self.child["id"], "logic", self.mode, self.cfg)
            self.trials = make_trials(self.mode, self.cfg, self._rng)
        else:
            self.restarts += 1
            mistakes = sum(int(r["tries"]) - 1 for r in self.results) + self._wrong
            self.db.log(self.child["id"], RESTART_EVENT, restart_payload(
                "logic", MODES.get(self.mode, self.mode), len(self.results), len(self.trials),
                mistakes, now - self._started, mode=self.mode))
        self.idx = 0
        self.results = []
        self._started = now
        self._show_trial()

    def _clear(self):
        while self.grid.count():
            w = self.grid.takeAt(0).widget()
            if w:
                w.setParent(None)
        self.buttons = []

    def _ok_color(self):
        return "#7D9483" if is_low_stim(self.child) else "#2ECC71"

    def _mark(self, btn, color):
        size = btn.property("font_px") or 34
        btn.setStyleSheet(f"font-size:{size}px; border:5px solid {color};")

    def _add_button(self, text, i, cols, big=36):
        b = QPushButton(str(text))
        b.setFocusPolicy(Qt.NoFocus)
        b.setMinimumHeight(98)
        b.setStyleSheet(f"font-size:{big}px;")
        b.setProperty("font_px", big)
        self.grid.addWidget(b, i // cols, i % cols)
        self.buttons.append(b)
        return b

    def _box_html(self, txt: str, accent: bool = False, big: int = 54) -> str:
        border = self.pal["accent"] if accent else self.pal["tile_border"]
        return (
            f"<span style='display:inline-block; padding:10px 18px; margin:4px; "
            f"border:4px solid {border}; border-radius:16px; background:{self.pal['tile']}; "
            f"font-size:{big}px; font-weight:bold;'>{txt}</span>"
        )

    def _show_trial(self):
        self._clear()
        self._wrong = 0
        self._locked = False
        self._built = []
        self._wrong_piece = 0
        self.hint_lbl.setText("")
        self.dots.setText(" ".join("⭐" if r["ok"] else "●" for r in self.results) + " " +
                          " ".join("○" for _ in range(len(self.trials) - len(self.results))))
        if not self.trials:
            return
        t = self.trials[self.idx]
        m = self.mode

        if m == "patterns":
            self.prompt.setText(tr("Co będzie dalej w szeregu?"))
            cells = [self._box_html(s) for s in t["sequence"]] + [self._box_html("❓", accent=True)]
            self.board.setText(" &nbsp; ".join(cells))
            opts = t["options"]
            cols = 2 if len(opts) == 4 else len(opts)
            for i, o in enumerate(opts):
                b = self._add_button(o["label"], i, cols, big=42)
                b.setProperty("value", o["value"])
                b.clicked.connect(lambda _=False, v=o["value"], b=b: self._choose(v, b))

        elif m == "odd_one_out":
            self.prompt.setText(tr("Co tutaj nie pasuje do pozostałych?"))
            self.board.setText("")
            opts = t["options"]
            cols = 2 if len(opts) == 4 else len(opts)
            for i, o in enumerate(opts):
                b = self._add_button(o["label"], i, cols, big=34)
                b.setMinimumHeight(135)
                b.setProperty("value", o["value"])
                b.clicked.connect(lambda _=False, v=o["value"], b=b: self._choose(v, b))

        elif m == "sequence_order":
            self.prompt.setText(t["story_title"] + " — " + tr("dotknij po kolei od 1 do 3"))
            self._render_sequence_board()
            parts = t["shuffled"]
            for i, part in enumerate(parts):
                b = self._add_button(part, i, len(parts), big=28)
                b.setProperty("value", part)
                b.clicked.connect(lambda _=False, v=part, b=b: self._tap_piece(v, b))

        elif m == "analogies":
            self.prompt.setText(tr("Co pasuje do obrazka tak samo jak w pierwszej parze?"))
            a, b_it, c = t["pair_a"], t["pair_b"], t["ask_c"]
            row1 = f"{self._box_html(a[0], big=48)} &nbsp; ➜ &nbsp; {self._box_html(b_it[0], big=48)}"
            row2 = f"{self._box_html(c[0], big=48)} &nbsp; ➜ &nbsp; {self._box_html('❓', accent=True, big=48)}"
            self.board.setText(f"{row1}<br><br>{row2}")
            opts = t["options"]
            cols = 2 if len(opts) == 4 else len(opts)
            for i, o in enumerate(opts):
                b = self._add_button(o["label"], i, cols, big=30)
                b.setProperty("value", o["value"])
                b.clicked.connect(lambda _=False, v=o["value"], b=b: self._choose(v, b))

        else:  # grid_sudoku
            self.prompt.setText(tr("Jaki obrazek ukrył się pod znakiem zapytania?"))
            rows_html = []
            for row in t["grid"]:
                r_cells = "".join(
                    f"<td style='border:3px solid {self.pal['tile_border']}; background:{self.pal['tile']}; "
                    f"padding:10px 22px; font-size:48px; text-align:center;'>{cell}</td>"
                    for cell in row
                )
                rows_html.append(f"<tr>{r_cells}</tr>")
            self.board.setText(f"<table align='center' style='border-collapse:collapse;'>{''.join(rows_html)}</table>")
            opts = t["options"]
            cols = 2 if len(opts) == 4 else len(opts)
            for i, o in enumerate(opts):
                b = self._add_button(o["label"], i, cols, big=46)
                b.setProperty("value", o["value"])
                b.clicked.connect(lambda _=False, v=o["value"], b=b: self._choose(v, b))

        self.say_prompt()

    def _render_sequence_board(self):
        t = self.trials[self.idx]
        slots = []
        for idx in range(len(t["parts"])):
            if idx < len(self._built):
                slots.append(self._box_html(self._built[idx], big=30))
            else:
                slots.append(self._box_html(f"{idx + 1}. ❓", accent=(idx == len(self._built)), big=30))
        self.board.setText(" &nbsp; ➜ &nbsp; ".join(slots))

    def _tap_piece(self, value: str, btn):
        if self._locked:
            return
        t = self.trials[self.idx]
        want = t["parts"][len(self._built)]
        if value == want:
            btn.setEnabled(False)
            self._mark(btn, self._ok_color())
            self._built.append(value)
            self._wrong_piece = 0
            self._render_sequence_board()
            if len(self._built) == len(t["parts"]):
                self._correct(tr("Świetna kolejność!"))
            else:
                # same słowo: bez obrazka i numeru („1. ziarenko” lektor czytał jako „jeden ziarenko”)
                self.speaker.speak_text(value.split(". ", 1)[-1], self.rate)
        else:
            self._wrong += 1
            self._wrong_piece += 1
            if self._wrong_piece >= 2:
                for b in self.buttons:
                    if b.isEnabled() and b.property("value") == want:
                        self._mark(b, self.pal["accent"])
                        break

    def say_prompt(self):
        if not self.trials or self.idx >= len(self.trials):
            return
        t = self.trials[self.idx]
        m = self.mode
        if m == "patterns":
            self.speaker.speak_text(tr("Co będzie dalej w szeregu?"), self.rate)
        elif m == "odd_one_out":
            self.speaker.speak_text(tr("Co tutaj nie pasuje do pozostałych?"), self.rate)
        elif m == "sequence_order":
            self.speaker.speak_text(t["story_title"] + ". " + tr("Ułóż po kolei."), self.rate)
        elif m == "analogies":
            a, b_it, c = t["pair_a"], t["pair_b"], t["ask_c"]
            gen = polish.genitive if current() == "pl" else tr
            self.speaker.speak_text(
                tr("{a} pasuje do {b}. A co pasuje do {c}?", a=tr(a[1]), b=gen(b_it[1]), c=gen(c[1])),
                self.rate,
            )
        elif m == "grid_sudoku":
            self.speaker.speak_text(tr("Jaki obrazek ukrył się pod znakiem zapytania?"), self.rate)

    def _choose(self, value, btn):
        if self._locked:
            return
        t = self.trials[self.idx]
        if value == t["target"]:
            self._mark(btn, self._ok_color())
            self._correct(t.get("target_word") or str(t["target"]))
        else:
            self._wrong += 1
            if self.mode == "odd_one_out":
                self.hint_lbl.setText("💡 " + tr("Większość obrazków to: {cat}", cat=t["category_hint"]))
            elif self.mode == "grid_sudoku":
                self.hint_lbl.setText("💡 " + tr("W każdym rzędzie i kolumnie każdy obrazek jest tylko raz"))
            if self._wrong >= 2:
                for b in self.buttons:
                    if b.isEnabled() and b.property("value") == t["target"]:
                        self._mark(b, self.pal["accent"])
                        break
            self.say_prompt()

    def _correct(self, spoken_text: str):
        self._locked = True
        t = self.trials[self.idx]
        self.results.append({"target": str(t["target"]), "ok": self._wrong == 0, "tries": self._wrong + 1})
        praise = tr("Brawo!") + " " if self.child.get("praise") else ""
        self.speaker.speak_text(praise + str(spoken_text), self.rate)
        self._wait.then(self._next, self.pace["post_ms"])

    def _next(self):
        if not self.trials:
            return
        self.idx += 1
        if self.idx >= len(self.trials):
            self._finish()
        else:
            self._show_trial()

    def _finish(self):
        self._clear()
        ok = sum(1 for r in self.results if r["ok"])
        log_screen(self.db, self.child, f"logic:{self.mode}", len(self.trials), ok,
                   {"mode": self.mode, "level": int(self.cfg.get("level") or 1)})
        after_run(self.db, self.child, "logic", self.mode)
        self.dots.setText(" ".join("⭐" if r["ok"] else "●" for r in self.results))
        self.prompt.setText(tr("Wygrana!") + " 👏 😊 👏")
        self.board.setText(
            f"<div style='font-size:74px;'>👏 😊 👏</div>"
            f"<div style='font-size:44px; font-weight:800;'>{tr('Wygrana! Brawo!')}</div>"
            f"<div style='font-size:26px;'>{tr('Koniec ćwiczenia')} ({ok}/{len(self.results)})</div>"
        )
        self.hint_lbl.setText("")
        if self.child.get("praise"):
            self.speaker.speak_text(tr("Brawo! Wygrana! Udało się!"), self.rate)
        self.finished.emit()
