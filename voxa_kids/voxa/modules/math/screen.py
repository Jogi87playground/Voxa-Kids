"""Ekran „Matematyka i metody świata” w Trybie Dziecka.

Zasady spójne z całą aplikacją AC Uklara Kids:
- uczenie bezbłędne (zero dźwięków błędu, brak komunikatów o porażce),
- po 1. pomyłce pojawia się i podświetla krok po kroku wyjaśnienie metody z danego kraju,
- po 2. pomyłce właściwy kafelek zostaje łagodnie wyróżniony obwódką,
- pełna obsługa profilu Spokojny / Low-Stimulation, palety szarej, tempa ćwiczeń (SpeechWaiter)
  oraz przycisku 🔁 „Od nowa” (restart bez liczenia przerwanej próby jako błędu).
"""
import random
import time

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton,
                               QVBoxLayout, QWidget)

from ...config import is_low_stim, pace_params, palette_for
from ...exercise_log import log_screen
from ...i18n import tr
from ...progression import after_run, apply_step, next_difficulty
from ...ui.auto_next import AutoNext
from ...ui.pacing import SpeechWaiter
from ...ui.restart import MIN_GAP_S, RESTART_EVENT, restart_button, restart_payload, style_restart
from ...ui.widgets import close_button
from .data import DEFAULT_MATH, MODES, WORLD_METHODS, make_trials
from .widgets import InteractiveSoroban, WorldMethodCanvas


def math_settings(db, child_id):
    data = dict(DEFAULT_MATH)
    data.update(db.get_json(f"math:{child_id}", {}) or {})
    return data


class MathScreen(QWidget):
    exitRequested = Signal()
    finished = Signal()

    def __init__(self, db, speaker, parent=None):
        super().__init__(parent)
        self.db = db
        self.speaker = speaker
        self.child = None
        self.trials = []
        self.buttons = []

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 10, 16, 14)
        root.setSpacing(8)

        head = QHBoxLayout()
        self.title = QLabel()
        self.title.setStyleSheet("font-size:22px; font-weight:bold;")
        self.dots = QLabel()
        self.dots.setStyleSheet("font-size:22px;")
        self.btn_method_info = QPushButton("🌍  " + tr("Jak liczą w tym kraju?"))
        self.btn_method_info.setFocusPolicy(Qt.NoFocus)
        self.btn_method_info.setMinimumHeight(46)
        self.btn_method_info.setCursor(Qt.PointingHandCursor)
        self.btn_method_info.clicked.connect(self.toggle_culture_card)
        self.btn_close = close_button()
        self.btn_close.clicked.connect(self.exitRequested.emit)
        head.addWidget(self.title)
        head.addSpacing(14)
        head.addWidget(self.dots, 1)
        self.extra_head = QHBoxLayout()
        head.addLayout(self.extra_head)
        head.addWidget(self.btn_method_info)
        head.addSpacing(8)
        head.addWidget(self.btn_close)
        root.addLayout(head)

        self.culture_badge = QLabel()
        self.culture_badge.setAlignment(Qt.AlignCenter)
        self.culture_badge.setWordWrap(True)
        self.culture_badge.setStyleSheet("font-size:18px; font-weight:bold;")
        root.addWidget(self.culture_badge)

        self.prompt = QLabel()
        self.prompt.setAlignment(Qt.AlignCenter)
        self.prompt.setWordWrap(True)
        self.prompt.setStyleSheet("font-size:42px; font-weight:800;")
        root.addWidget(self.prompt)

        self.canvas = WorldMethodCanvas()
        root.addWidget(self.canvas, 3)

        self.soroban = InteractiveSoroban()
        self.soroban.valueChanged.connect(self._soroban_changed)
        self.soroban.hide()
        root.addWidget(self.soroban, 3)

        self.steps_lbl = QLabel()
        self.steps_lbl.setAlignment(Qt.AlignCenter)
        self.steps_lbl.setWordWrap(True)
        self.steps_lbl.setStyleSheet("font-size:18px;")
        root.addWidget(self.steps_lbl)

        self.grid_host = QWidget()
        self.grid = QGridLayout(self.grid_host)
        self.grid.setSpacing(18)
        root.addWidget(self.grid_host, 2)

        self.b_again = QPushButton(tr("🔊  Posłuchaj jeszcze raz"))
        self.b_again.setFocusPolicy(Qt.NoFocus)
        self.b_again.setMinimumHeight(68)
        self.b_again.clicked.connect(self.say_prompt)
        self.b_restart = restart_button(height=68)
        self.b_restart.clicked.connect(self.restart_exercise)
        bottom = QHBoxLayout()
        bottom.addWidget(self.b_again, 3)
        bottom.addWidget(self.b_restart, 1)
        root.addLayout(bottom)

        # Karta ciekawostki kulturowej i instrukcji krok po kroku (nad planszą)
        self.culture_card = QFrame(self)
        self.culture_card.setObjectName("mathCultureCard")
        cl = QVBoxLayout(self.culture_card)
        cl.setContentsMargins(32, 24, 32, 24)
        self.culture_text = QLabel()
        self.culture_text.setWordWrap(True)
        self.culture_text.setTextFormat(Qt.RichText)
        self.culture_text.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        cl.addWidget(self.culture_text, 1)
        self.culture_close = QPushButton("▶  " + tr("Gramy dalej"))
        self.culture_close.setMinimumHeight(58)
        self.culture_close.clicked.connect(self.toggle_culture_card)
        cl.addWidget(self.culture_close, 0, Qt.AlignHCenter)
        self.culture_card.hide()

        self._next_timer = QTimer(self)
        self._next_timer.setSingleShot(True)
        self._next_timer.timeout.connect(self._next)
        self._wait = SpeechWaiter(self, speaker)
        self._wait.auto = AutoNext(self, db, head, bottom, self.btn_close)
        QShortcut(QKeySequence("Ctrl+Shift+Q"), self, activated=self.exitRequested.emit)

    # ---------- start / stop ----------
    def start(self, child_id, mode="add", rng=random):
        self._next_timer.stop()
        self._wait.cancel()
        self.culture_card.hide()
        self.child = self.db.get_child(child_id)
        self.pace = pace_params(self.child)
        self._wait.auto.load(self.child)
        self.mode = mode if mode in MODES else "add"
        self.cfg = apply_step(self.db, child_id, "math", self.mode, math_settings(self.db, child_id))
        if self.cfg.get("adaptive"):
            ch, _ = next_difficulty(self.db, child_id, f"math:{self.mode}", int(self.cfg.get("choices") or 3))
            self.cfg["choices"] = min(4, max(2, ch))
        self.pal = p = palette_for(self.child)
        low = is_low_stim(self.child)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            MathScreen {{ background:{p['bg']}; }}
            QLabel {{ color:{p['text']}; }}
            QPushButton {{ background:{p['tile']}; color:{p['text']}; border:3px solid {p['tile_border']};
                           border-radius:18px; font-size:26px; font-weight:bold; }}""")
        self.btn_close.setStyleSheet(close_button(p).styleSheet())
        self.btn_method_info.setStyleSheet(
            f"QPushButton {{ background:{p['tile']}; color:{p['text']}; border:2px solid {p['accent']}; "
            f"border-radius:14px; font-size:16px; font-weight:bold; padding:4px 14px; }}"
        )
        self.culture_card.setStyleSheet(
            f"#mathCultureCard {{ background:{p['tile']}; border:3px solid {p['tile_border']}; border-radius:22px; }}"
            f"QLabel {{ color:{p['text']}; font-size:20px; }}"
            f"QPushButton {{ font-size:22px; font-weight:bold; padding:8px 32px; "
            f"background:{p['accent']}; color:white; border:none; border-radius:16px; }}"
        )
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
        self.b_restart.setVisible(bool(self.trials))
        self._started = time.monotonic()
        self.db.log(child_id, "session_start", {"module": "math", "mode": self.mode})
        self._show_trial()

    def stop(self):
        self._next_timer.stop()
        self._wait.cancel()
        self.culture_card.hide()
        self.speaker.player.stop()
        if self.child and self.trials:
            if self.results or not self._logged_runs:
                self._log_run()
            self.db.log(self.child["id"], "session_end", {"module": "math"})
        self.trials = []

    def _log_run(self):
        ok = sum(1 for r in self.results if r["ok"])
        methods_used = sorted({r.get("method", "") for r in self.results if r.get("method")})
        self.db.log(self.child["id"], "math_session", {
            "mode": self.mode,
            "label": MODES.get(self.mode, self.mode),
            "level": int(self.cfg.get("level") or 2),
            "method": self.cfg.get("method") or "auto",
            "methods_used": methods_used,
            "trials": len(self.results),
            "correct_first": ok,
            "seconds": round(time.monotonic() - self._started, 1),
            "items": self.results,
            "restarts": self.restarts,
        })
        self._logged_runs += 1
        self.restarts = 0

    def restart_exercise(self):
        """v1.0: „Od nowa”. Przerwana próba nie liczy się jako błąd – zapis jako restart."""
        if not self.child or not self.trials:
            return
        now = time.monotonic()
        if now - self._last_restart < MIN_GAP_S:
            return
        done = self.idx >= len(self.trials)
        soroban_moved = (self.mode == "soroban_lab" and self.soroban.value() > 0)
        if not done and not self.results and not self._wrong and not soroban_moved:
            self.say_prompt()
            return
        self._last_restart = now
        self._next_timer.stop()
        self._wait.cancel()
        self.culture_card.hide()
        self.speaker.player.stop()
        if done:
            self._log_run()
            # nowa runda = nowe zadania, od razu na poziomie, na którym dziecko jest teraz
            self.cfg = apply_step(self.db, self.child["id"], "math", self.mode, self.cfg)
            self.trials = make_trials(self.mode, self.cfg, self._rng)
        else:
            self.restarts += 1
            mistakes = sum(int(r["tries"]) - 1 for r in self.results) + self._wrong
            self.db.log(self.child["id"], RESTART_EVENT, restart_payload(
                "math", MODES.get(self.mode, self.mode), len(self.results), len(self.trials),
                mistakes, now - self._started, mode=self.mode))
        self.idx = 0
        self.results = []
        self._started = now
        self._show_trial()

    # ---------- pomocnicze ----------
    @property
    def rate(self):
        return float(self.child.get("speech_rate") or 1.0)

    def _say(self, text):
        self.speaker.speak_text(text, self.rate)

    def _clear(self):
        while self.grid.count():
            w = self.grid.takeAt(0).widget()
            if w:
                w.setParent(None)
        self.buttons = []

    def _ok_color(self):
        return "#7D9483" if is_low_stim(self.child) else "#2ECC71"

    def _mark(self, btn, color):
        size = btn.property("font_px") or 42
        btn.setStyleSheet(f"font-size:{size}px; border:5px solid {color};")

    def _add_button(self, text, i, cols, on_click, big=44):
        b = QPushButton(str(text))
        b.setFocusPolicy(Qt.NoFocus)
        b.setMinimumHeight(96)
        b.setStyleSheet(f"font-size:{big}px;")
        b.setProperty("font_px", big)
        if on_click:
            b.clicked.connect(on_click)
        self.grid.addWidget(b, i // cols, i % cols)
        self.buttons.append(b)
        return b

    # ---------- karta kulturowa (i) ----------
    def toggle_culture_card(self):
        if not self.culture_card.isHidden():
            self.culture_card.hide()
            return
        if not self.trials or self.idx >= len(self.trials):
            return
        t = self.trials[self.idx]
        info = t["info"]
        steps_html = "".join(f"<li style='margin-bottom:8px;'>{s}</li>" for s in info["steps"])
        method_desc = tr(WORLD_METHODS.get(info["method"], ("", ""))[1])
        self.culture_text.setText(
            f"<h2 style='margin-top:0'>{info['title']}</h2>"
            f"<p><b>{tr('Ciekawostka ze świata')}:</b> {info['culture']}</p>"
            f"<p><b>{tr('Na czym polega ta metoda')}:</b> {method_desc}</p>"
            f"<p><b>{tr('Krok po kroku w tym zadaniu')}:</b></p><ul>{steps_html}</ul>"
        )
        self._place_culture_card()
        self.culture_card.show()
        self.culture_card.raise_()

    def _place_culture_card(self):
        m = 36
        self.culture_card.setGeometry(m, 64, max(240, self.width() - 2 * m), max(220, self.height() - 96))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if not self.culture_card.isHidden():
            self._place_culture_card()

    # ---------- przebieg próby ----------
    def _show_trial(self):
        self._clear()
        self.culture_card.hide()
        self._wrong = 0
        self._locked = False
        self.dots.setText(" ".join("⭐" if r["ok"] else "●" for r in self.results) + " " +
                          " ".join("○" for _ in range(len(self.trials) - len(self.results))))
        if not self.trials:
            self.prompt.setText(tr("Brak ćwiczeń dla tych ustawień."))
            return

        t = self.trials[self.idx]
        info = t["info"]
        low = is_low_stim(self.child)
        self.culture_badge.setText(info["title"])
        show_vis = bool(self.cfg.get("show_visual", True))

        if t["op"] == "soroban_lab":
            self.canvas.hide()
            self.soroban.show()
            self.soroban.configure(t.get("rods", 2), self.pal, low)
            self.prompt.setText(tr("Ułóż na liczydle Soroban:") + f"   {t['expr']}")
            self._update_soroban_caption()
            b_check = self._add_button("✓  " + tr("Gotowe! Sprawdź koraliki"), 0, 2, self._check_soroban, big=28)
            b_check.setProperty("value", t["target"])
            b_zero = self._add_button("↺  " + tr("Wyzeruj koraliki"), 1, 2, self.soroban.reset_beads, big=26)
            b_zero.setProperty("value", "__reset__")
        else:
            self.soroban.hide()
            self.canvas.setVisible(show_vis or t["op"] in ("count", "compare"))
            self.canvas.set_trial(t, self.pal, low, reveal=False)
            if t.get("story"):
                self.prompt.setStyleSheet("font-size:28px; font-weight:bold;")
                self.prompt.setText(f"{t['story']}<br><span style='font-size:36px'>{t['expr']}</span>")
            elif t["op"] == "count":
                self.prompt.setStyleSheet("font-size:36px; font-weight:800;")
                self.prompt.setText(tr("Ile tu widzisz?"))
            elif t["op"] == "compare":
                self.prompt.setStyleSheet("font-size:36px; font-weight:800;")
                self.prompt.setText(tr("Porównaj liczby:") + f"   {t['expr']}")
            else:
                self.prompt.setStyleSheet("font-size:44px; font-weight:800;")
                self.prompt.setText(t["expr"])

            self.steps_lbl.setText(info["steps"][0] if (show_vis and len(info["steps"]) > 1) else "")   # jedyny krok zawsze zawiera wynik
            opts = t["options"]
            cols = 2 if len(opts) == 4 else len(opts)
            cmp_labels = {
                ">": f">   ({tr('więcej po lewej')})",
                "=": f"=   ({tr('tyle samo')})",
                "<": f"<   ({tr('więcej po prawej')})",
            }
            for i, val in enumerate(opts):
                txt = cmp_labels.get(val, str(val)) if t["op"] == "compare" else str(val)
                big = 30 if t["op"] == "compare" else 44
                b = self._add_button(txt, i, cols, None, big=big)
                b.setProperty("value", val)
                b.clicked.connect(lambda _=False, v=val, b=b: self._choose(v, b))

        self.say_prompt()

    def _update_soroban_caption(self):
        cur = self.soroban.value()
        self.steps_lbl.setText(
            tr("Teraz na liczydle Soroban:") + f"  <b>{cur}</b>   ·   "
            + tr("Górny koralik = 5, każdy dolny = 1")
        )

    def _soroban_changed(self, _val):
        if not self._locked and self.trials and self.idx < len(self.trials):
            self._update_soroban_caption()

    def _check_soroban(self):
        if self._locked or not self.trials:
            return
        t = self.trials[self.idx]
        cur = self.soroban.value()
        if cur == t["target"]:
            if self.buttons:
                self._mark(self.buttons[0], self._ok_color())
            self.steps_lbl.setText(f"⭐  {t['target']}!")
            self._correct(str(t["target"]))
        else:
            self._wrong += 1
            self.soroban.show_hint_for(t["target"])
            info = t["info"]
            self.steps_lbl.setText("💡 " + " ".join(info["steps"]))
            self.say_prompt()

    def say_prompt(self):
        if not self.trials or self.idx >= len(self.trials):
            return
        t = self.trials[self.idx]
        op = t["op"]
        if t.get("story"):
            self._say(t.get("story_say") or t["story"])
        elif op == "count":
            self._say(tr("Ile tu widzisz?"))
        elif op == "compare":
            self._say(tr("Porównaj liczby: {a} oraz {b}", a=t["a"], b=t["b"]))
        elif op == "bonds":
            self._say(tr("{a} dodać ile równa się {b}?", a=t["a"], b=t["b"]))
        elif op == "soroban_lab":
            if t["b"]:
                self._say(tr("Ułóż na liczydle wynik: {a} dodać {b}", a=t["a"], b=t["b"]))
            else:
                self._say(tr("Ułóż na liczydle liczbę {a}", a=t["a"]))
        elif op == "add":
            self._say(tr("Ile to jest: {a} dodać {b}?", a=t["a"], b=t["b"]))
        elif op == "sub":
            self._say(tr("Ile to jest: {a} odjąć {b}?", a=t["a"], b=t["b"]))
        elif op == "mul":
            self._say(tr("Ile to jest: {a} razy {b}?", a=t["a"], b=t["b"]))
        elif op == "div":
            self._say(tr("Ile to jest: {a} podzielić przez {b}?", a=t["a"], b=t["b"]))

    def _hint(self, value):
        for b in self.buttons:
            if b.isEnabled() and b.property("value") == value:
                self._mark(b, self.pal["accent"])
                return

    def _choose(self, value, btn):
        if self._locked:
            return
        t = self.trials[self.idx]
        if value == t["target"]:
            self._mark(btn, self._ok_color())
            self.canvas.setVisible(True)
            self.canvas.set_trial(t, self.pal, is_low_stim(self.child), reveal=True)
            info = t["info"]
            if info["steps"]:
                self.steps_lbl.setText(" · ".join(info["steps"]))
            spoken_ans = (
                tr("więcej") if value == ">" else tr("mniej") if value == "<" else tr("tyle samo")
            ) if t["op"] == "compare" else str(t["target"])
            self._correct(spoken_ans)
        else:
            self._wrong += 1
            # Uczenie bezbłędne: pokaż wizualną wskazówkę z metody danego kraju!
            self.canvas.setVisible(True)
            self.canvas.set_trial(t, self.pal, is_low_stim(self.child), reveal=self._wrong >= 2)
            steps = t["info"]["steps"]
            if self._wrong >= 2:                     # pierwsza pomyłka: sama zasada, wynik dopiero po drugiej
                self.steps_lbl.setText("💡 " + " ".join(steps))
            else:                                    # jedyny krok zawiera wynik, więc wtedy tylko „popatrz na rysunek”
                self.steps_lbl.setText("💡 " + (steps[0] if len(steps) > 1 else "👀"))
            if self._wrong >= 2:
                self._hint(t["target"])
            self.say_prompt()

    def _correct(self, say_text):
        self._locked = True
        t = self.trials[self.idx]
        self.results.append({
            "target": str(t["expr"] if t["expr"] != "?" else t["target"]),
            "answer": t["target"],
            "method": t["method"],
            "ok": self._wrong == 0,
            "tries": self._wrong + 1,
        })
        if say_text:
            praise = tr("Brawo!") + " " if self.child.get("praise") else ""
            self._say(praise + str(say_text))
            self._wait.then(self._next, self.pace["post_ms"])
        else:
            self._next_timer.start(250)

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
        self.soroban.hide()
        self.canvas.hide()
        ok = sum(1 for r in self.results if r["ok"])
        log_screen(self.db, self.child, f"math:{self.mode}", len(self.trials), ok,
                   {"mode": self.mode, "level": int(self.cfg.get("level") or 2),
                    "method": self.cfg.get("method") or "auto"})
        after_run(self.db, self.child, "math", self.mode)
        self.dots.setText(" ".join("⭐" if r["ok"] else "●" for r in self.results))
        self.prompt.setStyleSheet("font-size:42px; font-weight:800;")
        self.prompt.setText(tr("Wygrana!") + " 👏 😊 👏 · " + tr("Koniec ćwiczenia") + f" ({ok}/{len(self.results)})")
        self.steps_lbl.setText(
            f"<div style='font-size:68px;'>👏 😊 👏</div>"
            f"<div style='font-size:42px; font-weight:800;'>{tr('Wygrana! Brawo!')}</div>"
            f"<div style='font-size:24px; opacity:0.85;'>{tr('Koniec ćwiczenia')} ({ok}/{len(self.results)})</div>"
        )
        if self.child.get("praise"):
            self._say(tr("Brawo! Wygrana! Udało się!"))
        self.finished.emit()
