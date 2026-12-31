"""Wspólne widżety: kafelek karty, pasek zdań, okno PIN."""
from PySide6.QtCore import Qt, QRectF, Signal, QSize
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QLineEdit,
                               QPushButton, QScrollArea, QSizePolicy, QVBoxLayout, QWidget,
                               QAbstractButton)

from .. import symbols
from ..speaker import abs_media
from ..i18n import tr


def to_grey(pm: QPixmap) -> QPixmap:
    """Wersja czarno-biała obrazka (v0.6, paleta szara). Przezroczystość zostaje."""
    img = pm.toImage().convertToFormat(QImage.Format_ARGB32)
    grey = img.convertToFormat(QImage.Format_Grayscale8).convertToFormat(QImage.Format_ARGB32)
    grey.setAlphaChannel(img.convertToFormat(QImage.Format_Alpha8))
    return QPixmap.fromImage(grey)


def emoji_pixmap(emoji: str, size: int, grey: bool = False) -> QPixmap:
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.TextAntialiasing)
    f = QFont("Segoe UI Emoji")
    f.setPixelSize(int(size * 0.8))
    p.setFont(f)
    p.drawText(QRectF(0, 0, size, size), Qt.AlignCenter, emoji or "")
    p.end()
    return to_grey(pm) if grey else pm


def emoji_icon(emoji: str, size: int = 64, grey: bool = False):
    """Emoji narysowane jako ikona (duże i ostre, niezależnie od rozmiaru czcionki przycisku)."""
    from PySide6.QtGui import QIcon
    return QIcon(emoji_pixmap(emoji, size, grey))


class CardTile(QAbstractButton):
    """Duży kafelek: zdjęcie lub emoji + podpis. Bez dźwięków błędu, bez migotania."""

    def __init__(self, card: dict, palette: dict, bg: str = None, compact=False, parent=None, fitz=None):
        """fitz: None albo (tryb 'border'|'background', kolor) – Klucz Fitzgeralda."""
        super().__init__(parent)
        self.card = card
        self.pal = palette
        self.fitz = fitz
        self.bg = bg or palette["tile"]
        if fitz and fitz[0] == "background":
            self.bg = fitz[1]
        self.compact = compact
        self.show_label = True
        self.highlight = None      # kolor obwódki podświetlenia (np. podpowiedź w ćwiczeniu rozumienia)
        self._pix = None
        self._scaled_cache = (None, None)
        self.grey = bool(palette.get("grey_images"))   # v0.6: paleta szara = obrazki czarno-białe
        self._emoji_cache = {}
        img = abs_media(card.get("image_path"))
        if img:
            pm = symbols.load_pixmap(img, size=320, grey=self.grey)
            if pm is not None and not pm.isNull():
                self._pix = pm
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.NoFocus)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setAccessibleName(card.get("label", ""))
        self.setMinimumSize(QSize(70, 70) if compact else QSize(120, 120))

    def sizeHint(self):
        return QSize(90, 90) if self.compact else QSize(200, 200)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(4, 4, -4, -4)
        radius = min(r.width(), r.height()) * 0.12
        path = QPainterPath()
        path.addRoundedRect(r, radius, radius)
        bg = QColor(self.bg)
        if self.isDown():
            bg = bg.darker(112)
        p.fillPath(path, bg)
        if self.fitz and self.fitz[0] == "border":
            w = max(4, int(min(r.width(), r.height()) * 0.05)) if not self.compact else 4
            inner = QPainterPath()
            inner.addRoundedRect(r.adjusted(w / 2, w / 2, -w / 2, -w / 2), radius, radius)
            p.setPen(QPen(QColor(self.fitz[1]), w))
            p.drawPath(inner)
        else:
            p.setPen(QPen(QColor(self.pal["tile_border"]), 3 if not self.compact else 2))
            p.drawPath(path)

        if self.highlight:
            p.setPen(QPen(QColor(self.highlight), max(6, int(min(r.width(), r.height()) * 0.045))))
            p.drawPath(path)
        raw_label = self.card.get("label", "") if self.show_label else ""
        label = tr(raw_label) if (raw_label and self.card.get("child_id") is None) else raw_label
        label_h = r.height() * (0.24 if not self.compact else 0.3) if self.show_label else r.height() * 0.04
        img_rect = QRectF(r.left() + r.width() * 0.08, r.top() + r.height() * 0.06,
                          r.width() * 0.84, r.height() - label_h - r.height() * 0.08)
        if self._pix:
            sz = img_rect.size().toSize()
            key = (sz.width(), sz.height())
            if self._scaled_cache[0] == key:
                pm = self._scaled_cache[1]
            else:
                pm = self._pix.scaled(sz, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                self._scaled_cache = (key, pm)
            x = img_rect.center().x() - pm.width() / 2
            y = img_rect.center().y() - pm.height() / 2
            clip = QPainterPath()
            clip.addRoundedRect(QRectF(x, y, pm.width(), pm.height()), 10, 10)
            p.save()
            p.setClipPath(clip)
            p.drawPixmap(int(x), int(y), pm)
            p.restore()
        elif self.grey:
            side = max(12, int(min(img_rect.width(), img_rect.height()) * 0.9))
            pm = self._emoji_cache.get(side)
            if pm is None:
                pm = self._emoji_cache[side] = emoji_pixmap(self.card.get("emoji") or "⬜", side, grey=True)
            p.drawPixmap(int(img_rect.center().x() - side / 2), int(img_rect.center().y() - side / 2), pm)
        else:
            emoji = self.card.get("emoji") or "⬜"
            f = QFont("Segoe UI Emoji")
            f.setPixelSize(max(12, int(min(img_rect.width(), img_rect.height()) * 0.72)))
            p.setFont(f)
            p.setPen(QColor(self.pal["text"]))
            p.drawText(img_rect, Qt.AlignCenter, emoji)

        f = QFont("Segoe UI")
        f.setBold(True)
        size = int(label_h * 0.55)
        f.setPixelSize(max(10, size))
        while size > 10:
            f.setPixelSize(size)
            p.setFont(f)
            if p.fontMetrics().horizontalAdvance(label) <= r.width() * 0.92:
                break
            size -= 1
        p.setFont(f)
        p.setPen(QColor(self.pal["text"]))
        p.drawText(QRectF(r.left(), r.bottom() - label_h, r.width(), label_h - 4),
                   Qt.AlignCenter, label)
        p.end()


class SentenceBar(QScrollArea):
    """Pasek zdań AAC: ułożone karty od lewej do prawej."""
    cardClicked = Signal(int)  # indeks karty w zdaniu

    def __init__(self, palette, parent=None):
        super().__init__(parent)
        self.pal = palette
        self.fitz_fn = None   # card -> (tryb, kolor) | None
        self.cards = []
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setFrameShape(QScrollArea.NoFrame)
        self._inner = QWidget()
        self._lay = QHBoxLayout(self._inner)
        self._lay.setContentsMargins(8, 4, 8, 4)
        self._lay.setSpacing(6)
        self.setWidget(self._inner)
        self._hint = QLabel(tr("Dotknij obrazka, aby ułożyć zdanie"))
        self._refresh()

    def set_palette(self, pal):
        self.pal = pal
        self._refresh()

    def add(self, card):
        self.cards.append(card)
        self._refresh()
        self.horizontalScrollBar().setValue(self.horizontalScrollBar().maximum())

    def pop(self):
        if self.cards:
            self.cards.pop()
            self._refresh()

    def clear(self):
        self.cards = []
        self._refresh()

    def _refresh(self):
        while self._lay.count():
            w = self._lay.takeAt(0).widget()
            if w:
                w.setParent(None)
        self._inner.setStyleSheet(f"background:{self.pal['bar']}; border-radius:14px;")
        h = max(80, self.height() - 16)
        if not self.cards:
            self._hint = QLabel(tr("Dotknij obrazka, aby ułożyć zdanie"))
            self._hint.setStyleSheet(f"color:{self.pal['text']}; font-size:22px; background:transparent;")
            self._lay.addWidget(self._hint)
        for i, c in enumerate(self.cards):
            t = CardTile(c, self.pal, compact=True, fitz=self.fitz_fn(c) if self.fitz_fn else None)
            t.setFixedSize(int(h * 0.95), h)
            t.clicked.connect(lambda _=False, i=i: self.cardClicked.emit(i))
            self._lay.addWidget(t)
        self._lay.addStretch(1)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._refresh()


class PinDialog(QDialog):
    """PIN opiekuna z blokadą czasową.

    mode="exit"    – wyjście z Trybu Dziecka: Panel opiekuna / Zamknij program / Anuluj
    mode="startup" – start programu: Otwórz panel / Zamknij program
    ``check_fn(pin)`` zwraca PinResult (albo bool – zgodność wstecz).
    """
    PANEL, QUIT = 1, 2

    def __init__(self, check_fn, parent=None, mode="exit", hint=""):
        super().__init__(parent)
        from PySide6.QtCore import QTimer
        self.mode = mode
        self.setWindowTitle(tr("Wyjście z Trybu Dziecka") if mode == "exit" else "AC Uklara Kids · " + tr("Panel Opiekuna"))
        self.check_fn = check_fn
        self.choice = 0
        lay = QVBoxLayout(self)
        t = QLabel(tr("Wpisz PIN opiekuna:") if mode == "exit" else
                   tr("🔒 Panel Opiekuna jest chroniony PIN-em.") + "\n" + tr("Wpisz PIN opiekuna:"))
        t.setStyleSheet("font-size:18px;")
        lay.addWidget(t)
        self.edit = QLineEdit()
        self.edit.setEchoMode(QLineEdit.Password)
        self.edit.setMaxLength(8)
        self.edit.setStyleSheet("font-size:26px; padding:6px;")
        lay.addWidget(self.edit)
        self.msg = QLabel(hint)
        self.msg.setWordWrap(True)
        self.msg.setStyleSheet("color:#a33;" if not hint else "color:#b35a00;")
        lay.addWidget(self.msg)
        row = QHBoxLayout()
        b_panel = QPushButton(tr("⚙  Panel opiekuna") if mode == "exit" else tr("🔓  Otwórz panel"))
        b_quit = QPushButton(tr("✕  Zamknij program"))
        buttons = [b_panel, b_quit]
        if mode == "exit":
            b_cancel = QPushButton(tr("Anuluj"))
            b_cancel.clicked.connect(self.reject)
            buttons.append(b_cancel)
        for b in buttons:
            b.setMinimumHeight(44)
            b.setStyleSheet("font-size:15px; padding:0 14px;")
            row.addWidget(b)
        b_panel.setDefault(True)
        b_panel.clicked.connect(lambda: self._ok(self.PANEL))
        if mode == "exit":
            b_quit.clicked.connect(lambda: self._ok(self.QUIT))
        else:  # przy starcie zamknięcie programu nie wymaga PIN-u
            b_quit.clicked.connect(self.reject)
        self._ok_buttons = [b_panel] + ([b_quit] if mode == "exit" else [])
        lay.addLayout(row)
        probe = getattr(check_fn, "__self__", None)
        if probe is not None and hasattr(probe, "has_recovery_code") and probe.has_recovery_code():
            b_rec = QPushButton(tr("🔑 Nie pamiętam PIN-u (kod odzyskiwania)"))
            b_rec.setFlat(True)
            b_rec.setStyleSheet("font-size:13px; text-decoration:underline;")
            b_rec.clicked.connect(lambda: self._recover_pin(probe))
            lay.addWidget(b_rec, 0, Qt.AlignRight)
        self.edit.returnPressed.connect(lambda: self._ok(self.PANEL))
        self.edit.setFocus()
        self._lock_left = 0
        self._lock_timer = QTimer(self, interval=1000)
        self._lock_timer.timeout.connect(self._lock_tick)

    def _ok(self, choice):
        if self._lock_left > 0:
            return
        res = self.check_fn(self.edit.text())
        ok = res if isinstance(res, bool) else res.ok
        if ok:
            self.choice = choice
            self.accept()
            return
        self.edit.clear()
        self.msg.setStyleSheet("color:#a33;")
        if isinstance(res, bool):
            self.msg.setText(tr("Nieprawidłowy PIN."))
        else:
            self.msg.setText(res.message())
            if res.locked_s > 0:
                self._start_lock(res.locked_s)
                return
        self.edit.setFocus()

    def _start_lock(self, secs):
        self._lock_left = int(secs)
        self.edit.setEnabled(False)
        for b in self._ok_buttons:
            b.setEnabled(False)
        self._lock_timer.start()

    def _lock_tick(self):
        self._lock_left -= 1
        if self._lock_left <= 0:
            self._lock_timer.stop()
            self.edit.setEnabled(True)
            for b in self._ok_buttons:
                b.setEnabled(True)
            self.msg.setText(tr("Możesz spróbować ponownie."))
            self.edit.setFocus()
        else:
            self.msg.setText(tr("Za dużo błędnych prób. Spróbuj ponownie za {s} s.", s=self._lock_left))

    def showEvent(self, e):
        super().showEvent(e)
        # blokada mogła zacząć się wcześniej (np. przy poprzednim oknie PIN)
        res = None
        try:
            probe = getattr(self.check_fn, "__self__", None)
            if probe is not None and hasattr(probe, "pin_locked_seconds"):
                res = probe.pin_locked_seconds()
        except Exception:
            res = None
        if res:
            self.msg.setText(tr("Za dużo błędnych prób. Spróbuj ponownie za {s} s.", s=res))
            self._start_lock(res)

    def _recover_pin(self, db):
        from PySide6.QtWidgets import QFormLayout, QMessageBox
        if self._lock_left > 0:
            return
        d = QDialog(self)
        d.setWindowTitle(tr("Odzyskiwanie PIN-u"))
        f = QFormLayout(d)
        e_code = QLineEdit()
        e_code.setPlaceholderText("VOXA-XXXX-XXXX")
        e_pin1 = QLineEdit()
        e_pin1.setEchoMode(QLineEdit.Password)
        e_pin1.setMaxLength(8)
        e_pin1.setPlaceholderText(tr("4–8 cyfr"))
        e_pin2 = QLineEdit()
        e_pin2.setEchoMode(QLineEdit.Password)
        e_pin2.setMaxLength(8)
        f.addRow(tr("Kod odzyskiwania:"), e_code)
        f.addRow(tr("Nowy PIN:"), e_pin1)
        f.addRow(tr("Powtórz nowy PIN:"), e_pin2)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(d.accept)
        bb.rejected.connect(d.reject)
        f.addRow(bb)
        if d.exec() != QDialog.Accepted:
            return
        p1, p2 = e_pin1.text().strip(), e_pin2.text().strip()
        if p1 != p2:
            QMessageBox.warning(self, "AC Uklara Kids", tr("Wpisane PIN-y różnią się."))
            return
        try:
            ok = db.reset_pin_with_recovery(e_code.text().strip(), p1)
        except ValueError as e:
            QMessageBox.warning(self, "AC Uklara Kids", str(e))
            return
        if ok:
            QMessageBox.information(self, "AC Uklara Kids", tr("PIN został zmieniony. Kod odzyskiwania został zużyty."))
            self.choice = self.PANEL
            self.accept()
        else:
            locked = db.pin_locked_seconds() if hasattr(db, "pin_locked_seconds") else 0
            if locked:
                self._start_lock(locked)
            QMessageBox.warning(self, "AC Uklara Kids", tr("Nieprawidłowy kod odzyskiwania."))


def close_button(palette: dict = None):
    """Duży, widoczny przycisk „✕ Zamknij” dla rodzica/terapeuty (otwiera okno PIN)."""
    b = QPushButton(tr("✕  Zamknij"))
    b.setFocusPolicy(Qt.NoFocus)
    b.setToolTip(tr("Zamknij Tryb Dziecka (wymaga PIN-u opiekuna). Skrót: Ctrl+Shift+Q"))
    b.setFixedSize(150, 48)
    border = (palette or {}).get("tile_border", "#999")
    text = (palette or {}).get("text", "#333")
    b.setStyleSheet(f"QPushButton {{ font-size:17px; font-weight:bold; color:{text}; background:rgba(255,255,255,0.85);"
                    f" border:2px solid {border}; border-radius:12px; }}"
                    f"QPushButton:pressed {{ background:#eee; }}")
    return b
