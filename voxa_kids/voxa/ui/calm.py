"""Ekrany profilu spokojnego (v0.6): stały rytuał na początek i ekran „Cisza” na koniec sesji.

Oba ekrany są nieruchome: bez animacji, bez migania, bez dźwięków poza jednym zdaniem lektora.
Ten sam tekst i ten sam układ za każdym razem – przewidywalność daje dziecku oparcie.
"""
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget

from ..config import palette_for
from .widgets import close_button
from ..i18n import tr

CALM_NEEDS = (
    ("🔇", "Za głośno"),
    ("⏸", "Chcę przerwę"),
    ("🤕", "Boli mnie"),
    ("🤍", "Chcę do opiekuna"),
)


def greeting_text(name: str) -> str:
    return tr("Cześć, {name}. Teraz ćwiczymy.", name=name)


def goodbye_text(after: str) -> str:
    after = (after or "").strip() or "odpoczynek"
    return tr("Koniec ćwiczeń. Teraz {after}.", after=after)


class _CalmBase(QWidget):
    exitRequested = Signal()

    def __init__(self, db, speaker, parent=None):
        super().__init__(parent)
        self.db = db
        self.speaker = speaker
        self.child = None
        self.setAttribute(Qt.WA_StyledBackground, True)
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 16, 24, 24)
        head = QHBoxLayout()
        head.addStretch(1)
        self.btn_close = close_button()
        self.btn_close.clicked.connect(self.exitRequested.emit)
        head.addWidget(self.btn_close)
        root.addLayout(head)
        root.addStretch(1)
        self.big = QLabel()
        self.big.setAlignment(Qt.AlignCenter)
        self.big.setWordWrap(True)
        root.addWidget(self.big)
        self.small = QLabel()
        self.small.setAlignment(Qt.AlignCenter)
        self.small.setWordWrap(True)
        root.addWidget(self.small)
        root.addStretch(1)
        self.body = root
        QShortcut(QKeySequence("Ctrl+Shift+Q"), self, activated=self.exitRequested.emit)

    def _style(self):
        p = palette_for(self.child)
        self.setStyleSheet(f"""
            {type(self).__name__} {{ background:{p['bg']}; }}
            QLabel {{ color:{p['text']}; }}
            QPushButton#calmGo {{ background:{p['tile']}; color:{p['text']}; border:3px solid {p['tile_border']};
                                  border-radius:24px; font-size:34px; font-weight:bold; padding:18px 60px; }}
            QPushButton#calmGo:pressed {{ background:{p['bar']}; }}""")
        self.btn_close.setStyleSheet(close_button(p).styleSheet())
        self.big.setStyleSheet("font-size:44px; font-weight:bold;")
        self.small.setStyleSheet("font-size:28px;")
        return p

    def _say(self, text):
        rate = float((self.child or {}).get("speech_rate") or 1.0)
        try:
            self.speaker.speak_text(text, rate)
        except Exception:  # brak lektora nie może zatrzymać rytuału
            pass


class RitualScreen(_CalmBase):
    """Powitanie i „Najpierw ćwiczenie – Potem …”. Dziecko (albo rodzic) dotyka „Zaczynamy”."""
    begin = Signal()

    def __init__(self, db, speaker, parent=None):
        super().__init__(db, speaker, parent)
        self.go = QPushButton(tr("▶  Zaczynamy"))
        self.go.setObjectName("calmGo")
        self.go.setFocusPolicy(Qt.NoFocus)
        self.go.clicked.connect(self._go)
        self.body.insertWidget(self.body.count() - 1, self.go, 0, Qt.AlignHCenter)

    def start(self, child_id):
        self.child = self.db.get_child(child_id)
        self._style()
        after = (self.child.get("ritual_after") or "").strip() or "odpoczynek"
        self.big.setText(greeting_text(self.child["name"]))
        self.small.setText(tr("Najpierw: ćwiczenie.   Potem: {after}.", after=after))
        self.db.log(child_id, "ritual_start")
        self._say(greeting_text(self.child["name"]))

    def _go(self):
        self.begin.emit()


class CalmScreen(_CalmBase):
    """Ekran „Cisza”: koniec sesji (limit czasu albo STOP). Wyjście jak zawsze tylko PIN-em."""
    calmExerciseRequested = Signal()

    def __init__(self, db, speaker, parent=None):
        super().__init__(db, speaker, parent)
        self.b_calm_exercise = QPushButton("🌙  " + tr("Usypianie misia"))
        self.b_calm_exercise.setObjectName("calmExercise")
        self.b_calm_exercise.setFocusPolicy(Qt.NoFocus)
        self.b_calm_exercise.setMinimumHeight(64)
        self.b_calm_exercise.clicked.connect(self.calmExerciseRequested.emit)
        self.body.insertWidget(self.body.count() - 1, self.b_calm_exercise, 0, Qt.AlignHCenter)

        self.needs_host = QWidget()
        row = QHBoxLayout(self.needs_host)
        row.setContentsMargins(0, 18, 0, 0)
        row.setSpacing(14)
        self.need_buttons = []
        for emoji, label in CALM_NEEDS:
            b = QPushButton(f"{emoji}\n{tr(label)}")
            b.setObjectName("calmNeed")
            b.setFocusPolicy(Qt.NoFocus)
            b.setMinimumHeight(110)
            b.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            b.clicked.connect(lambda _=False, lbl=label: self._pick_need(lbl))
            row.addWidget(b)
            self.need_buttons.append((label, b))
        self.body.insertWidget(self.body.count() - 1, self.needs_host)
        self.needs_host.hide()

    def start(self, child_id, reason: str):
        self.child = self.db.get_child(child_id)
        p = self._style()
        self.big.setText(tr("Cisza"))
        if self.child.get("ritual"):
            text = goodbye_text(self.child.get("ritual_after"))
        else:
            text = tr("Koniec ćwiczeń. Odpoczywamy.")
        self.small.setText(text)
        self.b_calm_exercise.setStyleSheet(
            f"QPushButton#calmExercise {{ background:{p['tile']}; color:{p['text']}; "
            f"border:3px solid {p['accent']}; border-radius:18px; "
            f"font-size:24px; font-weight:bold; padding:12px 28px; }}"
            f"QPushButton#calmExercise:pressed {{ background:{p['bar']}; }}"
        )
        show_needs = bool(self.child.get("calm_cards", 1))
        for _lbl, b in self.need_buttons:
            b.setStyleSheet(f"QPushButton#calmNeed {{ background:{p['tile']}; color:{p['text']}; "
                            f"border:2px solid {p['tile_border']}; border-radius:18px; "
                            f"font-size:22px; font-weight:bold; padding:10px 14px; }}"
                            f"QPushButton#calmNeed:pressed {{ background:{p['bar']}; }}")
        self.needs_host.setVisible(show_needs)
        self.db.log(child_id, "session_calm_end", {"reason": reason})
        self._say(text)

    def _pick_need(self, label: str):
        if not self.child:
            return
        spoken = tr(label)
        self.small.setText(spoken)
        self.db.log(self.child["id"], "calm_need", {"need": label})
        self._say(spoken)

    def stop(self):
        try:
            self.speaker.player.stop()
        except Exception:
            pass
