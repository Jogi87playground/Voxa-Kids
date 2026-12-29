"""Skanowanie jednym przyciskiem (Switch Access) dla Trybu Dziecka.

Dla dzieci z MPD lub trudnościami motorycznymi korzystających z przycisku terapeutycznego
(switch USB/Bluetooth wysyłającego Spację lub Enter):
- kolejne kafelki i przyciski robocze ekranu są spokojnie podświetlane wyraźną ramką,
- naciśnięcie Spacji lub Enter aktywuje aktualnie wskazany przycisk,
- przycisk wyjścia z PIN-em („✕ Zamknij”) i awaryjny „■ STOP” są celowo pomijane w pętli
  automatycznej, aby dziecko nie zamykało sesji przypadkowo,
- tempo skanowania (1,1 s / 1,8 s / 2,8 s) jest w pełni bezpieczne wg WCAG 2.3.1 (< 1 Hz).
"""
from PySide6.QtCore import QEvent, QObject, QPoint, QRect, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QAbstractButton, QApplication, QWidget

from ..config import palette_for

SWITCH_CHOICES = [
    (0, "wyłączone (zwykły dotyk i mysz)"),
    (2800, "bardzo wolne – co 2,8 s (na początek nauki ze switchem)"),
    (1800, "spokojne – co 1,8 s"),
    (1100, "szybsze – co 1,1 s"),
]


class _ScanOverlay(QWidget):
    """Przezroczysta dla myszy ramka wskazująca aktualnie skanowany kafelek."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setFocusPolicy(Qt.NoFocus)
        self.color = QColor("#F28C38")
        self.hide()

    def highlight_widget(self, target: QWidget, host: QWidget, color_hex: str):
        if target is None or not target.isVisible():
            self.hide()
            return
        tl = target.mapTo(host, QPoint(0, 0))
        pad = 5
        self.color = QColor(color_hex or "#F28C38")
        self.setGeometry(QRect(tl.x() - pad, tl.y() - pad, target.width() + 2 * pad, target.height() + 2 * pad))
        self.show()
        self.raise_()
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(3, 3, -3, -3)
        p.setPen(QPen(QColor("#FFFFFF"), 8))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(r, 18, 18)
        p.setPen(QPen(self.color, 5))
        p.drawRoundedRect(r, 18, 18)
        p.end()


class SwitchScanner(QObject):
    """Kontroler automatycznego skanowania kafelków w MainWindow."""

    def __init__(self, main_window):
        super().__init__(main_window)
        self.win = main_window
        self.overlay = _ScanOverlay(main_window)
        self.interval_ms = 0
        self.idx = -1
        self._targets = []
        self._color = "#F28C38"
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.advance)
        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self)

    def configure_for_child(self, child: dict | None):
        ms = int((child or {}).get("switch_scan") or 0)
        pal = palette_for(child or {})
        self._color = pal.get("accent") or "#F28C38"
        if ms <= 0 or not getattr(self.win, "_in_child", False):
            self.stop()
            return
        self.interval_ms = max(800, ms)
        self.idx = -1
        self.timer.start(self.interval_ms)
        QTimer.singleShot(80, self.advance)

    def stop(self):
        self.timer.stop()
        self.interval_ms = 0
        self.idx = -1
        self._targets = []
        self.overlay.hide()

    def collect_targets(self) -> list:
        """Aktywne przyciski bieżącego ekranu Trybu Dziecka w kolejności góra→dół, lewo→prawo."""
        if not getattr(self.win, "_in_child", False):
            return []
        scr = self.win.stack.currentWidget()
        if scr is None or scr is getattr(self.win, "caregiver", None):
            return []
        excluded = {
            getattr(scr, "btn_close", None),
            getattr(scr, "lock", None),
            getattr(self.win, "b_stop", None),
        }
        items = []
        for b in scr.findChildren(QAbstractButton):
            if b in excluded or b.objectName() == "autoNextBtn" or not b.isEnabled() or b.isHidden() or not b.isVisibleTo(scr):
                continue
            if b.width() < 20 or b.height() < 20:
                continue
            pt = b.mapTo(self.win, QPoint(0, 0))
            items.append(((pt.y() // 48), pt.x(), b))
        items.sort(key=lambda t: (t[0], t[1]))
        out = [b for _, _, b in items]
        b_plan = getattr(self.win, "b_plan", None)
        if b_plan is not None and b_plan.isEnabled() and not b_plan.isHidden():
            out.append(b_plan)
        return out

    def current_target(self):
        if 0 <= self.idx < len(self._targets):
            t = self._targets[self.idx]
            if t is not None and t.isEnabled() and not t.isHidden():
                return t
        return None

    def advance(self):
        if self.interval_ms <= 0 or not getattr(self.win, "_in_child", False):
            self.stop()
            return
        self._targets = self.collect_targets()
        if not self._targets:
            self.idx = -1
            self.overlay.hide()
            return
        self.idx = (self.idx + 1) % len(self._targets)
        self.overlay.highlight_widget(self._targets[self.idx], self.win, self._color)

    def trigger_current(self) -> bool:
        target = self.current_target()
        if target is None:
            self._targets = self.collect_targets()
            if not self._targets:
                return False
            self.idx = 0
            target = self._targets[0]
        target.click()
        if self.timer.isActive():
            self.idx = -1
            self.timer.start(self.interval_ms)
            QTimer.singleShot(120, self.advance)
        return True

    def eventFilter(self, obj, ev):
        if (self.interval_ms > 0 and getattr(self.win, "_in_child", False)
                and ev.type() == QEvent.KeyPress and not ev.isAutoRepeat()):
            # Jeśli otwarte jest modalne okno PIN opiekuna, nie przechwytuj klawiszy
            active_modal = QApplication.activeModalWidget()
            if active_modal is not None:
                return False
            # W grach głosowych z klawiaturowym trybem demo Spacja udaje mikrofon
            scr = self.win.stack.currentWidget()
            if scr is getattr(self.win, "bio", None) and getattr(scr, "demo", False) and not getattr(scr, "calm", False):
                return False
            if ev.key() in (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter):
                if self.trigger_current():
                    return True
        return False
