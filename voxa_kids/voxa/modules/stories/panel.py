"""Zakładka „Historyjki społeczne” w Panelu Opiekuna (lista + kreator ze zdjęciami i nagraniami)."""
import json
import os
import uuid

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout,
                               QHeaderView, QLabel, QLineEdit, QListWidget, QMessageBox, QPushButton,
                               QSplitter, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from ... import APP_NAME
from ...audio import Recorder
from ...config import DATA_DIR, PHOTOS_DIR, RECORDINGS_DIR
from ...i18n import tr
from ...speaker import abs_media
from ...ui.symbol_dialog import SymbolDialog
from ...ui.theme import muted
from .screen import stories_settings


def _rel(path: str) -> str:
    return os.path.relpath(path, DATA_DIR).replace("\\", "/")


class StoriesPanel(QWidget):
    startStory = Signal(int)

    def __init__(self, db, speaker, parent=None):
        super().__init__(parent)
        self.db = db
        self.speaker = speaker
        self.child_id = None
        self.cur_story = None
        self._rec = Recorder()
        self._rec_dst = None

        root = QHBoxLayout(self)
        split = QSplitter()
        root.addWidget(split)

        # --- Kolumna 1: spis historyjek ---
        left = QWidget()
        ll = QVBoxLayout(left)
        ll.addWidget(QLabel("<b>" + tr("Historyjki społeczne (offline)") + "</b>"))
        self.list = QListWidget()
        self.list.currentRowChanged.connect(self._selected)
        ll.addWidget(self.list, 1)

        self.cb_question = QCheckBox(tr("Zadaj krótkie pytanie utrwalające na końcu historyjki"))
        self.cb_question.toggled.connect(self._save_cfg)
        ll.addWidget(self.cb_question)

        self.b_run = QPushButton("▶  " + tr("Uruchom historyjkę w Trybie Dziecka"))
        self.b_run.setStyleSheet("background:#F28C38; color:white; font-weight:bold; padding:10px; "
                                 "border-radius:8px; font-size:14px;")
        self.b_run.clicked.connect(self._run)
        ll.addWidget(self.b_run)

        row_new = QHBoxLayout()
        b_new = QPushButton("+ " + tr("Nowa własna historyjka"))
        b_new.clicked.connect(self._new_story)
        b_dup = QPushButton("📋 " + tr("Kopiuj do edycji"))
        b_dup.clicked.connect(self._copy_story)
        row_new.addWidget(b_new)
        row_new.addWidget(b_dup)
        ll.addLayout(row_new)
        split.addWidget(left)

        # --- Kolumna 2: kreator slajdów ---
        mid = QGroupBox(tr("Podgląd i kreator historyjki"))
        f = QFormLayout(mid)
        top_r = QHBoxLayout()
        self.e_title = QLineEdit()
        self.e_emoji = QLineEdit()
        self.e_emoji.setMaximumWidth(64)
        self.e_emoji.setPlaceholderText("📖")
        self.e_level = QComboBox()
        for lv in (1, 2, 3):
            self.e_level.addItem(tr("Poziom {lv}", lv=lv), lv)
        top_r.addWidget(self.e_title, 1)
        top_r.addWidget(QLabel(tr("Emoji:")))
        top_r.addWidget(self.e_emoji)
        top_r.addWidget(self.e_level)
        f.addRow(tr("Tytuł:"), top_r)

        sl_row = QHBoxLayout()
        self.slides_list = QListWidget()
        self.slides_list.setMinimumHeight(165)
        self.slides_list.currentRowChanged.connect(self._slide_selected)
        sl_row.addWidget(self.slides_list, 1)
        side = QVBoxLayout()
        self.b_add_sl = QPushButton("+ " + tr("Dodaj slajd"))
        self.b_add_sl.clicked.connect(self._add_slide)
        self.b_up_sl = QPushButton("▲")
        self.b_up_sl.clicked.connect(lambda: self._move_slide(-1))
        self.b_dn_sl = QPushButton("▼")
        self.b_dn_sl.clicked.connect(lambda: self._move_slide(1))
        self.b_del_sl = QPushButton(tr("Usuń slajd"))
        self.b_del_sl.clicked.connect(self._del_slide)
        for btn in (self.b_add_sl, self.b_up_sl, self.b_dn_sl, self.b_del_sl):
            side.addWidget(btn)
        side.addStretch(1)
        sl_row.addLayout(side)
        f.addRow(tr("Slajdy (2–8):"), sl_row)

        self.e_sl_text = QLineEdit()
        self.e_sl_text.setPlaceholderText(tr("Krótkie, spokojne zdanie dla dziecka…"))
        self.e_sl_text.textEdited.connect(self._update_current_slide)
        f.addRow(tr("Tekst slajdu:"), self.e_sl_text)

        media_r = QHBoxLayout()
        self.e_sl_emoji = QLineEdit()
        self.e_sl_emoji.setMaximumWidth(74)
        self.e_sl_emoji.setPlaceholderText("😊")
        self.e_sl_emoji.textEdited.connect(self._update_current_slide)
        self.b_photo = QPushButton("📷 " + tr("Zdjęcie…"))
        self.b_photo.clicked.connect(self._pick_photo)
        self.b_sym = QPushButton("🖼 " + tr("Symbol…"))
        self.b_sym.clicked.connect(self._pick_symbol)
        self.b_rec = QPushButton("🎙 " + tr("Nagraj głos"))
        self.b_rec.setCheckable(True)
        self.b_rec.toggled.connect(self._toggle_rec)
        self.b_play = QPushButton("▶")
        self.b_play.setMaximumWidth(40)
        self.b_play.clicked.connect(self._play_slide)
        media_r.addWidget(QLabel(tr("Emoji:")))
        media_r.addWidget(self.e_sl_emoji)
        media_r.addWidget(self.b_photo)
        media_r.addWidget(self.b_sym)
        media_r.addWidget(self.b_rec)
        media_r.addWidget(self.b_play)
        f.addRow(tr("Obraz i głos:"), media_r)

        self.lbl_builtin_note = QLabel(
            tr("<span style='color:{x}'>Historyjka wbudowana jest chroniona przed nadpisaniem – kliknij „📋 "
                "Kopiuj do edycji”, aby dostosować ją pod własne zdjęcia i głos rodzica.</span>", x=muted(True))
        )
        self.lbl_builtin_note.setWordWrap(True)
        f.addRow("", self.lbl_builtin_note)

        act_r = QHBoxLayout()
        self.b_save = QPushButton("💾 " + tr("Zapisz historyjkę"))
        self.b_save.clicked.connect(self._save_story)
        self.b_del = QPushButton(tr("Usuń historyjkę"))
        self.b_del.clicked.connect(self._delete_story)
        act_r.addWidget(self.b_save)
        act_r.addStretch(1)
        act_r.addWidget(self.b_del)
        f.addRow(act_r)
        split.addWidget(mid)

        # --- Kolumna 3: historia przeczytanych ---
        right = QWidget()
        rl = QVBoxLayout(right)
        rl.addWidget(QLabel("<b>" + tr("Ostatnio czytane") + "</b>"))
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels([tr("Kiedy"), tr("Historyjka"), tr("Slajdy")])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        rl.addWidget(self.table, 1)
        split.addWidget(right)
        split.setSizes([300, 520, 280])

        self.reload()

    def set_child(self, child_id):
        self.child_id = child_id
        cfg = stories_settings(self.db, child_id)
        self.cb_question.blockSignals(True)
        self.cb_question.setChecked(bool(cfg.get("ask_question", True)))
        self.cb_question.blockSignals(False)
        self.refresh_history()

    def _save_cfg(self):
        if self.child_id is not None:
            self.db.set_json(f"stories:{self.child_id}", {"ask_question": self.cb_question.isChecked()})

    def reload(self, select_id=None):
        self._stories = self.db.list_stories()
        self.list.blockSignals(True)
        self.list.clear()
        for st in self._stories:
            star = "★ " if not st.get("builtin") else ""
            title = tr(st["title"]) if st.get("builtin") else st["title"]
            self.list.addItem(f"{star}P{st.get('level', 1)} · {st.get('emoji') or '📖'} {title}" + tr("  ({n} sl.)", n=len(st["slides"])))
        self.list.blockSignals(False)
        idx = next((i for i, s in enumerate(self._stories) if s["id"] == select_id), 0)
        if self._stories:
            self.list.setCurrentRow(idx)
            self._selected(idx)

    def _selected(self, row: int):
        if 0 <= row < len(self._stories):
            st = self._stories[row]
            self.cur_story = {**st, "slides": [dict(s) for s in st["slides"]]}
            self._fill_editor()

    def _fill_editor(self):
        st = self.cur_story or {}
        builtin = bool(st.get("builtin"))
        self.e_title.setText(tr(st.get("title", "")) if builtin else st.get("title", ""))
        self.e_emoji.setText(st.get("emoji") or "📖")
        self.e_level.setCurrentIndex(max(0, self.e_level.findData(int(st.get("level") or 1))))
        for w in (self.e_title, self.e_emoji, self.e_level, self.e_sl_text, self.e_sl_emoji,
                  self.b_add_sl, self.b_up_sl, self.b_dn_sl, self.b_del_sl,
                  self.b_photo, self.b_sym, self.b_rec, self.b_save, self.b_del):
            w.setEnabled(not builtin)
        self.lbl_builtin_note.setVisible(builtin)
        self._refresh_slides_list(0)

    def _refresh_slides_list(self, select_row=0):
        self.slides_list.blockSignals(True)
        self.slides_list.clear()
        st = self.cur_story or {"slides": []}
        builtin = bool(st.get("builtin"))
        for i, sl in enumerate(st["slides"]):
            tags = (" 📷" if sl.get("image_path") else "") + (" 🎙" if sl.get("audio_path") else "")
            txt = tr(sl.get("text", "")) if builtin else sl.get("text", "")
            self.slides_list.addItem(f"{i + 1}. {sl.get('emoji') or '📖'}  {txt[:46]}{tags}")
        self.slides_list.blockSignals(False)
        if st["slides"]:
            r = max(0, min(select_row, len(st["slides"]) - 1))
            self.slides_list.setCurrentRow(r)
            self._slide_selected(r)
        else:
            self.e_sl_text.clear()
            self.e_sl_emoji.clear()

    def _slide_selected(self, r: int):
        st = self.cur_story or {"slides": []}
        if 0 <= r < len(st["slides"]):
            sl = st["slides"][r]
            txt = tr(sl.get("text", "")) if st.get("builtin") else sl.get("text", "")
            self.e_sl_text.setText(txt)
            self.e_sl_emoji.setText(sl.get("emoji") or "")

    def _update_current_slide(self, *_):
        if not self.cur_story or self.cur_story.get("builtin"):
            return
        r = self.slides_list.currentRow()
        if 0 <= r < len(self.cur_story["slides"]):
            self.cur_story["slides"][r]["text"] = self.e_sl_text.text()
            self.cur_story["slides"][r]["emoji"] = self.e_sl_emoji.text().strip() or "📖"
            it = self.slides_list.item(r)
            if it:
                sl = self.cur_story["slides"][r]
                tags = (" 📷" if sl.get("image_path") else "") + (" 🎙" if sl.get("audio_path") else "")
                it.setText(f"{r + 1}. {sl['emoji']}  {sl['text'][:46]}{tags}")

    def _new_story(self):
        self.list.clearSelection()
        self.cur_story = {
            "id": None, "title": tr("Nowa historyjka"), "emoji": "📖", "level": 1, "builtin": 0,
            "slides": [
                {"emoji": "🙂", "text": tr("Pierwszy krok historyjki.")},
                {"emoji": "⭐", "text": tr("Drugi krok historyjki.")},
            ],
            "question": None,
        }
        self._fill_editor()

    def _copy_story(self):
        if not self.cur_story:
            return
        is_b = bool(self.cur_story.get("builtin"))
        base_title = tr(self.cur_story["title"]) if is_b else self.cur_story["title"]
        slides = [
            {**dict(s), "text": tr(s.get("text", "")) if is_b else s.get("text", "")}
            for s in self.cur_story.get("slides", [])
        ]
        self.list.clearSelection()
        self.cur_story = {
            "id": None, "title": tr("{base_title} (własna)", base_title=base_title), "emoji": self.cur_story.get("emoji") or "📖",
            "level": int(self.cur_story.get("level") or 1), "builtin": 0,
            "slides": slides, "question": self.cur_story.get("question"),
        }
        self._fill_editor()

    def _add_slide(self):
        if not self.cur_story or self.cur_story.get("builtin"):
            return
        if len(self.cur_story["slides"]) >= 8:
            QMessageBox.information(self, APP_NAME, tr("Historyjka ma najwyżej 8 slajdów (żeby nie męczyć dziecka)."))
            return
        self.cur_story["slides"].append({"emoji": "🙂", "text": tr("Kolejny spokojny krok.")})
        self._refresh_slides_list(len(self.cur_story["slides"]) - 1)

    def _move_slide(self, d: int):
        if not self.cur_story or self.cur_story.get("builtin"):
            return
        r = self.slides_list.currentRow()
        sl = self.cur_story["slides"]
        if 0 <= r < len(sl) and 0 <= r + d < len(sl):
            sl[r], sl[r + d] = sl[r + d], sl[r]
            self._refresh_slides_list(r + d)

    def _del_slide(self):
        if not self.cur_story or self.cur_story.get("builtin"):
            return
        r = self.slides_list.currentRow()
        if len(self.cur_story["slides"]) <= 2:
            QMessageBox.information(self, APP_NAME, tr("Historyjka powinna mieć co najmniej 2 slajdy."))
            return
        if 0 <= r < len(self.cur_story["slides"]):
            del self.cur_story["slides"][r]
            self._refresh_slides_list(max(0, r - 1))

    def _pick_photo(self):
        if not self.cur_story or self.cur_story.get("builtin"):
            return
        r = self.slides_list.currentRow()
        if r < 0:
            return
        path, _ = QFileDialog.getOpenFileName(self, tr("Zdjęcie do slajdu"), "",
                                              tr("Obrazy (*.png *.jpg *.jpeg *.bmp *.webp)"))
        if not path:
            return
        pm = QPixmap(path)
        if pm.isNull():
            return
        os.makedirs(PHOTOS_DIR, exist_ok=True)
        dst = os.path.join(PHOTOS_DIR, f"story_{uuid.uuid4().hex[:10]}.png")
        pm.scaled(640, 640, Qt.KeepAspectRatio, Qt.SmoothTransformation).save(dst, "PNG")
        self.cur_story["slides"][r]["image_path"] = _rel(dst)
        self._refresh_slides_list(r)

    def _pick_symbol(self):
        if not self.cur_story or self.cur_story.get("builtin"):
            return
        r = self.slides_list.currentRow()
        if r < 0:
            return
        dlg = SymbolDialog(self.db.data_dir, self)
        if dlg.exec() and dlg.selected_rel:
            self.cur_story["slides"][r]["image_path"] = dlg.selected_rel
            self._refresh_slides_list(r)

    def _toggle_rec(self, on: bool):
        r = self.slides_list.currentRow()
        if on:
            if not self.cur_story or self.cur_story.get("builtin") or r < 0:
                self.b_rec.setChecked(False)
                return
            os.makedirs(RECORDINGS_DIR, exist_ok=True)
            self._rec_dst = os.path.join(RECORDINGS_DIR, f"story_{uuid.uuid4().hex[:10]}.wav")
            try:
                self._rec.start()
                self.slides_list.setEnabled(False)
                self.list.setEnabled(False)
                self.b_rec.setText("■ Stop")
            except Exception as e:
                self._rec_dst = None
                self.b_rec.setChecked(False)
                QMessageBox.warning(self, APP_NAME, tr("Nie można uruchomić mikrofonu:\n{e}", e=e))
        else:
            self.slides_list.setEnabled(True)
            self.list.setEnabled(True)
            self.b_rec.setText("🎙 " + tr("Nagraj głos"))
            if self._rec_dst:
                dst, self._rec_dst = self._rec_dst, None
                if self._rec.stop_and_save(dst) and self.cur_story and 0 <= r < len(self.cur_story["slides"]):
                    self.cur_story["slides"][r]["audio_path"] = _rel(dst)
                    self._refresh_slides_list(r)

    def _play_slide(self):
        if not self.cur_story:
            return
        r = self.slides_list.currentRow()
        if 0 <= r < len(self.cur_story["slides"]):
            sl = self.cur_story["slides"][r]
            aud = abs_media(sl.get("audio_path"))
            if aud:
                self.speaker.play_file(aud)
            else:
                txt = tr(sl.get("text", "")) if self.cur_story.get("builtin") else sl.get("text", "")
                self.speaker.speak_text(txt, 1.0)

    def hideEvent(self, e):
        if self.b_rec.isChecked():
            self.b_rec.setChecked(False)
        super().hideEvent(e)

    def _save_story(self):
        if not self.cur_story or self.cur_story.get("builtin"):
            return None
        title = self.e_title.text().strip()
        slides = [s for s in self.cur_story["slides"] if (s.get("text") or "").strip()]
        if not title or len(slides) < 2:
            QMessageBox.information(self, APP_NAME, tr("Podaj tytuł i co najmniej 2 slajdy z tekstem."))
            return None
        self.cur_story.update(
            title=title,
            emoji=self.e_emoji.text().strip() or "📖",
            level=self.e_level.currentData() or 1,
            slides=slides,
        )
        sid = self.db.save_story(self.cur_story)
        self.reload(select_id=sid)
        return sid

    def _delete_story(self):
        if not self.cur_story or self.cur_story.get("builtin") or not self.cur_story.get("id"):
            return
        if QMessageBox.question(self, APP_NAME, tr("Usunąć historyjkę „{title}”?", title=self.cur_story['title'])) == QMessageBox.Yes:
            self.db.delete_story(self.cur_story["id"])
            self.reload()

    def _run(self):
        if not self.cur_story:
            return
        if not self.cur_story.get("builtin"):
            sid = self._save_story()
        else:
            sid = self.cur_story.get("id")
        if sid:
            self.startStory.emit(sid)

    def refresh_history(self):
        rows = self.db.conn.execute(
            "SELECT ts, payload FROM events WHERE child_id=? AND type='story_session' ORDER BY id DESC LIMIT 40",
            (self.child_id,)).fetchall() if self.child_id else []
        self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            p = json.loads(row["payload"])
            vals = [row["ts"].replace("T", " ")[:16], p.get("label", ""),
                    f"{p.get('reached', 0)} / {p.get('slides', 0)}"]
            for c, v in enumerate(vals):
                self.table.setItem(r, c, QTableWidgetItem(str(v)))
