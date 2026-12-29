"""Plan dnia / „Najpierw – Potem” w Trybie Dziecka.

Przewidywalność: dziecko widzi, co jest teraz i co będzie potem. Bieżący krok jest wyróżniony,
zrobione kroki dostają ✓ i bledną. Krok może uruchomić aktywność (lekcję, grę, ćwiczenie,
tablicę AAC) – po powrocie przyciskiem „📋 Wróć do planu” krok odhacza się sam.
Cichy timer: kolorowy pasek powoli znika, bez dźwięku i bez alarmu.
"""
import time

from PySide6.QtCore import QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QKeySequence, QPainter, QPainterPath, QShortcut
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget

from ...config import game_allowed, is_low_stim, palette_for
from ...i18n import tr
from ...ui.widgets import CardTile, close_button


def step_card(step: dict) -> dict:
    return {"label": step.get("label", ""), "emoji": step.get("emoji") or "⬜",
            "image_path": step.get("image_path"), "audio_path": step.get("audio_path")}


class QuietTimer(QWidget):
    """Znikający pasek czasu. Bez dźwięku. Kolor przechodzi łagodnie z zielonego w niebieski."""
    finished = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.total = 0.0
        self.left = 0.0
        self.low_stim = False
        self._last = None
        self._t = QTimer(self, interval=200)
        self._t.timeout.connect(self._tick)
        self.setMinimumHeight(46)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def start(self, seconds: float):
        self.total = self.left = float(seconds)
        self._last = time.monotonic()
        self._t.start()
        self.setVisible(seconds > 0)
        self.update()

    def stop(self):
        self._t.stop()
        self.total = self.left = 0.0
        self.setVisible(False)

    def _tick(self):
        now = time.monotonic()
        self.left = max(0.0, self.left - (now - self._last))
        self._last = now
        if self.left <= 0:
            self._t.stop()
            self.finished.emit()
        self.update()

    def fraction(self):
        return self.left / self.total if self.total else 0.0

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(4, 6, -4, -6)
        rad = r.height() / 2
        bg = QPainterPath()
        bg.addRoundedRect(r, rad, rad)
        p.fillPath(bg, QColor(0, 0, 0, 22))
        frac = self.fraction()
        if frac > 0:
            a, b = (QColor("#9FB8A5"), QColor("#A9B8C6")) if self.low_stim else (QColor("#6BCB77"), QColor("#4D96FF"))
            t = 1 - frac
            col = QColor(int(a.red() + (b.red() - a.red()) * t), int(a.green() + (b.green() - a.green()) * t),
                         int(a.blue() + (b.blue() - a.blue()) * t))
            bar = QPainterPath()
            bar.addRoundedRect(QRectF(r.left(), r.top(), max(r.height(), r.width() * frac), r.height()), rad, rad)
            p.fillPath(bar, col)
        else:
            f = QFont("Segoe UI Emoji")
            f.setPixelSize(int(r.height() * 0.7))
            p.setFont(f)
            p.drawText(r, Qt.AlignCenter, "⏳ ✓")
        p.end()


class ScheduleScreen(QWidget):
    exitRequested = Signal()
    launchRequested = Signal(dict)      # akcja kroku: {"type": "lesson"|"game"|"comp"|"reading"|"aac", ...}

    def __init__(self, db, speaker, parent=None):
        super().__init__(parent)
        self.db = db
        self.speaker = speaker
        self.sch = None
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 10, 16, 14)
        head = QHBoxLayout()
        self.title = QLabel()
        self.title.setStyleSheet("font-size:24px; font-weight:bold;")
        self.btn_close = close_button()
        self.btn_close.clicked.connect(self.exitRequested.emit)
        head.addWidget(self.title, 1)
        head.addWidget(self.btn_close)
        root.addLayout(head)
        self.strip = QHBoxLayout()
        self.strip.setSpacing(18)
        root.addLayout(self.strip, 1)
        self.timer = QuietTimer()
        self.timer.setVisible(False)
        root.addWidget(self.timer)
        nav = QHBoxLayout()
        self.b_start = self._btn("▶  " + tr("Zacznij"), self._launch)
        self.b_done = self._btn("✓  " + tr("Zrobione"), self.mark_done)
        self.b_say = self._btn("🔊", self._say_current)
        self.b_say.setFixedWidth(120)
        nav.addWidget(self.b_say)
        nav.addWidget(self.b_start, 1)
        nav.addWidget(self.b_done, 1)
        root.addLayout(nav)
        QShortcut(QKeySequence("Ctrl+Shift+Q"), self, activated=self.exitRequested.emit)

    def _btn(self, text, fn):
        b = QPushButton(text)
        b.setFocusPolicy(Qt.NoFocus)
        b.setMinimumHeight(90)
        b.clicked.connect(fn)
        return b

    # ---------- start ----------
    def start(self, child_id, schedule_id):
        self.child = self.db.get_child(child_id)
        self.sch = self.db.get_schedule(schedule_id)
        self.steps = self.sch["steps"] if self.sch else []
        self.done = [False] * len(self.steps)
        self.cur = 0
        self.pal = palette_for(self.child)
        p = self.pal
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            ScheduleScreen {{ background:{p['bg']}; }}
            QLabel {{ color:{p['text']}; }}
            QPushButton {{ background:{p['tile']}; color:{p['text']}; border:3px solid {p['tile_border']};
                           border-radius:18px; font-size:28px; font-weight:bold; }}
            QPushButton:disabled {{ color:#bbb; border-color:#ddd; }}""")
        self.btn_close.setStyleSheet(close_button(p).styleSheet())
        self.timer.low_stim = is_low_stim(self.child)
        self.title.setText(f"📋 {self.sch['name']}" if self.sch else "📋 " + tr("Plan"))
        self.db.log(child_id, "session_start", {"module": "schedule", "label": self.sch and self.sch["name"]})
        self._render()
        self._enter_step()

    def stop(self):
        self.timer.stop()
        if self.sch:
            self.db.log(self.child["id"], "schedule_session", {
                "label": self.sch["name"], "steps": len(self.steps), "done": sum(self.done)})
            self.db.log(self.child["id"], "session_end", {"module": "schedule"})
        self.sch = None

    # ---------- widok ----------
    def _render(self):
        while self.strip.count():
            it = self.strip.takeAt(0)
            if it.widget():
                it.widget().setParent(None)
            elif it.layout():
                lay = it.layout()
                while lay.count():
                    x = lay.takeAt(0).widget()
                    if x:
                        x.setParent(None)
        first_then = self.sch and self.sch.get("kind") == "first_then"
        captions = [tr("NAJPIERW"), tr("POTEM")] if first_then else [str(i + 1) for i in range(len(self.steps))]
        for i, step in enumerate(self.steps):
            col = QVBoxLayout()
            cap = QLabel(captions[i] if i < len(captions) else "")
            cap.setAlignment(Qt.AlignCenter)
            cap.setStyleSheet(f"font-size:{30 if first_then else 22}px; font-weight:800;")
            col.addWidget(cap)
            tile = CardTile(step_card(step), self.pal)
            if self.done[i]:
                tile.highlight = "#9AA79F"
                tile.card = dict(tile.card, label="✓ " + tile.card["label"])
                tile.bg = "#E4E6E4"
            elif i == self.cur:
                tile.highlight = self.pal["accent"]
            tile.clicked.connect(lambda _=False, i=i: self._tap(i))
            col.addWidget(tile, 1)
            self.strip.addLayout(col, 1)
            if first_then and i == 0 and len(self.steps) > 1:
                arrow = QLabel("➜")
                arrow.setStyleSheet("font-size:64px;")
                arrow.setAlignment(Qt.AlignCenter)
                self.strip.addWidget(arrow)
        all_done = all(self.done) and self.steps
        step = self.steps[self.cur] if self.steps and not all_done else None
        self.b_start.setEnabled(self._runnable(step))
        self.b_done.setEnabled(bool(step))
        if all_done:
            self.title.setText(f"📋 {self.sch['name']} · " + tr("Wygrana! Wszystko zrobione!") + " 👏 😊 👏")

    def _enter_step(self):
        self.timer.stop()
        if not self.steps or all(self.done):
            return
        step = self.steps[self.cur]
        if float(step.get("minutes") or 0) > 0:
            self.timer.start(float(step["minutes"]) * 60)
        self._say_current()

    def _say_current(self):
        if not self.steps or all(self.done):
            return
        step = self.steps[self.cur]
        rate = float(self.child.get("speech_rate") or 1.0)
        pre = tr("Najpierw") if (self.sch.get("kind") == "first_then" and self.cur == 0) else \
              tr("Potem") if self.sch.get("kind") == "first_then" else tr("Teraz")
        self.speaker.speak_cards([{"label": pre}, step_card(step)], rate,
                                 bool(self.child.get("prefer_caregiver_voice")), gap_ms=150)

    def _tap(self, i):
        if i < len(self.steps):
            self.speaker.speak_cards([step_card(self.steps[i])], float(self.child.get("speech_rate") or 1.0),
                                     bool(self.child.get("prefer_caregiver_voice")))

    def _runnable(self, step) -> bool:
        """Czy krok ma aktywność do uruchomienia. Gra głosowa przy blokadzie w profilu: nie (v0.6)."""
        act = (step or {}).get("action")
        if not act:
            return False
        return not (act.get("type") == "game" and not game_allowed(self.child, act.get("key")))

    def _launch(self):
        step = self.steps[self.cur] if self.steps else None
        if self._runnable(step):
            self.timer.stop()
            self.launchRequested.emit(dict(step["action"]))

    def mark_done(self):
        """Odhacza bieżący krok i przechodzi do następnego niezrobionego."""
        if not self.steps or all(self.done):
            return
        self.done[self.cur] = True
        nxt = next((i for i in range(len(self.steps)) if not self.done[i]), None)
        if nxt is not None:
            self.cur = nxt
        self._render()
        if nxt is None:
            self.timer.stop()
            if self.child.get("praise"):
                self.speaker.speak_text(tr("Brawo! Wygrana! Wszystko zrobione!"), float(self.child.get("speech_rate") or 1.0))
        else:
            self._enter_step()

    def resume(self):
        """Powrót z aktywności uruchomionej z planu: krok uznajemy za zrobiony."""
        self.mark_done()
