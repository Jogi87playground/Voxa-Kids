"""Tryb Opiekuna / Terapeuty: nagłówek, wybór dziecka i układ zakładek."""
import os

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (QComboBox, QDialog, QFrame, QHBoxLayout, QLabel, QPushButton,
                               QScrollArea, QTabWidget, QVBoxLayout, QWidget)

from .. import APP_BRAND, APP_NAME, APP_VERSION
from ..config import DATA_DIR, IS_DEMO
from ..i18n import tr
from ..safety import battery_status
from ..modules.biofeedback.panel import BiofeedbackPanel
from ..modules.comprehension.panel import ComprehensionPanel
from ..modules.lifeskills.panel import LifeSkillsPanel
from ..modules.logic.panel import LogicPanel
from ..modules.math.panel import MathPanel
from ..modules.reading.panel import ReadingPanel
from ..modules.schedule.panel import SchedulePanel
from ..modules.stories.panel import StoriesPanel
from ..modules.syllables.panel import SyllablePanel
from ..modules.tracing.panel import TracingPanel
from .bridge_tab import BridgeTab
from .cards_tab import CardsTab
from .intake_dialog import IntakeDialog
from .levels_tab import LevelsTab
from .log_tab import LogTab
from .profile_tab import ProfileTab
from .settings_tab import SettingsTab
from .support_tab import SupportTab
from .theme import muted

DISCLAIMER = ("AC Uklara Kids uzupełnia terapię i komunikację między gabinetem a domem. "
              "Nie zastępuje diagnozy ani terapii logopedycznej.")


def rel_to_data(path):
    return os.path.relpath(path, DATA_DIR).replace("\\", "/")


class CaregiverMode(QWidget):
    startChild = Signal(int)
    startGame = Signal(int, str)
    startLesson = Signal(int, int)
    startComp = Signal(int, str)
    startReading = Signal(int, str)
    startMath = Signal(int, str)
    startTracing = Signal(int, str)
    startLife = Signal(int, str)
    startLogic = Signal(int, str)
    startStory = Signal(int, int)
    startPlan = Signal(int, int)

    def __init__(self, db, speaker, parent=None):
        super().__init__(parent)
        self.db = db
        self.speaker = speaker
        self.child_id = None

        root = QVBoxLayout(self)
        head = QHBoxLayout()
        title = QLabel(f"<span style='font-size:12px; color:{muted(True)}'>{APP_BRAND}</span> "
                       f"<span style='font-size:24px; font-weight:bold'>{APP_NAME}</span> "
                       f"<span style='font-size:15px'>· " + tr("Panel Opiekuna") + "</span> "
                       f"<span style='font-size:13px; color:{muted()}'>v{APP_VERSION}</span>")
        head.addWidget(title)
        if IS_DEMO:
            demo_lbl = QLabel("  " + tr("TRYB DEMO (dane przykładowe)") + "  ")
            demo_lbl.setStyleSheet("background:#FFF0C2; color:#7A4900; border:1px solid #E5B94C; "
                                   "border-radius:8px; padding:4px 8px; font-weight:bold; font-size:12px;")
            head.addWidget(demo_lbl)
        head.addStretch(1)
        head.addWidget(QLabel(tr("Dziecko:")))
        self.child_combo = QComboBox()
        self.child_combo.setMinimumWidth(180)
        self.child_combo.currentIndexChanged.connect(self._child_changed)
        head.addWidget(self.child_combo)
        b_add = QPushButton(tr("+ Dodaj dziecko"))
        b_add.clicked.connect(self._add_child)
        head.addWidget(b_add)
        self.b_start = QPushButton(tr("▶  Uruchom Tryb Dziecka"))
        self.b_start.setStyleSheet("background:#F28C38; color:white; font-weight:bold; "
                                   "padding:10px 18px; border-radius:8px; font-size:15px;")
        self.b_start.clicked.connect(self._launch_child_mode)
        head.addWidget(self.b_start)
        b_quit = QPushButton(tr("✕  Zamknij program"))
        b_quit.setStyleSheet("padding:10px 14px; border-radius:8px; font-size:14px;")
        b_quit.clicked.connect(lambda: self.window().close())
        head.addWidget(b_quit)
        root.addLayout(head)

        self.tabs = QTabWidget()
        self.profile_tab = ProfileTab(db, speaker)
        self.profile_tab.reloadRequested.connect(self.reload_children)
        self.tabs.addTab(self._scrolled(self.profile_tab), tr("Dziecko i profil"))

        self.levels = LevelsTab(db)
        self.levels.levelChanged.connect(self.profile_tab.load)
        self.tabs.addTab(self.levels, tr("Poziomy i postępy"))

        self.cards_tab = CardsTab(db, speaker)
        self.tabs.addTab(self.cards_tab, tr("Karty AAC"))

        self.syl = SyllablePanel(db, speaker)
        self.syl.startLesson.connect(lambda lid: self.child_id and self.startLesson.emit(self.child_id, lid))
        self.tabs.addTab(self.syl, tr("Ścieżka sylabowa"))

        self.reading = ReadingPanel(db)
        self.reading.startGame.connect(lambda mode: self.child_id and self.startReading.emit(self.child_id, mode))
        self.tabs.addTab(self.reading, tr("Litery i czytanie"))

        self.math = MathPanel(db)
        self.math.startGame.connect(lambda mode: self.child_id and self.startMath.emit(self.child_id, mode))
        self.tabs.addTab(self.math, tr("Matematyka"))

        self.tracing = TracingPanel(db)
        self.tracing.startGame.connect(lambda mode: self.child_id and self.startTracing.emit(self.child_id, mode))
        self.tabs.addTab(self.tracing, tr("Pisanie po śladzie"))

        self.life = LifeSkillsPanel(db)
        self.life.startGame.connect(lambda mode: self.child_id and self.startLife.emit(self.child_id, mode))
        self.tabs.addTab(self.life, tr("Zegar i sklepik"))

        self.logic = LogicPanel(db)
        self.logic.startGame.connect(lambda mode: self.child_id and self.startLogic.emit(self.child_id, mode))
        self.tabs.addTab(self.logic, tr("Szeregi i logika"))

        self.bio = BiofeedbackPanel(db)
        self.bio.startGame.connect(lambda key: self.child_id and self.startGame.emit(self.child_id, key))
        self.profile_tab.profileApplied.connect(self.bio.apply_lock)
        self.tabs.addTab(self.bio, tr("Gry głosowe"))

        self.comp = ComprehensionPanel(db)
        self.comp.startGame.connect(lambda mode: self.child_id and self.startComp.emit(self.child_id, mode))
        self.tabs.addTab(self.comp, tr("Rozumienie mowy"))

        self.stories = StoriesPanel(db, speaker)
        self.stories.startStory.connect(lambda sid: self.child_id and self.startStory.emit(self.child_id, sid))
        self.tabs.addTab(self.stories, tr("Historyjki"))

        self.plans = SchedulePanel(db)
        self.plans.startPlan.connect(lambda sid: self.child_id and self.startPlan.emit(self.child_id, sid))
        self.tabs.addTab(self.plans, tr("Plan dnia"))

        self.log_tab = LogTab(db)
        self.tabs.addTab(self.log_tab, tr("Dziennik postępów"))

        self.bridge = BridgeTab(db)
        self.tabs.addTab(self.bridge, tr("Gabinet ↔ Dom"))

        self.settings_tab = SettingsTab(db, speaker)
        self.settings_tab.cardsChanged.connect(self.cards_tab.reload_cards)
        self.tabs.addTab(self._scrolled(self.settings_tab), tr("Ustawienia"))

        self.tabs.addTab(SupportTab(), tr("Wsparcie"))
        self.tabs.currentChanged.connect(self._tab_changed)
        root.addWidget(self.tabs, 1)

        self.sys_banner = QLabel("")
        self.sys_banner.setWordWrap(True)
        self.sys_banner.setStyleSheet("background:#FFF3D6; color:#6E4200; border:1px solid #E2B866; "
                                      "border-radius:6px; padding:6px 10px; font-size:12px;")
        self.sys_banner.hide()
        root.addWidget(self.sys_banner)

        foot = QLabel(tr(DISCLAIMER))
        foot.setStyleSheet(f"color:{muted()}; font-size:11px;")
        root.addWidget(foot)

        self.reload_children()
        self._update_system_banner()

    # ---------- zgodność wstecz dla skrótów do zakładki profilu ----------
    @property
    def p_name(self):
        return self.profile_tab.p_name

    @property
    def b_save_profile(self):
        return self.profile_tab.b_save_profile

    @property
    def _profile_dirty(self):
        return self.profile_tab.is_dirty

    # ---------- pomocnicze ----------
    @staticmethod
    def _scrolled(w):
        """Długa zakładka przewija się na małym ekranie zamiast wychodzić poza okno."""
        sa = QScrollArea()
        sa.setWidgetResizable(True)
        sa.setFrameShape(QFrame.NoFrame)
        sa.setWidget(w)
        return sa

    def reload_children(self, select_id=None):
        self.child_combo.blockSignals(True)
        self.child_combo.clear()
        for c in self.db.list_children():
            self.child_combo.addItem(c["name"], c["id"])
        self.child_combo.blockSignals(False)
        idx = self.child_combo.findData(select_id) if select_id else 0
        self.child_combo.setCurrentIndex(max(0, idx))
        keep_story = self.stories.cur_story.get("id") if self.stories.cur_story else None
        self.stories.reload(keep_story)
        self._child_changed()

    def _child_changed(self, *_):
        self.child_id = self.child_combo.currentData()
        self.profile_tab.set_child(self.child_id)
        self.cards_tab.set_child(self.child_id)
        self.log_tab.set_child(self.child_id)
        self.settings_tab.set_child(self.child_id)
        if self.child_id:
            self.bio.set_child(self.child_id)
            self.levels.set_child(self.child_id)
            self.syl.set_child(self.child_id)
            self.comp.set_child(self.child_id)
            self.reading.set_child(self.child_id)
            self.math.set_child(self.child_id)
            self.tracing.set_child(self.child_id)
            self.life.set_child(self.child_id)
            self.logic.set_child(self.child_id)
            self.stories.set_child(self.child_id)
            self.plans.set_child(self.child_id)
            self.bridge.set_child(self.child_id)
        self._update_system_banner()

    def _update_system_banner(self):
        """Nieinwazyjne przypomnienia środowiskowe: niska bateria laptopa i tryb Skupienie (Windows)."""
        notes = []
        bat = battery_status()
        if bat and not bat["ac_online"] and bat["percent"] is not None and bat["percent"] <= 20:
            notes.append(tr("🔋 Niski poziom baterii ({pct}%) – podłącz zasilacz przed sesją z dzieckiem.",
                            pct=bat["percent"]))
        c = self.db.get_child(self.child_id) if self.child_id else None
        if c and (c.get("profile") == "spokojny" or c.get("low_stim")):
            notes.append(tr("🔕 Wskazówka sensoryczna: przed sesją włącz w Windows tryb „Nie przeszkadzać / Skupienie”, "
                            "aby powiadomienia systemowe nie przerywały ćwiczenia."))
        if notes:
            self.sys_banner.setText("   ·   ".join(notes))
            self.sys_banner.show()
        else:
            self.sys_banner.hide()

    def _launch_child_mode(self):
        if not self.child_id:
            return
        if self.profile_tab.is_dirty:
            self.profile_tab.save(reload_ui=False)
        self.startChild.emit(self.child_id)

    def refresh_after_child(self):
        """Po powrocie z Trybu Dziecka odśwież liczniki ćwiczeń, dziennik i historię gier."""
        if self.child_id:
            self.levels.refresh()
            self.bio.refresh_history()
            self.syl.reload(keep=True)
            self.comp.refresh_history()
            self.reading.refresh_history()
            self.math.refresh_history()
            self.tracing.refresh_history()
            self.life.refresh_history()
            self.logic.refresh_history()
            self.stories.refresh_history()
            self.log_tab.refresh()

    def _tab_changed(self, _):
        w = self.tabs.currentWidget()
        if w is self.log_tab:
            self.log_tab.refresh()
        elif w is self.bio and self.child_id:
            self.bio.refresh_history()
        elif w is self.levels and self.child_id:
            self.levels.refresh()
        elif w is self.reading and self.child_id:
            self.reading.refresh_history()
        elif w is self.math and self.child_id:
            self.math.refresh_history()
        elif w is self.tracing and self.child_id:
            self.tracing.refresh_history()
        elif w is self.life and self.child_id:
            self.life.refresh_history()
        elif w is self.logic and self.child_id:
            self.logic.refresh_history()
        elif w is self.stories and self.child_id:
            self.stories.refresh_history()
        elif w is self.comp and self.child_id:
            self.comp.refresh_history()

    def _add_child(self):
        dlg = IntakeDialog(self)
        if dlg.exec() != QDialog.Accepted or not dlg.name:
            return
        cid = self.db.add_child(dlg.name, "asd")
        if dlg.answers:
            self.db.apply_intake(cid, dlg.answers)
        self.reload_children(cid)
        self.tabs.setCurrentIndex(0)
