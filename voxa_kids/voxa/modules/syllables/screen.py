"""Ekran lekcji sylabowej w Trybie Dziecka.

Rytm każdego elementu: wzór (lektor/głos opiekuna, wolno, sylaba po sylabie)
→ „Twoja kolej” (mikrofon czeka na DOWOLNY dźwięk, nie ocenia poprawności)
→ gwiazdka i następny element. Bez mikrofonu dziecko lub opiekun klika „Dalej”.
"""
import time

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QProgressBar, QPushButton, QSizePolicy,
                               QVBoxLayout, QWidget)

from ...config import is_low_stim, pace_params, palette_for, voice_games_allowed
from ...i18n import tr
from ...ui.restart import MIN_GAP_S, RESTART_EVENT, restart_button, restart_payload, style_restart
from ...ui.widgets import close_button
from ..biofeedback.analyzer import MicStream, VoiceAnalyzer
from ..biofeedback.screen import DEFAULT_BIO
from .data import hint_for, mouth_for, parts, spoken
from .mouth import MouthWidget

SYL_COLORS = ["#D62839", "#1D6FB8", "#2A9D3F", "#E07A00"]
SYL_COLORS_LOW = ["#4F5D56", "#6F7F76"]
LISTEN_TIMEOUT = 10.0


class LessonScreen(QWidget):
    exitRequested = Signal()

    def __init__(self, db, speaker, parent=None):
        super().__init__(parent)
        self.db = db
        self.speaker = speaker
        self.mic = None
        self.analyzer = None

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 10, 16, 14)
        head = QHBoxLayout()
        self.title = QLabel()
        self.title.setStyleSheet("font-size:22px; font-weight:bold;")
        self.dots = QLabel()
        self.dots.setStyleSheet("font-size:22px;")
        self.btn_close = close_button()
        self.btn_close.clicked.connect(self.exitRequested.emit)
        self.mic_badge = QLabel("🎤 " + tr("Mikrofon aktywny"))
        self.mic_badge.setStyleSheet(
            "background:#FDE7C2; color:#8C3B0C; border:1px solid #F28C38; "
            "border-radius:10px; padding:3px 10px; font-size:13px; font-weight:bold;"
        )
        self.mic_badge.hide()
        head.addWidget(self.title)
        head.addSpacing(20)
        head.addWidget(self.dots, 1)
        head.addWidget(self.mic_badge)
        head.addSpacing(8)
        head.addWidget(self.btn_close)
        root.addLayout(head)

        mid = QHBoxLayout()
        self.mouth = MouthWidget()
        self.mouth.setFixedSize(300, 300)
        left = QVBoxLayout()
        left.addStretch(1)
        left.addWidget(self.mouth, 0, Qt.AlignCenter)
        self.hint = QLabel()
        self.hint.setAlignment(Qt.AlignCenter)
        self.hint.setWordWrap(True)
        self.hint.setFixedWidth(300)
        self.hint.setStyleSheet("font-size:20px;")
        left.addWidget(self.hint)
        left.addStretch(1)
        mid.addLayout(left)
        self.word = QLabel()
        self.word.setAlignment(Qt.AlignCenter)
        self.word.setWordWrap(True)
        self.word.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.word.setTextFormat(Qt.RichText)
        mid.addWidget(self.word, 1)
        root.addLayout(mid, 1)

        self.prompt = QLabel()
        self.prompt.setAlignment(Qt.AlignCenter)
        self.prompt.setStyleSheet("font-size:30px; font-weight:bold;")
        root.addWidget(self.prompt)
        self.meter = QProgressBar()
        self.meter.setRange(0, 100)
        self.meter.setTextVisible(False)
        self.meter.setFixedHeight(16)
        root.addWidget(self.meter)

        nav = QHBoxLayout()
        self.b_prev = self._btn("◀", self.prev)
        self.b_again = self._btn("🔊  " + tr("Jeszcze raz"), self.play_model)
        self.b_next = self._btn(tr("Dalej") + "  ▶", self.next)
        self.b_prev.setFixedWidth(120)
        # v1.0: „Od nowa” – dziecko samo zaczyna lekcję od pierwszego elementu
        self.b_restart = restart_button(height=90)
        self.b_restart.clicked.connect(self.restart_exercise)
        nav.addWidget(self.b_prev)
        nav.addWidget(self.b_again, 1)
        nav.addWidget(self.b_next, 1)
        nav.addWidget(self.b_restart)
        root.addLayout(nav)

        self.timer = QTimer(self, interval=40)
        self.timer.timeout.connect(self._tick)
        QShortcut(QKeySequence("Ctrl+Shift+Q"), self, activated=self.exitRequested.emit)

    def _btn(self, text, fn):
        b = QPushButton(text)
        b.setFocusPolicy(Qt.NoFocus)
        b.setMinimumHeight(90)
        b.clicked.connect(fn)
        return b

    # ---------- start / stop ----------
    def start(self, child_id, lesson_id):
        self.child = self.db.get_child(child_id)
        self.lesson = self.db.get_lesson(lesson_id)
        self.items = self.lesson["items"] or [{"display": "a"}]
        self.low = is_low_stim(self.child)
        self.pace = pace_params(self.child)
        self.pal = palette_for(self.child)
        p = self.pal
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            LessonScreen {{ background:{p['bg']}; }}
            QLabel {{ color:{p['text']}; }}
            QPushButton {{ background:{p['tile']}; color:{p['text']}; border:3px solid {p['tile_border']};
                           border-radius:18px; font-size:28px; font-weight:bold; }}
            QPushButton:pressed {{ background:{p['bar']}; }}
            QProgressBar {{ border:none; background:rgba(0,0,0,0.06); border-radius:8px; }}
            QProgressBar::chunk {{ background:{p['accent']}; border-radius:8px; }}""")
        self.btn_close.setStyleSheet(close_button(p).styleSheet())
        self.mouth.low_stim = self.low
        style_restart(self.b_restart, p, self.low)
        self.title.setText(f"🔤 {tr(self.lesson['name'])}")
        self.idx = 0
        self.stars = 0
        self.sounds = 0
        self.finished = False
        self.restarts = 0
        self._logged_runs = 0
        self._last_restart = 0.0
        bio = self.db.get_bio(child_id, DEFAULT_BIO)
        self.analyzer = VoiceAnalyzer(sensitivity_db=float(bio["sensitivity_db"]))
        self.mic = MicStream(self.analyzer)
        # v0.6: gdy gry głosowe są zablokowane, lekcja idzie bez mikrofonu (tylko lektor i obraz ust)
        self.has_mic = voice_games_allowed(self.child) and (not bio.get("demo")) and self.mic.start()
        self.meter.setVisible(self.has_mic)
        self.mic_badge.setVisible(self.has_mic)
        self._started = time.monotonic()
        self.db.log(child_id, "session_start", {"module": "syllables", "lesson": self.lesson["name"]})
        if self.has_mic:
            self.analyzer.start_calibration(1.0)
            self.phase, self.phase_t = "calibrate", 0.0
            self._show_item(play=False)
            self.prompt.setText(tr("Chwila ciszy…"))
        else:
            self._show_item()
        self._last = time.monotonic()
        self.timer.start()

    def stop(self):
        self.timer.stop()
        self.mic_badge.hide()
        if self.mic:
            self.mic.stop()
        self.speaker.player.stop()
        if getattr(self, "lesson", None):
            if not self._logged_runs or self.idx > 0 or self.stars or self.finished:
                self._log_run()
            self.db.log(self.child["id"], "session_end", {"module": "syllables"})
            self.lesson = None

    def _log_run(self):
        self.db.lesson_run(self.child["id"], self.lesson["id"])
        self.db.log(self.child["id"], "lesson_session", {
            "lesson_id": self.lesson["id"], "label": self.lesson["name"],
            "items": len(self.items), "reached": self.idx + (1 if self.finished else 0),
            "stars": self.stars, "sounds": self.sounds, "finished": self.finished,
            "seconds": round(time.monotonic() - self._started, 1), "restarts": self.restarts})
        self._logged_runs += 1
        self.restarts = 0

    def restart_exercise(self):
        """v1.0: „Od nowa”. Przerwana lekcja nie liczy się jako nieukończona – zapis jako restart."""
        if not getattr(self, "lesson", None) or getattr(self, "phase", "") == "calibrate":
            return
        now = time.monotonic()
        if now - self._last_restart < MIN_GAP_S:
            return
        if not self.finished and self.idx == 0 and not self.stars:
            self.play_model()          # nic jeszcze nie zrobione: tylko powtórz wzór
            return
        self._last_restart = now
        if self.finished:
            self._log_run()            # ukończona lekcja liczy się normalnie, potem nowa
        else:
            self.restarts += 1
            self.db.log(self.child["id"], RESTART_EVENT, restart_payload(
                "syllables", self.lesson["name"], self.idx, len(self.items), 0, now - self._started,
                lesson_id=self.lesson["id"]))
        self.speaker.player.stop()
        self.stars = 0
        self.sounds = 0
        self._started = now
        self.restart()

    # ---------- elementy ----------
    def _rate(self):
        return float(self.child.get("speech_rate") or 1.0) * 0.85

    def _render_word(self, item, done=False):
        d = item["display"]
        cols = SYL_COLORS_LOW if self.low else SYL_COLORS
        if " " in d:  # zdanie: każde słowo osobno, sylaby w słowie kolorami
            words = d.split()
            size = 72 if len(d) < 18 else 56
        else:
            words = [d]
            size = 150 if len(d.replace("-", "")) <= 4 else 110
        html = []
        for w in words:
            segs = [s for s in w.split("-") if s]
            html.append("".join(f"<span style='color:{cols[i % len(cols)]}'>{s}</span>"
                                for i, s in enumerate(segs)))
        sep = "<span style='color:#bbb'>&nbsp;</span>"
        star = " ⭐" if done else ""
        self.word.setText(f"<div style='font-size:{size}px; font-weight:800; letter-spacing:4px;'>"
                          f"{sep.join(html)}{star}</div>")

    def _show_item(self, play=True):
        item = self.items[self.idx]
        self._render_word(item)
        v = mouth_for(item.get("say") or item["display"])
        first = item["display"].lower().lstrip()[:1]
        self.mouth.set_vowel(v, closed_start=first in ("p", "b", "m"))
        self.hint.setText(hint_for(item["display"]))
        n = len(self.items)
        on, off = ("●", "○")
        self.dots.setText(" ".join(("⭐" if i < self.idx else on if i == self.idx else off) for i in range(n)))
        self.b_prev.setEnabled(self.idx > 0)
        if play:
            self.play_model()

    def play_model(self):
        if self.finished:
            self.restart()
            return
        item = self.items[self.idx]
        from ...speaker import abs_media
        rec = abs_media(item.get("audio"))
        if rec:
            self.speaker.play_file(rec)
        else:
            ps = parts(item["display"])
            seq = [{"label": p} for p in ps] if len(ps) > 1 else []
            seq.append({"label": spoken(item)})
            self.speaker.speak_cards(seq, self._rate(), prefer_caregiver=False, gap_ms=450)
        self.phase, self.phase_t = "model", 0.0
        self.prompt.setText("👂 " + tr("Posłuchaj…"))
        self.mouth.talk = 0.0

    def next(self):
        if self.finished:
            return
        if self.idx < len(self.items) - 1:
            self.idx += 1
            self._show_item()
        else:
            self._finish()

    def prev(self):
        if self.idx > 0 and not self.finished:
            self.idx -= 1
            self._show_item()

    def restart(self):
        self.finished = False
        self.idx = 0
        self.b_next.setEnabled(True)
        self.b_again.setText("🔊  " + tr("Jeszcze raz"))
        self._show_item()

    def _finish(self):
        self.finished = True
        self.phase = "end"
        self.speaker.player.stop()
        self.dots.setText(" ".join("⭐" for _ in self.items))
        self.word.setText(f"<div style='font-size:80px; margin-bottom:8px;'>👏 😊 👏</div>"
                          f"<div style='font-size:56px; font-weight:800;'>{tr('Wygrana! Brawo!')}</div>"
                          f"<div style='font-size:32px; opacity:0.85;'>{tr('Lekcja skończona')}</div>")
        self.prompt.setText(tr("Wygrana!") + " 👏 😊 👏")
        self.hint.setText("")
        self.b_next.setEnabled(False)
        self.b_again.setText("🔁  " + tr("Jeszcze raz cała lekcja"))
        if self.child.get("praise"):
            self.speaker.speak_text(tr("Brawo! Wygrana! Udało się!"), float(self.child["speech_rate"]))

    # ---------- pętla ----------
    def _tick(self):
        now = time.monotonic()
        dt = min(0.1, now - self._last)
        self._last = now
        self.phase_t += dt if hasattr(self, "phase_t") else 0
        st = self.mic.snapshot() if self.has_mic else None
        if st:
            self.meter.setValue(int(st.level * 100))

        if self.phase == "calibrate":
            if st and not st.calibrating:
                self._show_item()
            return
        if self.phase == "model":
            busy = self.speaker.busy
            if busy and not self.low and self.child.get("animations"):
                self.mouth.talk = (self.mouth.talk + dt * 2.2) % 1.0
                self.mouth.update()
            if not busy and self.phase_t > 0.3:
                self.mouth.talk = 0.0
                self.mouth.update()
                if self.has_mic:
                    self.phase, self.phase_t = "listen_wait", 0.0
                else:
                    self.phase = "idle"
                    self.prompt.setText(tr("Twoja kolej! Potem „Dalej”."))
            return
        if self.phase == "listen_wait":
            # chwila na wygaszenie echa lektora, czekamy aż mikrofon „ucichnie”
            if self.phase_t > 0.4 and st and not st.active:
                self.phase, self.phase_t = "listen", 0.0
                self.prompt.setText("🎤 " + tr("Twoja kolej!"))
            return
        if self.phase == "listen":
            got = st and any(e[0] == "onset" or (e[0] == "end" and e[2] >= 0.12) for e in st.events)
            if got:
                self.sounds += 1
                self.stars += 1
                self._render_word(self.items[self.idx], done=True)
                self.prompt.setText("⭐ " + tr("Super!") if self.child.get("praise") else "⭐")
                self.phase, self.phase_t = "reward", 0.0
            elif self.phase_t > LISTEN_TIMEOUT:
                self.prompt.setText("🔊 " + tr("Posłuchaj jeszcze raz albo kliknij „Dalej”"))
                self.phase = "idle"
            return
        if self.phase == "reward" and self.phase_t > 1.0 + self.pace["post_ms"] / 1000:
            self.next()
