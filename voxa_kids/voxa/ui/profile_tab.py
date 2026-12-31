"""Zakładka „Dziecko i profil” w Panelu Opiekuna."""
import os
import uuid

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QFileDialog, QFormLayout, QGroupBox,
                               QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QSlider,
                               QWidget)

from .. import APP_NAME, fitzgerald, intake
from ..config import (DATA_DIR, DIM_MIN, PACE_CHOICES, PACES, PHOTOS_DIR, PROFILES, SESSION_CHOICES, TILE_CHOICES,
                      voice_games_allowed)
from ..i18n import tr
from ..rewards import REWARDS
from ..speaker import abs_media
from ..vocabulary import LEVELS
from .intake_dialog import IntakeDialog
from .switch_scan import SWITCH_CHOICES
from .theme import muted


def _rel_to_data(path):
    return os.path.relpath(path, DATA_DIR).replace("\\", "/")


class ProfileTab(QWidget):
    reloadRequested = Signal(object)   # child_id albo None
    profileApplied = Signal()          # np. do odświeżenia blokady gier głosowych

    def __init__(self, db, speaker, parent=None):
        super().__init__(parent)
        self.db = db
        self.speaker = speaker
        self.child_id = None
        self._reward_photo_rel = None
        self._profile_dirty = False
        self._loading_profile = False

        lay = QHBoxLayout(self)
        form_box = QGroupBox(tr("Ustawienia dziecka"))
        f = QFormLayout(form_box)
        self.p_name = QLineEdit()
        f.addRow(tr("Imię:"), self.p_name)
        self.p_profile = QComboBox()
        for key, p in PROFILES.items():
            self.p_profile.addItem(tr(p["name"]), key)
        self.p_profile.currentIndexChanged.connect(self._profile_desc)
        self.p_profile.currentIndexChanged.connect(lambda *_: hasattr(self, "p_session_hint") and self._session_hint())
        f.addRow(tr("Profil terapeutyczny:"), self.p_profile)
        self.p_desc = QLabel()
        self.p_desc.setWordWrap(True)
        self.p_desc.setStyleSheet(f"color:{muted(True)};")
        f.addRow("", self.p_desc)
        b_apply = QPushButton(tr("Wczytaj domyślne ustawienia profilu"))
        b_apply.clicked.connect(self._apply_profile_defaults)
        f.addRow("", b_apply)
        b_intake = QPushButton(tr("🧩 Wywiad „Poznajmy dziecko”"))
        b_intake.setToolTip(tr("Kilkanaście pytań do rodzica. Program zaproponuje ustawienia i wyjaśni dlaczego."))
        b_intake.clicked.connect(self._run_intake)
        self.p_intake_lbl = QLabel()
        self.p_intake_lbl.setStyleSheet(f"color:{muted(True)};")
        row = QHBoxLayout()
        row.addWidget(b_intake)
        row.addWidget(self.p_intake_lbl, 1)
        f.addRow("", row)

        self.p_level = QComboBox()
        for lvl, (name, _) in LEVELS.items():
            self.p_level.addItem(tr("Poziom {lvl} · {name}", lvl=lvl, name=tr(name)), lvl)
        f.addRow(tr("Poziom słownika:"), self.p_level)
        self.p_only_level = QCheckBox(tr("W Trybie Dziecka pokazuj tylko słowa bieżącego poziomu (domyślnie: wszystkie odblokowane)"))
        f.addRow("", self.p_only_level)
        self.p_tiles = QComboBox()
        for n in TILE_CHOICES:
            self.p_tiles.addItem(tr("1 karta na ekranie") if n == 1 else
                                 tr("{n} karty na ekranie", n=n) if n in (2, 3, 4) else tr("{n} kart na ekranie", n=n), n)
        f.addRow(tr("Liczba kart:"), self.p_tiles)
        rate_row = QHBoxLayout()
        self.p_rate = QSlider(Qt.Horizontal)
        self.p_rate.setRange(50, 130)
        self.p_rate_lbl = QLabel()
        self.p_rate.valueChanged.connect(lambda v: self.p_rate_lbl.setText(f"{v}%"))
        rate_row.addWidget(self.p_rate, 1)
        rate_row.addWidget(self.p_rate_lbl)
        b_test = QPushButton(tr("▶ Test"))
        b_test.clicked.connect(lambda: self.speaker.speak_text(tr("Ja chcę pić"), self.p_rate.value() / 100))
        rate_row.addWidget(b_test)
        f.addRow(tr("Tempo mowy lektora:"), rate_row)
        # v1.0: tempo ćwiczeń – pauzy przed poleceniem i po dobrej odpowiedzi
        self.p_pace = QComboBox()
        for key in PACE_CHOICES:
            self.p_pace.addItem(tr("automatycznie (z profilu)") if key == "auto" else tr(PACES[key]["name"]), key)
        self.p_pace.setToolTip(tr("Dziecko łatwo pobudzone: wolne – dłuższa cisza przed poleceniem i po pochwale.\nDziecko "
            "bardzo spokojne: szybsze – krótsze pauzy, żeby je ożywić.\nLektor zawsze kończy czytać dobrą "
            "odpowiedź, zanim przyjdzie następne zadanie."))
        f.addRow(tr("Tempo ćwiczeń:"), self.p_pace)

        self.p_switch = QComboBox()
        for ms, desc in SWITCH_CHOICES:
            self.p_switch.addItem(tr(desc), ms)
        self.p_switch.setToolTip(
            tr("Dostępność motoryczna (Switch Access): kafelki w Trybie Dziecka podświetlają się po kolei, "
                "a naciśnięcie Spacji lub Enter wybiera aktualnie zaznaczony kafelek.")
        )
        f.addRow(tr("Skanowanie 1 przyciskiem:"), self.p_switch)

        self.p_lowstim = QCheckBox(tr("Low-Stimulation (stonowane barwy, bez animacji)"))
        self.p_contrast = QCheckBox(tr("Wysoki kontrast"))
        self.p_anim = QCheckBox(tr("Łagodne animacje"))
        self.p_praise = QCheckBox(tr("Pochwała po wypowiedzeniu zdania (bez dźwięków błędu – zawsze)"))
        self.p_voice = QCheckBox(tr("Używaj nagranego głosu opiekuna, gdy jest dostępny"))
        self.p_grey = QCheckBox(tr("Paleta szara (czarno-biało-szara, najmniej bodźców)"))
        self.p_core_bar = QCheckBox(tr("Stały pasek słów rdzeniowych AAC (tak, nie, chcę, jeszcze, pomóż, koniec)"))
        self.p_core_bar.setToolTip(tr("Motor Planning: 6 najważniejszych słów zawsze w tym samym miejscu niezależnie od kategorii."))
        self.p_calm_cards = QCheckBox(tr("Na ekranie „Cisza” pokaż 4 spokojne przyciski pierwszej potrzeby"))
        self.p_calm_cards.setToolTip(tr("Za głośno / Chcę przerwę / Boli mnie / Chcę do opiekuna – nieruchome, stonowane."))
        for cb in (self.p_lowstim, self.p_grey, self.p_contrast, self.p_anim, self.p_praise,
                   self.p_voice, self.p_core_bar, self.p_calm_cards):
            f.addRow("", cb)
        dim_row = QHBoxLayout()
        self.p_dim = QSlider(Qt.Horizontal)
        self.p_dim.setRange(DIM_MIN, 100)
        self.p_dim_lbl = QLabel()
        self.p_dim.valueChanged.connect(lambda v: self.p_dim_lbl.setText(f"{v}%"))
        dim_row.addWidget(self.p_dim, 1)
        dim_row.addWidget(self.p_dim_lbl)
        f.addRow(tr("Jasność ekranu dziecka:"), dim_row)

        # --- bezpieczeństwo i sesja ---
        self.p_voice_games = QCheckBox(tr("Gry głosowe i mikrofon dozwolone"))
        self.p_voice_games.setToolTip(tr("Odznacz, gdy lekarz lub terapeuta nie zaleca biofeedbacku (np. padaczka). Gry znikną z "
            "Trybu Dziecka, lekcje sylabowe pójdą bez mikrofonu. Zmiana profilu nigdy nie włączy ich z "
            "powrotem."))
        f.addRow(tr("Bezpieczeństwo:"), self.p_voice_games)
        self.p_breath = QCheckBox(tr("W „Usypianiu misia” używaj mikrofonu mimo blokady gier głosowych (po zgodzie lekarza)"))
        self.p_breath.setToolTip(tr("Bez zaznaczenia „Usypianie misia” przy blokadzie prowadzi spokojny rytm kołem bez "
            "mikrofonu. Po zaznaczeniu (za zgodą lekarza) słucha cichego wydechu przez mikrofon."))
        self.p_voice_games.toggled.connect(lambda on: self.p_breath.setEnabled(not on))
        f.addRow("", self.p_breath)
        self.p_session = QComboBox()
        for m in SESSION_CHOICES:
            self.p_session.addItem(tr("bez limitu") if m == 0 else tr("{m} minut", m=m) if m >= 5 else tr("{m} minuty", m=m), m)
        self.p_session.setToolTip(tr("Po tym czasie Tryb Dziecka pokaże spokojny ekran „Cisza”. Długość ustala rodzic z terapeutą."))
        self.p_session.currentIndexChanged.connect(self._session_hint)
        f.addRow(tr("Długość sesji:"), self.p_session)
        self.p_session_hint = QLabel()
        self.p_session_hint.setWordWrap(True)
        self.p_session_hint.setStyleSheet(f"color:{muted(True)};")
        f.addRow("", self.p_session_hint)
        rit = QHBoxLayout()
        self.p_ritual = QCheckBox(tr("Stały rytuał: to samo powitanie i pożegnanie.  Potem:"))
        self.p_ritual_after = QLineEdit()
        self.p_ritual_after.setPlaceholderText(tr("odpoczynek"))
        self.p_ritual_after.setMaxLength(40)
        rit.addWidget(self.p_ritual)
        rit.addWidget(self.p_ritual_after, 1)
        f.addRow(tr("Rytuał sesji:"), rit)
        self.p_fitz = QComboBox()
        for key, name in fitzgerald.MODES.items():
            self.p_fitz.addItem(tr(name), key)
        self.p_fitz.setToolTip(tr("Kolory części mowy na kartach AAC: żółty osoby, zielony czynności, pomarańczowy "
            "rzeczowniki, niebieski cechy i uczucia, różowy zwroty społeczne."))
        f.addRow(tr("Klucz Fitzgeralda:"), self.p_fitz)
        legend = " ".join(f"<span style='background:{c}; padding:1px 6px; border-radius:4px;'>{tr(n)}</span>"
                          for n, c, _ in fitzgerald.POS.values())
        lg = QLabel(legend)
        lg.setWordWrap(True)
        f.addRow("", lg)
        rw = QHBoxLayout()
        self.p_reward = QComboBox()
        for key, (name, _) in REWARDS.items():
            self.p_reward.addItem(tr(name), key)
        self.p_reward.setToolTip(tr("Co pojawia się w grach głosowych zamiast gwiazdek. Silne zainteresowanie dziecka (koparki, "
            "dinozaury…) bywa najlepszym motywatorem."))
        self.p_reward.currentIndexChanged.connect(self._reward_changed)
        self.p_reward_photo = QLabel()
        self.p_reward_photo.setFixedSize(44, 44)
        self.b_reward_photo = QPushButton(tr("Wybierz zdjęcie…"))
        self.b_reward_photo.clicked.connect(self._pick_reward_photo)
        rw.addWidget(self.p_reward, 1)
        rw.addWidget(self.p_reward_photo)
        rw.addWidget(self.b_reward_photo)
        f.addRow(tr("Ulubiona nagroda:"), rw)
        sc = QHBoxLayout()
        self.p_id = QLabel()
        self.p_id.setStyleSheet(f"color:{muted()};")
        self.p_id.setTextInteractionFlags(Qt.TextSelectableByMouse)
        b_lnk = QPushButton(tr("🖥 Skrót na pulpicie dla tego dziecka"))
        b_lnk.setToolTip(tr("Tworzy skrót „AC Uklara Kids - Imię”, który od razu otwiera Tryb Dziecka tego profilu."))
        b_lnk.clicked.connect(self._make_shortcut)
        sc.addWidget(self.p_id, 1)
        sc.addWidget(b_lnk)
        f.addRow(tr("Start od razu:"), sc)
        btns = QHBoxLayout()
        self.b_save_profile = QPushButton(tr("💾 Zapisz"))
        self.b_save_profile.clicked.connect(self.save)
        b_del = QPushButton(tr("Usuń dziecko"))
        b_del.clicked.connect(self._delete_child)
        btns.addWidget(self.b_save_profile)
        btns.addStretch(1)
        btns.addWidget(b_del)
        f.addRow(btns)
        for w_sig in (self.p_name.textChanged, self.p_profile.currentIndexChanged, self.p_level.currentIndexChanged,
                      self.p_only_level.toggled, self.p_tiles.currentIndexChanged, self.p_rate.valueChanged, self.p_pace.currentIndexChanged,
                      self.p_switch.currentIndexChanged,
                      self.p_lowstim.toggled, self.p_grey.toggled, self.p_contrast.toggled, self.p_anim.toggled,
                      self.p_praise.toggled, self.p_voice.toggled, self.p_core_bar.toggled, self.p_calm_cards.toggled,
                      self.p_dim.valueChanged,
                      self.p_voice_games.toggled, self.p_breath.toggled, self.p_session.currentIndexChanged,
                      self.p_ritual.toggled, self.p_ritual_after.textChanged, self.p_fitz.currentIndexChanged,
                      self.p_reward.currentIndexChanged):
            w_sig.connect(self._mark_dirty)
        lay.addWidget(form_box, 2)

        info = QLabel(
            tr("<h3>Jak działają profile?</h3><p>Jeden silnik, cztery profile. Profil ustawia tylko "
                "<b>wartości startowe</b>; każdą z nich możesz potem zmienić ręcznie.</p><ul><li><b>ASD</b>: "
                "mało bodźców, przewidywalny układ, tablica AAC (wymiana obrazkowa).</li><li><b>Afazja</b>: "
                "wolniejszy, wyraźny lektor, kontrast, ścieżka sylabowa.</li><li><b>Opóźnienie "
                "środowiskowe</b>: ciepłe kolory, pochwała, głos opiekuna.</li><li><b>Spokojny / neuro</b>: "
                "szare barwy, jedna karta, bez animacji, stały rytuał, gry głosowe wyłączone. Także dla "
                "dziecka wysoko funkcjonującego, ale pobudzonego.</li></ul><p><b>Sesja:</b> długość "
                "wybierasz razem z terapeutą. Po czasie pojawia się ekran „Cisza”. Przycisk <b>■ STOP</b> w "
                "lewym dolnym rogu kończy sesję od razu.</p><p><b>Ważne:</b> program uzupełnia terapię, nie "
                "zastępuje jej. Najlepiej ćwiczyć w ciszy, w jednym pokoju, z jedną osobą, a szybkie bajki i "
                "gry ograniczyć.</p><p><b>Poziomy:</b> słownik ma 5 poziomów. Dziecko widzi słowa do swojego "
                "poziomu. W zakładce „Poziomy i postępy” zaliczasz słowa i odblokowujesz kolejny "
                "poziom.</p><p><b>Gry głosowe</b> uruchomisz w zakładce „Gry głosowe”.</p><p><b>Wyjście z "
                "Trybu Dziecka:</b> przycisk <b>✕ Zamknij</b> w prawym górnym rogu (albo Ctrl+Shift+Q), "
                "potem PIN. Możesz wrócić do panelu lub zamknąć program.</p>"))
        info.setWordWrap(True)
        info.setAlignment(Qt.AlignTop)
        info.setStyleSheet("background:#FFF8EC; color:#3A2E1F; padding:12px; border-radius:8px;")
        lay.addWidget(info, 1)

    @property
    def is_dirty(self) -> bool:
        return self._profile_dirty

    def set_child(self, child_id):
        self.child_id = child_id
        self.load()

    def _mark_dirty(self, *_):
        if self._loading_profile:
            return
        self._profile_dirty = True
        self.b_save_profile.setText(tr("💾 Zapisz *"))

    def _profile_desc(self):
        key = self.p_profile.currentData()
        self.p_desc.setText(tr(PROFILES.get(key, {}).get("description", "")))

    def load(self):
        c = self.db.get_child(self.child_id) if self.child_id else None
        if not c:
            return
        self._loading_profile = True
        try:
            self.p_name.setText(c["name"])
            self.p_intake_lbl.setText(tr("wywiad z {x}", x=c['intake_at'][:10]) if c.get("intake_at") else tr("wywiadu jeszcze nie było"))
            self.p_profile.setCurrentIndex(max(0, self.p_profile.findData(c["profile"])))
            self._profile_desc()
            self.p_tiles.setCurrentIndex(max(0, self.p_tiles.findData(c["tiles"])))
            self.p_level.setCurrentIndex(max(0, self.p_level.findData(int(c.get("current_level") or 1))))
            self.p_only_level.setChecked(c.get("level_filter") == "current")
            self.p_rate.setValue(int(round(c["speech_rate"] * 100)))
            self.p_rate_lbl.setText(f"{self.p_rate.value()}%")
            self.p_pace.setCurrentIndex(max(0, self.p_pace.findData(c.get("pace") or "auto")))
            self.p_switch.setCurrentIndex(max(0, self.p_switch.findData(int(c.get("switch_scan") or 0))))
            self.p_lowstim.setChecked(bool(c["low_stim"]))
            self.p_contrast.setChecked(bool(c["high_contrast"]))
            self.p_anim.setChecked(bool(c["animations"]))
            self.p_praise.setChecked(bool(c["praise"]))
            self.p_voice.setChecked(bool(c["prefer_caregiver_voice"]))
            self.p_grey.setChecked(bool(c.get("grey")))
            self.p_core_bar.setChecked(bool(c.get("core_bar", 1)))
            self.p_calm_cards.setChecked(bool(c.get("calm_cards", 1)))
            self.p_dim.setValue(int(c.get("dim") or 100))
            self.p_dim_lbl.setText(f"{self.p_dim.value()}%")
            self.p_voice_games.setChecked(voice_games_allowed(c))
            self.p_breath.setChecked(bool(c.get("breath_game")))
            self.p_breath.setEnabled(not voice_games_allowed(c))
            self.p_session.setCurrentIndex(max(0, self.p_session.findData(int(c.get("session_minutes") or 0))))
            self.p_ritual.setChecked(bool(c.get("ritual")))
            self.p_ritual_after.setText(c.get("ritual_after") or tr("odpoczynek"))
            self._session_hint()
            self.p_fitz.setCurrentIndex(max(0, self.p_fitz.findData(c.get("fitzgerald") or "off")))
            self._reward_photo_rel = c.get("reward_photo")
            self.p_reward.setCurrentIndex(max(0, self.p_reward.findData(c.get("reward") or "stars")))
            self._reward_changed()
            self.p_id.setText(tr("ID profilu: {id} · parametr: --child={id} albo --child=\"{name}\"", id=c['id'], name=c['name']))
        finally:
            self._loading_profile = False
            self._profile_dirty = False
            self.b_save_profile.setText(tr("💾 Zapisz"))

    def _run_intake(self):
        """Powtórzenie wywiadu dla wybranego dziecka (odpowiedzi wczytane z bazy)."""
        if not self.child_id:
            return
        c = self.db.get_child(self.child_id)
        dlg = IntakeDialog(self, name=c["name"], answers=intake.loads(c.get("intake")), ask_name=False)
        if dlg.exec() == QDialog.Accepted and dlg.answers:
            self.db.apply_intake(self.child_id, dlg.answers)
            self.load()
            self.profileApplied.emit()

    def _apply_profile_defaults(self):
        if not self.child_id:
            return
        self.db.apply_profile(self.child_id, self.p_profile.currentData())
        self.load()
        self.profileApplied.emit()

    def save(self, _checked=False, reload_ui=True):
        if not self.child_id:
            return
        self.db.update_child(
            self.child_id, name=self.p_name.text().strip() or "Dziecko",
            profile=self.p_profile.currentData(), tiles=self.p_tiles.currentData(),
            speech_rate=self.p_rate.value() / 100, pace=self.p_pace.currentData() or "auto",
            switch_scan=int(self.p_switch.currentData() or 0),
            low_stim=int(self.p_lowstim.isChecked()),
            high_contrast=int(self.p_contrast.isChecked()), animations=int(self.p_anim.isChecked()),
            praise=int(self.p_praise.isChecked()), prefer_caregiver_voice=int(self.p_voice.isChecked()),
            current_level=self.p_level.currentData(),
            level_filter="current" if self.p_only_level.isChecked() else "all",
            fitzgerald=self.p_fitz.currentData(),
            reward=self.p_reward.currentData(),
            reward_photo=self._reward_photo_rel if self.p_reward.currentData() == "photo" else None,
            grey=int(self.p_grey.isChecked()), dim=self.p_dim.value(),
            core_bar=int(self.p_core_bar.isChecked()), calm_cards=int(self.p_calm_cards.isChecked()),
            voice_games=int(self.p_voice_games.isChecked()), breath_game=int(self.p_breath.isChecked()),
            session_minutes=self.p_session.currentData(), ritual=int(self.p_ritual.isChecked()),
            ritual_after=self.p_ritual_after.text().strip() or tr("odpoczynek"))
        self._profile_dirty = False
        self.b_save_profile.setText(tr("💾 Zapisz"))
        if reload_ui:
            self.reloadRequested.emit(self.child_id)

    def _session_hint(self, *_):
        calm = self.p_profile.currentData() == "spokojny"
        if self.p_session.currentData() == 0 and calm:
            self.p_session_hint.setText(tr("Profil spokojny: ustalcie z terapeutą krótką sesję (np. 3 lub 5 minut)."))
        else:
            self.p_session_hint.setText(tr("Długość sesji ustala rodzic z terapeutą."))

    def _reward_changed(self, *_):
        is_photo = self.p_reward.currentData() == "photo"
        self.b_reward_photo.setVisible(is_photo)
        self.p_reward_photo.setVisible(is_photo)
        path = abs_media(self._reward_photo_rel) if is_photo else None
        if path:
            self.p_reward_photo.setPixmap(QPixmap(path).scaled(44, 44, Qt.KeepAspectRatio,
                                                               Qt.SmoothTransformation))
        else:
            self.p_reward_photo.setPixmap(QPixmap())

    def _pick_reward_photo(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("Zdjęcie-nagroda (np. ulubiona koparka)"), "",
                                              tr("Obrazy (*.png *.jpg *.jpeg *.bmp *.webp)"))
        if not path:
            return
        pm = QPixmap(path)
        if pm.isNull():
            QMessageBox.warning(self, APP_NAME, tr("Nie można wczytać tego obrazu."))
            return
        dst = os.path.join(PHOTOS_DIR, f"nagroda_{uuid.uuid4().hex[:10]}.png")
        pm.scaled(256, 256, Qt.KeepAspectRatio, Qt.SmoothTransformation).save(dst, "PNG")
        self._reward_photo_rel = _rel_to_data(dst)
        self._mark_dirty()
        self._reward_changed()
        QMessageBox.information(self, APP_NAME, tr("Zdjęcie wybrane. Kliknij „💾 Zapisz”, żeby je zachować."))

    def _make_shortcut(self):
        from ..shortcuts import create_desktop_shortcut
        c = self.db.get_child(self.child_id) if self.child_id else None
        if not c:
            return
        try:
            path = create_desktop_shortcut(c)
        except Exception as e:
            QMessageBox.warning(self, APP_NAME, tr("Nie udało się utworzyć skrótu:\n{e}\n\nMożesz zrobić go ręcznie: VoxaKids.exe --child={id}", e=e, id=c['id']))
            return
        QMessageBox.information(self, APP_NAME, tr("Utworzono skrót na pulpicie:\n{path}\n\nSkrót otwiera od razu Tryb Dziecka. Wyjście jak "
            "zawsze: ✕ Zamknij i PIN.", path=path))

    def _delete_child(self):
        if len(self.db.list_children()) <= 1:
            QMessageBox.information(self, APP_NAME, tr("Musi zostać co najmniej jeden profil dziecka."))
            return
        if QMessageBox.question(self, APP_NAME, tr("Usunąć profil dziecka razem z jego dziennikiem, kartami przypisanymi tylko do niego oraz "
            "ich zdjęciami i nagraniami?\n\nPliki zostaną trwale skasowane z dysku.")) == QMessageBox.Yes:
            removed = self.db.delete_child(self.child_id)
            self.reloadRequested.emit(None)
            if removed:
                QMessageBox.information(self, APP_NAME, tr("Usunięto z dysku plików: {n}.", n=len(removed)))
