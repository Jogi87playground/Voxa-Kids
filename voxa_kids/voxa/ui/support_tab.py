"""Zakładka „Wsparcie” w Panelu Opiekuna (v0.6.3): społeczność, poradnik HTML offline i wsparcie projektu."""
import os

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from .. import APP_BRAND, APP_NAME, APP_VERSION, i18n
from ..config import BASE_DIR
from ..i18n import tr

GUIDE_FILES = {
    "pl": "poradnik_pl.html",
    "en": "guide_en.html",
    "ru": "rukovodstvo_ru.html",
    "zh": "zhinan_zh.html",
}


def guide_path(code: str = None) -> str:
    """Zwraca ścieżkę do pliku HTML poradnika w katalogu docks/ dla wskazanego lub aktywnego języka."""
    lang = (code or i18n.current() or "pl").strip().lower()
    fname = GUIDE_FILES.get(lang, "index.html")
    docks_dir = os.path.join(BASE_DIR, "docks")
    cand = os.path.join(docks_dir, fname)
    if os.path.isfile(cand):
        return cand
    idx = os.path.join(docks_dir, "index.html")
    return idx if os.path.isfile(idx) else cand

LINKS = [
    ("🌐", "Strona", "https://aquariuscodex.com"),
    ("🎵", "TikTok", "https://www.tiktok.com/@jogin87"),
    ("📘", "Facebook", "https://www.facebook.com/profile.php?id=100024754463985"),
    ("☕", "Wsparcie (Ko-fi)", "https://ko-fi.com/jogin87"),
]


def support_html() -> str:
    rows = "".join(
        f"<p style='font-size:17px; margin:10px 0'>{emo}&nbsp; <b>{tr(name)}:</b> "
        f"<a href='{url}'>{url}</a></p>" for emo, name, url in LINKS)
    return (tr("<p style='margin:0'><span style='font-size:13px'>{app_brand}</span> <span "
        "style='font-size:26px; font-weight:bold'>{app_name}</span> <span "
        "style='font-size:13px'>v{app_version}</span></p><h2>🌐 Community &amp; Support</h2>{rows}<h3 "
        "style='margin-top:18px'>📄 Licencja</h3><p>AC Uklara Kids jest przeznaczony dla <b>rodziców i "
        "dzieci w domu</b> i w tym zakresie jest <b>bezpłatny</b>. Kod źródłowy jest dostępny do "
        "wglądu (Source Available), ale nie jest open source.</p><p>Terapeuci, gabinety, placówki i "
        "każde użycie komercyjne wymagają <b>pisemnej zgody autora</b>: contact@aquariuscodex.com. "
        "Nie wolno sprzedawać ani rozpowszechniać programu.</p><p>Pełny tekst: pliki <b>LICENSE</b> "
        "(EN) i <b>LICENCJA.txt</b> (PL) obok programu. Licencje bibliotek: "
        "<b>THIRD_PARTY_LICENSES_pl.txt</b>.</p><p style='margin-top:18px'>Program działa w całości "
        "na tym komputerze. Linki otwierają się w przeglądarce dopiero po kliknięciu; AC Uklara Kids "
        "niczego sam nie wysyła do internetu.</p>", app_brand=APP_BRAND, app_name=APP_NAME, app_version=APP_VERSION, rows=rows))


class SupportTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 20, 24, 20)
        top_row = QHBoxLayout()
        self.b_guide = QPushButton(tr("📖 Otwórz Poradnik HTML (offline)"))
        self.b_guide.setMinimumHeight(42)
        self.b_guide.setStyleSheet(
            "background:#F28C38; color:white; font-weight:bold; padding:8px 18px; "
            "border-radius:8px; font-size:15px;"
        )
        self.b_guide.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(guide_path())))
        top_row.addWidget(self.b_guide)
        top_row.addStretch(1)
        lay.addLayout(top_row)
        self.label = QLabel(support_html())
        self.label.setTextFormat(Qt.RichText)
        self.label.setOpenExternalLinks(True)
        self.label.setTextInteractionFlags(Qt.TextBrowserInteraction)
        self.label.setWordWrap(True)
        self.label.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        lay.addWidget(self.label)
        lay.addStretch(1)
