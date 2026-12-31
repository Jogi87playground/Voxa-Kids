"""v0.7: okno wywiadu „Poznajmy dziecko” (przy dodawaniu dziecka i z zakładki profilu)."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QGridLayout, QHBoxLayout,
                               QLabel, QLineEdit, QPushButton, QScrollArea, QStackedWidget, QVBoxLayout,
                               QWidget)

from .. import intake
from .theme import muted
from ..i18n import tr

INTRO = ("Kilkanaście krótkich pytań. Na ich podstawie AC Uklara Kids dobierze ustawienia tak, żeby ćwiczenia "
         "były dla dziecka jak najmniej męczące. Wszystko można potem zmienić ręcznie. "
         "Odpowiedzi zostają tylko na tym komputerze.")


class IntakeDialog(QDialog):
    """Strona 1: pytania. Strona 2: proponowane ustawienia z powodami.

    Po exec() == Accepted: .name (imię), .answers (dict; pusty, gdy wywiad pominięto).
    """

    def __init__(self, parent=None, name="", answers=None, ask_name=True):
        super().__init__(parent)
        self.setWindowTitle(tr("Poznajmy dziecko · wywiad"))
        self.resize(760, 720)
        self.answers = {}
        self.name = name
        self._inputs = {}
        self.stack = QStackedWidget()
        lay = QVBoxLayout(self)
        lay.addWidget(self.stack)

        # ---------- strona 1
        page1 = QWidget()
        p1 = QVBoxLayout(page1)
        intro = QLabel(tr(INTRO))
        intro.setWordWrap(True)
        p1.addWidget(intro)
        inner = QWidget()
        form = QVBoxLayout(inner)
        form.setSpacing(4)

        def add_row(label, widget):
            if isinstance(label, str):
                label = QLabel(f"<b>{label}</b>")
            label.setContentsMargins(0, 10, 0, 0)
            form.addWidget(label)
            form.addWidget(widget)
        self.name_edit = QLineEdit(name)
        self.name_edit.setPlaceholderText(tr("Imię dziecka"))
        if ask_name:
            add_row(tr("Imię dziecka:"), self.name_edit)
        prev = answers or {}
        for qid, text, opts, multi, hint in intake.QUESTIONS:
            label = QLabel(f"<b>{tr(text)}</b>" + (f"<br><span style='color:{muted(True)}'>{tr(hint)}</span>" if hint else ""))
            label.setWordWrap(True)
            if multi:
                box = QWidget()
                g = QGridLayout(box)
                g.setContentsMargins(0, 0, 0, 0)
                checks = {}
                chosen = set(prev.get(qid) or [])
                for i, (key, lab) in enumerate(opts):
                    cb = QCheckBox(tr(lab))
                    cb.setChecked(key in chosen)
                    g.addWidget(cb, i // 2, i % 2)
                    checks[key] = cb
                self._inputs[qid] = checks
                add_row(label, box)
            else:
                combo = QComboBox()
                combo.addItem(tr("— wybierz —"), None)
                for key, lab in opts:
                    combo.addItem(tr(lab), key)
                if qid in prev:
                    combo.setCurrentIndex(max(0, combo.findData(prev[qid])))
                self._inputs[qid] = combo
                add_row(label, combo)
        form.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(inner)
        p1.addWidget(scroll, 1)
        b1 = QHBoxLayout()
        self.b_skip = QPushButton(tr("Pomiń wywiad"))
        self.b_skip.setToolTip(tr("Dziecko dostanie profil startowy. Wywiad można zrobić później w zakładce profilu."))
        self.b_skip.clicked.connect(self._skip)
        self.b_next = QPushButton(tr("Dalej: zobacz propozycję ▶"))
        self.b_next.setDefault(True)
        self.b_next.clicked.connect(self._show_summary)
        b_cancel = QPushButton(tr("Anuluj"))
        b_cancel.clicked.connect(self.reject)
        b1.addWidget(b_cancel)
        b1.addStretch(1)
        if ask_name:
            b1.addWidget(self.b_skip)
        b1.addWidget(self.b_next)
        p1.addLayout(b1)
        self.stack.addWidget(page1)

        # ---------- strona 2
        page2 = QWidget()
        p2 = QVBoxLayout(page2)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.summary.setTextFormat(Qt.RichText)
        self.summary.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        s2 = QScrollArea()
        s2.setWidgetResizable(True)
        s2.setWidget(self.summary)
        p2.addWidget(s2, 1)
        b2 = QHBoxLayout()
        b_back = QPushButton(tr("◀ Wróć do pytań"))
        b_back.clicked.connect(lambda: self.stack.setCurrentIndex(0))
        self.b_apply = QPushButton(tr("✔ Zastosuj ustawienia"))
        self.b_apply.clicked.connect(self._apply)
        b2.addWidget(b_back)
        b2.addStretch(1)
        b2.addWidget(self.b_apply)
        p2.addLayout(b2)
        self.stack.addWidget(page2)
        self.name_edit.textChanged.connect(self._name_ok)
        self._ask_name = ask_name
        self._name_ok()

    def _name_ok(self, *_):
        ok = (not self._ask_name) or bool(self.name_edit.text().strip())
        self.b_next.setEnabled(ok)
        self.b_skip.setEnabled(ok)

    def collect(self):
        out = {}
        for qid, w in self._inputs.items():
            if isinstance(w, dict):
                vals = [k for k, cb in w.items() if cb.isChecked()]
                if vals:
                    out[qid] = vals
            else:
                v = w.currentData()
                if v is not None:
                    out[qid] = v
        return out

    def _show_summary(self):
        self.answers = self.collect()
        profile, settings, reasons = intake.recommend(self.answers)
        from ..config import PROFILES
        items = "".join(f"<li style='margin:4px 0'>{r}</li>" for r in reasons)
        missing = len(intake.QUESTIONS) - len(self.answers)
        note = (f"<p style='color:{muted(True)}'>" + tr("Pytania bez odpowiedzi: {n}. Można je uzupełnić później, "
                                                  "przyciskiem „Wywiad” w profilu dziecka.", n=missing) + "</p>"
                if missing else "")
        self.summary.setText(
            f"<h2>{tr('Propozycja ustawień')}</h2><p><b>{tr('Profil:')}</b> {tr(PROFILES[profile]['name'])}</p>"
            f"<ul>{items}</ul>{note}"
            f"<p style='color:{muted(True)}'>" + tr("Każde ustawienie można zmienić w zakładce „Dziecko i profil”. "
                                                   "AC Uklara Kids uzupełnia terapię, nie zastępuje jej.") + "</p>")
        self.stack.setCurrentIndex(1)

    def _apply(self):
        self.name = self.name_edit.text().strip() or self.name
        self.accept()

    def _skip(self):
        self.name = self.name_edit.text().strip()
        self.answers = {}
        self.accept()
