"""Ekran Historyjek Społecznych w Trybie Dziecka (spokojny czytnik slajdów + opcjonalne pytanie)."""
import time

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ... import symbols
from ...config import is_low_stim, pace_params, palette_for
from ...exercise_log import log_screen
from ...i18n import tr
from ...speaker import abs_media
from ...ui.pacing import SpeechWaiter
from ...ui.restart import MIN_GAP_S, RESTART_EVENT, restart_button, restart_payload, style_restart
from ...ui.widgets import close_button
from .data import DEFAULT_STORIES_CFG


def stories_settings(db, child_id):
    data = dict(DEFAULT_STORIES_CFG)
    data.update(db.get_json(f"stories:{child_id}", {}) or {})
    return data


class StoriesScreen(QWidget):
    exitRequested = Signal()
    finished = Signal()

    def __init__(self, db, speaker, parent=None):
        super().__init__(parent)
        self.db = db
        self.speaker = speaker
        self.child = None
        self.story = None
        self.slides = []
        self.buttons = []

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 12, 20, 16)
        head = QHBoxLayout()
        self.title = QLabel()
        self.title.setStyleSheet("font-size:24px; font-weight:bold;")
        self.step_lbl = QLabel()
        self.step_lbl.setStyleSheet("font-size:20px;")
        self.btn_close = close_button()
        self.btn_close.clicked.connect(self.exitRequested.emit)
        head.addWidget(self.title)
        head.addSpacing(20)
        head.addWidget(self.step_lbl, 1)
        self.extra_head = QHBoxLayout()
        head.addLayout(self.extra_head)
        head.addWidget(self.btn_close)
        root.addLayout(head)

        self.picture = QLabel()
        self.picture.setAlignment(Qt.AlignCenter)
        root.addWidget(self.picture, 3)

        self.text_lbl = QLabel()
        self.text_lbl.setAlignment(Qt.AlignCenter)
        self.text_lbl.setWordWrap(True)
        self.text_lbl.setStyleSheet("font-size:34px; font-weight:bold; padding:12px 24px;")
        root.addWidget(self.text_lbl, 2)

        self.q_host = QWidget()
        self.q_grid = QGridLayout(self.q_host)
        self.q_grid.setSpacing(18)
        self.q_host.hide()
        root.addWidget(self.q_host, 2)

        nav = QHBoxLayout()
        self.b_prev = QPushButton("◀  " + tr("Wstecz"))
        self.b_prev.setFocusPolicy(Qt.NoFocus)
        self.b_prev.setMinimumHeight(76)
        self.b_prev.clicked.connect(self.prev_slide)

        self.b_say = QPushButton("🔊  " + tr("Przeczytaj"))
        self.b_say.setFocusPolicy(Qt.NoFocus)
        self.b_say.setMinimumHeight(76)
        self.b_say.clicked.connect(self.say_current)

        self.b_next = QPushButton(tr("Dalej") + "  ▶")
        self.b_next.setFocusPolicy(Qt.NoFocus)
        self.b_next.setMinimumHeight(76)
        self.b_next.clicked.connect(self.next_slide)

        self.b_restart = restart_button(height=76)
        self.b_restart.clicked.connect(self.restart_exercise)

        nav.addWidget(self.b_prev, 1)
        nav.addWidget(self.b_say, 2)
        nav.addWidget(self.b_next, 2)
        nav.addWidget(self.b_restart, 1)
        root.addLayout(nav)

        self._done_timer = QTimer(self)
        self._done_timer.setSingleShot(True)
        self._done_timer.timeout.connect(self._show_finish)
        self._wait = SpeechWaiter(self, speaker)
        QShortcut(QKeySequence("Ctrl+Shift+Q"), self, activated=self.exitRequested.emit)

    @property
    def rate(self):
        return float((self.child or {}).get("speech_rate") or 1.0)

    def start(self, child_id, story_id):
        self._done_timer.stop()
        self._wait.cancel()
        self.child = self.db.get_child(child_id)
        self.pace = pace_params(self.child)
        self.cfg = stories_settings(self.db, child_id)
        self.story = self.db.get_story(story_id)
        if not self.story:
            all_s = self.db.list_stories()
            self.story = all_s[0] if all_s else {"id": 0, "title": tr("Historyjka"), "emoji": "📖", "slides": []}
        self.slides = list(self.story.get("slides") or [])
        self.pal = p = palette_for(self.child)
        low = is_low_stim(self.child)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            StoriesScreen {{ background:{p['bg']}; }}
            QLabel {{ color:{p['text']}; }}
            QPushButton {{ background:{p['tile']}; color:{p['text']}; border:3px solid {p['tile_border']};
                           border-radius:18px; font-size:26px; font-weight:bold; padding:0 16px; }}
            QPushButton:disabled {{ color:#aaa; border-color:#ccc; }}""")
        self.btn_close.setStyleSheet(close_button(p).styleSheet())
        style_restart(self.b_restart, p, low)
        self.title.setText(f"{self.story.get('emoji') or '📖'}  {tr(self.story['title'])}")
        self.idx = 0
        self.in_question = False
        self.is_finished = False
        self._wrong = 0
        self.restarts = 0
        self._logged_runs = 0
        self._last_restart = 0.0
        self._started = time.monotonic()
        self.db.log(child_id, "session_start", {"module": "stories", "story": self.story["title"]})
        self._render_slide()

    def stop(self):
        self._done_timer.stop()
        self._wait.cancel()
        self.speaker.player.stop()
        if self.child and self.story:
            if not self._logged_runs:
                self._log_run()
            self.db.log(self.child["id"], "session_end", {"module": "stories"})
        self.story = None

    def _log_run(self):
        self.db.log(self.child["id"], "story_session", {
            "story_id": self.story.get("id"),
            "label": self.story.get("title", ""),
            "slides": len(self.slides),
            "reached": min(len(self.slides), self.idx + 1),
            "finished": self.is_finished,
            "question_ok": (self._wrong == 0) if self.is_finished else None,
            "seconds": round(time.monotonic() - self._started, 1),
            "restarts": self.restarts,
        })
        self._logged_runs += 1
        self.restarts = 0

    def restart_exercise(self):
        if not self.child or not self.story:
            return
        now = time.monotonic()
        if now - self._last_restart < MIN_GAP_S:
            return
        if not self.is_finished and self.idx == 0 and not self.in_question:
            self.say_current()
            return
        self._last_restart = now
        self._done_timer.stop()
        self._wait.cancel()
        self.speaker.player.stop()
        if self.is_finished:
            self._log_run()
        else:
            self.restarts += 1
            self.db.log(self.child["id"], RESTART_EVENT, restart_payload(
                "stories", self.story.get("title", ""), self.idx, len(self.slides),
                self._wrong, now - self._started))
        self.idx = 0
        self.in_question = False
        self.is_finished = False
        self._wrong = 0
        self._started = now
        self._render_slide()

    def _clear_q(self):
        while self.q_grid.count():
            w = self.q_grid.takeAt(0).widget()
            if w:
                w.setParent(None)
        self.buttons = [self.b_next, self.b_say, self.b_prev]

    def _render_slide(self):
        self._clear_q()
        self.q_host.hide()
        self.picture.show()
        self.b_prev.setVisible(True)
        self.b_next.setVisible(True)
        if not self.slides:
            self.text_lbl.setText(tr("Brak slajdów w tej historyjce."))
            return
        sl = self.slides[self.idx]
        self.step_lbl.setText(
            " ".join("●" if i <= self.idx else "○" for i in range(len(self.slides)))
            + f"   ({self.idx + 1} / {len(self.slides)})"
        )
        self.b_prev.setEnabled(self.idx > 0)
        self.b_next.setEnabled(True)
        img = abs_media(sl.get("image_path"))
        pm = symbols.load_pixmap(img, size=340, grey=bool(self.pal.get("grey_images"))) if img else None
        if pm is not None and not pm.isNull():
            self.picture.setPixmap(pm.scaledToHeight(min(280, pm.height()), Qt.SmoothTransformation))
        else:
            self.picture.setText(f"<span style='font-size:115px'>{sl.get('emoji') or '📖'}</span>")
        txt = tr(sl.get("text", "")) if self.story.get("builtin") else sl.get("text", "")
        self.text_lbl.setText(txt)
        self.say_current()

    def say_current(self):
        if self.is_finished or not self.story:
            return
        if self.in_question:
            q = self.story.get("question") or {}
            q_txt = tr(q.get("prompt", "")) if self.story.get("builtin") else q.get("prompt", "")
            self.speaker.speak_text(q_txt, self.rate)
            return
        if not self.slides or self.idx >= len(self.slides):
            return
        sl = self.slides[self.idx]
        aud = abs_media(sl.get("audio_path"))
        if aud and self.child.get("prefer_caregiver_voice", 1):
            self.speaker.play_file(aud)
        else:
            txt = tr(sl.get("text", "")) if self.story.get("builtin") else sl.get("text", "")
            self.speaker.speak_text(txt, self.rate)

    def prev_slide(self):
        if self.in_question:
            self.in_question = False
            self._render_slide()
        elif self.idx > 0 and not self.is_finished:
            self.idx -= 1
            self._render_slide()

    def next_slide(self):
        if self.is_finished or self.in_question:
            return
        if self.idx < len(self.slides) - 1:
            self.idx += 1
            self._render_slide()
        else:
            q = self.story.get("question")
            if q and q.get("options") and self.cfg.get("ask_question", True) and self.child.get("profile") != "spokojny":
                self._show_question(q)
            else:
                self._show_finish()

    def _show_question(self, q: dict):
        self.in_question = True
        self._locked = False
        self._clear_q()
        self.buttons = []
        self.picture.hide()
        self.b_next.setEnabled(False)
        is_builtin = bool(self.story.get("builtin"))
        prompt_txt = tr(q.get("prompt", "")) if is_builtin else q.get("prompt", "")
        self.text_lbl.setText("❓  " + prompt_txt)
        opts = q.get("options") or []
        cols = len(opts)
        for i, o in enumerate(opts):
            raw_lbl = o.get("label", "")
            disp_lbl = tr(raw_lbl) if is_builtin else raw_lbl
            b = QPushButton(f"{o.get('emoji') or '⭐'}\n{disp_lbl}")
            b.setFocusPolicy(Qt.NoFocus)
            b.setMinimumHeight(130)
            b.setStyleSheet("font-size:24px;")
            b.setProperty("value", raw_lbl)
            b.clicked.connect(lambda _=False, v=raw_lbl, disp=disp_lbl, b=b: self._answer(v, disp, b))
            self.q_grid.addWidget(b, 0, i % max(1, cols))
            self.buttons.append(b)
        self.q_host.show()
        self.say_current()

    def _answer(self, raw_val: str, disp_lbl: str, btn):
        if self._locked:
            return
        q = self.story.get("question") or {}
        if raw_val == q.get("target"):
            self._locked = True
            col = "#7D9483" if is_low_stim(self.child) else "#2ECC71"
            btn.setStyleSheet(f"font-size:24px; border:5px solid {col};")
            praise = tr("Brawo!") + " " if self.child.get("praise") else ""
            self.speaker.speak_text(praise + disp_lbl, self.rate)
            self._wait.then(self._show_finish, self.pace["post_ms"])
        else:
            self._wrong += 1
            if self._wrong >= 2:
                for b in self.buttons:
                    if b.property("value") == q.get("target"):
                        b.setStyleSheet(f"font-size:24px; border:5px solid {self.pal['accent']};")
            self.say_current()

    def _show_finish(self):
        self.is_finished = True
        self.in_question = False
        self._clear_q()
        self.q_host.hide()
        self.picture.show()
        self.b_next.setEnabled(False)
        self.b_prev.setEnabled(False)
        log_screen(self.db, self.child, "stories:read", 1, 1 if self._wrong == 0 else 0,
                   {"story": self.story.get("title", "")})
        self.picture.setText("<span style='font-size:96px'>👏 😊 👏</span>")
        self.text_lbl.setText(tr("Historyjka przeczytana!"))
        if self.child.get("praise") and not is_low_stim(self.child):
            self.speaker.speak_text(tr("Brawo! Historyjka przeczytana!"), self.rate)
        self._log_run()
        self.finished.emit()
