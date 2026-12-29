"""Zakładka „Gabinet ↔ Dom”: zadania domowe (.voxa), raport postępów, karty AAC do druku."""
import os
from datetime import datetime

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout,
                               QGroupBox, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
                               QMessageBox, QPlainTextEdit, QPushButton, QSpinBox, QTabWidget, QVBoxLayout,
                               QWidget)

from .. import APP_NAME, fitzgerald
from ..bridge import package, pecs, report, worksheets
from ..i18n import tr
from ..shortcuts import safe_name
from .theme import muted


def _checklist(items, checked=lambda x: False):
    lw = QListWidget()
    for text, data, obj in items:
        it = QListWidgetItem(text)
        it.setData(Qt.UserRole, data)
        it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
        it.setCheckState(Qt.Checked if checked(obj) else Qt.Unchecked)
        lw.addItem(it)
    return lw


def _checked(lw):
    return [lw.item(i).data(Qt.UserRole) for i in range(lw.count())
            if lw.item(i).checkState() == Qt.Checked and not lw.item(i).isHidden()]


def _filter_row(lw):
    row = QHBoxLayout()
    search = QLineEdit()
    search.setPlaceholderText("Szukaj…")
    search.textChanged.connect(lambda t: [lw.item(i).setHidden(t.lower() not in lw.item(i).text().lower())
                                          for i in range(lw.count())])
    b_all = QPushButton("Zaznacz widoczne")
    b_all.clicked.connect(lambda: [lw.item(i).setCheckState(Qt.Checked) for i in range(lw.count())
                                   if not lw.item(i).isHidden()])
    b_none = QPushButton("Odznacz")
    b_none.clicked.connect(lambda: [lw.item(i).setCheckState(Qt.Unchecked) for i in range(lw.count())])
    row.addWidget(search, 1)
    row.addWidget(b_all)
    row.addWidget(b_none)
    return row


def _is_own(card):
    """Karta „własna”: tylko dla dziecka albo z własnym zdjęciem/nagraniem."""
    return bool(card.get("child_id") or card.get("audio_path") or
                (card.get("image_path") or "").startswith("media/photos/"))


class ExportDialog(QDialog):
    def __init__(self, db, child_id, parent=None):
        super().__init__(parent)
        self.db = db
        self.setWindowTitle("Eksport paczki terapeutycznej (.voxa)")
        self.resize(900, 620)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Wybierz, co wysłać. Paczka <b>nie zawiera</b> danych dziecka "
                             "(imienia, dziennika, postępów)."))
        tabs = QTabWidget()
        cats = {c["id"]: c["name"] for c in db.list_categories()}
        cards = db.list_cards(child_id=child_id, include_inactive=True)
        cards.sort(key=lambda c: (not _is_own(c), c["label"].lower()))
        w = QWidget()
        wl = QVBoxLayout(w)
        self.cards = _checklist([(f"{'★ ' if _is_own(c) else ''}{c.get('emoji') or ''} {c['label']}  · "
                                  f"{cats.get(c.get('category_id'), '')}"
                                  f"{'  🎙' if c.get('audio_path') else ''}{'  📷' if c.get('image_path') else ''}",
                                  c["id"], c) for c in cards], _is_own)
        wl.addLayout(_filter_row(self.cards))
        wl.addWidget(self.cards, 1)
        wl.addWidget(QLabel(f"<span style='color:{muted()}'>★ = karty własne (zdjęcie/nagranie/tylko dla dziecka) – "
                            "zaznaczone domyślnie.</span>"))
        tabs.addTab(w, "Karty")
        lessons = db.list_lessons()
        self.lessons = _checklist([(f"{'' if l['builtin'] else '★ '}{l['stage']} · {l['name']}", l["id"], l)
                                   for l in lessons], lambda l: not l["builtin"])
        tabs.addTab(self.lessons, "Lekcje sylabowe")
        plans = db.list_schedules(child_id) if child_id else []
        self.plans = _checklist([(s["name"], s["id"], s) for s in plans])
        tabs.addTab(self.plans, "Plany dnia")
        stories = db.list_stories()
        self.stories = _checklist(
            [(f"{'' if s.get('builtin') else '★ '}P{s.get('level', 1)} · {s.get('emoji') or '📖'} {s['title']}",
              s["id"], s) for s in stories],
            lambda s: not s.get("builtin"),
        )
        tabs.addTab(self.stories, "Historyjki")
        lay.addWidget(tabs, 1)
        f = QFormLayout()
        self.pairs = QCheckBox("Dołącz własne pary minimalne")
        self.pairs.setChecked(bool(db.get_json("comp_pairs", [])))
        f.addRow("", self.pairs)
        self.title = QLineEdit(f"Zadanie domowe {datetime.now():%d.%m.%Y}")
        f.addRow("Tytuł:", self.title)
        self.note = QPlainTextEdit()
        self.note.setPlaceholderText("Notatka dla rodzica, np. „Codziennie 10 minut, najpierw lekcja P, potem żabka.”")
        self.note.setMaximumHeight(80)
        f.addRow("Notatka:", self.note)
        lay.addLayout(f)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText("Zapisz paczkę…")
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)


class PecsDialog(QDialog):
    def __init__(self, db, child, parent=None):
        super().__init__(parent)
        self.db = db
        self.child = child
        self.setWindowTitle("Drukuj karty AAC (PDF A4)")
        self.resize(760, 640)
        lay = QVBoxLayout(self)
        self.cats = {c["id"]: c["name"] for c in db.list_categories()}
        flt = db.child_card_filter(child)
        self._cards = db.list_cards(child_id=child["id"], **flt)
        row = QHBoxLayout()
        self.cat = QComboBox()
        self.cat.addItem("Wszystkie kategorie", None)
        for cid, name in self.cats.items():
            self.cat.addItem(name, cid)
        self.cat.currentIndexChanged.connect(self._apply_cat)
        row.addWidget(QLabel("Kategoria:"))
        row.addWidget(self.cat, 1)
        lay.addLayout(row)
        self.list = _checklist([(f"{c.get('emoji') or ''} {c['label']}{'  📷' if c.get('image_path') else ''}",
                                 c["id"], c) for c in self._cards])
        lay.addLayout(_filter_row(self.list))
        lay.addWidget(self.list, 1)
        f = QFormLayout()
        self.size = QComboBox()
        for s in pecs.SIZES_CM:
            cols, rows = pecs.layout(s)
            self.size.addItem(f"{s} × {s} cm  ({cols * rows} na stronie)", s)
        self.size.setCurrentIndex(1)
        f.addRow("Rozmiar karty:", self.size)
        self.labels = QCheckBox("Podpis pod obrazkiem")
        self.labels.setChecked(True)
        f.addRow("", self.labels)
        self.fitz = QComboBox()
        for k, n in fitzgerald.MODES.items():
            self.fitz.addItem(n, k)
        self.fitz.setCurrentIndex(max(0, self.fitz.findData(child.get("fitzgerald") or "off")))
        f.addRow("Klucz Fitzgeralda:", self.fitz)
        lay.addLayout(f)
        lay.addWidget(QLabel(f"<span style='color:{muted()}'>Wskazówka: wydrukuj w skali 100% („rzeczywisty rozmiar”), "
                             "wytnij wzdłuż linii przerywanych i zalaminuj.</span>"))
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText("Zapisz PDF…")
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def _apply_cat(self):
        cid = self.cat.currentData()
        for i, c in enumerate(self._cards):
            self.list.item(i).setHidden(cid is not None and c.get("category_id") != cid)

    def selected_cards(self):
        ids = set(_checked(self.list))
        return [c for c in self._cards if c["id"] in ids]


class WorksheetDialog(QDialog):
    def __init__(self, child, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Karty pracy A4 do druku (bez ekranu)"))
        self.resize(560, 280)
        lay = QVBoxLayout(self)
        f = QFormLayout()
        self.kind = QComboBox()
        for k, label in worksheets.WORKSHEET_TYPES.items():
            self.kind.addItem(tr(label), k)
        f.addRow(tr("Rodzaj karty pracy:"), self.kind)

        self.level = QComboBox()
        default_lvl = 1 if (child or {}).get("profile") in ("spokojny", "asd") else int((child or {}).get("current_level") or 1)
        for lv in range(1, 6):
            self.level.addItem(f"{tr('Poziom')} {lv}", lv)
        self.level.setCurrentIndex(max(0, min(4, default_lvl - 1)))
        f.addRow(tr("Poziom trudności:"), self.level)

        self.cb_name = QCheckBox(tr("Wpisz imię dziecka w nagłówku karty"))
        self.cb_name.setChecked(True)
        f.addRow("", self.cb_name)
        lay.addLayout(f)
        lay.addWidget(QLabel(
            f"<span style='color:{muted()}'>"
            + tr("Karta A4 300 DPI z wyraźnymi czarnymi i przerywanymi liniami – gotowa na każdą domową drukarkę.")
            + "</span>"
        ))
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText(tr("Zapisz PDF…"))
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)


class BridgeTab(QWidget):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.child_id = None
        lay = QVBoxLayout(self)

        g1 = QGroupBox("Zadanie domowe (paczka .voxa)")
        l1 = QVBoxLayout(g1)
        l1.addWidget(QLabel("Logopeda układa w gabinecie zestaw na tydzień (lekcje, własne karty ze zdjęciami "
                            "i nagraniami, plan dnia) i wysyła rodzicowi jeden plik mailem. Rodzic klika "
                            "„Importuj zadanie domowe”. Paczka nie zawiera danych dziecka."))
        r1 = QHBoxLayout()
        b_exp = QPushButton("📤 Eksportuj paczkę…")
        b_exp.clicked.connect(self._export)
        b_hard = QPushButton("🎯 Paczka z trudnych słów…")
        b_hard.setToolTip("Tworzy paczkę .voxa z kart słów, które sprawiały trudność w module Rozumienia mowy.")
        b_hard.clicked.connect(self._export_hard_words)
        b_imp = QPushButton("📥 Importuj zadanie domowe…")
        b_imp.setStyleSheet("font-weight:bold;")
        b_imp.clicked.connect(self._import)
        r1.addWidget(b_exp)
        r1.addWidget(b_hard)
        r1.addWidget(b_imp)
        r1.addStretch(1)
        l1.addLayout(r1)
        lay.addWidget(g1)

        g2 = QGroupBox("Raport postępów dla terapeuty i poradni")
        l2_box = QVBoxLayout(g2)
        l2 = QHBoxLayout()
        l2.addWidget(QLabel("Okres:"))
        self.days = QSpinBox()
        self.days.setRange(7, 365)
        self.days.setValue(30)
        self.days.setSuffix(" dni")
        l2.addWidget(self.days)
        b_pdf = QPushButton("📄 Raport PDF…")
        b_pdf.clicked.connect(lambda: self._report("pdf"))
        b_csv = QPushButton("📊 Raport CSV (Excel)…")
        b_csv.clicked.connect(lambda: self._report("csv"))
        l2.addWidget(b_pdf)
        l2.addWidget(b_csv)
        l2.addWidget(QLabel(f"<span style='color:{muted()}'>czas ćwiczeń, karty AAC, zaliczone poziomy i lekcje, "
                            "średnia długość fonacji, rozumienie mowy</span>"), 1)
        l2_box.addLayout(l2)
        self.cb_pseudo = QCheckBox("Pseudonimizuj imię dziecka w eksporcie (np. ID-001 zamiast imienia – zalecane przy wysyłce)")
        l2_box.addWidget(self.cb_pseudo)
        lay.addWidget(g2)

        g3 = QGroupBox("Karty AAC do druku (wymiana obrazkowa)")
        l3 = QHBoxLayout(g3)
        b_pecs = QPushButton("🖨 Drukuj wybrane karty (PDF)…")
        b_pecs.clicked.connect(self._pecs)
        l3.addWidget(b_pecs)
        l3.addWidget(QLabel("Kafelki dziecka (zdjęcia, własne symbole, emoji) w siatce A4 z liniami cięcia "
                            "– do zalaminowania. Tablica AAC cyfrowa i papierowa naraz."), 1)
        lay.addWidget(g3)

        g4 = QGroupBox(tr("Karty pracy A4 do druku (ćwiczenia przy stoliku bez ekranu)"))
        l4 = QHBoxLayout(g4)
        b_ws = QPushButton("🖨 " + tr("Generuj kartę pracy A4 (PDF)…"))
        b_ws.clicked.connect(self._worksheet)
        l4.addWidget(b_ws)
        l4.addWidget(QLabel(tr("Gotowe arkusze do pisania ołówkiem po śladzie, cyfr, Sorobanu i Majów, "
                               "zegarów ze sklepikiem oraz szeregów logicznych (Poziomy 1–5).")), 1)
        lay.addWidget(g4)
        lay.addStretch(1)

    def set_child(self, child_id):
        self.child_id = child_id

    def _child(self):
        return self.db.get_child(self.child_id) if self.child_id else None

    def _open(self, path):
        QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    # ---------- paczki ----------
    def _export_hard_words(self):
        c = self._child()
        if not c:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Zapisz paczkę z trudnych słów",
            os.path.join(os.path.expanduser("~"), f"Trudne_slowa_{datetime.now():%Y-%m-%d}.voxa"),
            "Paczka Voxa Kids (*.voxa)",
        )
        if not path:
            return
        if not path.lower().endswith(".voxa"):
            path += ".voxa"
        try:
            res = package.export_hard_words_package(self.db, c["id"], path, days=self.days.value())
        except Exception as e:
            QMessageBox.information(self, APP_NAME, str(e))
            return
        QMessageBox.information(
            self, APP_NAME,
            f"Zapisano paczkę z trudnych słów ({res['cards']} kart):\n{path}\n\n"
            f"Słowa: {', '.join(res['words'])}",
        )

    def _export(self):
        dlg = ExportDialog(self.db, self.child_id, self)
        if not dlg.exec():
            return
        cards, lessons, plans = _checked(dlg.cards), _checked(dlg.lessons), _checked(dlg.plans)
        stories = _checked(dlg.stories)
        if not (cards or lessons or plans or stories or dlg.pairs.isChecked()):
            QMessageBox.information(self, APP_NAME, "Nic nie zaznaczono.")
            return
        name = safe_name(dlg.title.text()) or "zadanie"
        path, _ = QFileDialog.getSaveFileName(self, "Zapisz paczkę", os.path.join(os.path.expanduser("~"),
                                              f"{name}.voxa"), "Paczka Voxa Kids (*.voxa)")
        if not path:
            return
        if not path.lower().endswith(".voxa"):
            path += ".voxa"
        try:
            n = package.export_package(self.db, path, cards, lessons, plans, dlg.pairs.isChecked(),
                                       dlg.title.text().strip(), dlg.note.toPlainText().strip(),
                                       story_ids=stories)
        except Exception as e:
            QMessageBox.warning(self, APP_NAME, f"Nie udało się zapisać paczki:\n{e}")
            return
        size = os.path.getsize(path) / 1024 / 1024
        st_info = f", historyjki: {n['stories']}" if n.get("stories") else ""
        QMessageBox.information(self, APP_NAME, f"Zapisano paczkę ({size:.1f} MB):\n{path}\n\n"
                                f"Karty: {n['cards']}, lekcje: {n['lessons']}, plany: {n['schedules']}, "
                                f"pary: {n['pairs']}{st_info}.\nMożesz ją wysłać mailem jako załącznik.")

    def _import(self):
        c = self._child()
        path, _ = QFileDialog.getOpenFileName(self, "Importuj zadanie domowe", os.path.expanduser("~"),
                                              "Paczka Voxa Kids (*.voxa *.zip)")
        if not path:
            return
        try:
            zf, man = package.read_manifest(path)
            zf.close()
        except package.PackageError as e:
            QMessageBox.warning(self, APP_NAME, str(e))
            return
        box = QMessageBox(self)
        box.setWindowTitle("Importuj zadanie domowe")
        box.setText(package.describe(man))
        box.setInformativeText(f"Zaimportować dla dziecka: {c['name'] if c else '–'}?")
        only = QCheckBox("Karty widoczne tylko u tego dziecka")
        only.setChecked(True)
        box.setCheckBox(only)
        box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        if box.exec() != QMessageBox.Yes:
            return
        try:
            s = package.import_package(self.db, path, self.child_id, only.isChecked())
        except Exception as e:
            QMessageBox.warning(self, APP_NAME, f"Import nie powiódł się:\n{e}")
            return
        st_imp = f", historyjki {s['stories']}" if s.get("stories") else ""
        QMessageBox.information(self, APP_NAME, f"Zaimportowano: karty {s['cards']} (pominięte duplikaty: "
                                f"{s['skipped']}), lekcje {s['lessons']}, plany {s['schedules']}, "
                                f"pary {s['pairs']}{st_imp}.\n\nLekcje znajdziesz w „Ścieżce sylabowej”, plany w "
                                f"„Planie dnia”, karty w „Kartach AAC”.")
        w = self.window()
        if hasattr(w, "caregiver"):
            w.caregiver.reload_children(self.child_id)

    # ---------- raport ----------
    def _report(self, kind):
        c = self._child()
        if not c:
            return
        pseudo = self.cb_pseudo.isChecked()
        rep = report.build_report(self.db, c["id"], self.days.value(), pseudonymize=pseudo)
        tag = f"ID-{int(c['id']):03d}" if pseudo else safe_name(c["name"])
        default = os.path.join(os.path.expanduser("~"),
                               f"Raport_{tag}_{datetime.now():%Y-%m-%d}.{kind}")
        filt = "PDF (*.pdf)" if kind == "pdf" else "CSV (*.csv)"
        path, _ = QFileDialog.getSaveFileName(self, "Zapisz raport", default, filt)
        if not path:
            return
        try:
            (report.write_pdf if kind == "pdf" else report.write_csv)(rep, path)
        except Exception as e:
            QMessageBox.warning(self, APP_NAME, f"Nie udało się zapisać raportu:\n{e}")
            return
        self._open(path)

    # ---------- PECS ----------
    def _pecs(self):
        c = self._child()
        if not c:
            return
        dlg = PecsDialog(self.db, c, self)
        if not dlg.exec():
            return
        cards = dlg.selected_cards()
        if not cards:
            QMessageBox.information(self, APP_NAME, "Zaznacz karty do druku.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Zapisz karty AAC", os.path.join(
            os.path.expanduser("~"), f"Karty_AAC_{safe_name(c['name'])}.pdf"), "PDF (*.pdf)")
        if not path:
            return
        try:
            pecs.render_pdf(cards, path, dlg.size.currentData(), dlg.labels.isChecked(), dlg.fitz.currentData(),
                            bool(c.get("low_stim")), dlg.cats, f"Karty AAC – {c['name']}")
        except Exception as e:
            QMessageBox.warning(self, APP_NAME, f"Nie udało się zapisać PDF:\n{e}")
            return
        self._open(path)

    # ---------- Karty pracy A4 ----------
    def _worksheet(self):
        c = self._child()
        dlg = WorksheetDialog(c, self)
        if not dlg.exec():
            return
        kind = dlg.kind.currentData()
        lvl = dlg.level.currentData() or 1
        cname = (c["name"] if (c and dlg.cb_name.isChecked()) else "")
        tag = f"_{safe_name(c['name'])}" if cname else ""
        default = os.path.join(os.path.expanduser("~"), f"Karta_pracy_{kind}_P{lvl}{tag}.pdf")
        path, _ = QFileDialog.getSaveFileName(self, tr("Zapisz kartę pracy A4"), default, "PDF (*.pdf)")
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        try:
            worksheets.render_worksheet_pdf(kind, path, level=lvl, child_name=cname)
        except Exception as e:
            QMessageBox.warning(self, APP_NAME, f"Nie udało się zapisać PDF:\n{e}")
            return
        self._open(path)
