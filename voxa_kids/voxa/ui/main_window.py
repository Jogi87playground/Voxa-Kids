"""Główne okno: przełączanie Panel Opiekuna <-> ekrany Trybu Dziecka.

v0.6: sesja Trybu Dziecka ma opcjonalny limit czasu i stały rytuał (profil dziecka). Po limicie albo
po przycisku STOP program pokazuje spokojny ekran „Cisza”. Wyjście z Trybu Dziecka nadal tylko PIN-em.
"""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QMainWindow, QMessageBox, QPushButton, QStackedWidget

from .. import APP_BRAND, APP_NAME, APP_VERSION
from ..config import game_allowed
from ..session import SessionGuard
from ..modules.biofeedback.screen import BiofeedbackScreen
from ..modules.comprehension.screen import ComprehensionScreen
from ..modules.lifeskills.screen import LifeSkillsScreen
from ..modules.logic.screen import LogicScreen
from ..modules.math.screen import MathScreen
from ..modules.reading.screen import ReadingScreen
from ..modules.schedule.screen import ScheduleScreen
from ..modules.stories.screen import StoriesScreen
from ..modules.syllables.screen import LessonScreen
from ..modules.tracing.screen import TracingScreen
from .calm import CalmScreen, RitualScreen
from .caregiver_mode import CaregiverMode
from .child_mode import ChildMode
from .switch_scan import SwitchScanner
from .widgets import PinDialog
from ..i18n import tr


class MainWindow(QMainWindow):
    def __init__(self, db, speaker):
        super().__init__()
        self.db = db
        self.setWindowTitle(f"{APP_BRAND} · {APP_NAME} {APP_VERSION}")
        self.fit_to_screen()
        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)
        self.caregiver = CaregiverMode(db, speaker)
        self.child = ChildMode(db, speaker)
        self.bio = BiofeedbackScreen(db, speaker)
        self.lesson = LessonScreen(db, speaker)
        self.comp = ComprehensionScreen(db, speaker)
        self.reading = ReadingScreen(db, speaker)
        self.math = MathScreen(db, speaker)
        self.tracing = TracingScreen(db, speaker)
        self.life = LifeSkillsScreen(db, speaker)
        self.logic = LogicScreen(db, speaker)
        self.stories = StoriesScreen(db, speaker)
        self.plan = ScheduleScreen(db, speaker)
        self.ritual = RitualScreen(db, speaker)
        self.calm = CalmScreen(db, speaker)
        for w in (self.caregiver, self.child, self.bio, self.lesson, self.comp, self.reading,
                  self.math, self.tracing, self.life, self.logic, self.stories, self.plan, self.ritual, self.calm):
            self.stack.addWidget(w)
        # każde wejście z Panelu Opiekuna to nowa sesja (rytuał + limit czasu z profilu dziecka)
        self.caregiver.startChild.connect(lambda cid: self.start_session(cid, lambda: self.enter_child(cid)))
        self.caregiver.startGame.connect(self._start_game_session)
        self.caregiver.startLesson.connect(lambda cid, lid: self.start_session(cid, lambda: self.enter_lesson(cid, lid)))
        self.caregiver.startComp.connect(lambda cid, m: self.start_session(cid, lambda: self.enter_comp(cid, m)))
        self.caregiver.startReading.connect(lambda cid, m: self.start_session(cid, lambda: self.enter_reading(cid, m)))
        self.caregiver.startMath.connect(lambda cid, m: self.start_session(cid, lambda: self.enter_math(cid, m)))
        self.caregiver.startTracing.connect(lambda cid, m: self.start_session(cid, lambda: self.enter_tracing(cid, m)))
        self.caregiver.startLife.connect(lambda cid, m: self.start_session(cid, lambda: self.enter_life(cid, m)))
        self.caregiver.startLogic.connect(lambda cid, m: self.start_session(cid, lambda: self.enter_logic(cid, m)))
        self.caregiver.startStory.connect(lambda cid, sid: self.start_session(cid, lambda: self.enter_story(cid, sid)))
        self.caregiver.startPlan.connect(lambda cid, sid: self.start_session(cid, lambda: self.enter_plan(cid, sid)))
        self.child.calmExerciseRequested.connect(self._launch_calm_exercise)
        self.calm.calmExerciseRequested.connect(self._launch_calm_exercise)
        for scr in (self.child, self.bio, self.lesson, self.comp, self.reading, self.math,
                    self.tracing, self.life, self.logic, self.stories, self.plan, self.ritual, self.calm):
            scr.exitRequested.connect(self.request_exit)
        self.ritual.begin.connect(self._ritual_done)
        self.guard = None
        self._pending = None
        self._session_timer = QTimer(self, interval=1000)
        self._session_timer.timeout.connect(self._check_session)
        self.plan.launchRequested.connect(self._launch_from_plan)
        self._in_child = False
        self._child_id = None
        self._from_plan = False
        self._current_stopped = False
        # „📋 Wróć do planu” – pływający przycisk nad aktywnością uruchomioną z planu (bez PIN-u,
        # bo dziecko zostaje w Trybie Dziecka)
        self.b_plan = QPushButton(tr("📋  Wróć do planu"), self)
        self.b_plan.setFocusPolicy(Qt.NoFocus)
        self.b_plan.setFixedSize(230, 52)
        self.b_plan.setStyleSheet("QPushButton { font-size:18px; font-weight:bold; background:#FFFFFF; "
                                  "border:3px solid #7D9483; border-radius:14px; color:#37403A; }")
        self.b_plan.clicked.connect(self.back_to_plan)
        self.b_plan.hide()
        # „■ STOP” – rodzic kończy sesję jednym dotknięciem (bez PIN-u: dziecko trafia na spokojny
        # ekran „Cisza”, nie do Panelu Opiekuna)
        self.b_stop = QPushButton("■  STOP", self)
        self.b_stop.setFocusPolicy(Qt.NoFocus)
        self.b_stop.setToolTip(tr("Zakończ sesję teraz i pokaż spokojny ekran „Cisza”"))
        self.b_stop.setFixedSize(150, 56)
        self.b_stop.setStyleSheet("QPushButton { font-size:20px; font-weight:bold; background:#FFFFFF; "
                                  "border:3px solid #6E6E6E; border-radius:14px; color:#2E2E2E; }")
        self.b_stop.clicked.connect(lambda: self.end_session("stop"))
        self.b_stop.hide()
        self.scanner = SwitchScanner(self)

    # ---------- okno dopasowane do ekranu (v0.6.2) ----------
    def fit_to_screen(self):
        """Rozmiar „normalnego” okna: 90 % wolnego pulpitu (bez paska zadań), na środku ekranu."""
        scr = self.screen() or QGuiApplication.primaryScreen()
        if scr is None:
            self.resize(1280, 820)
            return
        g = scr.availableGeometry()
        w, h = int(g.width() * 0.9), int(g.height() * 0.9)
        self.setMinimumSize(min(800, g.width()), min(560, g.height()))
        self.resize(w, h)
        self.move(g.x() + (g.width() - w) // 2, g.y() + (g.height() - h) // 2)

    def show_fitted(self):
        """Start programu: okno zmaksymalizowane, czyli dokładnie na wolną część pulpitu
        (rozdzielczość i skalowanie Windows brane z ekranu). Po odmaksymalizowaniu: 90 % pulpitu."""
        self.fit_to_screen()
        self.showMaximized()

    # ---------- sesja: rytuał, limit czasu, STOP (v0.6) ----------
    def start_session(self, child_id, launch):
        """Początek sesji Trybu Dziecka. ``launch`` uruchamia właściwy ekran."""
        self._child_id = child_id
        child = self.db.get_child(child_id) or {}
        self.guard = SessionGuard(child.get("session_minutes") or 0)
        self._pending = launch
        if child.get("ritual"):
            self._show_child_screen(self.ritual)
            self.ritual.start(child_id)
        else:
            self._begin()

    def _start_game_session(self, child_id, game_key):
        if not game_allowed(self.db.get_child(child_id), game_key):
            QMessageBox.information(self, APP_NAME, tr("Gry głosowe są zablokowane w profilu tego dziecka."))
            return
        if game_key == "sleep" and self.db.get_setting(f"breath_safety_ack:{child_id}") != "1":
            from ..modules.biofeedback.games_breath import BREATH_SAFETY_HTML
            box = QMessageBox(self)
            box.setWindowTitle(tr("{app_name} · Zasady bezpieczeństwa", app_name=APP_NAME))
            box.setTextFormat(Qt.RichText)
            box.setText(BREATH_SAFETY_HTML)
            b_ok = box.addButton(tr("Rozumiem zasady – rozpocznij"), QMessageBox.AcceptRole)
            box.addButton(tr("Anuluj"), QMessageBox.RejectRole)
            box.exec()
            if box.clickedButton() is not b_ok:
                return
            self.db.set_setting(f"breath_safety_ack:{child_id}", "1")
        self.start_session(child_id, lambda: self.enter_game(child_id, game_key))

    def _launch_calm_exercise(self):
        if self._child_id is not None:
            self._start_game_session(self._child_id, "sleep")

    def _ritual_done(self):
        if self.stack.currentWidget() is self.ritual:
            self.ritual.speaker.player.stop()
            self._begin()

    def _begin(self):
        launch, self._pending = self._pending, None
        if self.guard is None:
            self.guard = SessionGuard(0)
        self.guard.start()
        if self.guard.limited:
            self.db.log(self._child_id, "session_limit_set", {"minutes": self.guard.minutes})
            self._session_timer.start()
        if launch:
            launch()
        self._place_plan_button()

    def _check_session(self):
        if self.guard is not None and self.guard.expired() and self._in_child:
            self.end_session("limit")

    def end_session(self, reason="stop"):
        """Koniec sesji (limit albo STOP): zatrzymaj aktywność i pokaż ekran „Cisza”."""
        if not self._in_child or self.stack.currentWidget() is self.calm:
            return
        self._session_timer.stop()
        self._stop_current()
        if self._from_plan:
            self.plan.stop()
        self._from_plan = False
        self._pending = None
        self._show_child_screen(self.calm)
        self.calm.start(self._child_id, reason)

    # ---------- wejście w ekrany dziecka ----------
    def _refresh_scanner(self):
        child = self.db.get_child(self._child_id) if self._child_id else None
        self.scanner.configure_for_child(child)

    def _show_child_screen(self, w):
        self.stack.setCurrentWidget(w)
        self._in_child = True
        self._current_stopped = False
        self.showFullScreen()
        self._place_plan_button()
        self._refresh_scanner()

    def enter_child(self, child_id):
        self._child_id = child_id
        self.child.start(child_id)
        self._show_child_screen(self.child)

    def enter_game(self, child_id, game_key):
        """Zwraca False, gdy gry głosowe są zablokowane w profilu dziecka (bezpiecznik v0.6)."""
        if not game_allowed(self.db.get_child(child_id), game_key):
            return False
        self._child_id = child_id
        self.caregiver.bio.save()
        self._show_child_screen(self.bio)
        self.bio.start(child_id, game_key)
        return True

    def enter_lesson(self, child_id, lesson_id):
        self._child_id = child_id
        self._show_child_screen(self.lesson)
        self.lesson.start(child_id, lesson_id)

    def enter_comp(self, child_id, mode):
        self._child_id = child_id
        self._show_child_screen(self.comp)
        self.comp.start(child_id, mode)

    def enter_reading(self, child_id, mode):
        self._child_id = child_id
        self._show_child_screen(self.reading)
        self.reading.start(child_id, mode)

    def enter_math(self, child_id, mode):
        self._child_id = child_id
        self._show_child_screen(self.math)
        self.math.start(child_id, mode)

    def enter_tracing(self, child_id, mode):
        self._child_id = child_id
        self._show_child_screen(self.tracing)
        self.tracing.start(child_id, mode)

    def enter_life(self, child_id, mode):
        self._child_id = child_id
        self._show_child_screen(self.life)
        self.life.start(child_id, mode)

    def enter_logic(self, child_id, mode):
        self._child_id = child_id
        self._show_child_screen(self.logic)
        self.logic.start(child_id, mode)

    def enter_story(self, child_id, story_id):
        self._child_id = child_id
        self._show_child_screen(self.stories)
        self.stories.start(child_id, story_id)

    def enter_plan(self, child_id, schedule_id):
        self._child_id = child_id
        self._from_plan = False
        self._show_child_screen(self.plan)
        self.plan.start(child_id, schedule_id)

    # ---------- plan dnia: aktywności i powrót ----------
    def _launch_from_plan(self, action):
        cid = self._child_id
        t = action.get("type")
        if t == "lesson" and self.db.get_lesson(action.get("id")):
            self.enter_lesson(cid, action["id"])
        elif t == "game" and action.get("key"):
            if not self.enter_game(cid, action["key"]):
                return
        elif t == "comp":
            self.enter_comp(cid, action.get("mode") or "show")
        elif t == "reading":
            self.enter_reading(cid, action.get("mode") or "alphabet")
        elif t == "math":
            self.enter_math(cid, action.get("mode") or "add")
        elif t == "tracing":
            self.enter_tracing(cid, action.get("mode") or "lines")
        elif t == "lifeskills":
            self.enter_life(cid, action.get("mode") or "day_parts")
        elif t == "logic":
            self.enter_logic(cid, action.get("mode") or "patterns")
        elif t == "story":
            sid = action.get("id")
            if not self.db.get_story(sid):
                all_s = self.db.list_stories()
                if not all_s:
                    return
                sid = all_s[0]["id"]
            self.enter_story(cid, sid)
        elif t == "aac":
            self.enter_child(cid)
        else:
            return
        self._from_plan = True
        self._place_plan_button()

    def _stop_current(self):
        """Zatrzymuje bieżący ekran (timery, odtwarzacz, strumień mikrofonu).

        Wykonuje się tylko raz na sesję – powtórne wywołanie nie dubluje zdarzeń w bazie.
        """
        if self._current_stopped:
            return
        self._current_stopped = True
        cur = self.stack.currentWidget()
        if cur is self.bio:
            self.bio.stop()
        elif cur is self.lesson:
            self.lesson.stop()
        elif cur is self.comp:
            self.comp.stop()
        elif cur is self.reading:
            self.reading.stop()
        elif cur is self.math:
            self.math.stop()
        elif cur is self.tracing:
            self.tracing.stop()
        elif cur is self.life:
            self.life.stop()
        elif cur is self.logic:
            self.logic.stop()
        elif cur is self.stories:
            self.stories.stop()
        elif cur is self.plan:
            self.plan.stop()
        elif cur is self.child:
            self.child.stop()
        elif cur is self.calm:
            self.calm.stop()
        elif cur is self.ritual:
            self.ritual.speaker.player.stop()

    def back_to_plan(self):
        if not self._from_plan:
            return
        self._stop_current()
        self._from_plan = False
        self.stack.setCurrentWidget(self.plan)
        self._place_plan_button()
        self.plan.resume()
        self._refresh_scanner()

    def _place_plan_button(self):
        show = self._from_plan and self.stack.currentWidget() is not self.plan
        self.b_plan.setVisible(show)
        if show:
            self.b_plan.move((self.width() - self.b_plan.width()) // 2, 8)
            self.b_plan.raise_()
        stop = self._in_child and self.stack.currentWidget() not in (self.calm, self.caregiver)
        self.b_stop.setVisible(stop)
        if stop:
            self.b_stop.move(14, self.height() - self.b_stop.height() - 14)
            self.b_stop.raise_()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._place_plan_button()

    # ---------- wyjście (PIN) ----------
    def _pause_for_pin(self, paused: bool):
        cur = self.stack.currentWidget()
        if paused:
            self.scanner.timer.stop()
            self.scanner.overlay.hide()
            self._pin_was_session = self._session_timer.isActive()
            self._session_timer.stop()
            if cur is self.bio:
                self.bio.set_paused(True)
            elif cur is self.lesson:
                self._pin_was_lesson = self.lesson.timer.isActive()
                self.lesson.timer.stop()
        else:
            if getattr(self, "_pin_was_session", False) and self._in_child:
                self._session_timer.start()
            if cur is self.bio:
                self.bio.set_paused(False)
            elif cur is self.lesson and getattr(self, "_pin_was_lesson", False):
                self.lesson.timer.start()
            self._refresh_scanner()

    def request_exit(self):
        self._pause_for_pin(True)
        dlg = PinDialog(self.db.try_pin, self)
        accepted = bool(dlg.exec())
        if not accepted:
            self._pause_for_pin(False)
            return
        self.scanner.stop()
        self._stop_current()
        if self._from_plan:
            self.plan.stop()
        self._from_plan = False
        self._session_timer.stop()
        self.guard = None
        self._pending = None
        self._in_child = False
        self._place_plan_button()
        if dlg.choice == PinDialog.QUIT:
            self.close()
            return
        self.caregiver.refresh_after_child()
        self.stack.setCurrentWidget(self.caregiver)
        self.showMaximized()          # powrót do panelu: znów cały pulpit, nie małe okno

    def shutdown(self):
        """Pełne zwolnienie zasobów: bieżący ekran, timery sesji i strumień mikrofonu.

        Bez tego zamykanie okna (np. Alt+F4 poza Trybem Dziecka albo koniec testu) zostawia
        otwarty sounddevice.InputStream – wątek PortAudio pracuje dalej po zamknięciu okna,
        sypie ostrzeżeniami i potrafi wywrócić proces przy wyjściu.
        """
        self.scanner.stop()
        self._session_timer.stop()
        self._stop_current()
        if self._from_plan:
            self.plan.stop()
        self._from_plan = False
        self._pending = None
        self.guard = None
        self._in_child = False

    def closeEvent(self, e):
        # W Trybie Dziecka nie da się zamknąć okna bez PIN-u (Alt+F4 też).
        if self._in_child:
            e.ignore()
            self.request_exit()
            return
        self.shutdown()
        super().closeEvent(e)

    def keyPressEvent(self, e):
        if self._in_child and e.key() == Qt.Key_Escape:
            return  # Esc nic nie robi w Trybie Dziecka
        super().keyPressEvent(e)
