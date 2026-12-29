"""Zakładka „Karty AAC” w Panelu Opiekuna: kategorie, edytor kart, zdjęcia, biblioteka symboli i nagrania."""
import os
import uuid
from datetime import datetime

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFileDialog, QFormLayout, QGroupBox,
                               QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget,
                               QListWidgetItem, QMessageBox, QProgressBar, QPushButton, QSplitter,
                               QVBoxLayout, QWidget)

from .. import APP_NAME, fitzgerald, symbols
from ..audio import Recorder, audio_available
from ..config import DATA_DIR, PHOTOS_DIR, RECORDINGS_DIR
from ..speaker import abs_media
from ..vocabulary import LEVELS
from .symbol_dialog import SymbolDialog
from .theme import muted
from ..i18n import tr


def _rel_to_data(path):
    return os.path.relpath(path, DATA_DIR).replace("\\", "/")


class CardsTab(QWidget):
    def __init__(self, db, speaker, parent=None):
        super().__init__(parent)
        self.db = db
        self.speaker = speaker
        self.child_id = None
        self._cats = []
        self._cards = []
        self._edit = {}

        lay = QHBoxLayout(self)
        split = QSplitter()
        lay.addWidget(split)

        left = QWidget()
        ll = QVBoxLayout(left)
        ll.addWidget(QLabel(tr("Kategorie")))
        self.cat_list = QListWidget()
        self.cat_list.currentRowChanged.connect(lambda _: self.reload_cards())
        ll.addWidget(self.cat_list, 1)
        b_cat = QPushButton(tr("+ Nowa kategoria"))
        b_cat.clicked.connect(self._add_category)
        ll.addWidget(b_cat)
        split.addWidget(left)

        mid = QWidget()
        ml = QVBoxLayout(mid)
        ml.addWidget(QLabel(tr("Karty")))
        self.card_list = QListWidget()
        self.card_list.currentRowChanged.connect(self._card_selected)
        ml.addWidget(self.card_list, 1)
        b_new = QPushButton(tr("+ Nowa karta"))
        b_new.clicked.connect(self._new_card)
        ml.addWidget(b_new)
        b_quick = QPushButton(tr("⚡ Szybko dodaj słowo (biblioteka symboli)"))
        b_quick.setStyleSheet("font-weight:bold;")
        b_quick.clicked.connect(self._quick_add)
        ml.addWidget(b_quick)
        split.addWidget(mid)

        right = QGroupBox(tr("Edycja karty"))
        f = QFormLayout(right)
        self.c_label = QLineEdit()
        self.c_label.setPlaceholderText(tr("np. „mój kubek”, „Burek”, „pić”"))
        f.addRow(tr("Słowo / zwrot:"), self.c_label)
        self.c_cat = QComboBox()
        f.addRow(tr("Kategoria:"), self.c_cat)
        self.c_level = QComboBox()
        for lvl, (name, _) in LEVELS.items():
            self.c_level.addItem(f"{lvl} · {tr(name)}", lvl)
        f.addRow(tr("Poziom:"), self.c_level)
        self.c_pos = QComboBox()
        self.c_pos.addItem(tr("automatycznie"), None)
        for key, (name, col, _) in fitzgerald.POS.items():
            self.c_pos.addItem(tr(name), key)
        self.c_pos.setToolTip(tr("Część mowy dla Klucza Fitzgeralda (kolor ramki/tła karty)."))
        f.addRow(tr("Część mowy:"), self.c_pos)
        self.c_emoji = QLineEdit()
        self.c_emoji.setMaxLength(8)
        self.c_emoji.setPlaceholderText(tr("emoji zastępcze, np. 🥤"))
        f.addRow(tr("Symbol:"), self.c_emoji)

        ph_host = QWidget()
        ph_host.setFixedHeight(146)
        ph = QHBoxLayout(ph_host)
        ph.setContentsMargins(0, 0, 0, 0)
        self.c_photo = QLabel(tr("brak zdjęcia"))
        self.c_photo.setFixedSize(140, 140)
        self.c_photo.setAlignment(Qt.AlignCenter)
        self.c_photo.setStyleSheet(f"border:1px dashed #aaa; color:{muted()};")
        ph.addWidget(self.c_photo)
        phb = QVBoxLayout()
        b_ph = QPushButton(tr("Wybierz zdjęcie…"))
        b_ph.clicked.connect(self._pick_photo)
        b_phx = QPushButton(tr("Usuń obrazek"))
        b_phx.clicked.connect(self._clear_photo)
        b_ar = QPushButton(tr("🖼 Biblioteka symboli…"))
        b_ar.clicked.connect(self._pick_symbol)
        phb.addWidget(b_ar)
        phb.addWidget(b_ph)
        phb.addWidget(b_phx)
        phb.addStretch(1)
        ph.addLayout(phb)
        ph.addStretch(1)
        f.addRow(tr("Zdjęcie:"), ph_host)

        rec = QHBoxLayout()
        self.b_rec = QPushButton(tr("● Nagraj głos"))
        self.b_rec.setCheckable(True)
        self.b_rec.toggled.connect(self._toggle_record)
        self.b_rec.setEnabled(audio_available())
        self.rec_level = QProgressBar()
        self.rec_level.setRange(0, 100)
        self.rec_level.setTextVisible(False)
        self.rec_level.setFixedWidth(100)
        self.b_play_rec = QPushButton(tr("▶ Nagranie"))
        self.b_play_rec.clicked.connect(self._play_recording)
        self.b_del_rec = QPushButton(tr("Usuń nagranie"))
        self.b_del_rec.clicked.connect(self._delete_recording)
        for x in (self.b_rec, self.rec_level, self.b_play_rec, self.b_del_rec):
            rec.addWidget(x)
        f.addRow(tr("Głos opiekuna:"), rec)
        self.rec_info = QLabel("" if audio_available() else
                               tr("Nagrywanie niedostępne: zainstaluj pakiet sounddevice."))
        self.rec_info.setStyleSheet(f"color:{muted()};")
        f.addRow("", self.rec_info)
        b_tts = QPushButton(tr("▶ Odsłuchaj lektora"))
        b_tts.clicked.connect(lambda: self.speaker.speak_text(self.c_label.text(), self._child_rate()))
        f.addRow("", b_tts)
        self.c_only_child = QCheckBox(tr("Karta tylko dla wybranego dziecka"))
        self.c_active = QCheckBox(tr("Widoczna w Trybie Dziecka"))
        f.addRow("", self.c_only_child)
        f.addRow("", self.c_active)
        bb = QHBoxLayout()
        b_save = QPushButton(tr("💾 Zapisz kartę"))
        b_save.clicked.connect(self._save_card)
        b_del = QPushButton(tr("Usuń kartę"))
        b_del.clicked.connect(self._delete_card)
        bb.addWidget(b_save)
        bb.addStretch(1)
        bb.addWidget(b_del)
        f.addRow(bb)
        split.addWidget(right)
        split.setSizes([200, 240, 520])

        self._recorder = Recorder(level_cb=self._on_level)
        self._level = 0.0
        self._level_timer = QTimer(self, interval=60)
        self._level_timer.timeout.connect(lambda: self.rec_level.setValue(int(min(1.0, self._level) * 100)))
        self.reload_categories()

    def set_child(self, child_id):
        self.child_id = child_id
        self.reload_cards()

    def _child_rate(self):
        c = self.db.get_child(self.child_id) if self.child_id else None
        return float(c["speech_rate"]) if c else 1.0

    def reload_categories(self):
        cur = self.cat_list.currentRow()
        self.cat_list.blockSignals(True)
        self.cat_list.clear()
        self.c_cat.clear()
        self._cats = self.db.list_categories()
        for c in self._cats:
            self.cat_list.addItem(f"{c.get('emoji') or ''}  {tr(c['name'])}")
            self.c_cat.addItem(tr(c["name"]), c["id"])
        self.cat_list.blockSignals(False)
        self.cat_list.setCurrentRow(cur if 0 <= cur < len(self._cats) else 0)

    def _add_category(self):
        name, ok = QInputDialog.getText(self, tr("Nowa kategoria"), tr("Nazwa kategorii:"))
        if ok and name.strip():
            emoji, _ = QInputDialog.getText(self, tr("Nowa kategoria"), tr("Emoji (opcjonalnie):"))
            try:
                self.db.add_category(name.strip(), emoji.strip())
            except Exception as e:
                QMessageBox.warning(self, APP_NAME, tr("Nie udało się dodać kategorii: {e}", e=e))
            self.reload_categories()
            self.cat_list.setCurrentRow(self.cat_list.count() - 1)

    def reload_cards(self, select_id=None):
        row = self.cat_list.currentRow()
        self.card_list.blockSignals(True)
        self.card_list.clear()
        self._cards = []
        if 0 <= row < len(self._cats):
            self._cards = self.db.list_cards(self._cats[row]["id"], self.child_id, include_inactive=True)
        for c in self._cards:
            marks = ("🎙" if c.get("audio_path") else "") + ("📷" if c.get("image_path") else "")
            off = "" if c["active"] else tr("  (ukryta)")
            it = QListWidgetItem(f"{c.get('emoji') or '⬜'}  {tr(c['label'])}  · P{c.get('level') or 1}  {marks}{off}")
            self.card_list.addItem(it)
        self.card_list.blockSignals(False)
        idx = next((i for i, c in enumerate(self._cards) if c["id"] == select_id), 0)
        if self._cards:
            self.card_list.setCurrentRow(idx)
            self._card_selected(idx)
        else:
            self._new_card()

    def _card_selected(self, i):
        if not (0 <= i < len(self._cards)):
            return
        self._fill_editor(dict(self._cards[i]))

    def _new_card(self):
        row = self.cat_list.currentRow()
        cat_id = self._cats[row]["id"] if 0 <= row < len(self._cats) else None
        ch = self.db.get_child(self.child_id) if self.child_id else None
        self._fill_editor({"id": None, "label": "", "emoji": "", "category_id": cat_id,
                           "level": (ch or {}).get("current_level") or 1,
                           "child_id": None, "image_path": None, "audio_path": None, "active": 1})
        self.c_label.setFocus()

    def _fill_editor(self, card):
        self._edit = card
        self.c_label.setText(tr(card.get("label") or ""))
        self.c_emoji.setText(card.get("emoji") or "")
        self.c_level.setCurrentIndex(max(0, self.c_level.findData(int(card.get("level") or 1))))
        self.c_cat.setCurrentIndex(max(0, self.c_cat.findData(card.get("category_id"))))
        cat_name = next((c["name"] for c in self._cats if c["id"] == card.get("category_id")), None)
        self.c_pos.setItemText(0, tr("automatycznie: ") + tr(fitzgerald.POS[fitzgerald.guess_pos(
            card.get("label") or "", cat_name)][0]))
        self.c_pos.setCurrentIndex(max(0, self.c_pos.findData(card.get("pos"))) if card.get("pos") else 0)
        self.c_only_child.setChecked(card.get("child_id") is not None)
        self.c_active.setChecked(bool(card.get("active", 1)))
        self._show_photo()
        self._update_rec_buttons()

    def _show_photo(self):
        p = abs_media(self._edit.get("image_path"))
        pm = symbols.load_pixmap(p, size=136) if p else None
        if pm is not None and not pm.isNull():
            self.c_photo.setPixmap(pm.scaled(136, 136, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            self.c_photo.setPixmap(QPixmap())
            self.c_photo.setText(tr("brak zdjęcia"))

    def _update_rec_buttons(self):
        has = bool(abs_media(self._edit.get("audio_path")))
        self.b_play_rec.setEnabled(has)
        self.b_del_rec.setEnabled(has)

    def _pick_photo(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("Wybierz zdjęcie"), "",
                                              tr("Obrazy (*.png *.jpg *.jpeg *.bmp *.webp)"))
        if not path:
            return
        pm = QPixmap(path)
        if pm.isNull():
            QMessageBox.warning(self, APP_NAME, tr("Nie można wczytać tego obrazu."))
            return
        dst = os.path.join(PHOTOS_DIR, f"{uuid.uuid4().hex[:12]}.png")
        pm.scaled(600, 600, Qt.KeepAspectRatio, Qt.SmoothTransformation).save(dst, "PNG")
        self._edit["image_path"] = _rel_to_data(dst)
        self._edit["arasaac_id"] = None
        self._show_photo()

    def _clear_photo(self):
        self._edit["image_path"] = None
        self._edit["arasaac_id"] = None
        self._show_photo()

    def _pick_symbol(self):
        dlg = SymbolDialog(self.c_label.text().strip(), parent=self)
        if dlg.exec() and dlg.picked:
            self._edit["image_path"] = dlg.picked["rel"]
            self._edit["arasaac_id"] = None
            if not self.c_label.text().strip():
                self.c_label.setText(dlg.picked["label"])
            self._show_photo()

    def _quick_add(self):
        row = self.cat_list.currentRow()
        cat_id = self._cats[row]["id"] if 0 <= row < len(self._cats) else None
        ch = self.db.get_child(self.child_id) if self.child_id else {}
        dlg = SymbolDialog("", categories=self._cats, category_id=cat_id,
                           level=(ch or {}).get("current_level") or 1, quick_add=True, parent=self)
        if dlg.exec() and dlg.picked and dlg.picked["label"]:
            pk = dlg.picked
            cid = self.db.save_card({"label": pk["label"], "category_id": pk["category_id"],
                                     "level": pk["level"], "image_path": pk["rel"],
                                     "active": 1})
            r = next((i for i, c in enumerate(self._cats) if c["id"] == pk["category_id"]), 0)
            self.cat_list.blockSignals(True)
            self.cat_list.setCurrentRow(r)
            self.cat_list.blockSignals(False)
            self.reload_cards(cid)

    def _on_level(self, v):
        self._level = v

    def _toggle_record(self, on):
        if on:
            try:
                self._recorder.start()
            except Exception as e:
                self.b_rec.setChecked(False)
                QMessageBox.warning(self, APP_NAME, tr("Nie można uruchomić mikrofonu:\n{e}", e=e))
                return
            self.b_rec.setText(tr("■ Zatrzymaj"))
            self.rec_info.setText(tr("Nagrywam… powiedz słowo ciepło i wyraźnie."))
            self._level_timer.start()
        else:
            self._level_timer.stop()
            self.rec_level.setValue(0)
            self.b_rec.setText(tr("● Nagraj głos"))
            dst = os.path.join(RECORDINGS_DIR, f"rec_{datetime.now():%Y%m%d_%H%M%S}_{uuid.uuid4().hex[:6]}.wav")
            if self._recorder.stop_and_save(dst):
                self._edit["audio_path"] = _rel_to_data(dst)
                self.rec_info.setText(tr("Nagrano. Kliknij „Zapisz kartę”, aby zachować."))
                self.speaker.play_file(dst)
            else:
                self.rec_info.setText(tr("Nagranie zbyt ciche lub za krótkie. Spróbuj jeszcze raz."))
            self._update_rec_buttons()

    def _play_recording(self):
        p = abs_media(self._edit.get("audio_path"))
        if p:
            self.speaker.play_file(p)

    def _delete_recording(self):
        self._edit["audio_path"] = None
        self._update_rec_buttons()
        self.rec_info.setText(tr("Nagranie zostanie usunięte z karty po zapisaniu."))

    def _save_card(self):
        label = self.c_label.text().strip()
        if not label:
            QMessageBox.information(self, APP_NAME, tr("Wpisz słowo lub zwrot dla karty."))
            return
        # słowo z wbudowanego słownika pokazujemy przetłumaczone, ale w bazie zostaje klucz polski
        orig = self._edit.get("label") or ""
        if orig and label == tr(orig):
            label = orig
        card = dict(self._edit)
        card.update(label=label, emoji=self.c_emoji.text().strip(),
                    category_id=self.c_cat.currentData(), level=self.c_level.currentData(),
                    child_id=self.child_id if self.c_only_child.isChecked() else None,
                    active=int(self.c_active.isChecked()), pos=self.c_pos.currentData())
        cid = self.db.save_card(card)
        cat_row = next((i for i, c in enumerate(self._cats) if c["id"] == card["category_id"]), 0)
        self.cat_list.blockSignals(True)
        self.cat_list.setCurrentRow(cat_row)
        self.cat_list.blockSignals(False)
        self.reload_cards(cid)

    def _delete_card(self):
        if not self._edit.get("id"):
            return
        if QMessageBox.question(self, APP_NAME, tr("Usunąć kartę „{label}”?\nJej własne zdjęcie i nagranie zostaną skasowane z dysku (jeśli nie "
            "używa ich inna karta).", label=tr(self._edit['label']))) == QMessageBox.Yes:
            self.db.delete_card(self._edit["id"])
            self.reload_cards()

    def hideEvent(self, e):
        if self.b_rec.isChecked():
            self.b_rec.setChecked(False)
        super().hideEvent(e)
