"""Rolka myszy nie zmienia list, pól liczbowych ani suwaków, dopóki ich nie klikniesz (v0.6.2).

Bez tego przewijanie długiego formularza (np. „Ustawienia gier dla tego dziecka”) przestawiało
wartości, nad którymi akurat przejeżdżał kursor. Teraz:
  * pole reaguje na rolkę tylko wtedy, gdy ma fokus (po kliknięciu albo Tabem),
  * w przeciwnym razie rolka przewija stronę, na której pole leży.
Filtr działa w całym programie (instalowany raz w main.py).
"""
from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtWidgets import (QAbstractScrollArea, QAbstractSlider, QAbstractSpinBox, QApplication,
                               QComboBox, QScrollBar)

GUARDED = (QComboBox, QAbstractSpinBox, QAbstractSlider)


def _guarded(obj):
    """Pole chronione, którego dotyczy zdarzenie (także wewnętrzny QLineEdit spinboxa)."""
    w = obj
    for _ in range(2):
        if isinstance(w, GUARDED) and not isinstance(w, QAbstractScrollArea):
            if isinstance(w, QScrollBar):
                return None          # pasek przewijania strony – zostawiamy w spokoju
            return w
        w = w.parent() if hasattr(w, "parent") else None
        if w is None:
            return None
    return None


class WheelGuard(QObject):
    _busy = False

    def eventFilter(self, obj, ev):
        t = ev.type()
        if t == QEvent.Polish and isinstance(obj, GUARDED):
            if obj.focusPolicy() == Qt.WheelFocus:
                obj.setFocusPolicy(Qt.StrongFocus)     # rolka nie daje fokusu
            return False
        if t != QEvent.Wheel:
            return False
        if self._busy:
            return False
        w = _guarded(obj)
        if w is None or w.hasFocus():
            return False
        # przekaż rolkę najbliższemu przewijanemu rodzicowi, pole zostaje bez zmian
        p = w.parentWidget()
        while p is not None and not isinstance(p, QAbstractScrollArea):
            p = p.parentWidget()
        if p is not None:
            self._busy = True
            try:
                QApplication.sendEvent(p.viewport(), ev)
            finally:
                self._busy = False
        return True


_guard = None


def install(app=None):
    global _guard
    app = app or QApplication.instance()
    if app is not None and _guard is None:
        _guard = WheelGuard(app)
        app.installEventFilter(_guard)
    return _guard
