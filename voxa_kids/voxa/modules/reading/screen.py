"""v0.8 / v1.1: ekran „Litery i czytanie” w Trybie Dziecka.

Dwanaście krótkich ćwiczeń (zob. data.MODES). Zasady jak w „Rozumieniu mowy”: uczenie bezbłędne,
bez dźwięku błędu; po pomyłce lektor powtarza polecenie, po drugiej właściwy wybór zostaje
łagodnie podświetlony. Profil spokojny: stonowane kolory, bez pochwał dźwiękowych.
"""
import random
import time

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ... import symbols
from ...config import is_low_stim, pace_params, palette_for
from ...exercise_log import log_screen
from ...progression import after_run, apply_step
from ...speaker import abs_media
from ...ui.auto_next import AutoNext
from ...ui.pacing import SpeechWaiter
from ...ui.restart import MIN_GAP_S, RESTART_EVENT, restart_button, restart_payload, style_restart
from ...ui.widgets import CardTile, close_button
from ..comprehension.screen import lookup_card
from ... import i18n
from ...i18n import tr
from .data import DEFAULT_READING, MODES, make_trials, show_letter


def reading_settings(db, child_id):
    data = dict(DEFAULT_READING)
    data.update(db.get_json(f"reading:{child_id}", {}) or {})
    return data


class ReadingScreen(QWidget):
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
        head = QHBoxLayout()
        self.title = QLabel()
        self.title.setStyleSheet("font-size:22px; font-weight:bold;")
        self.dots = QLabel()
        self.dots.setStyleSheet("font-size:22px;")
        self.btn_close = close_button()
        self.btn_close.clicked.connect(self.exitRequested.emit)
        head.addWidget(self.title)
        head.addSpacing(20)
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
        self.picture = QLabel()
        self.picture.setAlignment(Qt.AlignCenter)
        self.picture.setWordWrap(True)
        root.addWidget(self.picture, 2)
        self.built = QLabel()
        self.built.setAlignment(Qt.AlignCenter)
        self.built.setStyleSheet("font-size:44px; font-weight:bold; letter-spacing:2px;")
        root.addWidget(self.built)
        self.grid_host = QWidget()
        self.grid = QGridLayout(self.grid_host)
        self.grid.setSpacing(22)
        root.addWidget(self.grid_host, 2)
        self.b_again = QPushButton(tr("🔊  Posłuchaj jeszcze raz"))
        self.b_again.setFocusPolicy(Qt.NoFocus)
        self.b_again.setMinimumHeight(70)
        self.b_again.clicked.connect(self.say_prompt)
        # v1.0: „Od nowa” – dziecko samo zaczyna ćwiczenie od początku (bez PIN-u, bez komunikatu o błędzie)
        self.b_restart = restart_button(height=70)
        self.b_restart.clicked.connect(self.restart_exercise)
        bottom = QHBoxLayout()
        bottom.addWidget(self.b_again, 3)
        bottom.addWidget(self.b_restart, 1)
        root.addLayout(bottom)
        self._next_timer = QTimer(self)
        self._next_timer.setSingleShot(True)
        self._next_timer.timeout.connect(self._next)
        self._wait = SpeechWaiter(self, speaker)      # v1.0: następne zadanie dopiero po lektorze
        self._wait.auto = AutoNext(self, db, head, bottom, self.btn_close)
        QShortcut(QKeySequence("Ctrl+Shift+Q"), self, activated=self.exitRequested.emit)

    # ---------- start / stop ----------
    def start(self, child_id, mode="alphabet", rng=random):
        self._next_timer.stop()
        self._wait.cancel()
        self.child = self.db.get_child(child_id)
        self.pace = pace_params(self.child)
        self._wait.auto.load(self.child)
        self.mode = mode if mode in MODES else "read_word"
        self.cfg = apply_step(self.db, child_id, "reading", self.mode, reading_settings(self.db, child_id))
        self.pal = p = palette_for(self.child)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            ReadingScreen {{ background:{p['bg']}; }}
            QLabel {{ color:{p['text']}; }}
            QPushButton {{ background:{p['tile']}; color:{p['text']}; border:3px solid {p['tile_border']};
                           border-radius:18px; font-size:26px; font-weight:bold; }}""")
        self.btn_close.setStyleSheet(close_button(p).styleSheet())
        style_restart(self.b_restart, p, is_low_stim(self.child))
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
        self.db.log(child_id, "session_start", {"module": "reading", "mode": self.mode})
        self._show_trial()

    def stop(self):
        self._next_timer.stop()
        self._wait.cancel()
        self.speaker.player.stop()
        if self.child and self.trials:
            if self.results or not self._logged_runs:
                self._log_run()
            self.db.log(self.child["id"], "session_end", {"module": "reading"})
        self.trials = []

    def _log_run(self):
        ok = sum(1 for r in self.results if r["ok"])
        self.db.log(self.child["id"], "reading_session", {
            "mode": self.mode, "label": MODES.get(self.mode, self.mode), "trials": len(self.results),
            "correct_first": ok, "seconds": round(time.monotonic() - self._started, 1),
            "items": self.results, "restarts": self.restarts})
        self._logged_runs += 1
        self.restarts = 0

    def restart_exercise(self):
        """v1.0: „Od nowa”. Przerwana próba nie liczy się do wyników – zapis jako restart."""
        if not self.child or not self.trials:
            return
        now = time.monotonic()
        if now - self._last_restart < MIN_GAP_S:
            return
        done = self.idx >= len(self.trials)
        started_build = bool(getattr(self, "_built", None)) and self.mode in ("build_word", "sentence")
        if not done and not self.results and not self._wrong and not started_build:
            self.say_prompt()          # nic jeszcze nie zrobione: tylko powtórz polecenie
            return
        self._last_restart = now
        self._next_timer.stop()
        self._wait.cancel()
        self.speaker.player.stop()
        if done:
            self._log_run()            # ukończona runda liczy się normalnie, potem nowa
            # nowa runda = nowe zadania, od razu na poziomie, na którym dziecko jest teraz
            self.cfg = apply_step(self.db, self.child["id"], "reading", self.mode, self.cfg)
            self.trials = make_trials(self.mode, self.cfg, self._rng)
        else:
            self.restarts += 1
            mistakes = sum(int(r["tries"]) - 1 for r in self.results) + self._wrong
            self.db.log(self.child["id"], RESTART_EVENT, restart_payload(
                "reading", MODES.get(self.mode, self.mode), len(self.results), len(self.trials),
                mistakes, now - self._started, mode=self.mode))
        self.idx = 0
        self.results = []
        self._wrong_piece = 0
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
        size = btn.property("font_px") or 40
        btn.setStyleSheet(f"font-size:{size}px; border:5px solid {color};")

    def _letter(self, l):
        return show_letter(l, self.cfg.get("case") or "both")

    def _format_word(self, txt):
        case = self.cfg.get("case") or "both"
        return txt.upper() if case == "upper" else txt

    def _add_button(self, text, i, cols, on_click, big=60):
        b = QPushButton(text)
        b.setFocusPolicy(Qt.NoFocus)
        b.setMinimumHeight(110)
        b.setStyleSheet(f"font-size:{big}px;")
        b.setProperty("font_px", big)
        if on_click:
            b.clicked.connect(on_click)
        self.grid.addWidget(b, i // cols, i % cols)
        self.buttons.append(b)
        return b

    def _picture(self, emoji, word=None, show_word=False):
        card = lookup_card(self.db, word, self.child["id"]) if word else None
        img = abs_media(card.get("image_path")) if card else None
        if img:
            pm = symbols.load_pixmap(img, size=280, grey=bool(self.pal.get("grey_images")))
            if pm is not None and not pm.isNull():
                self.picture.setPixmap(pm.scaledToHeight(min(220, pm.height()), Qt.SmoothTransformation))
                if show_word and word:
                    self.built.setText(self._format_word(word))
                    self.built.setVisible(True)
                return
        self.picture.setText(f"<span style='font-size:105px'>{emoji}</span>" +
                             (f"<br><span style='font-size:40px; font-weight:bold'>{self._format_word(word)}</span>"
                              if show_word and word else ""))

    # ---------- próby ----------
    def _show_trial(self):
        self._clear()
        self.built.setText("")
        self.picture.clear()
        self.picture.setVisible(self.mode not in ("find_letter", "read_word", "word_for_letter"))
        self.built.setVisible(self.mode in ("build_word", "sentence", "last_letter", "missing_letter"))
        self._wrong = 0
        self._locked = False
        self.dots.setText(" ".join("⭐" if r["ok"] else "●" for r in self.results) + " " +
                          " ".join("○" for _ in range(len(self.trials) - len(self.results))))
        if not self.trials:
            self.prompt.setText(tr("Brak ćwiczeń dla tych ustawień."))
            return
        t = self.trials[self.idx]
        m = self.mode
        if m == "alphabet":
            self.prompt.setText(f"<span style='font-size:120px'>{self._letter(t['target'])}</span>")
            self._picture(t["emoji"], t["word"], show_word=True)
            self._add_button(tr("Dalej ▶"), 0, 1, lambda: self._correct(None), big=32)
        elif m in ("find_letter", "first_letter"):
            if m == "find_letter":
                self.prompt.setText(tr("Znajdź literę"))
            else:
                self.prompt.setText(tr("Od jakiej litery zaczyna się to słowo?"))
                self._picture(t["emoji"], t["word"], show_word=False)
            opts = t["options"]
            cols = 2 if len(opts) == 4 else len(opts)
            for i, l in enumerate(opts):
                b = self._add_button(self._letter(l), i, cols, None)
                b.clicked.connect(lambda _=False, l=l, b=b: self._choose(l, b))
                b.setProperty("value", l)
        elif m == "pair_case":
            shown = show_letter(t["target"], t["ask_case"])
            self.prompt.setText(tr("Znajdź parę do litery"))
            self.picture.setText(f"<span style='font-size:120px; font-weight:800;'>{shown}</span>")
            opts = t["options"]
            cols = 2 if len(opts) == 4 else len(opts)
            for i, l in enumerate(opts):
                b = self._add_button(show_letter(l, t["ans_case"]), i, cols, None)
                b.clicked.connect(lambda _=False, l=l, b=b: self._choose(l, b))
                b.setProperty("value", l)
        elif m == "word_for_letter":
            self.prompt.setText(
                tr("Co zaczyna się na literę") + f"  <span style='font-size:64px'>{self._letter(t['letter'])}</span> ?"
            )
            opts = t["options"]
            cols = 2 if len(opts) == 4 else len(opts)
            for i, o in enumerate(opts):
                card = lookup_card(self.db, o["label"], self.child["id"]) or {}
                tile = CardTile({"label": o["label"], "emoji": o["emoji"], "image_path": card.get("image_path")},
                                self.pal)
                tile.show_label = False
                tile.setProperty("value", o["label"])
                tile.clicked.connect(lambda _=False, v=o["label"], tl=tile: self._choose(v, tl))
                self.grid.addWidget(tile, i // cols, i % cols)
                self.buttons.append(tile)
        elif m in ("last_letter", "missing_letter"):
            self.prompt.setText(
                tr("Jaką literą kończy się to słowo?") if m == "last_letter"
                else tr("Jakiej litery brakuje w słowie?")
            )
            self._picture(t["emoji"], t["word"], show_word=False)
            self.built.setText(self._format_word(t["masked"]))
            opts = t["options"]
            cols = 2 if len(opts) == 4 else len(opts)
            for i, l in enumerate(opts):
                b = self._add_button(self._letter(l), i, cols, None)
                b.clicked.connect(lambda _=False, l=l, b=b: self._choose(l, b))
                b.setProperty("value", l)
        elif m == "letter_order":
            self.prompt.setText(tr("Jaka litera jedzie w pociągu?"))
            wagons = []
            border = self.pal["accent"] if not is_low_stim(self.child) else self.pal["tile_border"]
            for ch in t["train"]:
                disp = "❓" if ch == "?" else self._letter(ch)
                bcol = border if ch == "?" else self.pal["tile_border"]
                wagons.append(
                    f"<span style='display:inline-block; padding:10px 22px; border:4px solid {bcol}; "
                    f"border-radius:16px; background:{self.pal['tile']}; font-size:58px; font-weight:800;'>"
                    f"{disp}</span>"
                )
            self.picture.setText("<span style='font-size:56px'>🚂</span> &nbsp; " + " &nbsp; ➜ &nbsp; ".join(wagons))
            opts = t["options"]
            cols = 2 if len(opts) == 4 else len(opts)
            for i, l in enumerate(opts):
                b = self._add_button(self._letter(l), i, cols, None)
                b.clicked.connect(lambda _=False, l=l, b=b: self._choose(l, b))
                b.setProperty("value", l)
        elif m == "vowel_consonant":
            self.prompt.setText(tr("Samogłoska czy spółgłoska?"))
            self.picture.setText(f"<span style='font-size:125px; font-weight:800;'>{self._letter(t['letter'])}</span>")
            low = is_low_stim(self.child)
            labels = {
                "vowel": ("◯  " if low else "🔴  ") + tr("Samogłoska"),
                "consonant": ("◻  " if low else "🔵  ") + tr("Spółgłoska"),
            }
            for i, key in enumerate(t["options"]):
                b = self._add_button(labels[key], i, 2, None, big=38)
                b.clicked.connect(lambda _=False, k=key, b=b: self._choose(k, b))
                b.setProperty("value", key)
        elif m == "read_word":
            self.prompt.setText(f"<span style='font-size:64px'>{t['target']}</span>")
            opts = t["options"]
            cols = 2 if len(opts) == 4 else len(opts)
            for i, o in enumerate(opts):
                card = lookup_card(self.db, o["label"], self.child["id"]) or {}
                tile = CardTile({"label": o["label"], "emoji": o["emoji"], "image_path": card.get("image_path")},
                                self.pal)
                tile.show_label = False
                tile.setProperty("value", o["label"])
                tile.clicked.connect(lambda _=False, v=o["label"], tl=tile: self._choose(v, tl))
                self.grid.addWidget(tile, i // cols, i % cols)
                self.buttons.append(tile)
        elif m in ("build_word", "sentence"):
            self.prompt.setText(tr("Złóż słowo") if m == "build_word" else tr("Ułóż zdanie"))
            self._picture(t["emoji"], t["target"] if m == "build_word" else None)
            self._pos = 0
            self._built = []
            parts = t["shuffled"]
            cols = min(len(parts), 4)
            for i, part in enumerate(parts):
                b = self._add_button(part, i, cols, None, big=44 if m == "build_word" else 34)
                b.clicked.connect(lambda _=False, v=part, b=b: self._piece(v, b))
                b.setProperty("value", part)
            self._update_built()
        self.say_prompt()

    def say_prompt(self):
        if not self.trials or self.idx >= len(self.trials):
            return
        t = self.trials[self.idx]
        m = self.mode
        if m == "alphabet":
            self._say(f"{t['target']}. {t['word']}" if self.cfg.get("say_word", True) else t["target"])
        elif m == "find_letter":
            # v1.0: „Znajdź literę…” – cisza (tempo dziecka) – „A”: czas, żeby się wsłuchać
            self.speaker.speak_cards([{"label": tr("Znajdź literę")}, {"label": t["target"]}], self.rate,
                                     prefer_caregiver=False, gap_ms=int(self.pace["pre_ms"]))
        elif m == "pair_case":
            self.speaker.speak_cards([{"label": tr("Znajdź parę do litery")}, {"label": t["target"]}], self.rate,
                                     prefer_caregiver=False, gap_ms=int(self.pace["pre_ms"]))
        elif m in ("first_letter", "last_letter", "missing_letter"):
            self._say(t["word"])
        elif m == "word_for_letter":
            self.speaker.speak_cards([{"label": tr("Co zaczyna się na literę")}, {"label": t["letter"]}], self.rate,
                                     prefer_caregiver=False, gap_ms=int(self.pace["pre_ms"]))
        elif m == "letter_order":
            known = [ch for ch in t["train"] if ch != "?"]
            self.speaker.speak_cards([{"label": tr("Jaka litera jedzie w pociągu?")}] + [{"label": c} for c in known],
                                     self.rate, prefer_caregiver=False, gap_ms=350)
        elif m == "vowel_consonant":
            self.speaker.speak_cards([{"label": tr("Samogłoska czy spółgłoska?")}, {"label": t["letter"]}],
                                     self.rate, prefer_caregiver=False, gap_ms=int(self.pace["pre_ms"]))
        elif m == "read_word":
            self._say(tr("Przeczytaj i pokaż obrazek"))
        elif m == "build_word":
            self._say(t["target"])
        elif m == "sentence":
            self._say(tr("Ułóż zdanie"))

    def _hint(self, value):
        for b in self.buttons:
            if b.isEnabled() and b.property("value") == value:
                if isinstance(b, CardTile):
                    b.highlight = self.pal["accent"]
                    b.update()
                else:
                    self._mark(b, self.pal["accent"])
                return

    def _spoken_on_correct(self, t):
        m = self.mode
        if m in ("first_letter", "last_letter", "missing_letter"):
            return t["word"]
        if m in ("read_word", "word_for_letter"):
            return t["target"]
        if m == "pair_case":
            return f"{t['target']} – {t['word']}" if self.cfg.get("say_word", True) else t["target"]
        if m == "letter_order":
            return ", ".join(t["seq"])
        if m == "vowel_consonant":
            kind = tr("Samogłoska") if t["target"] == "vowel" else tr("Spółgłoska")
            return f"{t['letter']} – {kind}"
        return None

    def _choose(self, value, btn):
        if self._locked:
            return
        t = self.trials[self.idx]
        if value == t["target"]:
            if isinstance(btn, CardTile):
                btn.highlight = self._ok_color()
                btn.update()
            else:
                self._mark(btn, self._ok_color())
            if self.mode in ("last_letter", "missing_letter"):
                self.built.setText(self._format_word(t["word"]))
            self._correct(self._spoken_on_correct(t))
        else:
            self._wrong += 1
            if self._wrong >= 2:
                self._hint(t["target"])
            self.say_prompt()

    def _update_built(self):
        t = self.trials[self.idx]
        sep = "" if self.mode == "build_word" else " "
        rest = ["_" * max(2, len(p)) for p in t["parts"][len(self._built):]]
        if self.mode == "sentence" and i18n.current() == "zh":
            sep = ""
        self.built.setText(sep.join(self._built + rest))

    def _piece(self, value, btn):
        if self._locked:
            return
        t = self.trials[self.idx]
        want = t["parts"][len(self._built)]
        if value == want:
            btn.setEnabled(False)
            self._mark(btn, self._ok_color())
            self._built.append(value)
            self._wrong_piece = 0
            self._update_built()
            if len(self._built) == len(t["parts"]):
                self._correct(t["target"])     # lektor czyta cały wyraz (bez ucinania ostatniej sylaby)
            else:
                self._say(value)
        else:
            self._wrong += 1
            self._wrong_piece = getattr(self, "_wrong_piece", 0) + 1
            if self._wrong_piece >= 2:
                self._hint(want)

    def _correct(self, say):
        self._locked = True
        t = self.trials[self.idx]
        self.results.append({"target": t["target"], "ok": self._wrong == 0, "tries": self._wrong + 1})
        if say:
            praise = tr("Brawo!") + " " if self.child.get("praise") else ""
            self._say(praise + say.rstrip("."))
            # v1.0: lektor czyta do końca, potem pauza z tempa dziecka, potem następne zadanie
            self._wait.then(self._next, self.pace["post_ms"])
        else:
            self._next_timer.start(200)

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
        # v1.1: wspólna miara postępów. „results” rośnie tylko przy poprawnej odpowiedzi,
        # więc próbami są wszystkie zadania, a trafieniami te rozwiązane za pierwszym razem.
        log_screen(self.db, self.child, f"read:{self.mode}", len(self.trials), ok,
                   {"mode": self.mode, "choices": int(self.cfg.get("choices") or 3)})
        after_run(self.db, self.child, "reading", self.mode)
        self.dots.setText(" ".join("⭐" if r["ok"] else "●" for r in self.results))
        self.prompt.setText(tr("Wygrana!") + " 👏 😊 👏 · " + tr("Koniec ćwiczenia") + f" ({ok}/{len(self.results)})")
        self.picture.setText("<div style='font-size:80px;'>👏 😊 👏</div>")
        self.built.setText(f"<div style='font-size:48px; font-weight:800;'>{tr('Wygrana! Brawo!')}</div>"
                           f"<div style='font-size:26px; opacity:0.85;'>{tr('Koniec ćwiczenia')} ({ok}/{len(self.results)})</div>")
        if self.child.get("praise"):
            self._say(tr("Brawo! Wygrana! Udało się!"))
        self.finished.emit()
