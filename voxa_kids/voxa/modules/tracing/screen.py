"""Ekran pisania po śladzie w Trybie Dziecka (uczenie bezbłędne, adaptacja do profilu i motoryki)."""
import math
import random
import time

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QKeySequence, QPainter, QPainterPath, QPen, QShortcut
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget

from ...config import is_low_stim, pace_params, palette_for
from ...exercise_log import log_screen
from ...progression import after_run, apply_step
from ...i18n import tr
from ...ui.auto_next import AutoNext
from ...ui.pacing import SpeechWaiter
from ...ui.restart import MIN_GAP_S, RESTART_EVENT, restart_button, restart_payload, style_restart
from ...ui.widgets import close_button
from .data import DEFAULT_TRACING, MODES, make_trials


def tracing_settings(db, child_id):
    data = dict(DEFAULT_TRACING)
    data.update(db.get_json(f"tracing:{child_id}", {}) or {})
    return data


class TracingCanvas(QWidget):
    """Tablica do rysowania palcem lub myszą po szerokim, przyjaznym śladzie.

    Brak kar za wyjechanie poza linię: liczy się spokojne przejechanie kolejnych odcinków
    od kropki startowej ● do gwiazdki mety ★.
    """
    strokeCompleted = Signal()
    allCompleted = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.strokes = []          # [[(x, y), ...], ...] w [0..1]²
        self.cur_stroke = 0
        self.cur_pt = 0            # indeks ostatniego zaliczonego punktu w bieżącym pociągnięciu
        self.user_trails = []      # ślad ręki dziecka (dla przyjemnego poczucia rysowania)
        self._active_trail = None
        self.pal = {"bg": "#FFF8EC", "tile": "#FFFFFF", "tile_border": "#F2B84B",
                    "text": "#3A2E1F", "accent": "#F28C38", "bar": "#FDE7C2"}
        self.low_stim = False
        self.wide = False
        self._done = False
        self.setMinimumHeight(280)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setCursor(Qt.CrossCursor)

    def set_pattern(self, strokes: list, palette: dict, low_stim: bool = False, wide: bool = False):
        self.strokes = [list(s) for s in strokes if len(s) >= 2] or [[(0.2, 0.5), (0.8, 0.5)]]
        self.pal = palette
        self.low_stim = low_stim
        self.wide = wide
        self.clear_trace()

    def clear_trace(self):
        self.cur_stroke = 0
        self.cur_pt = 0
        self.user_trails = []
        self._active_trail = None
        self._done = False
        self.update()

    def is_complete(self) -> bool:
        return self._done

    def _board_rect(self) -> QRectF:
        r = QRectF(self.rect()).adjusted(14, 10, -14, -10)
        return r

    def _to_px(self, pt) -> QPointF:
        b = self._board_rect()
        side = min(b.width() * 0.92, b.height() * 0.92)
        # Dla szerokich słów rozciągamy poziomo do planszy
        wide_span = max((x for s in self.strokes for x, _ in s), default=0.8) - min((x for s in self.strokes for x, _ in s), default=0.2)
        sx = b.width() * 0.88 if wide_span > 0.68 else side
        sy = side
        x0 = b.center().x() - sx / 2
        y0 = b.center().y() - sy / 2
        return QPointF(x0 + pt[0] * sx, y0 + pt[1] * sy)

    def _tolerance_px(self) -> float:
        b = self._board_rect()
        base = min(b.width(), b.height()) * (0.14 if self.wide else 0.105)
        return max(34.0, base)

    def step_assist(self):
        """Pomoc jednym dotknięciem (także dla Switch Access): wykonuje bieżące pociągnięcie."""
        if self._done or self.cur_stroke >= len(self.strokes):
            return
        self.cur_pt = len(self.strokes[self.cur_stroke]) - 1
        self._advance_stroke()
        self.update()

    def _feed_point(self, px_pt: QPointF):
        if self._done or self.cur_stroke >= len(self.strokes):
            return
        pts = self.strokes[self.cur_stroke]
        tol = self._tolerance_px()
        # Patrzymy kilka punktów do przodu od cur_pt, aby ruch szedł we właściwym kierunku
        look_ahead = min(len(pts), self.cur_pt + 10)
        advanced = False
        for idx in range(self.cur_pt, look_ahead):
            target = self._to_px(pts[idx])
            if math.hypot(px_pt.x() - target.x(), px_pt.y() - target.y()) <= tol:
                self.cur_pt = max(self.cur_pt, idx)
                advanced = True
        if advanced and self.cur_pt >= max(1, int((len(pts) - 1) * 0.88)):
            self.cur_pt = len(pts) - 1
            self._advance_stroke()
        self.update()

    def _advance_stroke(self):
        self.cur_stroke += 1
        self.cur_pt = 0
        self._active_trail = None
        if self.cur_stroke >= len(self.strokes):
            self._done = True
            self.allCompleted.emit()
        else:
            self.strokeCompleted.emit()

    def mousePressEvent(self, ev):
        pos = QPointF(ev.position()) if hasattr(ev, "position") else QPointF(ev.pos())
        if not self._done:
            self._active_trail = [pos]
            self.user_trails.append(self._active_trail)
            self._feed_point(pos)

    def mouseMoveEvent(self, ev):
        if ev.buttons() & Qt.LeftButton and not self._done:
            pos = QPointF(ev.position()) if hasattr(ev, "position") else QPointF(ev.pos())
            if self._active_trail is not None:
                self._active_trail.append(pos)
            self._feed_point(pos)

    def mouseReleaseEvent(self, ev):
        self._active_trail = None
        super().mouseReleaseEvent(ev)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        board = self._board_rect()
        p.setPen(QPen(QColor(self.pal["tile_border"]), 3))
        p.setBrush(QColor(self.pal["tile"]))
        p.drawRoundedRect(board, 22, 22)

        # Delikatne linie pomocnicze zeszytu (liniatura)
        guide_line = QColor(self.pal["tile_border"])
        guide_line.setAlpha(65)
        p.setPen(QPen(guide_line, 1.5, Qt.DashLine))
        for fy in (0.20, 0.50, 0.82):
            y = self._to_px((0.5, fy)).y()
            p.drawLine(QPointF(board.left() + 24, y), QPointF(board.right() - 24, y))

        track_w = max(28.0, min(board.width(), board.height()) * (0.12 if self.wide else 0.09))
        track_col = QColor("#D5DBD7" if self.low_stim else "#EAE2D3")
        done_col = QColor("#6E7F75" if self.low_stim else "#2ECC71")
        ink_col = QColor("#4A5550" if self.low_stim else "#2980B9")

        # 1. Cały tunel wzoru
        for s_pts in self.strokes:
            path = QPainterPath()
            p0 = self._to_px(s_pts[0])
            path.moveTo(p0)
            for pt in s_pts[1:]:
                path.lineTo(self._to_px(pt))
            p.setPen(QPen(track_col, track_w, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
            p.setPen(QPen(QColor("#8E959C"), 2.5, Qt.DashLine, Qt.RoundCap))
            p.drawPath(path)

        # 2. Zaliczone odcinki
        for si, s_pts in enumerate(self.strokes):
            end_idx = len(s_pts) - 1 if (self._done or si < self.cur_stroke) else (self.cur_pt if si == self.cur_stroke else -1)
            if end_idx >= 1:
                dpath = QPainterPath()
                dpath.moveTo(self._to_px(s_pts[0]))
                for pt in s_pts[1:end_idx + 1]:
                    dpath.lineTo(self._to_px(pt))
                p.setPen(QPen(done_col, track_w * 0.76, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                p.drawPath(dpath)

        # 3. Delikatny ślad ruchu dziecka
        p.setPen(QPen(ink_col, max(8.0, track_w * 0.28), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        for tr_pts in self.user_trails:
            if len(tr_pts) >= 2:
                up = QPainterPath()
                up.moveTo(tr_pts[0])
                for q in tr_pts[1:]:
                    up.lineTo(q)
                p.drawPath(up)

        # 4. Punkt prowadzący ● i meta ★ dla aktualnego pociągnięcia
        if not self._done and self.cur_stroke < len(self.strokes):
            cur_s = self.strokes[self.cur_stroke]
            lead = self._to_px(cur_s[min(self.cur_pt, len(cur_s) - 1)])
            goal = self._to_px(cur_s[-1])

            p.setPen(QPen(QColor("#FFFFFF"), 3))
            p.setBrush(QColor(self.pal["accent"]))
            r_dot = max(14.0, track_w * 0.42)
            p.drawEllipse(lead, r_dot, r_dot)

            p.setFont(QFont("Segoe UI Emoji", int(max(16, r_dot))))
            p.setPen(QColor(self.pal["text"]))
            p.drawText(QRectF(goal.x() - 22, goal.y() - 22, 44, 44), Qt.AlignCenter, "★")
        p.end()


class TracingScreen(QWidget):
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
        head.addSpacing(18)
        head.addWidget(self.dots, 1)
        self.extra_head = QHBoxLayout()
        head.addLayout(self.extra_head)
        head.addWidget(self.btn_close)
        root.addLayout(head)

        self.prompt = QLabel()
        self.prompt.setAlignment(Qt.AlignCenter)
        self.prompt.setWordWrap(True)
        self.prompt.setStyleSheet("font-size:32px; font-weight:bold;")
        root.addWidget(self.prompt)

        self.canvas = TracingCanvas()
        self.canvas.allCompleted.connect(self._on_traced)
        root.addWidget(self.canvas, 1)

        bottom = QHBoxLayout()
        self.b_again = QPushButton(tr("🔊  Posłuchaj jeszcze raz"))
        self.b_again.setFocusPolicy(Qt.NoFocus)
        self.b_again.setMinimumHeight(70)
        self.b_again.clicked.connect(self.say_prompt)

        self.b_assist = QPushButton("👣  " + tr("Pomóż narysować kreskę"))
        self.b_assist.setFocusPolicy(Qt.NoFocus)
        self.b_assist.setMinimumHeight(70)
        self.b_assist.clicked.connect(self._assist_clicked)

        self.b_clear = QPushButton("🧽  " + tr("Wyczyść ślad"))
        self.b_clear.setFocusPolicy(Qt.NoFocus)
        self.b_clear.setMinimumHeight(70)
        self.b_clear.clicked.connect(self.canvas.clear_trace)

        self.b_restart = restart_button(height=70)
        self.b_restart.clicked.connect(self.restart_exercise)

        bottom.addWidget(self.b_again, 2)
        bottom.addWidget(self.b_assist, 2)
        bottom.addWidget(self.b_clear, 1)
        bottom.addWidget(self.b_restart, 1)
        root.addLayout(bottom)
        self.buttons = [self.b_assist, self.b_again, self.b_clear]

        self._next_timer = QTimer(self)
        self._next_timer.setSingleShot(True)
        self._next_timer.timeout.connect(self._next)
        self._wait = SpeechWaiter(self, speaker)
        self._wait.auto = AutoNext(self, db, head, bottom, self.btn_close)
        QShortcut(QKeySequence("Ctrl+Shift+Q"), self, activated=self.exitRequested.emit)

    @property
    def rate(self):
        return float((self.child or {}).get("speech_rate") or 1.0)

    def start(self, child_id, mode="lines", rng=random):
        self._next_timer.stop()
        self._wait.cancel()
        self.child = self.db.get_child(child_id)
        self.pace = pace_params(self.child)
        self._wait.auto.load(self.child)
        self.mode = mode if mode in MODES else "lines"
        self.cfg = apply_step(self.db, child_id, "tracing", self.mode, tracing_settings(self.db, child_id))
        self.pal = p = palette_for(self.child)
        low = is_low_stim(self.child)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            TracingScreen {{ background:{p['bg']}; }}
            QLabel {{ color:{p['text']}; }}
            QPushButton {{ background:{p['tile']}; color:{p['text']}; border:3px solid {p['tile_border']};
                           border-radius:18px; font-size:22px; font-weight:bold; padding:0 14px; }}""")
        self.btn_close.setStyleSheet(close_button(p).styleSheet())
        style_restart(self.b_restart, p, low)
        self.title.setText(tr(MODES[self.mode]))
        self._rng = rng
        self.trials = make_trials(self.mode, self.cfg, self._rng)
        self.idx = 0
        self.results = []
        self._assisted = False
        self.restarts = 0
        self._logged_runs = 0
        self._last_restart = 0.0
        self._started = time.monotonic()
        self.db.log(child_id, "session_start", {"module": "tracing", "mode": self.mode})
        self._show_trial()

    def stop(self):
        self._next_timer.stop()
        self._wait.cancel()
        self.speaker.player.stop()
        if self.child and self.trials:
            if self.results or not self._logged_runs:
                self._log_run()
            self.db.log(self.child["id"], "session_end", {"module": "tracing"})
        self.trials = []

    def _log_run(self):
        ok = sum(1 for r in self.results if r["ok"])
        self.db.log(self.child["id"], "tracing_session", {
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
        moved = bool(self.canvas.cur_stroke or self.canvas.cur_pt)
        if not done and not self.results and not moved:
            self.say_prompt()
            return
        self._last_restart = now
        self._next_timer.stop()
        self._wait.cancel()
        self.speaker.player.stop()
        if done:
            self._log_run()
            # nowa runda = nowe zadania, od razu na poziomie, na którym dziecko jest teraz
            self.cfg = apply_step(self.db, self.child["id"], "tracing", self.mode, self.cfg)
            self.trials = make_trials(self.mode, self.cfg, self._rng)
        else:
            self.restarts += 1
            self.db.log(self.child["id"], RESTART_EVENT, restart_payload(
                "tracing", MODES.get(self.mode, self.mode), len(self.results), len(self.trials),
                0, now - self._started, mode=self.mode))
        self.idx = 0
        self.results = []
        self._started = now
        self._show_trial()

    def _show_trial(self):
        self._locked = False
        self._assisted = False
        self.dots.setText(" ".join("⭐" if r["ok"] else "●" for r in self.results) + " " +
                          " ".join("○" for _ in range(len(self.trials) - len(self.results))))
        if not self.trials:
            return
        t = self.trials[self.idx]
        low = is_low_stim(self.child)
        wide = bool(self.cfg.get("wide_track")) or low or int(self.cfg.get("level") or 1) == 1
        self.canvas.show()
        self.canvas.set_pattern(t["strokes"], self.pal, low_stim=low, wide=wide)
        disp = f"<b>{t['display']}</b> · " if t["display"] else ""
        self.prompt.setText(f"{t['emoji']}   {disp}{t['word']}   —   " + tr("Jedź po śladzie od ● do ★"))
        self.b_assist.setEnabled(True)
        self.b_clear.setEnabled(True)
        self.say_prompt()

    def say_prompt(self):
        if not self.trials or self.idx >= len(self.trials):
            return
        t = self.trials[self.idx]
        lead = tr("Narysuj po śladzie:")
        word = t.get("say") or t["word"]
        shown = t.get("display_say") or t["display"]
        target_say = f"{shown}. {word}" if (shown and shown.lower() != word.lower()) else word
        self.speaker.speak_text(f"{lead} {target_say}", self.rate)

    def _assist_clicked(self):
        if self._locked:
            return
        self._assisted = True
        self.canvas.step_assist()

    def _on_traced(self):
        if self._locked:
            return
        self._locked = True
        t = self.trials[self.idx]
        self.results.append({"target": t["target"], "ok": not self._assisted, "tries": 2 if self._assisted else 1})
        praise = tr("Brawo!") + " " if self.child.get("praise") else ""
        self.speaker.speak_text(praise + (t.get("say") or t["word"]), self.rate)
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
        self.canvas.hide()
        self.b_assist.setEnabled(False)
        self.b_clear.setEnabled(False)
        ok = sum(1 for r in self.results if r["ok"])
        log_screen(self.db, self.child, f"trace:{self.mode}", len(self.trials), ok,
                   {"mode": self.mode, "level": int(self.cfg.get("level") or 1)})
        after_run(self.db, self.child, "tracing", self.mode)
        self.dots.setText(" ".join("⭐" if r["ok"] else "●" for r in self.results))
        self.prompt.setText(
            f"<div style='font-size:68px;'>👏 😊 👏</div>"
            f"<div style='font-size:42px; font-weight:800;'>{tr('Wygrana! Brawo!')}</div>"
            f"<div style='font-size:26px;'>{tr('Koniec ćwiczenia')} ({ok}/{len(self.results)})</div>"
        )
        if self.child.get("praise"):
            self.speaker.speak_text(tr("Brawo! Wygrana! Udało się!"), self.rate)
        self.finished.emit()
