"""Generator fizycznych kart AAC do druku (PDF A4) z liniami cięcia.

Dziecko nie nosi laptopa do łazienki ani na plac zabaw: te same karty (własne zdjęcia,
symbole z biblioteki, emoji), wydrukowane, wycięte i zalaminowane, tworzą papierową część
tablicy wymiany obrazkowej AAC.
"""
import math

from PySide6.QtCore import QMarginsF, QPointF, QRectF, Qt
from PySide6.QtGui import (QColor, QFont, QImage, QPageLayout, QPageSize, QPainter, QPainterPath,
                           QPdfWriter, QPen)

from .. import APP_NAME, APP_VERSION, fitzgerald, symbols
from ..speaker import abs_media
from ..i18n import tr

DPI = 300
MM = DPI / 25.4
SIZES_CM = [4, 5, 6, 7, 8]


def emoji_image(emoji: str, px: int) -> QImage:
    """Emoji rysowane rastrowo (kolorowe także w PDF)."""
    img = QImage(px, px, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.TextAntialiasing)
    f = QFont("Segoe UI Emoji")
    f.setPixelSize(int(px * 0.8))
    p.setFont(f)
    p.drawText(QRectF(0, 0, px, px), Qt.AlignCenter, emoji or "⬜")
    p.end()
    return img


def layout(size_cm, margin_mm=10, gap_mm=0):
    """(kolumny, wiersze) na stronie A4 dla kart size_cm × size_cm."""
    w_mm, h_mm = 210 - 2 * margin_mm, 297 - 2 * margin_mm - 8   # 8 mm na stopkę
    cell = size_cm * 10 + gap_mm
    return max(1, int(w_mm // cell)), max(1, int(h_mm // cell))


def render_pdf(cards, path, size_cm=5, labels=True, fitz_mode="off", low_stim=False, categories=None,
               title=""):
    """cards: lista dictów kart. Zwraca liczbę stron."""
    cols, rows = layout(size_cm)
    per_page = cols * rows
    pages = max(1, math.ceil(len(cards) / per_page))
    w = QPdfWriter(path)
    w.setPageSize(QPageSize(QPageSize.A4))
    w.setPageMargins(QMarginsF(0, 0, 0, 0), QPageLayout.Millimeter)
    w.setResolution(DPI)
    w.setTitle(title or tr("Karty AAC do druku"))
    w.setCreator(f"{APP_NAME} {APP_VERSION}")
    p = QPainter(w)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    cell = size_cm * 10 * MM
    margin = 10 * MM
    x0 = (210 * MM - cols * cell) / 2
    y0 = margin
    categories = categories or {}
    for page in range(pages):
        if page:
            w.newPage()
        chunk = cards[page * per_page:(page + 1) * per_page]
        for i, card in enumerate(chunk):
            r = QRectF(x0 + (i % cols) * cell, y0 + (i // cols) * cell, cell, cell)
            _draw_card(p, card, r, labels, fitz_mode, low_stim, categories.get(card.get("category_id")))
        # linie cięcia: przerywane, szare, na całej siatce
        n_rows = math.ceil(len(chunk) / cols)
        pen = QPen(QColor("#9A9A9A"), 0.25 * MM, Qt.DashLine)
        p.setPen(pen)
        for c in range(cols + 1):
            x = x0 + c * cell
            p.drawLine(QPointF(x, y0 - 4 * MM), QPointF(x, y0 + n_rows * cell + 4 * MM))
        for rr in range(n_rows + 1):
            y = y0 + rr * cell
            p.drawLine(QPointF(x0 - 4 * MM, y), QPointF(x0 + cols * cell + 4 * MM, y))
        f = QFont("Segoe UI")
        f.setPixelSize(int(2.6 * MM))
        p.setFont(f)
        p.setPen(QColor("#777"))
        foot = tr("{x} · {app_name} · strona {x2}/{pages} · wytnij wzdłuż linii przerywanych", x=title or tr("Karty AAC"), app_name=APP_NAME, x2=page + 1, pages=pages)
        p.drawText(QRectF(10 * MM, 297 * MM - 16 * MM, 190 * MM, 12 * MM), Qt.AlignCenter | Qt.TextWordWrap, foot)
    p.end()
    return pages


def _draw_card(p, card, cell, labels, fitz_mode, low_stim, category):
    pad = 2.5 * MM
    r = cell.adjusted(pad, pad, -pad, -pad)
    rad = r.width() * 0.08
    path = QPainterPath()
    path.addRoundedRect(r, rad, rad)
    col = None
    if fitz_mode and fitz_mode != "off":
        col = QColor(fitzgerald.color(fitzgerald.pos_of(card, category), low_stim))
    p.fillPath(path, col if (col and fitz_mode == "background") else QColor("white"))
    bw = (2.2 if col and fitz_mode == "border" else 0.5) * MM
    p.setPen(QPen(col if (col and fitz_mode == "border") else QColor("#444"), bw))
    p.drawPath(path)
    label_h = r.height() * 0.2 if labels else 0
    inner = r.adjusted(r.width() * 0.08, r.height() * 0.07, -r.width() * 0.08, -label_h - r.height() * 0.04)
    img = None
    src = abs_media(card.get("image_path"))
    if src:
        img = symbols.load_image(src, size=512)
    if img is None:
        img = emoji_image(card.get("emoji") or "⬜", 512)
    s = img.size().scaled(inner.size().toSize(), Qt.KeepAspectRatio)
    text_rect = QRectF(inner.center().x() - s.width() / 2, inner.center().y() - s.height() / 2, s.width(), s.height())
    p.drawImage(text_rect, img)
    if labels:
        f = QFont("Segoe UI")
        f.setBold(True)
        size = int(label_h * 0.6)
        while size > 8:
            f.setPixelSize(size)
            p.setFont(f)
            if p.fontMetrics().horizontalAdvance(card.get("label", "")) <= r.width() * 0.9:
                break
            size -= 2
        p.setPen(QColor("#222"))
        p.drawText(QRectF(r.left(), r.bottom() - label_h - r.height() * 0.03, r.width(), label_h),
                   Qt.AlignCenter, card.get("label", ""))
