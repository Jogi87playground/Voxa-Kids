"""Zakładka „Ścieżka sylabowa”: lista lekcji, kreator lekcji, zaliczanie, uruchamianie."""
import os
import uuid
from datetime import datetime

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFormLayout, QGridLayout, QGroupBox,
                               QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
                               QMessageBox, QProgressBar, QPushButton, QSplitter, QTreeWidget,
                               QTreeWidgetItem, QVBoxLayout, QWidget)

from ...audio import Recorder, audio_available
from ...config import DATA_DIR, RECORDINGS_DIR
from ...speaker import abs_media
from .data import CONSONANTS, STAGES, VOWELS, parts, spoken
from ...ui.theme import muted
from ...i18n import tr


class SyllablePanel(QWidget):
    startLesson = Signal(int)

    def __init__(self, db, speaker, parent=None):
        super().__init__(parent)
        self.db = db
        self.speaker = speaker
        self.child_id = None
        self.lesson = None

        root = QHBoxLayout(self)
        split = QSplitter()
        root.addWidget(split)

        # ----- lewa: lista lekcji -----
        left = QWidget()
        ll = QVBoxLayout(left)
        ll.addWidget(QLabel(tr("<b>Lekcje</b> (etapy od najłatwiejszego)")))
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels([tr("Lekcja"), tr("Postęp")])
        self.tree.setColumnWidth(0, 230)
        self.tree.currentItemChanged.connect(self._selected)
        ll.addWidget(self.tree, 1)
        self.b_run = QPushButton(tr("▶  Uruchom lekcję w Trybie Dziecka"))
        self.b_run.setStyleSheet("background:#F28C38; color:white; font-weight:bold; padding:10px; "
                                 "border-radius:8px; font-size:14px;")
        self.b_run.clicked.connect(lambda: self.lesson and self.lesson.get("id") and
                                   self.startLesson.emit(self.lesson["id"]))
        ll.addWidget(self.b_run)
        self.b_master = QPushButton(tr("✓ Zalicz lekcję"))
        self.b_master.clicked.connect(self._toggle_master)
        ll.addWidget(self.b_master)
        row = QHBoxLayout()
        b_new = QPushButton(tr("+ Nowa lekcja"))
        b_new.clicked.connect(self._new)
        b_dup = QPushButton(tr("Duplikuj"))
        b_dup.clicked.connect(self._duplicate)
        row.addWidget(b_new)
        row.addWidget(b_dup)
        ll.addLayout(row)
        split.addWidget(left)

        # ----- prawa: kreator -----
        right = QGroupBox(tr("Kreator lekcji"))
        f = QFormLayout(right)
        self.e_name = QLineEdit()
        f.addRow(tr("Nazwa:"), self.e_name)
        self.e_stage = QComboBox()
        for k, (n, _) in STAGES.items():
            self.e_stage.addItem(f"{k} · {tr(n)}", k)
        self.e_stage.currentIndexChanged.connect(self._stage_desc)
        f.addRow(tr("Etap:"), self.e_stage)
        self.stage_desc = QLabel()
        self.stage_desc.setWordWrap(True)
        self.stage_desc.setStyleSheet(f"color:{muted()};")
        f.addRow("", self.stage_desc)

        il = QHBoxLayout()
        self.items = QListWidget()
        self.items.setMinimumHeight(180)
        self.items.currentRowChanged.connect(self._item_selected)
        il.addWidget(self.items, 1)
        side = QVBoxLayout()
        self._rec_lock_widgets = [self.tree, self.items]
        for text, fn in (("▲", lambda: self._move(-1)), ("▼", lambda: self._move(1)),
                         (tr("Usuń"), self._remove_item), (tr("▶ Odsłuchaj"), self._preview)):
            b = QPushButton(text)
            b.clicked.connect(fn)
            side.addWidget(b)
            self._rec_lock_widgets.append(b)
        self.b_rec = QPushButton(tr("● Nagraj głos"))
        self.b_rec.setCheckable(True)
        self.b_rec.setEnabled(audio_available())
        self.b_rec.toggled.connect(self._toggle_rec)
        side.addWidget(self.b_rec)
        self.rec_level = QProgressBar()
        self.rec_level.setRange(0, 100)
        self.rec_level.setTextVisible(False)
        self.rec_level.setFixedHeight(8)
        side.addWidget(self.rec_level)
        side.addStretch(1)
        il.addLayout(side)
        f.addRow(tr("Elementy:"), il)

        add = QHBoxLayout()
        self.e_item = QLineEdit()
        self.e_item.setPlaceholderText(tr("np. ma-ma, ko-tek, To ma-ma.  (myślnik dzieli sylaby)"))
        self.e_item.returnPressed.connect(self._add_item)
        b_add = QPushButton(tr("Dodaj"))
        b_add.clicked.connect(self._add_item)
        self._rec_lock_widgets.append(b_add)
        add.addWidget(self.e_item, 1)
        add.addWidget(b_add)
        f.addRow(tr("Nowy element:"), add)

        gen = QGroupBox(tr("Generator sylab otwartych"))
        gl = QGridLayout(gen)
        self.cons_boxes = {}
        for i, c in enumerate(CONSONANTS):
            cb = QCheckBox(c.upper())
            self.cons_boxes[c] = cb
            gl.addWidget(cb, i // 12, i % 12)
        r = (len(CONSONANTS) - 1) // 12 + 1
        self.vow_boxes = {}
        for i, v in enumerate(VOWELS):
            cb = QCheckBox(v.upper())
            cb.setChecked(True)
            cb.setStyleSheet("color:#C0392B; font-weight:bold;")
            self.vow_boxes[v] = cb
            gl.addWidget(cb, r, i)
        b_gen = QPushButton(tr("Dodaj sylaby do lekcji"))
        b_gen.clicked.connect(self._generate)
        self._rec_lock_widgets.append(b_gen)
        gl.addWidget(b_gen, r, 7, 1, 5)
        f.addRow(gen)

        bb = QHBoxLayout()
        b_save = QPushButton(tr("💾 Zapisz lekcję"))
        b_save.clicked.connect(self._save)
        self.b_del = QPushButton(tr("Usuń lekcję"))
        self.b_del.clicked.connect(self._delete)
        bb.addWidget(b_save)
        bb.addStretch(1)
        bb.addWidget(self.b_del)
        f.addRow(bb)
        self.info = QLabel(tr("Lektor czyta element wolno, sylaba po sylabie, a potem całość. Nagranie opiekuna zastępuje "
            "lektora. W Trybie Dziecka mikrofon czeka na dowolny dźwięk i nagradza każdą próbę; nie "
            "ocenia poprawności."))
        self.info.setWordWrap(True)
        self.info.setStyleSheet(f"color:{muted()};")
        f.addRow(self.info)
        split.addWidget(right)
        split.setSizes([360, 640])

        self._rec = Recorder(level_cb=lambda v: setattr(self, "_lvl", v))
        self._lvl = 0.0
        self._rt = QTimer(self, interval=60)
        self._rt.timeout.connect(lambda: self.rec_level.setValue(int(min(1, self._lvl) * 100)))
        self.reload()

    # ---------- lista ----------
    def set_child(self, child_id):
        self.child_id = child_id
        self.reload(keep=True)

    def reload(self, keep=False, select_id=None):
        cur_id = select_id or (self.lesson or {}).get("id") if keep or select_id else None
        prog = self.db.lesson_progress(self.child_id) if self.child_id else {}
        self.tree.blockSignals(True)
        self.tree.clear()
        target = None
        for stage, (name, _) in STAGES.items():
            lessons = self.db.list_lessons(stage)
            done = sum(1 for l in lessons if prog.get(l["id"], {}).get("mastered"))
            top = QTreeWidgetItem([tr("Etap {stage}: {name}", stage=stage, name=tr(name)), f"{done}/{len(lessons)}"])
            f = top.font(0)
            f.setBold(True)
            top.setFont(0, f)
            top.setFlags(top.flags() & ~Qt.ItemIsSelectable)
            self.tree.addTopLevelItem(top)
            for l in lessons:
                p = prog.get(l["id"], {})
                mark = "✓ " if p.get("mastered") else ""
                runs = p.get("runs", 0)
                it = QTreeWidgetItem([f"{mark}{tr(l['name'])}", tr("{runs}× ćwiczona", runs=runs) if runs else ""])
                it.setData(0, Qt.UserRole, l["id"])
                top.addChild(it)
                if l["id"] == cur_id:
                    target = it
            top.setExpanded(True)
        self.tree.blockSignals(False)
        if target is None and self.tree.topLevelItemCount():
            target = self.tree.topLevelItem(0).child(0)
        if target:
            self.tree.setCurrentItem(target)
            self._selected(target)

    def _selected(self, it, _prev=None):
        if not it or it.data(0, Qt.UserRole) is None:
            return
        self.lesson = self.db.get_lesson(it.data(0, Qt.UserRole))
        self._fill()

    def _fill(self):
        l = self.lesson
        self.e_name.setText(tr(l.get("name", "")))
        self.e_stage.setCurrentIndex(max(0, self.e_stage.findData(l.get("stage", 1))))
        self._stage_desc()
        self._refresh_items()
        self.b_del.setEnabled(bool(l.get("id")) and not l.get("builtin"))
        prog = self.db.lesson_progress(self.child_id).get(l.get("id"), {}) if self.child_id else {}
        self.b_master.setText(tr("↺ Cofnij zaliczenie") if prog.get("mastered") else tr("✓ Zalicz lekcję"))
        self.b_run.setEnabled(bool(l.get("id")))

    def _stage_desc(self):
        self.stage_desc.setText(tr(STAGES[self.e_stage.currentData()][1]))

    def _refresh_items(self, row=None):
        self.items.blockSignals(True)
        self.items.clear()
        for it in self.lesson.get("items", []):
            mark = "  🎙" if it.get("audio") else ""
            self.items.addItem(f"{it['display']}{mark}")
        self.items.blockSignals(False)
        if row is not None and 0 <= row < self.items.count():
            self.items.setCurrentRow(row)

    # ---------- edycja ----------
    def _new(self):
        self.lesson = {"id": None, "name": tr("Moja lekcja"), "stage": self.e_stage.currentData() or 3,
                       "items": []}
        self._fill()
        self.e_name.setFocus()
        self.e_name.selectAll()

    def _duplicate(self):
        if not self.lesson:
            return
        self.lesson = {"id": None, "name": tr(self.lesson["name"]) + tr(" (kopia)"), "stage": self.lesson["stage"],
                       "items": [dict(i) for i in self.lesson["items"]]}
        self._fill()

    def _add_item(self):
        t = self.e_item.text().strip()
        if not t or not self.lesson:
            return
        self.lesson["items"].append({"display": t})
        self.e_item.clear()
        self._refresh_items(len(self.lesson["items"]) - 1)

    def _generate(self):
        if not self.lesson:
            return
        cons = [c for c, cb in self.cons_boxes.items() if cb.isChecked()]
        vows = [v for v, cb in self.vow_boxes.items() if cb.isChecked()]
        if not cons or not vows:
            QMessageBox.information(self, tr("Generator"), tr("Zaznacz co najmniej jedną spółgłoskę i samogłoskę."))
            return
        for c in cons:
            for v in vows:
                self.lesson["items"].append({"display": c + v})
        self._refresh_items(len(self.lesson["items"]) - 1)

    def _move(self, d):
        r = self.items.currentRow()
        it = self.lesson["items"] if self.lesson else []
        if 0 <= r < len(it) and 0 <= r + d < len(it):
            it[r], it[r + d] = it[r + d], it[r]
            self._refresh_items(r + d)

    def _remove_item(self):
        r = self.items.currentRow()
        if self.lesson and 0 <= r < len(self.lesson["items"]):
            self.lesson["items"].pop(r)
            self._refresh_items(min(r, len(self.lesson["items"]) - 1))

    def _item_selected(self, r):
        pass

    def _preview(self):
        r = self.items.currentRow()
        if not self.lesson or not (0 <= r < len(self.lesson["items"])):
            return
        item = self.lesson["items"][r]
        rec = abs_media(item.get("audio"))
        if rec:
            self.speaker.play_file(rec)
            return
        c = self.db.get_child(self.child_id) if self.child_id else None
        rate = (float(c["speech_rate"]) if c else 1.0) * 0.85
        ps = parts(item["display"])
        seq = [{"label": p} for p in ps] if len(ps) > 1 else []
        seq.append({"label": spoken(item)})
        self.speaker.speak_cards(seq, rate, prefer_caregiver=False, gap_ms=450)

    def _set_rec_lock(self, locked: bool):
        for w in self._rec_lock_widgets:
            w.setEnabled(not locked)

    def _toggle_rec(self, on):
        r = self.items.currentRow()
        if on:
            if not self.lesson or not (0 <= r < len(self.lesson["items"])):
                self.b_rec.setChecked(False)
                QMessageBox.information(self, tr("Nagrywanie"), tr("Najpierw zaznacz element lekcji."))
                return
            try:
                self._rec.start()
            except Exception as e:
                self.b_rec.setChecked(False)
                QMessageBox.warning(self, tr("Nagrywanie"), str(e))
                return
            self._rec_row = r
            self._set_rec_lock(True)
            self.b_rec.setText("■ Stop")
            self._rt.start()
        else:
            self._rt.stop()
            self.rec_level.setValue(0)
            self.b_rec.setText(tr("● Nagraj głos"))
            self._set_rec_lock(False)
            if not hasattr(self, "_rec_row"):
                return
            row = self._rec_row
            del self._rec_row
            dst = os.path.join(RECORDINGS_DIR, f"syl_{datetime.now():%Y%m%d_%H%M%S}_{uuid.uuid4().hex[:6]}.wav")
            if self._rec.stop_and_save(dst) and self.lesson and 0 <= row < len(self.lesson["items"]):
                self.lesson["items"][row]["audio"] = os.path.relpath(dst, DATA_DIR).replace("\\", "/")
                self.speaker.play_file(dst)
                self._refresh_items(row)

    def hideEvent(self, e):
        if self.b_rec.isChecked():
            self.b_rec.setChecked(False)
        super().hideEvent(e)

    def _save(self):
        if not self.lesson:
            return
        name = self.e_name.text().strip()
        if not name or not self.lesson["items"]:
            QMessageBox.information(self, tr("Lekcja"), tr("Lekcja musi mieć nazwę i co najmniej jeden element."))
            return
        self.lesson["name"] = name
        self.lesson["stage"] = self.e_stage.currentData()
        lid = self.db.save_lesson(self.lesson)
        self.reload(select_id=lid)

    def _delete(self):
        if self.lesson and self.lesson.get("id") and not self.lesson.get("builtin"):
            if QMessageBox.question(self, tr("Lekcja"), tr("Usunąć lekcję „{name}”?", name=self.lesson['name'])) == QMessageBox.Yes:
                self.db.delete_lesson(self.lesson["id"])
                self.lesson = None
                self.reload()

    def _toggle_master(self):
        if not (self.child_id and self.lesson and self.lesson.get("id")):
            return
        cur = self.db.lesson_progress(self.child_id).get(self.lesson["id"], {}).get("mastered")
        self.db.set_lesson_mastered(self.child_id, self.lesson["id"], not cur)
        self.reload(keep=True)
