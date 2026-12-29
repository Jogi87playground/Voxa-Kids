"""Gry głosowe v0.5, zbudowane na tym samym analizatorze (RMS, czas trwania, F0, ZCR).

Zasady jak w pozostałych grach: każda próba się liczy, nie ma dźwięków błędu ani porażek.
Logika (`tick`) jest oddzielona od rysowania, więc da się ją testować na sztucznych stanach.
"""
import math
import random

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QPixmap, QRadialGradient

from .analyzer import SR
from .games import BioGame, _mix

try:
    import sounddevice as sd
except Exception:
    sd = None


# ------------------------------------------------------------------ dźwięk z pamięci
def play_array(x: np.ndarray, sr: int = SR) -> float:
    """Odtwarza tablicę próbek (bez zapisu na dysk). Zwraca czas trwania w sekundach (0 bez dźwięku)."""
    if x is None or not len(x):
        return 0.0
    dur = len(x) / float(sr)
    if sd is None:
        return dur
    try:
        sd.play(np.asarray(x, dtype=np.float32), sr)
    except Exception:
        pass
    return dur


def stop_audio():
    if sd is not None:
        try:
            sd.stop()
        except Exception:
            pass


def parrot_voice(x: np.ndarray, factor: float = 1.25, sr: int = SR) -> np.ndarray:
    """Papuzi głos: przyspieszenie i podwyższenie (resampling), normalizacja, łagodne wejście i wyjście."""
    x = np.asarray(x, dtype=np.float32).ravel()
    if x.size < 16:
        return x
    x = x - float(np.mean(x))
    if factor and abs(factor - 1.0) > 1e-3:
        idx = np.arange(0, x.size - 1, factor)
        x = np.interp(idx, np.arange(x.size), x).astype(np.float32)
    peak = float(np.max(np.abs(x))) or 1.0
    x = x / peak * 0.8
    n = min(int(0.012 * sr), x.size // 4)
    if n > 1:
        ramp = np.linspace(0.0, 1.0, n, dtype=np.float32)
        x[:n] *= ramp
        x[-n:] *= ramp[::-1]
    return x.astype(np.float32)


def knock(long: bool, sr: int = SR) -> np.ndarray:
    """Stukanie dzięcioła: krótki stuk albo dłuższe „trrrr” (seria stuków)."""
    def one(f=900.0, d=0.06):
        t = np.arange(int(d * sr)) / sr
        return (np.sin(2 * np.pi * f * t) * np.exp(-t * 60)).astype(np.float32)
    if not long:
        return 0.6 * one()
    gap = np.zeros(int(0.035 * sr), dtype=np.float32)
    parts = []
    for _ in range(8):
        parts += [0.45 * one(820.0, 0.05), gap]
    return np.concatenate(parts)


def _emoji_font(px):
    f = QFont("Segoe UI Emoji")
    f.setPixelSize(max(8, int(px)))
    return f


# ======================================================================== 🐭 myszka i kotek
class MouseGame(BioGame):
    """Myszka idzie tylko przy głosie w zielonej strefie głośności (min < poziom < max)."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.lo = float(self.s.get("mouse_lo", 0.12))
        self.hi = float(self.s.get("mouse_hi", 0.60))
        if self.hi <= self.lo:
            self.hi = min(1.0, self.lo + 0.2)
        self.need = float(self.s.get("mouse_need_s", 5.0))
        self.progress = 0.0
        self.cat_eye = 0.0       # 0 śpi, 1 jedno oko otwarte i ziewa
        self.pause = 0.0
        self.zone = ""           # '' | 'quiet' | 'ok' | 'loud'
        self.level = 0.0
        self.rest = 0.0

    def tick(self, st, dt):
        super().tick(st, dt)
        self.level = st.level if st.active else 0.0
        self.pause = max(0.0, self.pause - dt)
        if self.rest > 0:
            self.rest -= dt
            if self.rest <= 0:
                self.progress = 0.0
            self.cat_eye = max(0.0, self.cat_eye - dt * 0.5)
            return
        if not st.active:
            self.zone = ""
        elif st.level > self.hi:
            self.zone = "loud"
            self.cat_eye = 1.0
            self.pause = 1.0          # myszka staje na sekundę i czeka, aż głos się uspokoi
        elif st.level >= self.lo:
            self.zone = "ok"
            if self.pause <= 0:
                self.progress = min(1.0, self.progress + dt / self.need)
        else:
            self.zone = "quiet"
        if self.zone != "loud":
            self.cat_eye = max(0.0, self.cat_eye - dt * 0.5)
        if self.progress >= 1.0 and self.rest <= 0:
            self.rest = 3.0
            self.reward(QPointF(self.width() * 0.86, self.height() * 0.7))

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        low = self.low_stim
        self.sky(p, "#E9ECE8" if low else "#FFF1D6", "#DCE2DC" if low else "#F6DDB8")
        p.setPen(Qt.NoPen)
        floor_y = h * 0.74
        p.setBrush(QColor("#CBD2CB" if low else "#C98F5A"))
        p.drawRect(QRectF(0, floor_y, w, h - floor_y))
        # kotek na poduszce
        cx, cy = w * 0.5, h * 0.42
        R = min(w, h) * 0.13
        p.setBrush(QColor("#D5D9DD" if low else "#B7A3E0"))
        p.drawEllipse(QPointF(cx, cy + R * 0.9), R * 2.0, R * 0.45)
        cat = QColor("#B9B3AA" if low else "#F2A65A")
        p.setBrush(cat)
        breathe = math.sin(self.t * 1.2) * R * 0.03 if self.cat_eye < 0.3 else 0
        p.drawEllipse(QPointF(cx + R * 0.5, cy + R * 0.35), R * 1.25, R * 0.62 + breathe)
        hx, hy = cx - R * 0.65, cy + R * 0.05
        for dx in (-0.45, 0.45):
            ear = QPainterPath()
            ear.moveTo(hx + dx * R - R * 0.25, hy - R * 0.35)
            ear.lineTo(hx + dx * R, hy - R * 0.95)
            ear.lineTo(hx + dx * R + R * 0.25, hy - R * 0.35)
            ear.closeSubpath()
            p.drawPath(ear)
        p.drawEllipse(QPointF(hx, hy), R * 0.62, R * 0.55)
        p.setPen(QPen(QColor("#5A4636"), max(2.0, R * 0.05)))
        p.setBrush(Qt.NoBrush)
        # lewe oko zawsze śpi, prawe otwiera się przy krzyku
        p.drawArc(QRectF(hx - R * 0.38, hy - R * 0.12, R * 0.22, R * 0.14), 200 * 16, 140 * 16)
        if self.cat_eye > 0.3:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#FFF7D6"))
            p.drawEllipse(QPointF(hx + R * 0.27, hy - R * 0.05), R * 0.11, R * 0.11 * self.cat_eye)
            p.setBrush(QColor("#3A2E1F"))
            p.drawEllipse(QPointF(hx + R * 0.27, hy - R * 0.05), R * 0.04, R * 0.09 * self.cat_eye)
            p.setBrush(QColor("#8C4A3A"))
            p.drawEllipse(QPointF(hx, hy + R * 0.25), R * 0.1, R * 0.13 * self.cat_eye)   # ziewnięcie
        else:
            p.drawArc(QRectF(hx + R * 0.16, hy - R * 0.12, R * 0.22, R * 0.14), 200 * 16, 140 * 16)
            f = QFont("Segoe UI", 1, QFont.Bold)
            f.setPixelSize(int(R * 0.3))
            p.setFont(f)
            p.setPen(QColor(90, 90, 120, 150))
            drift = (self.t * 0.3) % 1.0 if self.anim else 0.3
            p.drawText(QPointF(hx + R * 0.6, hy - R * (0.6 + drift * 0.5)), "z")
        # ser i myszka
        p.setPen(Qt.NoPen)
        x0, x1 = w * 0.1, w * 0.84
        p.setBrush(QColor("#E3DAB3" if low else "#FFD43B"))
        cheese = QPainterPath()
        cheese.moveTo(x1 + 10, floor_y)
        cheese.lineTo(x1 + 70, floor_y)
        cheese.lineTo(x1 + 70, floor_y - 40)
        cheese.closeSubpath()
        p.drawPath(cheese)
        mx = x0 + (x1 - x0) * self.progress
        step = math.sin(self.t * 12) * 3 if (self.zone == "ok" and self.pause <= 0 and self.anim) else 0
        my = floor_y - 18 + step
        mouse = QColor("#A9A9A9" if low else "#9AA0A6")
        p.setBrush(mouse)
        p.drawEllipse(QPointF(mx, my), 30, 18)
        p.drawEllipse(QPointF(mx + 26, my - 6), 14, 12)
        p.setBrush(QColor("#E8B4B8"))
        p.drawEllipse(QPointF(mx + 22, my - 20), 9, 9)
        p.setBrush(QColor("#222"))
        p.drawEllipse(QPointF(mx + 32, my - 8), 2.6, 2.6)
        p.setPen(QPen(mouse.darker(120), 3))
        p.setBrush(Qt.NoBrush)
        tail = QPainterPath()
        tail.moveTo(mx - 28, my + 4)
        tail.cubicTo(mx - 50, my - 10, mx - 60, my + 16, mx - 76, my)
        p.drawPath(tail)
        # pasek strefy głośności (z boku, mały)
        bx, by, bw, bh = w - 40, h * 0.18, 18, h * 0.5
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 25))
        p.drawRoundedRect(QRectF(bx, by, bw, bh), 9, 9)
        p.setBrush(QColor("#9DC7A6" if low else "#7BD389"))
        p.drawRect(QRectF(bx, by + bh * (1 - self.hi), bw, bh * (self.hi - self.lo)))
        p.setBrush(QColor("#37403A" if low else "#2D3047"))
        ly = by + bh * (1 - min(1.0, self.level))
        p.drawRoundedRect(QRectF(bx - 6, ly - 3, bw + 12, 6), 3, 3)
        text = {"loud": "Ciii… kotek śpi. Spokojniej.", "quiet": "Troszkę głośniej.",
                "": "Mów spokojnie, a myszka pójdzie po ser."}.get(self.zone, "")
        self.caption(p, text)
        self.draw_sparks(p)
        self.draw_score(p, None)
        p.end()


# ======================================================================== 🦜 papuga echo
class ParrotGame(BioGame):
    """Dziecko mówi → pauza → papuga powtarza (bufor tylko w RAM, odtwarzanie podwyższonym głosem)."""
    praise_ok = False

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.pause_s = float(self.s.get("parrot_pause_s", 0.8))
        self.factor = 1.25 if self.s.get("parrot_funny", True) else 1.0
        self.phase = "listen"     # listen | speak | cool
        self.left = 0.0
        self.hop = 0.0
        self.heard = False
        self.echoes = 0

    def setup(self):
        mic = self.ctx.get("mic")
        if mic is not None:
            mic.analyzer.enable_capture(float(self.s.get("parrot_max_s", 4.0)))

    def take(self):
        mic = self.ctx.get("mic")
        return mic.take_utterance(self.pause_s) if mic is not None else None

    def clear(self):
        mic = self.ctx.get("mic")
        if mic is not None:
            mic.clear_capture()

    def tick(self, st, dt):
        super().tick(st, dt)
        self.hop = max(0.0, self.hop - dt)
        if self.phase == "listen":
            self.heard = st.active or self.heard
            utt = self.take()
            if utt is not None:
                voice = parrot_voice(utt, self.factor)
                self.left = max(0.6, play_array(voice)) + 0.1
                self.phase = "speak"
                self.hop = self.left
                self.heard = False
                self.echoes += 1
                self.reward(QPointF(self.width() * 0.55, self.height() * 0.3))
        elif self.phase == "speak":
            self.left -= dt
            self.clear()                      # mikrofon słyszy papugę – tego nie powtarzamy
            if self.left <= 0:
                self.phase, self.left = "cool", 0.4
        else:
            self.left -= dt
            self.clear()
            if self.left <= 0:
                self.phase = "listen"

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        low = self.low_stim
        self.sky(p, "#E6ECE8" if low else "#C8F2D9", "#EEF0EE" if low else "#F4FFF6")
        p.setPen(Qt.NoPen)
        # gałąź
        p.setBrush(QColor("#B8AE9C" if low else "#8B5E3C"))
        p.drawRoundedRect(QRectF(w * 0.2, h * 0.66, w * 0.6, 18), 9, 9)
        # ramka „twoja kolej” wokół papugi
        cx = w * 0.5
        bounce = abs(math.sin(self.t * 9)) * 22 if (self.phase == "speak" and self.anim) else \
            (abs(math.sin(self.t * 9)) * 8 if self.phase == "speak" else 0)
        cy = h * 0.47 - bounce
        R = min(w, h) * 0.16
        if self.phase == "listen":
            glow = QColor("#7D9483" if low else "#2ECC71")
            glow.setAlpha(110 + int(60 * math.sin(self.t * 2.5)) if self.anim else 150)
            p.setPen(QPen(glow, 10))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(QRectF(cx - R * 1.9, h * 0.08, R * 3.8, h * 0.7), 28, 28)
            p.setPen(Qt.NoPen)
        body = QColor("#A7B5AA" if low else "#2ECC71")
        wing = QColor("#8FA195" if low else "#1E9E57")
        p.setBrush(QColor("#C9B8A8" if low else "#3498DB"))       # ogon
        tail = QPainterPath()
        tail.moveTo(cx - R * 0.2, cy + R * 0.8)
        tail.lineTo(cx - R * 0.5, cy + R * 1.9)
        tail.lineTo(cx + R * 0.2, cy + R * 1.9)
        tail.lineTo(cx + R * 0.3, cy + R * 0.8)
        tail.closeSubpath()
        p.drawPath(tail)
        p.setBrush(body)
        p.drawEllipse(QPointF(cx, cy + R * 0.35), R * 0.75, R * 0.95)
        p.drawEllipse(QPointF(cx + R * 0.1, cy - R * 0.55), R * 0.55, R * 0.5)
        p.setBrush(wing)
        p.drawEllipse(QPointF(cx - R * 0.35, cy + R * 0.4), R * 0.35, R * 0.7)
        p.setBrush(QColor("#D8C9A8" if low else "#F7C548"))
        beak = QPainterPath()
        open_ = 0.25 if self.phase == "speak" and int(self.t * 8) % 2 else 0.0
        beak.moveTo(cx + R * 0.5, cy - R * 0.6)
        beak.lineTo(cx + R * 1.0, cy - R * (0.45 - open_))
        beak.lineTo(cx + R * 0.5, cy - R * 0.3)
        beak.closeSubpath()
        p.drawPath(beak)
        p.setBrush(QColor("white"))
        p.drawEllipse(QPointF(cx + R * 0.28, cy - R * 0.65), R * 0.13, R * 0.13)
        p.setBrush(QColor("#222"))
        p.drawEllipse(QPointF(cx + R * 0.3, cy - R * 0.65), R * 0.06, R * 0.06)
        if self.phase == "speak":
            self.caption(p, "🦜 Papuga powtarza…", y=0.82)
        elif self.phase == "listen":
            self.caption(p, "Twoja kolej! Powiedz coś do papugi." if not self.heard else "Słucham…", y=0.82)
        self.draw_sparks(p)
        self.draw_score(p, None)
        p.end()

    def hideEvent(self, e):
        stop_audio()
        super().hideEvent(e)


# ======================================================================== 🚂 pociąg na światłach
ANIMALS = ["🐰", "🐻", "🦊", "🐸", "🐷", "🐥", "🐼", "🐨"]


class TrainGame(BioGame):
    """Maszyna stanów GO / WAIT: zielone = głos jedzie, czerwone = cisza, by zwierzątko wsiadło."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.need = float(self.s.get("train_need_s", 3.0))
        self.wait = float(self.s.get("train_wait_s", 2.5))
        self.stations = int(self.s.get("train_stations", 4))
        self.mode = "GO"
        self.progress = 0.0
        self.silence = 0.0
        self.board_t = 0.0
        self.boarded = []
        self.animal = ANIMALS[0]
        self.talking_on_red = False
        self.rest = 0.0

    @property
    def light(self):
        if self.mode == "GO":
            return "yellow" if self.progress >= 0.85 else "green"
        if self.mode == "WAIT_SILENCE":
            return "yellow" if self.silence >= self.wait * 0.6 else "red"
        return "green"

    def tick(self, st, dt):
        BioGame.tick(self, st, dt)
        if self.rest > 0:
            self.rest -= dt
            if self.rest <= 0:
                self.boarded = []
                self.progress = 0.0
                self.mode = "GO"
            return
        if self.mode == "GO":
            if st.active:
                self.progress = min(1.0, self.progress + dt / self.need)
            if self.progress >= 1.0:
                self.mode = "WAIT_SILENCE"
                self.silence = 0.0
                self.animal = ANIMALS[len(self.boarded) % len(ANIMALS)]
        elif self.mode == "WAIT_SILENCE":
            self.talking_on_red = st.active
            if st.active:
                self.silence = 0.0              # zwierzątka grzecznie czekają na peronie
            else:
                self.silence += dt
            if self.silence >= self.wait:
                self.mode = "BOARD"
                self.board_t = 1.2
                self.boarded.append(self.animal)
                self.reward(QPointF(self.width() * 0.8, self.height() * 0.5))
        elif self.mode == "BOARD":
            self.board_t -= dt
            if self.board_t <= 0:
                if len(self.boarded) >= self.stations:
                    self.rest = 3.0
                    self.mode = "DONE"
                else:
                    self.mode = "GO"
                    self.progress = 0.0

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        low = self.low_stim
        self.sky(p, "#E4EAEE" if low else "#9FD8FF", "#EEF0EE" if low else "#E9F7FF")
        p.setPen(Qt.NoPen)
        ground = h * 0.7
        p.setBrush(QColor("#CDD5CE" if low else "#8BD17C"))
        p.drawRect(QRectF(0, ground, w, h - ground))
        # tory
        p.setBrush(QColor("#9A8F85" if low else "#7A5C45"))
        for i in range(int(w / 40) + 1):
            p.drawRect(QRectF(i * 40, ground + 8, 22, 10))
        p.setBrush(QColor("#8A8F94"))
        p.drawRect(QRectF(0, ground + 6, w, 4))
        # stacja z peronem i światłem
        sx = w * 0.8
        p.setBrush(QColor("#D7CFC4" if low else "#E8C07D"))
        p.drawRect(QRectF(sx - 40, ground - 24, w * 0.2 + 40, 24))
        p.setBrush(QColor("#555"))
        p.drawRect(QRectF(sx + 70, ground - 150, 10, 130))
        p.drawRoundedRect(QRectF(sx + 55, ground - 230, 40, 92), 10, 10)
        on = self.light
        cols = {"red": "#E74C3C", "yellow": "#F1C40F", "green": "#2ECC71"}
        for i, name in enumerate(("red", "yellow", "green")):
            c = QColor(cols[name]) if on == name else QColor("#3C3C3C")
            if low and on == name:
                c = c.lighter(115)
            p.setBrush(c)
            p.drawEllipse(QPointF(sx + 75, ground - 214 + i * 28), 11, 11)
        # zwierzątko czeka na peronie
        if self.mode in ("GO", "WAIT_SILENCE"):
            p.setFont(_emoji_font(46))
            p.setPen(QColor("#000"))
            bob = math.sin(self.t * 3) * 3 if self.anim else 0
            nxt = ANIMALS[len(self.boarded) % len(ANIMALS)]
            p.drawText(QRectF(sx - 10, ground - 90 + bob, 70, 64), Qt.AlignCenter, nxt)
        # pociąg
        x0, x1 = w * 0.08, sx - 30
        tx = x0 + (x1 - x0) * (self.progress if self.mode == "GO" else 1.0)
        loco = QColor("#8C9AA3" if low else "#E74C3C")
        wag = QColor("#AAB5AD" if low else "#3498DB")
        n_wag = max(1, len(self.boarded) + (1 if self.mode == "WAIT_SILENCE" else 0))
        for i in range(n_wag):
            wx = tx - 110 - i * 92
            p.setBrush(wag)
            p.drawRoundedRect(QRectF(wx, ground - 58, 84, 50), 8, 8)
            p.setBrush(QColor("#333"))
            p.drawEllipse(QPointF(wx + 18, ground - 4), 10, 10)
            p.drawEllipse(QPointF(wx + 66, ground - 4), 10, 10)
            if i < len(self.boarded):
                p.setFont(_emoji_font(34))
                p.setPen(QColor("#000"))
                p.drawText(QRectF(wx, ground - 100, 84, 50), Qt.AlignCenter, self.boarded[i])
                p.setPen(Qt.NoPen)
        p.setBrush(loco)
        p.drawRoundedRect(QRectF(tx - 20, ground - 76, 100, 68), 10, 10)
        p.drawRect(QRectF(tx + 42, ground - 104, 22, 30))
        p.setBrush(QColor("#FFE9A8"))
        p.drawRect(QRectF(tx - 8, ground - 66, 32, 26))
        p.setBrush(QColor("#333"))
        for dx in (0, 54):
            p.drawEllipse(QPointF(tx + dx, ground - 4), 13, 13)
        if self.mode == "GO" and self.anim and self.progress < 1.0:
            p.setBrush(QColor(255, 255, 255, 150))
            for i in range(3):
                ph = (self.t * 0.8 + i * 0.33) % 1.0
                p.drawEllipse(QPointF(tx + 53 - ph * 60, ground - 110 - ph * 70), 10 + ph * 14, 8 + ph * 10)
        text = ""
        if self.mode == "GO":
            text = "Zielone! „Czu-czu” albo „uuu” i jedziemy." if self.progress < 0.85 else "Uwaga, stacja!"
        elif self.mode == "WAIT_SILENCE":
            text = "Ciii… zwierzątko czeka." if self.talking_on_red else "Cisza… zwierzątko wsiada."
        elif self.mode == "BOARD":
            text = "Wsiadło!"
        self.caption(p, text, y=0.86)
        self.draw_sparks(p)
        self.draw_score(p, None)
        p.end()


# ======================================================================== 🪟 zaparowane okno
class FogGame(BioGame):
    """Dźwięk lub dmuchanie ściera mgłę z karty dziecka; po odsłonięciu lektor nazywa obrazek."""
    praise_ok = False
    COLS, ROWS = 6, 4

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.need = float(self.s.get("fog_need_s", 4.0))
        self.cleared = 0.0
        self.order = list(range(self.COLS * self.ROWS))
        random.shuffle(self.order)
        self.card = {"label": "piesek", "emoji": "🐶"}
        self.pix = None
        self.rest = 0.0
        self.recent = []

    def setup(self):
        self.next_card()

    def candidate_cards(self):
        db, child = self.ctx.get("db"), self.ctx.get("child")
        if db is None or not child:
            return []
        cards = db.list_cards(child_id=child["id"], **db.child_card_filter(child))
        return [c for c in cards if c.get("image_path") or c.get("emoji")]

    def next_card(self):
        from ...speaker import abs_media
        cards = self.candidate_cards()
        fresh = [c for c in cards if c["id"] not in self.recent] or cards
        if fresh:
            self.card = random.choice(fresh)
            self.recent = (self.recent + [self.card["id"]])[-5:]
        path = abs_media(self.card.get("image_path"))
        self.pix = QPixmap(path) if path else None
        if self.pix is not None and self.pix.isNull():
            self.pix = None
        self.cleared = 0.0
        random.shuffle(self.order)

    def tick(self, st, dt):
        super().tick(st, dt)
        if self.rest > 0:
            self.rest -= dt
            if self.rest <= 0:
                self.next_card()
            return
        if st.active:
            self.cleared = min(1.0, self.cleared + dt / self.need * (0.6 + st.level))
        if self.cleared >= 1.0:
            self.rest = 4.0
            self.reward(QPointF(self.width() / 2, self.height() * 0.2))
            self.name_card()

    def name_card(self):
        sp, child = self.ctx.get("speaker"), self.ctx.get("child") or {}
        if sp is not None and self.card.get("label"):
            sp.speak_cards([self.card], float(child.get("speech_rate") or 1.0),
                           prefer_caregiver=bool(child.get("prefer_caregiver_voice", 1)))

    def blob_alpha(self, i):
        """Przezroczystość chmurki i (1 = pełna mgła). Chmurki znikają po kolei, w losowej kolejności."""
        n = len(self.order)
        pos = self.order.index(i)
        x = self.cleared * n - pos
        return float(max(0.0, min(1.0, 1.0 - x)))

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        w, h = self.width(), self.height()
        low = self.low_stim
        self.sky(p, "#E9ECEA" if low else "#DDEBF7", "#EEF0EE" if low else "#F5F9FC")
        side = min(w * 0.62, h * 0.72)
        r = QRectF((w - side) / 2, h * 0.1, side, side)
        # ramka okna
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#C8C2B8" if low else "#FFFFFF"))
        p.drawRoundedRect(r.adjusted(-16, -16, 16, 16), 18, 18)
        p.setBrush(QColor("#FFFFFF"))
        p.drawRect(r)
        if self.pix is not None:
            pm = self.pix.scaled(int(side), int(side), Qt.KeepAspectRatio, Qt.SmoothTransformation)
            p.drawPixmap(int(r.center().x() - pm.width() / 2), int(r.center().y() - pm.height() / 2), pm)
        else:
            p.setFont(_emoji_font(side * 0.55))
            p.setPen(QColor("#000"))
            p.drawText(r, Qt.AlignCenter, self.card.get("emoji") or "🙂")
        # mgła: miękkie chmurki
        p.setPen(Qt.NoPen)
        base = QColor("#EEF1F3" if low else "#F4F7FA")
        cw, ch = side / self.COLS, side / self.ROWS
        for j in range(self.ROWS):
            for i in range(self.COLS):
                a = self.blob_alpha(j * self.COLS + i)
                if a <= 0:
                    continue
                c = QPointF(r.left() + (i + 0.5) * cw, r.top() + (j + 0.5) * ch)
                g = QRadialGradient(c, max(cw, ch) * 0.8)
                c1 = QColor(base)
                c1.setAlphaF(0.97 * a)
                c2 = QColor(base)
                c2.setAlphaF(0.0)
                g.setColorAt(0.0, c1)
                g.setColorAt(0.62, c1)
                g.setColorAt(1.0, c2)
                p.setBrush(g)
                p.drawEllipse(c, max(cw, ch) * 0.8, max(cw, ch) * 0.8)
        haze = QColor(base)
        haze.setAlphaF(0.35 * (1.0 - self.cleared))
        p.setBrush(haze)
        p.drawRect(r)
        # krzyżyk okna
        p.setBrush(QColor("#C8C2B8" if low else "#FFFFFF"))
        p.drawRect(QRectF(r.center().x() - 5, r.top(), 10, side))
        p.drawRect(QRectF(r.left(), r.center().y() - 5, side, 10))
        if self.rest > 0:
            self.caption(p, self.card.get("label", "").capitalize() + "!", y=0.86, alpha=220)
        else:
            self.caption(p, "Dmuchaj albo mów, a mgła zniknie.", y=0.86)
        self.draw_sparks(p)
        self.draw_score(p, None)
        p.end()


# ======================================================================== 🥁 dzięcioł i bębenek
PATTERNS = {
    1: ["SS", "SSS", "L", "SL", "SSSS"],
    2: ["SL", "LS", "SSL", "LL", "SLS"],
    3: ["SLS", "SSLL", "LSL", "SLSS", "LSSL"],
}
SHORT_MAX, LONG_MIN = 0.35, 0.45


def classify_duration(d: float):
    """'S' (krótki), 'L' (długi) lub None (stuknięcie). Strefę 0,35–0,45 s rozstrzygamy łagodnie po środku."""
    if d < 0.06:
        return None
    if d < SHORT_MAX:
        return "S"
    if d > LONG_MIN:
        return "L"
    return "S" if d < (SHORT_MAX + LONG_MIN) / 2 else "L"


class WoodpeckerGame(BioGame):
    praise_ok = False
    FOREST = ["🐿️", "🦉", "🦔", "🐦", "🦊", "🐞", "🐌", "🦋"]

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.level = int(self.s.get("wood_level", 1))
        self.patterns = list(PATTERNS.get(self.level, PATTERNS[1]))
        self.pi = 0
        self.pattern = self.patterns[0]
        self.got = []
        self.tries = 0
        self.phase = "intro"
        self.left = 1.0
        self.shown = 0
        self.peck = 0.0
        self.listened = 0.0
        self.since = 0.0
        self.heard_onset = False
        self.friends = []
        self.note = ""
        self._demo_steps = []

    # ---- pokaz rytmu ----
    def start_demo(self):
        self.phase = "demo"
        self.shown = 0
        self.got = []
        self._demo_steps = []
        t = 0.4
        for ch in self.pattern:
            dur = 0.7 if ch == "L" else 0.18
            self._demo_steps.append((t, ch, dur))
            t += dur + 0.4
        self.left = t + 0.2
        self._demo_t = 0.0

    def tick(self, st, dt):
        super().tick(st, dt)
        self.peck = max(0.0, self.peck - dt)
        if self.phase == "intro":
            self.left -= dt
            if self.left <= 0:
                self.start_demo()
            return
        if self.phase == "demo":
            self._demo_t += dt
            while self.shown < len(self._demo_steps) and self._demo_t >= self._demo_steps[self.shown][0]:
                _, ch, dur = self._demo_steps[self.shown]
                play_array(knock(ch == "L"))
                self.peck = dur
                self.shown += 1
            self.left -= dt
            if self.left <= 0:
                self.phase, self.left = "cool", 0.4
            return
        if self.phase == "cool":           # mikrofon mógł usłyszeć stukanie – zapominamy je
            self.left -= dt
            if self.left <= 0:
                self.phase = "listen"
                self.heard_onset = False
                self.since = 0.0
            return
        if self.phase == "listen":
            for e in st.events:
                if e[0] == "onset":
                    self.heard_onset = True
                elif e[0] == "end" and self.heard_onset:
                    c = classify_duration(e[2])
                    if c:
                        self.got.append(c)
            self.since = 0.0 if st.active else self.since + dt
            if len(self.got) >= len(self.pattern) or (self.got and self.since >= 1.5):
                self.judge()
            return
        if self.phase == "show":
            self.left -= dt
            if self.left <= 0:
                self.start_demo()

    def judge(self):
        ok = "".join(self.got[:len(self.pattern)]) == self.pattern
        if ok:
            self.friends.append(self.FOREST[len(self.friends) % len(self.FOREST)])
            self.reward(QPointF(self.width() * 0.3, self.height() * 0.35))
            self.note = "Tak samo! Ktoś wygląda z dziupli."
            self.tries = 0
            self.pi = (self.pi + 1) % len(self.patterns)
        else:
            self.tries += 1
            if self.tries >= 3:
                self.note = "Spróbujemy innego rytmu."
                self.tries = 0
                self.pi = (self.pi + 1) % len(self.patterns)
            else:
                self.note = "Posłuchaj jeszcze raz."
        self.pattern = self.patterns[self.pi]
        self.phase, self.left = "show", 2.2

    @staticmethod
    def _marks(p, s, cx, y, size, color):
        total = sum(size * (2.6 if ch == "L" else 1.0) + size * 0.8 for ch in s)
        x = cx - total / 2
        p.setBrush(QColor(color))
        p.setPen(Qt.NoPen)
        for ch in s:
            wdt = size * (2.6 if ch == "L" else 1.0)
            if ch == "L":
                p.drawRoundedRect(QRectF(x, y - size * 0.25, wdt, size * 0.5), size * 0.25, size * 0.25)
            else:
                p.drawEllipse(QRectF(x, y - size / 2, size, size))
            x += wdt + size * 0.8

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        low = self.low_stim
        self.sky(p, "#E6ECE8" if low else "#CFEFD2", "#EEF0EE" if low else "#F3FFF0")
        p.setPen(Qt.NoPen)
        # drzewo z dziuplą
        tx = w * 0.3
        p.setBrush(QColor("#B4A99A" if low else "#8B5E3C"))
        p.drawRect(QRectF(tx - 45, h * 0.12, 90, h * 0.88))
        p.setBrush(QColor("#C4CFC6" if low else "#5DBB63"))
        p.drawEllipse(QPointF(tx, h * 0.1), w * 0.2, h * 0.14)
        hole = QPointF(tx, h * 0.42)
        p.setBrush(QColor("#4A3626"))
        p.drawEllipse(hole, 30, 38)
        if self.friends:
            p.setFont(_emoji_font(44))
            p.setPen(QColor("#000"))
            p.drawText(QRectF(hole.x() - 34, hole.y() - 40, 68, 76), Qt.AlignCenter, self.friends[-1])
            p.setPen(Qt.NoPen)
        # dzięcioł na pniu
        bx, by = tx + 62 - (10 if self.peck > 0 and int(self.t * 20) % 2 else 0), h * 0.3
        p.setBrush(QColor("#B6BCC2" if low else "#2D3047"))
        p.drawEllipse(QPointF(bx + 20, by + 20), 22, 34)
        p.setBrush(QColor("#D9B3B3" if low else "#E63946"))
        p.drawEllipse(QPointF(bx + 14, by - 18), 16, 16)
        p.setBrush(QColor("#E3DAB3" if low else "#F7C548"))
        beak = QPainterPath()
        beak.moveTo(bx + 2, by - 22)
        beak.lineTo(bx - 22, by - 16)
        beak.lineTo(bx + 2, by - 12)
        beak.closeSubpath()
        p.drawPath(beak)
        p.setBrush(QColor("white"))
        p.drawEllipse(QPointF(bx + 10, by - 21), 4, 4)
        # tablica z rytmem
        px = w * 0.68
        p.setBrush(QColor(255, 255, 255, 200))
        p.drawRoundedRect(QRectF(px - w * 0.26, h * 0.18, w * 0.52, h * 0.44), 20, 20)
        f = QFont("Segoe UI", 1, QFont.Bold)
        f.setPixelSize(max(16, int(h * 0.035)))
        p.setFont(f)
        p.setPen(QColor(60, 60, 60, 200))
        p.drawText(QRectF(px - w * 0.25, h * 0.2, w * 0.5, h * 0.06), Qt.AlignCenter, "Dzięcioł:")
        p.drawText(QRectF(px - w * 0.25, h * 0.41, w * 0.5, h * 0.06), Qt.AlignCenter, "Ty:")
        shown = self.pattern if self.phase not in ("demo", "intro") else self.pattern[:self.shown]
        self._marks(p, shown, px, h * 0.33, max(18, h * 0.04), "#7D9483" if low else "#8B5E3C")
        self._marks(p, "".join(self.got), px, h * 0.54, max(18, h * 0.04), "#9AA79F" if low else "#2E86DE")
        text = {"intro": "Posłuchaj dzięcioła…", "demo": "Posłuchaj dzięcioła…", "cool": "Teraz Ty!",
                "listen": "Teraz Ty! ● krótko „pa”, ━ długo „baaa”", "show": self.note}.get(self.phase, "")
        self.caption(p, text, y=0.84)
        self.draw_sparks(p)
        self.draw_score(p, None)
        p.end()

    def hideEvent(self, e):
        stop_audio()
        super().hideEvent(e)


# ======================================================================== 🌈 zjeżdżalnia na tęczy
class RainbowGame(BioGame):
    """Nagroda za płynną zmianę wysokości głosu (ΔF0) w górę albo w dół w jednym wydechu."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.span = float(self.s.get("rainbow_span", 0.35))      # część zakresu głosu dziecka
        self.direction = 1 if self.s.get("rainbow_start", "up") == "up" else -1
        self.gliding = False
        self.p0 = 0.0
        self.best = 0.0
        self.pos = 0.0           # wyświetlana pozycja wózka 0..1
        self.gap = 0.0
        self.rest = 0.0
        self.trace = []

    def tick(self, st, dt):
        super().tick(st, dt)
        self.pos += (self.best - self.pos) * min(1.0, 6.0 * dt)
        if self.rest > 0:
            self.rest -= dt
            if self.rest <= 0:
                self.direction = -self.direction
                self.best = self.pos = 0.0
            return
        if st.active and st.kind == "voice" and st.f0:
            self.gap = 0.0
            if not self.gliding:
                self.gliding = True
                self.p0 = st.pitch
                self.trace = []
            self.trace = (self.trace + [st.pitch])[-60:]
            prog = (st.pitch - self.p0) * self.direction / max(0.05, self.span)
            self.best = max(self.best, min(1.0, prog))
            if self.best >= 1.0:
                self.rest = 2.5
                self.gliding = False
                self.reward(self._point(1.0))
        else:
            self.gap += dt
            if self.gap > 0.25:
                self.gliding = False
                self.best = max(0.0, self.best - dt * 0.5)    # powoli wraca, bez kary

    def _point(self, prog):
        w, h = self.width(), self.height()
        cx, cy = w / 2, h * 0.82
        R = min(w * 0.42, h * 0.66)
        # w górę: od lewej podstawy na szczyt; w dół: ze szczytu do prawej podstawy
        a = math.pi - prog * math.pi / 2 if self.direction > 0 else math.pi / 2 - prog * math.pi / 2
        return QPointF(cx + math.cos(a) * R * 0.86, cy - math.sin(a) * R * 0.86)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        low = self.low_stim
        self.sky(p, "#E4EAEE" if low else "#A8DBFF", "#EEF0EE" if low else "#F2FBFF")
        cx, cy = w / 2, h * 0.82
        R = min(w * 0.42, h * 0.66)
        bands = (["#D7C9C9", "#DDD3C6", "#DEDAC6", "#CBD6CB", "#C6D2DA", "#CCC8DA", "#D6CCD9"] if low else
                 ["#FF595E", "#FF924C", "#FFCA3A", "#8AC926", "#1982C4", "#4267AC", "#6A4C93"])
        bw = R * 0.045
        for i, col in enumerate(bands):
            rr = R * 0.86 + (3 - i) * bw
            p.setPen(QPen(QColor(col), bw + 1, Qt.SolidLine, Qt.FlatCap))
            p.setBrush(Qt.NoBrush)
            p.drawArc(QRectF(cx - rr, cy - rr, 2 * rr, 2 * rr), 0, 180 * 16)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#CDD8CE" if low else "#7CCB6A"))
        p.drawRect(QRectF(0, cy, w, h - cy))
        # meta
        goal = self._point(1.0)
        p.setBrush(QColor("#D8D2BE" if low else "#FFD166"))
        self._star(p, QPointF(goal.x(), goal.y() - 34), 18)
        # kropelka
        c = self._point(self.pos)
        drop = QPainterPath()
        r = max(16, h * 0.035)
        drop.moveTo(c.x(), c.y() - r * 1.8)
        drop.cubicTo(c.x() + r * 1.2, c.y() - r * 0.4, c.x() + r, c.y() + r, c.x(), c.y() + r)
        drop.cubicTo(c.x() - r, c.y() + r, c.x() - r * 1.2, c.y() - r * 0.4, c.x(), c.y() - r * 1.8)
        p.setBrush(QColor("#9FB3C8" if low else "#3FA9F5"))
        p.drawPath(drop)
        p.setBrush(QColor("white"))
        p.drawEllipse(QPointF(c.x() - r * 0.3, c.y() - r * 0.1), r * 0.18, r * 0.18)
        p.drawEllipse(QPointF(c.x() + r * 0.3, c.y() - r * 0.1), r * 0.18, r * 0.18)
        text = ("⤴ Z niskiego do wysokiego: uuuUUU!" if self.direction > 0
                else "⤵ Z wysokiego do niskiego: UUUuuu…")
        self.caption(p, text if self.rest <= 0 else "Hop! Zjeżdżamy dalej.", y=0.88)
        self.draw_sparks(p)
        self.draw_score(p, None)
        p.end()


EXTRA_CLASSES = {"mouse": MouseGame, "parrot": ParrotGame, "train": TrainGame, "fog": FogGame,
                 "woodpecker": WoodpeckerGame, "rainbow": RainbowGame}
