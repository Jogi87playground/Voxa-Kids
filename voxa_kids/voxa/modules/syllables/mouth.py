"""Rysowany wzór ułożenia ust dla samogłosek (bez zdjęć, spokojna grafika)."""
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

# szerokość, wysokość otwarcia (względem rozmiaru), grubość warg, widoczne zęby
SHAPES = {
    "a": (0.56, 0.46, 0.07, False),
    "o": (0.38, 0.40, 0.09, False),
    "u": (0.22, 0.20, 0.12, False),
    "e": (0.56, 0.26, 0.07, True),
    "i": (0.66, 0.12, 0.06, True),
    "y": (0.50, 0.16, 0.07, True),
}


class MouthWidget(QWidget):
    def __init__(self, low_stim=False, parent=None):
        super().__init__(parent)
        self.vowel = "a"
        self.low_stim = low_stim
        self.talk = 0.0      # 0..1 – animacja „mówienia”
        self.closed_start = False
        self.setMinimumSize(220, 220)

    def set_vowel(self, v, closed_start=False):
        self.vowel = v if v in SHAPES else "a"
        self.closed_start = closed_start
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        s = min(self.width(), self.height())
        cx, cy = self.width() / 2, self.height() / 2
        skin = QColor("#F3D2B8") if not self.low_stim else QColor("#E3D9D0")
        lip = QColor("#D9727A") if not self.low_stim else QColor("#B99A9A")
        p.setPen(Qt.NoPen)
        p.setBrush(skin)
        p.drawEllipse(QPointF(cx, cy), s * 0.46, s * 0.46)
        # nos – delikatnie
        p.setBrush(skin.darker(108))
        p.drawEllipse(QPointF(cx, cy - s * 0.27), s * 0.07, s * 0.05)

        w, h, th, teeth = SHAPES[self.vowel]
        k = 1.0
        if self.talk > 0:
            k = 0.55 + 0.45 * abs(math.sin(self.talk * math.pi))
        if self.closed_start and self.talk > 0 and self.talk < 0.15:
            k = 0.05
        W, H = s * w, max(s * 0.02, s * h * k)
        mouth = QRectF(cx - W / 2, cy + s * 0.08 - H / 2, W, H)
        # wargi
        p.setBrush(lip)
        p.drawRoundedRect(mouth.adjusted(-s * th, -s * th, s * th, s * th), (H + 2 * s * th) / 2,
                          (H + 2 * s * th) / 2)
        # wnętrze
        p.setBrush(QColor("#5B2A2E") if not self.low_stim else QColor("#6E5A5C"))
        p.drawRoundedRect(mouth, H / 2, H / 2)
        if teeth and H > s * 0.05:
            p.setBrush(QColor("white"))
            p.drawRect(QRectF(mouth.left() + W * 0.15, mouth.top(), W * 0.7, H * 0.32))
        if self.vowel in ("a", "o") and H > s * 0.15:
            p.setBrush(QColor("#E88A93") if not self.low_stim else QColor("#C9A3A6"))
            p.drawEllipse(QPointF(cx, mouth.bottom() - H * 0.2), W * 0.25, H * 0.18)
        p.end()
