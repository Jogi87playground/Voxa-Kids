"""Tryb Dziecka: pełny ekran, duże pola, zero dźwięków błędu, wyjście tylko PIN-em."""
import math

from PySide6.QtCore import Qt, QSize, QTimer, Signal, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (QGraphicsOpacityEffect, QGridLayout, QHBoxLayout, QLabel,
                               QPushButton, QSizePolicy, QVBoxLayout, QWidget)

from ..config import is_low_stim, palette_for
from .. import fitzgerald, symbols
from ..speaker import abs_media
from .widgets import CardTile, SentenceBar, close_button, emoji_icon
from ..i18n import tr

GRID_SHAPES = {1: (1, 1), 2: (1, 2), 4: (2, 2), 6: (2, 3), 8: (2, 4), 12: (3, 4), 16: (4, 4)}
CORE_WORDS = ("tak", "nie", "chcę", "jeszcze", "pomóż", "koniec")


class ChildMode(QWidget):
    exitRequested = Signal()
    calmExerciseRequested = Signal()

    def __init__(self, db, speaker, parent=None):
        super().__init__(parent)
        self.db = db
        self.speaker = speaker
        self.child = None
        self.pal = None
        self.categories = []
        self.cat_idx = 0
        self.page = 0
        self.cards = []

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        # --- pasek zdań + akcje ---
        head = QHBoxLayout()
        self.title = QLabel("")
        self.title.setObjectName("childTitle")
        head.addWidget(self.title, 1)
        self.btn_calm = QPushButton("🌙  " + tr("Usypianie misia"))
        self.btn_calm.setObjectName("childCalmBtn")
        self.btn_calm.setFocusPolicy(Qt.NoFocus)
        self.btn_calm.setMinimumHeight(44)
        self.btn_calm.clicked.connect(self.calmExerciseRequested.emit)
        head.addWidget(self.btn_calm)
        self.btn_close = close_button()
        self.btn_close.clicked.connect(self.exitRequested.emit)
        head.addWidget(self.btn_close)
        root.addLayout(head)

        top = QHBoxLayout()
        self.bar = SentenceBar({"bar": "#eee", "text": "#333", "tile": "#fff", "tile_border": "#999"})
        self.bar.setMinimumHeight(120)
        self.bar.setMaximumHeight(150)
        self.bar.cardClicked.connect(self._speak_one_from_bar)
        top.addWidget(self.bar, 1)
        self.btn_speak = self._action("🔊\n" + tr("Powiedz"), self.speak_sentence)
        self.btn_back = self._action("⌫\n" + tr("Cofnij"), self.bar_pop)
        self.btn_clear = self._action("🗑\n" + tr("Wyczyść"), self.bar_clear)
        for b in (self.btn_speak, self.btn_back, self.btn_clear):
            top.addWidget(b)
        root.addLayout(top)

        # --- stały pasek słów rdzeniowych AAC (Core Vocabulary / Motor Planning) ---
        self.core_host = QWidget()
        self.core_row = QHBoxLayout(self.core_host)
        self.core_row.setContentsMargins(0, 0, 0, 0)
        self.core_row.setSpacing(8)
        self._core_buttons = []
        root.addWidget(self.core_host)

        # --- kategorie ---
        self.cat_row = QGridLayout()
        self.cat_row.setSpacing(8)
        root.addLayout(self.cat_row)

        # --- siatka kart + strzałki ---
        mid = QHBoxLayout()
        self.btn_prev = self._nav("◀", lambda: self._turn(-1))
        self.btn_next = self._nav("▶", lambda: self._turn(1))
        self.grid_host = QWidget()
        self.grid = QGridLayout(self.grid_host)
        self.grid.setSpacing(14)
        self.grid.setContentsMargins(0, 0, 0, 0)
        mid.addWidget(self.btn_prev)
        mid.addWidget(self.grid_host, 1)
        mid.addWidget(self.btn_next)
        root.addLayout(mid, 1)

        # --- stopka: pochwała ---
        bottom = QHBoxLayout()
        self.praise = QLabel("")
        self.praise.setAlignment(Qt.AlignCenter)
        self._praise_fx = QGraphicsOpacityEffect(self.praise)
        self.praise.setGraphicsEffect(self._praise_fx)
        self._praise_fx.setOpacity(0.0)
        self._praise_timer = QTimer(self)
        self._praise_timer.setSingleShot(True)
        self._praise_timer.timeout.connect(lambda: self._praise_fx.setOpacity(0.0))
        self._praise_anim = None
        bottom.addStretch(1)
        bottom.addWidget(self.praise, 3)
        bottom.addStretch(1)
        root.addLayout(bottom)

        QShortcut(QKeySequence("Ctrl+Shift+Q"), self, activated=self.exitRequested.emit)

    # ---------- budowa ----------
    def _action(self, text, fn):
        b = QPushButton(text)
        b.setFocusPolicy(Qt.NoFocus)
        b.setFixedSize(130, 120)
        b.setObjectName("action")
        b.clicked.connect(fn)
        return b

    def _nav(self, text, fn):
        b = QPushButton(text)
        b.setFocusPolicy(Qt.NoFocus)
        b.setFixedWidth(80)
        b.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)
        b.clicked.connect(fn)
        return b

    def start(self, child_id):
        self._stop_praise()
        self.child = self.db.get_child(child_id)
        self.pal = palette_for(self.child)
        self._filter = self.db.child_card_filter(self.child)
        self.categories = [c for c in self.db.list_categories()
                           if self.db.list_cards(c["id"], child_id, **self._filter)]
        self._cat_names = {c["id"]: c["name"] for c in self.db.list_categories()}
        mode = self.child.get("fitzgerald") or "off"
        self.bar.fitz_fn = self._fitz if mode != "off" else None
        self.cat_idx = 0
        self.page = 0
        self.bar.clear()
        self._style()
        self._build_core_bar()
        self._build_categories()
        self._load_category()
        self.db.log(child_id, "session_start")

    def stop(self):
        self._stop_praise()
        if self.child:
            self.db.log(self.child["id"], "session_end")
        self.speaker.player.stop()

    def _stop_praise(self):
        self._praise_timer.stop()
        if self._praise_anim is not None:
            self._praise_anim.stop()
            self._praise_anim = None
        self._praise_fx.setOpacity(0.0)

    def _style(self):
        p = self.pal
        big = "font-size:30px; font-weight:bold;"
        self.setStyleSheet(f"""
            ChildMode {{ background:{p['bg']}; }}
            QPushButton {{ background:{p['tile']}; color:{p['text']}; border:3px solid {p['tile_border']};
                           border-radius:18px; {big} }}
            QPushButton:pressed {{ background:{p['bar']}; }}
            QPushButton:disabled {{ color:transparent; border-color:transparent; background:transparent; }}
            QPushButton#action {{ font-size:21px; }}
            QLabel {{ color:{p['text']}; font-size:34px; font-weight:bold; }}
        """)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.btn_speak.setStyleSheet(f"background:{p['accent']}; color:white; font-size:22px;"
                                     f"border-radius:18px; border:none; font-weight:bold;")
        self.btn_calm.setStyleSheet(f"QPushButton#childCalmBtn {{ background:{p['tile']}; color:{p['text']}; "
                                    f"border:2px solid {p['accent']}; border-radius:14px; font-size:17px; "
                                    f"font-weight:bold; padding:4px 14px; }}"
                                    f"QPushButton#childCalmBtn:pressed {{ background:{p['bar']}; }}")
        self.btn_close.setStyleSheet(close_button(p).styleSheet())
        self.title.setStyleSheet(f"font-size:20px; color:{p['text']};")
        lvl = int(self.child.get("current_level") or 1)
        self.title.setText(f"{self.child['name']} · " + tr("poziom") + f" {lvl}")
        self.bar.set_palette(p)

    def _build_core_bar(self):
        while self.core_row.count():
            w = self.core_row.takeAt(0).widget()
            if w:
                w.setParent(None)
        self._core_buttons = []
        if not self.child or not self.child.get("core_bar", 1):
            self.core_host.hide()
            return
        all_cards = self.db.list_cards(child_id=self.child["id"])
        by_lbl = {}
        for c in all_cards:
            key = (c.get("label") or "").strip().lower()
            if key and key not in by_lbl:
                by_lbl[key] = c
        p = self.pal
        grey = bool(p.get("grey_images"))
        for word in CORE_WORDS:
            card = by_lbl.get(word)
            if not card:
                continue
            disp_lbl = tr(card["label"]) if card.get("child_id") is None else card["label"]
            b = QPushButton(disp_lbl)
            b.setObjectName("coreBtn")
            b.setFocusPolicy(Qt.NoFocus)
            b.setMinimumHeight(56)
            b.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            path = abs_media(card.get("image_path"))
            if path:
                pm = symbols.load_pixmap(path, 38, grey=grey)
                if pm:
                    b.setIcon(QIcon(pm))
                    b.setIconSize(QSize(34, 34))
            elif card.get("emoji"):
                b.setIcon(emoji_icon(card["emoji"], 64, grey=grey))
                b.setIconSize(QSize(32, 32))
            fitz = self._fitz(card)
            border = f"3px solid {fitz[1]}" if fitz else f"2px solid {p['accent']}"
            b.setStyleSheet(f"QPushButton#coreBtn {{ background:{p['bar']}; color:{p['text']}; "
                            f"border:{border}; border-radius:14px; font-size:19px; font-weight:bold; "
                            f"padding:4px 8px; }}"
                            f"QPushButton#coreBtn:pressed {{ background:{p['tile']}; }}")
            b.clicked.connect(lambda _=False, card=card: self.tap(card))
            self.core_row.addWidget(b)
            self._core_buttons.append(b)
        self.core_host.setVisible(bool(self._core_buttons))

    def _build_categories(self):
        while self.cat_row.count():
            w = self.cat_row.takeAt(0).widget()
            if w:
                w.setParent(None)
        self._cat_buttons = []
        for i, c in enumerate(self.categories):
            b = QPushButton(tr(c["name"]))
            if c.get("emoji"):
                b.setIcon(emoji_icon(c["emoji"], 72, grey=bool(self.pal.get("grey_images"))))
                b.setIconSize(QSize(40, 40) if len(self.categories) <= 7 else QSize(32, 32))
            b.setFocusPolicy(Qt.NoFocus)
            per_row = 7 if len(self.categories) <= 7 else (len(self.categories) + 1) // 2
            b.setMinimumHeight(76 if len(self.categories) <= 7 else 60)
            b.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            b.clicked.connect(lambda _=False, i=i: self._select_cat(i))
            self.cat_row.addWidget(b, i // per_row, i % per_row)
            self._cat_buttons.append(b)
        self._mark_cat()

    def _mark_cat(self):
        p = self.pal
        for i, b in enumerate(self._cat_buttons):
            col = p["cats"][i % len(p["cats"])]
            border = f"5px solid {p['accent']}" if i == self.cat_idx else f"2px solid {p['tile_border']}"
            fs = 17 if len(self._cat_buttons) <= 7 else 15
            b.setStyleSheet(f"background:{col}; border:{border}; font-size:{fs}px; "
                            f"border-radius:16px; padding:0 4px;")

    def _select_cat(self, i):
        self.cat_idx = i
        self.page = 0
        self._mark_cat()
        self._load_category()

    def _load_category(self):
        if not self.categories:
            self.cards = []
        else:
            cat = self.categories[self.cat_idx]
            self.cards = self.db.list_cards(cat["id"], self.child["id"], **self._filter)
        self._render_page()

    def _per_page(self):
        n = int(self.child.get("tiles") or 4)
        return n if n in GRID_SHAPES else 4

    def _render_page(self):
        while self.grid.count():
            w = self.grid.takeAt(0).widget()
            if w:
                w.setParent(None)
        n = self._per_page()
        rows, cols = GRID_SHAPES[n]
        pages = max(1, math.ceil(len(self.cards) / n))
        self.page = max(0, min(self.page, pages - 1))
        chunk = self.cards[self.page * n:(self.page + 1) * n]
        bg = self.pal["cats"][self.cat_idx % len(self.pal["cats"])] if self.categories else None
        for r in range(rows):
            self.grid.setRowStretch(r, 1)
        for c in range(cols):
            self.grid.setColumnStretch(c, 1)
        for i, card in enumerate(chunk):
            t = CardTile(card, self.pal, bg=bg, fitz=self._fitz(card))
            t.clicked.connect(lambda _=False, card=card: self.tap(card))
            self.grid.addWidget(t, i // cols, i % cols)
        self.btn_prev.setEnabled(self.page > 0)
        self.btn_next.setEnabled(self.page < pages - 1)
        self.speaker.prewarm(chunk, self._rate())

    def _fitz(self, card):
        mode = self.child.get("fitzgerald") or "off"
        if mode == "off":
            return None
        pos = fitzgerald.pos_of(card, self._cat_names.get(card.get("category_id")))
        return mode, fitzgerald.color(pos, is_low_stim(self.child))

    def _turn(self, d):
        self.page += d
        self._render_page()

    # ---------- akcje dziecka ----------
    def _rate(self):
        return float(self.child.get("speech_rate") or 1.0)

    def _prefer_voice(self):
        return bool(self.child.get("prefer_caregiver_voice", 1))

    @staticmethod
    def _spoken_card(card: dict) -> dict:
        if card.get("child_id") is None and not card.get("audio_path"):
            return {**card, "label": tr(card.get("label", ""))}
        return card

    def tap(self, card):
        self.bar.add(card)
        self.speaker.speak_cards([self._spoken_card(card)], self._rate(), self._prefer_voice())
        self.db.log(self.child["id"], "card_tap", {"card_id": card["id"], "label": card["label"]})

    def _speak_one_from_bar(self, i):
        if 0 <= i < len(self.bar.cards):
            self.speaker.speak_cards([self._spoken_card(self.bar.cards[i])], self._rate(), self._prefer_voice())

    def speak_sentence(self):
        if not self.bar.cards:
            return
        self.speaker.speak_cards([self._spoken_card(c) for c in self.bar.cards], self._rate(), self._prefer_voice())
        self.db.log(self.child["id"], "sentence_spoken",
                    {"labels": [c["label"] for c in self.bar.cards]})
        self._show_praise()

    def bar_pop(self):
        self.bar.pop()

    def bar_clear(self):
        self.bar.clear()

    def _show_praise(self):
        if not self.child.get("praise"):
            return
        self._stop_praise()
        self.praise.setText("👏  😊  👏   " + tr("Wygrana! Brawo!") + "   👏  😊  👏")
        if self.child.get("animations") and not is_low_stim(self.child):
            a = QPropertyAnimation(self._praise_fx, b"opacity", self)
            a.setDuration(1800)
            a.setKeyValueAt(0.0, 0.0)
            a.setKeyValueAt(0.2, 1.0)
            a.setKeyValueAt(0.75, 1.0)
            a.setKeyValueAt(1.0, 0.0)
            a.setEasingCurve(QEasingCurve.InOutQuad)
            self._praise_anim = a
            a.start()
        else:
            self._praise_fx.setOpacity(1.0)
            self._praise_timer.start(1500)
