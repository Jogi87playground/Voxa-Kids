"""Kolory pomocnicze Panelu Opiekuna zależne od motywu systemu (jasny / ciemny).

W ciemnym motywie Windows szare opisy (#555, #666) były prawie niewidoczne na ciemnym tle.
"""
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QApplication

DARK_MUTED = "#B0B6BE"
DARK_MUTED_STRONG = "#C4C9D0"
LIGHT_MUTED = "#666666"
LIGHT_MUTED_STRONG = "#555555"


def is_dark() -> bool:
    app = QApplication.instance()
    if app is None:
        return False
    return app.palette().color(QPalette.Window).lightness() < 128


def muted(strong: bool = False) -> str:
    """Kolor opisów i podpowiedzi: czytelny w obu motywach."""
    if is_dark():
        return DARK_MUTED_STRONG if strong else DARK_MUTED
    return LIGHT_MUTED_STRONG if strong else LIGHT_MUTED
