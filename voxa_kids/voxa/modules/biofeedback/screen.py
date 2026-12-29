"""Ekran gry biofeedbacku w Trybie Dziecka: mikrofon → analizator → gra."""
import time

import numpy as np
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QProgressBar, QPushButton, QVBoxLayout,
                               QWidget)

from ...config import CALM_PREFIX, is_calm_exercise, is_low_stim, palette_for, voice_games_allowed
from ...i18n import tr
from ...ui.restart import MIN_GAP_S, RESTART_EVENT, announce_restart, restart_button, restart_payload, style_restart
from ...ui.widgets import close_button
from .analyzer import FRAME, SR, MicStream, VoiceAnalyzer, VoiceState
from .catalog import GAME_CLASSES, GAMES, help_html
from .games_extra import stop_audio

DEFAULT_BIO = {"sensitivity_db": 10.0, "balloon_goal_s": 3.0, "frog_leaves": 6,
               "wake_need_s": 1.5, "demo": False,
               # DSP v2
               "pitch_low_hz": 200.0, "pitch_high_hz": 450.0, "snake_need_s": 2.5, "blow_need_s": 2.0,
               # v0.5
               "mouse_lo": 0.12, "mouse_hi": 0.60, "mouse_need_s": 5.0,
               "parrot_pause_s": 0.8, "parrot_funny": True, "parrot_max_s": 4.0,
               "train_need_s": 3.0, "train_wait_s": 2.5, "train_stations": 4,
               "fog_need_s": 4.0, "wood_level": 1, "rainbow_span": 0.35,
               # v0.6.1: Usypianie zwierzaka
               "sleep_pet": "bear", "breath_pace": "kid", "breath_need": 5, "breath_loud": 0.65,
               "breath_mode": "mouth"}

PRAISE = ["Wygrana! Brawo!", "Super!", "Ale fajnie!", "Udało się!"]


class BiofeedbackScreen(QWidget):
    exitRequested = Signal()

    def __init__(self, db, speaker, parent=None):
        super().__init__(parent)
        self.db = db
        self.speaker = speaker
        self.game = None
        self.mic = None
        self.child = None
        self.demo = False
        self.calm = False          # v1.1: True dla cwiczen wyciszajacych (bez strumienia dzwieku)
        self._cal_note = False
        self._space = False
        self._last = time.monotonic()
        self._praise_i = 0

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        top = QHBoxLayout()
        top.setContentsMargins(14, 8, 14, 8)
        self.title = QLabel()
        self.title.setStyleSheet("font-size:22px; font-weight:bold;")
        self.info = QLabel()
        self.info.setStyleSheet("font-size:16px; color:#666;")
        self.meter = QProgressBar()
        self.meter.setRange(0, 100)
        self.meter.setTextVisible(False)
        self.meter.setFixedSize(180, 14)
        self.mic_badge = QLabel("🎤 " + tr("Mikrofon aktywny"))
        self.mic_badge.setStyleSheet(
            "background:#FDE7C2; color:#8C3B0C; border:1px solid #F28C38; "
            "border-radius:10px; padding:3px 10px; font-size:13px; font-weight:bold;"
        )
        self.mic_badge.hide()
        self.lock = close_button()
        self.lock.clicked.connect(self.exitRequested.emit)
        self.help_btn = QPushButton("i")
        self.help_btn.setToolTip(tr("Jak grać i co ćwiczy ta gra"))
        self.help_btn.setFixedSize(46, 46)
        self.help_btn.setCursor(Qt.PointingHandCursor)
        self.help_btn.clicked.connect(self.toggle_help)
        top.addWidget(self.title)
        top.addSpacing(10)
        top.addWidget(self.help_btn)
        top.addSpacing(10)
        top.addWidget(self.info, 1)
        top.addWidget(self.mic_badge)
        top.addWidget(self.meter)
        top.addSpacing(10)
        # v1.0: „Od nowa” – gra zaczyna się od początku (mikrofon działa dalej, bez ponownej kalibracji)
        self.b_restart = restart_button(height=48)
        self.b_restart.setMinimumWidth(170)
        self.b_restart.clicked.connect(self.restart_exercise)
        top.addWidget(self.b_restart)
        top.addSpacing(10)
        top.addWidget(self.lock)
        self.top_host = QWidget()
        self.top_host.setLayout(top)
        lay.addWidget(self.top_host)
        self.game_host = QVBoxLayout()
        lay.addLayout(self.game_host, 1)

        # (i) – objaśnienie gry nad planszą; gra stoi, dopóki jest otwarte
        self.help = QFrame(self)
        self.help.setObjectName("bioHelp")
        hl = QVBoxLayout(self.help)
        hl.setContentsMargins(36, 28, 36, 28)
        self.help_text = QLabel()
        self.help_text.setWordWrap(True)
        self.help_text.setTextFormat(Qt.RichText)
        self.help_text.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        hl.addWidget(self.help_text, 1)
        self.help_close = QPushButton("▶ " + tr("Gramy dalej"))
        self.help_close.setMinimumHeight(64)
        self.help_close.clicked.connect(self.toggle_help)
        hl.addWidget(self.help_close, 0, Qt.AlignHCenter)
        self.help.hide()

        # Baner wygranej: uśmiechnięta mina i gratulujące dłonie
        self.win_banner = QLabel("👏  😊  👏   " + tr("Wygrana! Brawo!"), self)
        self.win_banner.setStyleSheet(
            "background:rgba(255, 255, 255, 0.95); color:#2C3E50; "
            "border:3px solid #6BCB77; border-radius:20px; font-size:32px; font-weight:800; "
            "padding:10px 24px;"
        )
        self.win_banner.setAlignment(Qt.AlignCenter)
        self.win_banner.hide()
        self._win_timer = QTimer(self)
        self._win_timer.setSingleShot(True)
        self._win_timer.timeout.connect(self.win_banner.hide)

        self.timer = QTimer(self, interval=33)
        self.timer.timeout.connect(self._tick)
        QShortcut(QKeySequence("Ctrl+Shift+Q"), self, activated=self.exitRequested.emit)
        self.setFocusPolicy(Qt.StrongFocus)

    # ---------- start/stop ----------
    def start(self, child_id, game_key):
        self.child = self.db.get_child(child_id)
        bio = self.db.get_bio(child_id, DEFAULT_BIO)
        pal = palette_for(self.child)
        self.setStyleSheet(f"BiofeedbackScreen {{ background:{pal['bg']}; }} QLabel {{ color:{pal['text']}; }}")
        self.lock.setStyleSheet(close_button(pal).styleSheet())
        self.help_btn.setStyleSheet(f"QPushButton {{ font: bold italic 24px 'Georgia'; color:{pal['accent']}; "
                                    f"background:{pal['tile']}; border:3px solid {pal['accent']}; "
                                    f"border-radius:23px; }}")
        self.help.setStyleSheet(f"#bioHelp {{ background:{pal['tile']}; border:3px solid {pal['tile_border']}; "
                                f"border-radius:22px; }} QLabel {{ color:{pal['text']}; font-size:18px; }} "
                                f"QPushButton {{ font-size:22px; font-weight:bold; padding:6px 30px; "
                                f"background:{pal['accent']}; color:white; border:none; border-radius:16px; }}")
        self.help.hide()
        self.setAttribute(Qt.WA_StyledBackground, True)
        style_restart(self.b_restart, pal, is_low_stim(self.child))
        self.b_restart.setStyleSheet(self.b_restart.styleSheet().replace("font-size:26px", "font-size:19px"))
        self.game_key = game_key
        self._bio = bio
        self.restarts = 0
        self._last_restart = 0.0
        self._rewards_before = 0
        self._make_game()
        self.title.setText(tr(GAMES[game_key][0]))
        self.help_text.setText(help_html(game_key))

        # v1.1: cwiczenia wyciszajace bez mikrofonu (calm_*) oraz „sleep” przy blokadzie mikrofonu
        # w profilu dziecka nie otwieraja strumienia dzwieku. Gdy mikrofon jest dozwolony (albo
        # opiekun wlaczyl zgode na oddech), „Usypianie misia” korzysta z mikrofonu / trybu demo.
        mic_blocked_sleep = (
            game_key == "sleep"
            and not voice_games_allowed(self.child)
            and not bool((self.child or {}).get("breath_game"))
        )
        self.calm = str(game_key).startswith(CALM_PREFIX) or mic_blocked_sleep
        self._cal_note = False
        if self.calm:
            self.analyzer = VoiceAnalyzer()      # tylko do summary(); bez sprzetu i bez kalibracji
            self.mic = None
            self.demo = False
            self.mic_badge.hide()
        else:
            self.analyzer = VoiceAnalyzer(sensitivity_db=float(bio["sensitivity_db"]),
                                          pitch_range=(float(bio["pitch_low_hz"]), float(bio["pitch_high_hz"])))
            self.mic = MicStream(self.analyzer)
            self.demo = bool(bio.get("demo")) or not self.mic.start()
            self.mic_badge.setVisible(not self.demo)
        self._bind_game()
        if not self.calm:
            self.analyzer.start_calibration(1.5)
            self._cal_note = True
        self._started = time.monotonic()
        self._attempt_started = self._started
        self._last = time.monotonic()
        self.info.setText(self._status_text())
        self.timer.start()
        self.setFocus()
        self.db.log(child_id, "session_start", {"module": "biofeedback", "game": game_key})

    def _make_game(self):
        if self.game:
            self.game.setParent(None)
            self.game.deleteLater()
        self.game = GAME_CLASSES[self.game_key](self._bio, is_low_stim(self.child), bool(self.child["animations"]))
        self.game.rewarded.connect(self._on_reward)
        self.game_host.addWidget(self.game)

    def _bind_game(self):
        self.game.bind({"db": self.db, "child": self.child, "speaker": self.speaker, "mic": self.mic})

    def restart_exercise(self):
        """v1.0: „Od nowa”. Nowa plansza tej samej gry; przerwana próba zapisuje się jako restart.

        Dane głosu (fonacja, F0) zostają w sesji – to prawdziwa praca dziecka, nie wynik gry."""
        if not self.child or not self.game:
            return
        now = time.monotonic()
        if now - self._last_restart < MIN_GAP_S or now - self._started < MIN_GAP_S:
            return
        self._last_restart = now
        self.restarts += 1
        self.db.log(self.child["id"], RESTART_EVENT, restart_payload(
            "biofeedback", GAMES[self.game_key][0], int(self.game.rewards), 0, 0,
            now - self._attempt_started, game=self.game_key))
        self._rewards_before += int(self.game.rewards)
        stop_audio()
        self.speaker.player.stop()
        self.help.hide()
        self._make_game()
        self._bind_game()
        if self.mic:
            self.mic.clear_capture()
        self._attempt_started = now
        self._last = now
        announce_restart(self.speaker, self.child)
        self.setFocus()

    def set_paused(self, paused: bool):
        """Wstrzymuje/wznawia pętlę gry (np. na czas wpisywania PIN-u opiekuna)."""
        if paused:
            self.timer.stop()
        elif self.game is not None and not self.timer.isActive():
            self._last = time.monotonic()
            if self.mic:
                self.mic.clear_capture()
            self.timer.start()

    def stop(self):
        self.timer.stop()
        self.help.hide()
        self.mic_badge.hide()
        stop_audio()
        if self.mic:
            self.mic.stop()
            self.analyzer.disable_capture()       # Papuga: bufor głosu znika z pamięci
        if self.child and self.game:
            summ = self.analyzer.summary()
            summ.update({"game": self.game_key, "label": GAMES[self.game_key][0],
                         "seconds": round(time.monotonic() - self._started, 1),
                         "voiced_s": round(summ["voiced_s"], 1), "rewards": self.game.rewards,
                         "rewards_before_restart": self._rewards_before, "restarts": self.restarts})
            self.db.log(self.child["id"], "bio_session", summ)
            self.db.log(self.child["id"], "session_end", {"module": "biofeedback"})
        self.speaker.player.stop()

    def closeEvent(self, e):
        """Siatka bezpieczeństwa: zamknięcie widżetu nie może zostawić żywego PortAudio."""
        self.timer.stop()
        if self.mic is not None:
            self.mic.stop()
        super().closeEvent(e)

    def _status_text(self):
        if self.analyzer.calibrating:
            return tr("Chwila ciszy… słucham tła")
        if self.demo:
            why = f" ({tr('mikrofon')}: {self.mic.error})" if self.mic and self.mic.error else ""
            return (tr("Tryb pokazowy: SPACJA = głos, G = głośno, S = syk, D = dmuchanie, ↑↓ = wyżej/niżej") + why)
        return ""

    # ---------- pętla ----------
    def _tick(self):
        now = time.monotonic()
        dt = min(0.1, now - self._last)
        self._last = now
        if self.demo:
            n = max(1, int(round(dt * SR / FRAME)))
            for _ in range(n):
                if self._space and not self.analyzer.calibrating:
                    self._ph = getattr(self, "_ph", 0.0)
                    f0 = self._demo_f0
                    tt = self._ph + 2 * np.pi * f0 * np.arange(FRAME) / SR
                    self._ph = float(tt[-1] + 2 * np.pi * f0 / SR) % (2 * np.pi)
                    if self._demo_kind == "hiss":
                        frame = 0.08 * np.diff(np.random.randn(FRAME + 1))
                    elif self._demo_kind == "blow":
                        frame = np.convolve(np.random.randn(FRAME), np.ones(24) / 24, "same") * 0.4
                    else:
                        amp = 0.9 if self._demo_kind == "loud" else 0.15
                        frame = amp * np.sin(tt) + amp / 3 * np.sin(2 * tt) + 0.002 * np.random.randn(FRAME)
                else:
                    frame = 0.002 * np.random.randn(FRAME)
                self.mic.feed(frame.astype(np.float32))
        if self.mic is None:
            st = VoiceState()          # cwiczenie wyciszajace: nie ma strumienia dzwieku
        else:
            st = self.mic.snapshot()
        if self._cal_note and not st.calibrating:
            self._cal_note = False
            self.info.setText(self._status_text())
        self.meter.setValue(int(st.level * 100))
        if self.help.isVisible():
            return                     # objaśnienie otwarte: gra czeka
        self.game.tick(st, dt)
        self.game.update()

    # ---------- (i) objaśnienie ----------
    def toggle_help(self):
        if self.help.isVisible():
            self.help.hide()
            if self.mic:
                self.mic.clear_capture()
            self.setFocus()
        else:
            self._place_help()
            self.help.show()
            self.help.raise_()

    def _place_help(self):
        top = self.top_host.height()
        m = 40
        self.help.setGeometry(m, top + 10, max(200, self.width() - 2 * m), max(200, self.height() - top - 30))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self.help.isVisible():
            self._place_help()

    def _on_reward(self):
        self.win_banner.adjustSize()
        self.win_banner.move(
            (self.width() - self.win_banner.width()) // 2,
            self.top_host.height() + 16
        )
        self.win_banner.show()
        self.win_banner.raise_()
        self._win_timer.start(2400)
        if self.child.get("praise") and getattr(self.game, "praise_ok", True):
            self.speaker.speak_text(tr(PRAISE[self._praise_i % len(PRAISE)]), float(self.child["speech_rate"]))
            self._praise_i += 1

    # ---------- klawisz spacji w trybie pokazowym ----------
    _demo_f0 = 300.0
    _demo_kind = "voice"

    def keyPressEvent(self, e):
        keys = {Qt.Key_Space: "voice", Qt.Key_S: "hiss", Qt.Key_D: "blow", Qt.Key_G: "loud"}
        if e.key() in keys and not e.isAutoRepeat():
            self._demo_kind = keys[e.key()]
            self._space = True
        elif e.key() in (Qt.Key_Up, Qt.Key_Down):
            self._demo_f0 = max(150.0, min(600.0, self._demo_f0 * (1.06 if e.key() == Qt.Key_Up else 1 / 1.06)))
        elif e.key() == Qt.Key_Escape:
            return
        else:
            super().keyPressEvent(e)

    def keyReleaseEvent(self, e):
        if e.key() in (Qt.Key_Space, Qt.Key_S, Qt.Key_D, Qt.Key_G) and not e.isAutoRepeat():
            self._space = False
        else:
            super().keyReleaseEvent(e)
