"""Zakładka „Gry głosowe” w Panelu Opiekuna: wybór gry, kalibracja, test mikrofonu, historia."""
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout, QFrame, QGridLayout,
                               QGroupBox, QHBoxLayout, QHeaderView, QLabel, QMessageBox, QProgressBar,
                               QPushButton, QScrollArea, QSlider, QSpinBox, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QWidget)

from ...config import game_allowed, voice_games_allowed
from ...ui.theme import muted
from .analyzer import KINDS, MicStream, VoiceAnalyzer
from .catalog import GAMES, help_html
from .games_breath import MODES as BREATH_MODES, PACES, PETS
from .screen import DEFAULT_BIO
from ...i18n import tr


def _dspin(lo, hi, step, suffix):
    w = QDoubleSpinBox()
    w.setRange(lo, hi)
    w.setSingleStep(step)
    w.setSuffix(suffix)
    return w


class BiofeedbackPanel(QWidget):
    startGame = Signal(str)

    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.child_id = None
        self._test_mic = None

        root = QHBoxLayout(self)
        left_host = QWidget()
        left = QVBoxLayout(left_host)
        left.setContentsMargins(0, 0, 6, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setWidget(left_host)
        # v0.6: informacja o blokadzie gier głosowych (profil dziecka → „Gry głosowe zablokowane”)
        self.lock_note = QLabel(tr("🔒 <b>Gry głosowe są zablokowane w profilu tego dziecka</b> (np. zalecenie neurologa przy "
            "padaczce). Ćwiczenia uspokajające (Usypianie misia, Oddychaj z kołem, Jedna rzecz) "
            "pozostają zawsze dostępne bez otwierania mikrofonu. Odblokować pozostałe gry może tylko "
            "opiekun w zakładce „Dziecko i profil”."))
        self.lock_note.setWordWrap(True)
        self.lock_note.setStyleSheet("background:#ECECEC; color:#2E2E2E; padding:10px; border-radius:8px;")
        self.lock_note.hide()
        left.addWidget(self.lock_note)
        self._game_buttons = []
        g = QGroupBox(tr("Uruchom grę w Trybie Dziecka"))
        gl = QGridLayout(g)
        for i, (key, (name, desc)) in enumerate(GAMES.items()):
            b = QPushButton(tr(name))
            b.setMinimumHeight(52)
            b.setStyleSheet("font-size:17px; font-weight:bold; text-align:left; padding-left:14px;")
            b.clicked.connect(lambda _=False, k=key: self.startGame.emit(k))
            b.setProperty("game_key", key)
            self._game_buttons.append(b)
            info = QPushButton("i")
            info.setFixedSize(34, 34)
            info.setToolTip(tr("Jak grać, co ćwiczy, wskazówki"))
            info.setStyleSheet("QPushButton { font: bold italic 17px 'Georgia'; border-radius:17px; "
                               "border:2px solid #F28C38; color:#F28C38; }")
            info.clicked.connect(lambda _=False, k=key: self._show_help(k))
            d = QLabel(tr(desc))
            d.setWordWrap(True)
            d.setStyleSheet(f"color:{muted(True)};")
            gl.addWidget(b, i, 0)
            gl.addWidget(info, i, 1)
            gl.addWidget(d, i, 2)
        gl.setColumnStretch(2, 1)
        left.addWidget(g)

        s = QGroupBox(tr("Ustawienia gier dla tego dziecka"))
        f = QFormLayout(s)
        row = QHBoxLayout()
        self.sens = QSlider(Qt.Horizontal)
        self.sens.setRange(4, 20)
        self.sens_lbl = QLabel()
        self.sens.valueChanged.connect(self._sens_label)
        row.addWidget(QLabel(tr("czulej")))
        row.addWidget(self.sens, 1)
        row.addWidget(QLabel(tr("mniej czule")))
        row.addWidget(self.sens_lbl)
        f.addRow(tr("Próg ponad szumem tła:"), row)
        self.goal = QDoubleSpinBox()
        self.goal.setRange(0.5, 10.0)
        self.goal.setSingleStep(0.5)
        self.goal.setSuffix(tr(" s dźwięku"))
        f.addRow(tr("Balon – czas do chmurki:"), self.goal)
        self.leaves = QSpinBox()
        self.leaves.setRange(3, 12)
        self.leaves.setSuffix(tr(" liści"))
        f.addRow(tr("Żabka – długość ścieżki:"), self.leaves)
        self.wake = QDoubleSpinBox()
        self.wake.setRange(0.3, 5.0)
        self.wake.setSingleStep(0.1)
        self.wake.setSuffix(tr(" s dźwięku"))
        f.addRow(tr("Miś – ile dźwięku, by się obudził:"), self.wake)
        pr = QHBoxLayout()
        self.p_lo = QSpinBox()
        self.p_lo.setRange(80, 600)
        self.p_lo.setSuffix(" Hz")
        self.p_hi = QSpinBox()
        self.p_hi.setRange(120, 900)
        self.p_hi.setSuffix(" Hz")
        pr.addWidget(QLabel(tr("nisko")))
        pr.addWidget(self.p_lo)
        pr.addWidget(QLabel(tr("wysoko")))
        pr.addWidget(self.p_hi)
        pr.addStretch(1)
        f.addRow(tr("Samolot – zakres głosu dziecka:"), pr)
        self.snake_need = QDoubleSpinBox()
        self.snake_need.setRange(0.5, 10.0)
        self.snake_need.setSingleStep(0.5)
        self.snake_need.setSuffix(tr(" s dźwięku"))
        f.addRow(tr("Wąż i pszczoła – czas do mety:"), self.snake_need)
        self.blow_need = QDoubleSpinBox()
        self.blow_need.setRange(0.5, 10.0)
        self.blow_need.setSingleStep(0.5)
        self.blow_need.setSuffix(tr(" s wydechu"))
        f.addRow(tr("Dmuchawiec – czas wydechu:"), self.blow_need)
        # ---- v0.5 ----
        zr = QHBoxLayout()
        self.m_lo = QSpinBox()
        self.m_lo.setRange(0, 90)
        self.m_lo.setSuffix(" %")
        self.m_hi = QSpinBox()
        self.m_hi.setRange(10, 100)
        self.m_hi.setSuffix(" %")
        zr.addWidget(QLabel(tr("od")))
        zr.addWidget(self.m_lo)
        zr.addWidget(QLabel(tr("do")))
        zr.addWidget(self.m_hi)
        zr.addWidget(QLabel(tr("głośności")))
        zr.addStretch(1)
        f.addRow(tr("Myszka – zielona strefa:"), zr)
        self.m_need = _dspin(1.0, 20.0, 0.5, tr(" s spokojnego głosu"))
        f.addRow(tr("Myszka – droga do sera:"), self.m_need)
        pr2 = QHBoxLayout()
        self.par_pause = _dspin(0.4, 2.0, 0.1, tr(" s pauzy"))
        self.par_funny = QCheckBox(tr("śmieszny, wyższy głos papugi"))
        pr2.addWidget(self.par_pause)
        pr2.addWidget(self.par_funny)
        pr2.addStretch(1)
        f.addRow(tr("Papuga – odpowiada po:"), pr2)
        tr2 = QHBoxLayout()
        self.tr_need = _dspin(1.0, 10.0, 0.5, tr(" s głosu"))
        self.tr_wait = _dspin(1.0, 6.0, 0.5, tr(" s ciszy"))
        self.tr_st = QSpinBox()
        self.tr_st.setRange(2, 8)
        self.tr_st.setSuffix(tr(" stacji"))
        for wdg in (self.tr_need, self.tr_wait, self.tr_st):
            tr2.addWidget(wdg)
        tr2.addStretch(1)
        f.addRow(tr("Pociąg – jazda / cisza / stacje:"), tr2)
        self.fog_need = _dspin(1.0, 15.0, 0.5, tr(" s dźwięku"))
        f.addRow(tr("Zaparowane okno – ścieranie:"), self.fog_need)
        self.wood_lvl = QComboBox()
        self.wood_lvl.addItem(tr("1 · krótkie: ● ●, ● ● ●, ━"), 1)
        self.wood_lvl.addItem(tr("2 · krótki i długi: ● ━, ━ ●, ● ● ━"), 2)
        self.wood_lvl.addItem(tr("3 · dłuższe: ● ━ ●, ● ● ━ ━"), 3)
        f.addRow(tr("Dzięcioł – poziom rytmów:"), self.wood_lvl)
        self.rb_span = QSpinBox()
        self.rb_span.setRange(10, 80)
        self.rb_span.setSuffix(tr(" % zakresu głosu"))
        f.addRow(tr("Tęcza – wymagany skok tonu:"), self.rb_span)
        # ---- v0.6.1: Usypianie zwierzaka ----
        sp = QHBoxLayout()
        self.sl_pet = QComboBox()
        for k, (emo, name) in PETS.items():
            self.sl_pet.addItem(f"{emo} {tr(name)}", k)
        self.sl_pace = QComboBox()
        for k, (_, _, desc) in PACES.items():
            self.sl_pace.addItem(tr(desc), k)
        self.sl_need = QSpinBox()
        self.sl_need.setRange(2, 12)
        self.sl_need.setSuffix(tr(" spokojnych oddechów"))
        sp.addWidget(self.sl_pet)
        sp.addWidget(self.sl_pace, 1)
        sp.addWidget(self.sl_need)
        f.addRow(tr("Usypianie – zwierzątko / tempo:"), sp)
        self.sl_mode = QComboBox()
        for k, desc in BREATH_MODES.items():
            self.sl_mode.addItem(tr(desc), k)
        f.addRow(tr("Usypianie – sposób oddychania:"), self.sl_mode)
        self.demo = QCheckBox(tr("Tryb pokazowy: klawiatura zamiast mikrofonu (do sprawdzenia gry)"))
        f.addRow("", self.demo)
        b_save = QPushButton(tr("💾 Zapisz ustawienia gier"))
        b_save.clicked.connect(self.save)
        f.addRow("", b_save)
        left.addWidget(s)

        t = QGroupBox(tr("Test mikrofonu i kalibracja"))
        tl = QVBoxLayout(t)
        tl.addWidget(QLabel(tr("Kliknij „Start”, zachowaj 1,5 s ciszy, potem powiedz „aaa” albo „pa-pa-pa”.\nWysokość głosu "
            "(F0) pomaga ustawić zakres Samolotu: poproś o niskie i wysokie „uuu”.")))
        test_row = QHBoxLayout()
        self.b_test = QPushButton(tr("▶ Start testu"))
        self.b_test.setCheckable(True)
        self.b_test.toggled.connect(self._toggle_test)
        self.b_test.setEnabled(MicStream.available())
        self.t_level = QProgressBar()
        self.t_level.setRange(0, 100)
        self.t_level.setTextVisible(False)
        self.t_dot = QLabel("●")
        self.t_dot.setStyleSheet("color:#ccc; font-size:26px;")
        test_row.addWidget(self.b_test)
        test_row.addWidget(self.t_level, 1)
        test_row.addWidget(self.t_dot)
        tl.addLayout(test_row)
        self.t_info = QLabel("" if MicStream.available() else tr("Brak modułu sounddevice – zainstaluj go, aby używać mikrofonu."))
        self.t_info.setStyleSheet(f"color:{muted(True)};")
        tl.addWidget(self.t_info)
        left.addWidget(t)
        left.addStretch(1)
        root.addWidget(scroll, 5)

        right = QVBoxLayout()
        right.addWidget(QLabel(tr("<b>Historia gier głosowych</b>")))
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels([tr("Kiedy"), tr("Gra"), tr("Czas"), tr("Dźwięki/sylaby"),
                                              tr("Najdłuższy / średni"), tr("F0 śr."), tr("Nagrody")])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        right.addWidget(self.table, 1)
        root.addLayout(right, 4)

        self._timer = QTimer(self, interval=40)
        self._timer.timeout.connect(self._test_tick)

    # ---------- dane ----------
    def set_child(self, child_id):
        self.child_id = child_id
        self.apply_lock()
        bio = self.db.get_bio(child_id, DEFAULT_BIO)
        self.sens.setValue(int(round(bio["sensitivity_db"])))
        self._sens_label()
        self.goal.setValue(float(bio["balloon_goal_s"]))
        self.leaves.setValue(int(bio["frog_leaves"]))
        self.wake.setValue(float(bio["wake_need_s"]))
        self.demo.setChecked(bool(bio.get("demo")))
        self.p_lo.setValue(int(bio["pitch_low_hz"]))
        self.p_hi.setValue(int(bio["pitch_high_hz"]))
        self.snake_need.setValue(float(bio["snake_need_s"]))
        self.blow_need.setValue(float(bio["blow_need_s"]))
        self.m_lo.setValue(int(round(float(bio["mouse_lo"]) * 100)))
        self.m_hi.setValue(int(round(float(bio["mouse_hi"]) * 100)))
        self.m_need.setValue(float(bio["mouse_need_s"]))
        self.par_pause.setValue(float(bio["parrot_pause_s"]))
        self.par_funny.setChecked(bool(bio["parrot_funny"]))
        self.tr_need.setValue(float(bio["train_need_s"]))
        self.tr_wait.setValue(float(bio["train_wait_s"]))
        self.tr_st.setValue(int(bio["train_stations"]))
        self.fog_need.setValue(float(bio["fog_need_s"]))
        self.wood_lvl.setCurrentIndex(max(0, self.wood_lvl.findData(int(bio["wood_level"]))))
        self.rb_span.setValue(int(round(float(bio["rainbow_span"]) * 100)))
        self.sl_pet.setCurrentIndex(max(0, self.sl_pet.findData(bio.get("sleep_pet", "bear"))))
        self.sl_pace.setCurrentIndex(max(0, self.sl_pace.findData(bio.get("breath_pace", "kid"))))
        self.sl_need.setValue(int(bio.get("breath_need", 5)))
        self.sl_mode.setCurrentIndex(max(0, self.sl_mode.findData(bio.get("breath_mode", "mouth"))))
        self.refresh_history()

    def apply_lock(self):
        """Wyłącza przyciski gier, gdy profil dziecka blokuje gry głosowe."""
        child = self.db.get_child(self.child_id) if self.child_id else None
        allowed = voice_games_allowed(child)
        self.lock_note.setVisible(not allowed)
        for b in self._game_buttons:
            ok = game_allowed(child, b.property("game_key"))
            b.setEnabled(ok)
            b.setToolTip("" if ok else tr("Zablokowane w profilu dziecka"))

    def save(self):
        if self.child_id is None:
            return
        self.db.set_bio(self.child_id, {"sensitivity_db": float(self.sens.value()),
                                        "balloon_goal_s": self.goal.value(),
                                        "frog_leaves": self.leaves.value(),
                                        "wake_need_s": self.wake.value(),
                                        "demo": self.demo.isChecked(),
                                        "pitch_low_hz": float(min(self.p_lo.value(), self.p_hi.value() - 40)),
                                        "pitch_high_hz": float(self.p_hi.value()),
                                        "snake_need_s": self.snake_need.value(),
                                        "blow_need_s": self.blow_need.value(),
                                        "mouse_lo": min(self.m_lo.value(), self.m_hi.value() - 10) / 100,
                                        "mouse_hi": self.m_hi.value() / 100,
                                        "mouse_need_s": self.m_need.value(),
                                        "parrot_pause_s": self.par_pause.value(),
                                        "parrot_funny": self.par_funny.isChecked(),
                                        "train_need_s": self.tr_need.value(),
                                        "train_wait_s": self.tr_wait.value(),
                                        "train_stations": self.tr_st.value(),
                                        "fog_need_s": self.fog_need.value(),
                                        "wood_level": self.wood_lvl.currentData(),
                                        "rainbow_span": self.rb_span.value() / 100,
                                        "sleep_pet": self.sl_pet.currentData(),
                                        "breath_pace": self.sl_pace.currentData(),
                                        "breath_need": self.sl_need.value(),
                                        "breath_mode": self.sl_mode.currentData()})

    def _show_help(self, key):
        box = QMessageBox(self)
        box.setWindowTitle(tr(GAMES[key][0]))
        box.setTextFormat(Qt.RichText)
        box.setText(help_html(key))
        box.exec()

    def refresh_history(self):
        rows = self.db.bio_stats(self.child_id) if self.child_id else []
        self.table.setRowCount(len(rows))
        for r, (ts, p) in enumerate(rows):
            vals = [ts.replace("T", " ")[:16], tr(p.get("label") or p.get("game") or ""), f"{p.get('seconds', 0):.0f} s",
                    f"{p.get('sounds', 0)} / {p.get('onsets', 0)}",
                    f"{p.get('longest_s', 0):.1f} s / {p.get('mean_s', 0):.1f} s",
                    f"{p.get('f0_mean', 0):.0f} Hz" if p.get("f0_mean") else "–",
                    "⭐" * min(10, p.get("rewards", 0)) or "–"]
            for c, v in enumerate(vals):
                self.table.setItem(r, c, QTableWidgetItem(str(v)))

    def _sens_label(self):
        self.sens_lbl.setText(f"{self.sens.value()} dB")

    # ---------- test mikrofonu ----------
    def _toggle_test(self, on):
        if on:
            self._an = VoiceAnalyzer(sensitivity_db=float(self.sens.value()))
            self._test_mic = MicStream(self._an)
            if not self._test_mic.start():
                self.t_info.setText(tr("Nie można otworzyć mikrofonu: {error}", error=self._test_mic.error))
                self.b_test.setChecked(False)
                return
            self._an.start_calibration(1.5)
            self.b_test.setText("■ Stop")
            self._timer.start()
        else:
            self._timer.stop()
            if self._test_mic:
                self._test_mic.stop()
                self._test_mic = None
            self.b_test.setText(tr("▶ Start testu"))
            self.t_level.setValue(0)
            self.t_dot.setStyleSheet("color:#ccc; font-size:26px;")

    def _test_tick(self):
        self._an.sensitivity_db = float(self.sens.value())
        st = self._test_mic.snapshot()
        self.t_level.setValue(int(st.level * 100))
        self.t_dot.setStyleSheet(f"color:{'#2ECC71' if st.active else '#ccc'}; font-size:26px;")
        if st.calibrating:
            self.t_info.setText(tr("Kalibracja… cisza, proszę."))
        else:
            s = self._an.stats
            self.t_info.setText(tr("Szum tła: {noise_db} dBFS · próg: {threshold_db} dBFS · teraz: {db} dBFS · dźwięki: "
                "{sounds} · sylaby: {onsets} · najdłuższy: {longest_s} s\nF0: {f0} Hz · rodzaj: {x} · ZCR "
                "{zcr} · dźwięczność {voicing}", noise_db=f"{st.noise_db:.0f}", threshold_db=f"{st.threshold_db:.0f}", db=f"{st.db:.0f}", sounds=s['sounds'], onsets=s['onsets'], longest_s=f"{s['longest_s']:.1f}", f0=f"{st.f0:.0f}", x=tr(KINDS.get(st.kind, '')), zcr=f"{st.zcr:.2f}", voicing=f"{st.voicing:.2f}"))

    def hideEvent(self, e):
        if self.b_test.isChecked():
            self.b_test.setChecked(False)
        super().hideEvent(e)
