"""Ekran ćwiczenia rozumienia w Trybie Dziecka.

Lektor mówi polecenie („Pokaż, gdzie jest piłka”), dziecko dotyka jednej z 2–4 kart.
Uczenie bezbłędne: przy złym wyborze NIE ma dźwięku błędu – lektor powtarza polecenie,
a po drugiej pomyłce właściwa karta zostaje łagodnie podświetlona. Liczy się wynik
„za pierwszym razem” (do dziennika i raportu).
"""
import random
import time

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ...config import is_low_stim, pace_params, palette_for
from ...exercise_log import log_screen
from ...progression import after_run, apply_step
from ...ui.auto_next import AutoNext
from ...ui.pacing import SpeechWaiter
from ...ui.restart import MIN_GAP_S, RESTART_EVENT, restart_button, restart_payload, style_restart
from ...ui.widgets import CardTile, close_button
from ... import polish
from ...i18n import current, tr
from .data import DEFAULT_COMP, PROMPTS, all_pairs, make_pair_trials, make_show_trials

MODES = {"show": "👉 Pokaż, gdzie jest…", "pairs": "👂 Pary minimalne"}


def comp_settings(db, child_id):
    data = dict(DEFAULT_COMP)
    data.update(db.get_json(f"comp:{child_id}", {}) or {})
    return data


def lookup_card(db, label, child_id):
    """Karta ze słownika o tej samej nazwie (dla zdjęcia/piktogramu i nagrania opiekuna)."""
    r = db.conn.execute("SELECT * FROM cards WHERE lower(label)=lower(?) AND (child_id IS NULL OR child_id=?) "
                        "AND active=1 ORDER BY child_id IS NULL, image_path IS NULL, id LIMIT 1",
                        (label, child_id)).fetchone()
    return dict(r) if r else None


class ComprehensionScreen(QWidget):
    exitRequested = Signal()
    finished = Signal()

    def __init__(self, db, speaker, parent=None):
        super().__init__(parent)
        self.db = db
        self.speaker = speaker
        self.child = None
        self.trials = []
        self.tiles = []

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
        self.extra_head = QHBoxLayout()   # miejsce na przycisk „Wróć do planu”
        head.addLayout(self.extra_head)
        head.addWidget(self.btn_close)
        root.addLayout(head)

        self.prompt = QLabel()
        self.prompt.setAlignment(Qt.AlignCenter)
        self.prompt.setStyleSheet("font-size:34px; font-weight:bold;")
        root.addWidget(self.prompt)
        self.grid_host = QWidget()
        self.grid = QGridLayout(self.grid_host)
        self.grid.setSpacing(24)
        root.addWidget(self.grid_host, 1)
        self.b_again = QPushButton(tr("🔊  Posłuchaj jeszcze raz"))
        self.b_again.setFocusPolicy(Qt.NoFocus)
        self.b_again.setMinimumHeight(80)
        self.b_again.clicked.connect(self.say_prompt)
        # v1.0: „Od nowa” – dziecko samo zaczyna ćwiczenie od początku (bez PIN-u, bez komunikatu o błędzie)
        self.b_restart = restart_button(height=80)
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
    def start(self, child_id, mode="show", rng=random):
        self._next_timer.stop()
        self._wait.cancel()
        self.child = self.db.get_child(child_id)
        self.pace = pace_params(self.child)
        self._wait.auto.load(self.child)
        self.mode = mode
        self.cfg = apply_step(self.db, child_id, "comp", self.mode, comp_settings(self.db, child_id))
        self.pal = palette_for(self.child)
        p = self.pal
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            ComprehensionScreen {{ background:{p['bg']}; }}
            QLabel {{ color:{p['text']}; }}
            QPushButton {{ background:{p['tile']}; color:{p['text']}; border:3px solid {p['tile_border']};
                           border-radius:18px; font-size:26px; font-weight:bold; }}""")
        self.btn_close.setStyleSheet(close_button(p).styleSheet())
        style_restart(self.b_restart, p, is_low_stim(self.child))
        self.title.setText(tr(MODES.get(mode, "")))
        self._rng = rng
        self.trials = self._build_trials(self._rng)
        self.idx = 0
        self.results = []
        self._wrong = 0
        self.restarts = 0
        self._logged_runs = 0
        self._last_restart = 0.0
        self.b_restart.setVisible(bool(self.trials))
        self._started = time.monotonic()
        self.db.log(child_id, "session_start", {"module": "comprehension", "mode": mode})
        if not self.trials:
            self.prompt.setText(tr("Za mało kart do ćwiczenia. Dodaj karty w Panelu Opiekuna."))
            return
        self._show_trial()

    def _build_trials(self, rng):
        cid = self.child["id"]
        n = int(self.cfg.get("trials") or 8)
        if self.mode == "pairs":
            custom = self.db.get_json("comp_pairs", []) or []
            pairs = all_pairs(custom)
            enabled = self.cfg.get("pairs")
            if enabled:
                pairs = [p for p in pairs if f"{p['a']['label']}|{p['b']['label']}" in enabled] or pairs
            trials = make_pair_trials(pairs, n, rng)
            for t in trials:  # obrazki z kart o tej samej nazwie
                t["options"] = [self._as_card(o) for o in t["options"]]
                t["target"] = next(o for o in t["options"] if o["label"] == t["target"]["label"])
            return trials
        cats = set(self.cfg.get("categories") or [])
        flt = self.db.child_card_filter(self.child)
        pool = []
        for c in self.db.list_categories():
            if cats and c["name"] not in cats:
                continue
            for card in self.db.list_cards(c["id"], cid, **flt):
                if self.cfg.get("only_images") and not card.get("image_path"):
                    continue
                pool.append(card)
        return make_show_trials(pool, n, int(self.cfg.get("choices") or 3), rng)

    def _as_card(self, opt):
        card = lookup_card(self.db, opt["label"], self.child["id"])
        out = {"label": opt["label"], "emoji": opt.get("emoji") or "⬜", "image_path": opt.get("image_path")}
        if card:
            out["image_path"] = out["image_path"] or card.get("image_path")
            out["audio_path"] = card.get("audio_path")
        return out

    def stop(self):
        self._next_timer.stop()
        self._wait.cancel()
        self.speaker.player.stop()
        if self.child and self.trials:
            if self.results or not self._logged_runs:
                self._log_run()
            self.db.log(self.child["id"], "session_end", {"module": "comprehension"})
        self.trials = []

    def _log_run(self):
        ok = sum(1 for r in self.results if r["ok"])
        self.db.log(self.child["id"], "comp_session", {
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
        if not done and not self.results and not self._wrong:
            self.say_prompt()          # nic jeszcze nie zrobione: tylko powtórz polecenie
            return
        self._last_restart = now
        self._next_timer.stop()
        self._wait.cancel()
        self.speaker.player.stop()
        if done:
            self._log_run()            # ukończona runda liczy się normalnie, potem nowa
            # nowa runda = nowe zadania, od razu na poziomie, na którym dziecko jest teraz
            self.cfg = apply_step(self.db, self.child["id"], "comp", self.mode, self.cfg)
            self.trials = self._build_trials(self._rng)
        else:
            self.restarts += 1
            mistakes = sum(int(r["tries"]) - 1 for r in self.results) + self._wrong
            self.db.log(self.child["id"], RESTART_EVENT, restart_payload(
                "comprehension", MODES.get(self.mode, self.mode), len(self.results), len(self.trials),
                mistakes, now - self._started, mode=self.mode))
        self.idx = 0
        self.results = []
        self._started = now
        self._show_trial()

    # ---------- próby ----------
    def _prompt_text(self, label):
        key = "show" if self.mode == "pairs" else (self.cfg.get("prompt") or "show")
        text = tr(PROMPTS.get(key, PROMPTS["show"]))
        if current() == "pl" and polish.is_plural_label(label):
            text = text.replace("jest {}", "są {}")      # „gdzie są buty”, nie „gdzie jest buty”
        return text.format(label)

    def _show_trial(self):
        while self.grid.count():
            w = self.grid.takeAt(0).widget()
            if w:
                w.setParent(None)
        t = self.trials[self.idx]
        self._wrong = 0
        self._locked = False
        opts = t["options"]
        cols = 2 if len(opts) == 4 else len(opts)
        self.tiles = []
        for i, card in enumerate(opts):
            tile = CardTile(card, self.pal)
            tile.show_label = bool(self.cfg.get("show_labels"))
            tile.clicked.connect(lambda _=False, c=card, tl=tile: self._tap(c, tl))
            self.grid.addWidget(tile, i // cols, i % cols)
            self.tiles.append(tile)
        for c in range(4):
            self.grid.setColumnStretch(c, 1 if c < cols else 0)
        self.dots.setText(" ".join("⭐" if r["ok"] else "●" for r in self.results) +
                          " " + " ".join("○" for _ in range(len(self.trials) - len(self.results))))
        self.prompt.setText(self._prompt_text(t["target"]["label"]).replace(t["target"]["label"], "…")
                            if not self.cfg.get("show_labels") else self._prompt_text(t["target"]["label"]))
        self.say_prompt()

    def say_prompt(self):
        if not self.trials or self.idx >= len(self.trials):
            return
        t = self.trials[self.idx]
        text = self._prompt_text(t["target"]["label"])
        rate = float(self.child.get("speech_rate") or 1.0)
        rec = t["target"].get("audio_path")
        if rec and self.child.get("prefer_caregiver_voice") and text != t["target"]["label"]:
            # polecenie lektorem, samo słowo głosem opiekuna
            lead = text.replace(t["target"]["label"], "").strip(" ?,")
            self.speaker.speak_cards([{"label": lead}, t["target"]], rate, prefer_caregiver=True, gap_ms=120)
        else:
            self.speaker.speak_cards([{"label": text, "audio_path": rec if text == t["target"]["label"] else None}],
                                     rate, prefer_caregiver=bool(self.child.get("prefer_caregiver_voice")))

    def _tap(self, card, tile):
        if self._locked:
            return
        t = self.trials[self.idx]
        if card["label"] == t["target"]["label"]:
            self._locked = True
            first = self._wrong == 0
            self.results.append({"target": card["label"], "ok": first, "tries": self._wrong + 1,
                                 "contrast": t.get("contrast", "")})
            tile.highlight = "#2ECC71" if not is_low_stim(self.child) else "#7D9483"
            tile.update()
            self.prompt.setText(("⭐ " + tr("Brawo!") + " " if self.child.get("praise") else "⭐ ") + card["label"])
            self.speaker.speak_cards([card], float(self.child.get("speech_rate") or 1.0),
                                     bool(self.child.get("prefer_caregiver_voice")))
            self._wait.then(self._next, self.pace["post_ms"])   # v1.0: bez ucinania lektora
        else:
            # bez dźwięku błędu: powtórz polecenie, po 2. pomyłce podpowiedz właściwą kartę
            self._wrong += 1
            if self._wrong >= 2:
                for tl in self.tiles:
                    if tl.card["label"] == t["target"]["label"]:
                        tl.highlight = self.pal["accent"]
                        tl.update()
            self.say_prompt()

    def _next(self):
        if not self.trials:
            return
        self.idx += 1
        if self.idx >= len(self.trials):
            self._finish()
        else:
            self._show_trial()

    def _finish(self):
        while self.grid.count():
            w = self.grid.takeAt(0).widget()
            if w:
                w.setParent(None)
        ok = sum(1 for r in self.results if r["ok"])
        # v1.1: wspólna miara postępów. „results” rośnie tylko przy poprawnej odpowiedzi,
        # więc próbami są wszystkie zadania, a trafieniami te rozwiązane za pierwszym razem.
        log_screen(self.db, self.child, f"comp:{self.mode}", len(self.trials), ok,
                   {"mode": self.mode, "choices": int(self.cfg.get("choices") or 3)})
        after_run(self.db, self.child, "comp", self.mode)
        self.dots.setText(" ".join("⭐" if r["ok"] else "●" for r in self.results))
        self.prompt.setText(tr("Wygrana! Brawo!") + " 👏 😊 👏 · " + tr("Koniec ćwiczenia") + f" ({ok}/{len(self.results)})")
        p = self.pal
        win_card = QWidget()
        win_lay = QVBoxLayout(win_card)
        win_lay.setAlignment(Qt.AlignCenter)
        win_lay.setSpacing(14)
        lbl_icons = QLabel("👏  😊  👏")
        lbl_icons.setAlignment(Qt.AlignCenter)
        lbl_icons.setStyleSheet("font-size:80px;")
        lbl_title = QLabel(tr("Wygrana! Brawo!"))
        lbl_title.setAlignment(Qt.AlignCenter)
        lbl_title.setStyleSheet(f"font-size:52px; font-weight:800; color:{p['text']};")
        lbl_sub = QLabel(tr("Koniec ćwiczenia") + f" ({ok}/{len(self.results)})")
        lbl_sub.setAlignment(Qt.AlignCenter)
        lbl_sub.setStyleSheet(f"font-size:28px; color:{p['text']}; opacity:0.85;")
        win_lay.addWidget(lbl_icons)
        win_lay.addWidget(lbl_title)
        win_lay.addWidget(lbl_sub)
        self.grid.addWidget(win_card, 0, 0, 1, 1, Qt.AlignCenter)
        if self.child.get("praise"):
            self.speaker.speak_text(tr("Brawo! Wygrana! Udało się!"), float(self.child.get("speech_rate") or 1.0))
        self.finished.emit()
