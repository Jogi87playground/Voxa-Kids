"""Poziom ćwiczenia rośnie razem z dzieckiem (progression.TRACKS, zakładka „Poziomy i postępy”)."""
import json
import random

import pytest

from voxa import exercise_log
from voxa import progression as pg


class _Player:
    def stop(self):
        pass


class _Speaker:
    busy = False
    player = _Player()

    def __getattr__(self, _):
        return lambda *a, **k: None


@pytest.fixture
def child(db):
    db.add_child("Test", "asd")
    return db.list_children()[0]


def play(db, child, step, hits, n=pg.LEVEL_RUNS, track="math", mode="add", trials=10):
    t = pg.TRACKS[track]
    for _ in range(n):
        exercise_log.log_screen(db, child, f"{t.runs}:{mode}", trials, hits, {t.field: step})
        pg.after_run(db, child, track, mode)


def step(db, child, track="math", mode="add"):
    return pg.current_step(db, child["id"], track, mode)


def test_level_rises_only_after_full_window(db, child):
    play(db, child, 2, 10, n=pg.LEVEL_RUNS - 1)
    assert step(db, child) == 2
    play(db, child, 2, 10, n=1)
    assert step(db, child) == 3
    assert step(db, child, mode="mul") == 2                      # inne ćwiczenie nie skacze razem
    assert any(e["type"] == "step_changed" for e in db.list_events(child["id"]))


def test_level_climbs_to_top_one_by_one(db, child):
    for lvl in (2, 3, 4):
        play(db, child, lvl, 9)
        assert step(db, child) == lvl + 1
    play(db, child, 5, 10)
    assert step(db, child) == 5
    assert pg.evaluate(db, child["id"], "math", "add")["decision"] == "top"


def test_auto_goes_down_but_never_below_caregiver_level(db, child):
    play(db, child, 2, 10)
    play(db, child, 3, 2)
    assert step(db, child) == 2
    assert pg.evaluate(db, child["id"], "math", "add")["runs"] == 0   # stare dobre rundy nie podbijają od razu
    play(db, child, 2, 1)
    assert step(db, child) == 2
    assert pg.evaluate(db, child["id"], "math", "add")["decision"] == "down"   # propozycja dla opiekuna


def test_ask_and_fixed_do_not_change_level(db, child):
    for mode in (pg.ASK, pg.FIXED):
        pg.set_step_mode(db, child["id"], mode)
        play(db, child, 2, 10)
        assert step(db, child) == 2
    assert pg.evaluate(db, child["id"], "math", "add")["target"] == 3


def test_new_caregiver_level_wins_and_plain_save_keeps_progress(db, child):
    cid = child["id"]
    db.set_json(f"math:{cid}", {"level": 2})
    play(db, child, 2, 10)
    pg.base_changed(db, cid, "math", 2)
    assert step(db, child) == 3
    pg.base_changed(db, cid, "math", 1)
    db.set_json(f"math:{cid}", {"level": 1})
    assert step(db, child) == 1


def test_ladders_match_modules_and_every_step_changes_tasks():
    from voxa.modules.lifeskills import data as life
    from voxa.modules.logic import data as logic
    from voxa.modules.math import data as mth
    from voxa.modules.tracing import data as tracing
    for track, mod in (("math", mth), ("life", life), ("logic", logic), ("tracing", tracing)):
        for mode, ladder in pg.TRACKS[track].ladders.items():
            assert mode in mod.MODES
            seen = [json.dumps([mod.make_trials(mode, {"level": s, "trials": 20}, random.Random(i)) for i in range(5)],
                               default=str) for s in ladder]
            if track != "tracing":              # tam poziom 1 różni się też szerokością śladu
                assert len(set(seen)) == len(ladder), (track, mode)


@pytest.mark.parametrize("track,mode", [("math", "add"), ("logic", "patterns"), ("life", "coins_know"),
                                        ("tracing", "lines"), ("reading", "find_letter"), ("comp", "show")])
def test_screens_start_next_round_higher(qapp, db, child, track, mode):
    from voxa.modules.comprehension.screen import ComprehensionScreen
    from voxa.modules.lifeskills.screen import LifeSkillsScreen
    from voxa.modules.logic.screen import LogicScreen
    from voxa.modules.math.screen import MathScreen
    from voxa.modules.reading.screen import ReadingScreen
    from voxa.modules.tracing.screen import TracingScreen
    cls = {"math": MathScreen, "logic": LogicScreen, "life": LifeSkillsScreen, "tracing": TracingScreen,
           "reading": ReadingScreen, "comp": ComprehensionScreen}[track]
    scr = cls(db, _Speaker())
    fld = pg.TRACKS[track].field
    scr.start(child["id"], mode, random.Random(1))
    before = scr.cfg[fld]
    for i in range(pg.LEVEL_RUNS):
        old = scr.trials
        scr.results = [{"target": "x", "ok": True, "tries": 1} for _ in scr.trials]
        scr.idx = len(scr.trials)
        scr._finish()
        scr._last_restart = -1e9
        scr.restart_exercise()                 # „Od nowa” po ukończonej rundzie
        assert scr.idx == 0 and scr.trials is not old
    assert scr.cfg[fld] == before + 1
    scr.stop()
    scr.start(child["id"], mode, random.Random(1))
    assert scr.cfg[fld] == before + 1
    scr.stop()
    scr.deleteLater()


def test_levels_tab_shows_and_approves(qapp, db, child):
    from voxa.ui.levels_tab import LevelsTab
    cid = child["id"]
    pg.set_step_mode(db, cid, pg.ASK)
    play(db, child, 2, 10)
    tab = LevelsTab(db)
    tab.set_child(cid)
    assert "1" in tab.inner.tabText(1)
    ex = tab.exercises
    ex._set(ex.rows[0], ex.rows[0]["target"])
    assert step(db, child) == 3 and tab.inner.tabText(1) == "Ćwiczenia"
    ex.mode.setCurrentIndex(ex.mode.findData(pg.FIXED))
    ex._mode_picked(0)
    assert pg.step_mode(db, cid) == pg.FIXED
    for w in db.level_words(cid, 1):
        db.set_mastered(cid, w["id"], True)
    tab.refresh()
    assert "gotowe na poziom 2" in tab.h_total.text()
    tab.deleteLater()


def test_math_panel_note_and_atlas(qapp, db, child, monkeypatch):
    from PySide6.QtWidgets import QMessageBox
    from voxa.modules.math.panel import MathPanel
    monkeypatch.setattr(QMessageBox, "exec", lambda self: 0)
    play(db, child, 2, 10)
    p = MathPanel(db)
    p.set_child(child["id"])
    assert "poziom 3" in p.step_note.text()
    p.save()                                   # zapis przy starcie ćwiczenia nie cofa postępu
    assert step(db, child) == 3
    p._show_atlas()
    p.deleteLater()


def test_state_removed_with_child(db, child):
    play(db, child, 2, 10)
    db.delete_child(child["id"])
    assert db.get_json(f"steps:{child['id']}") is None


def test_low_score_on_easiest_level_is_not_called_just_right(db, child):
    from voxa.ui.exercise_levels import status_text
    play(db, child, 1, 3, track="logic", mode="patterns")
    ev = pg.overview(db, child["id"])[0]
    assert ev["lower"] is None and "najłatwiejszy" in status_text(ev)
