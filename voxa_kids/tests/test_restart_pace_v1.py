"""v1.0: przycisk „Od nowa”, tempo ćwiczeń zależne od dziecka i profil „ćwiczenia wspomagające”."""
import json
import random
import time

import pytest


class FakePlayer:
    def stop(self):
        pass


class FakeSp:
    def __init__(self):
        self.player = FakePlayer()
        self.said = []
        self.cards = []
        self.busy = False

    def speak_text(self, t, rate=1.0):
        self.said.append(t)

    def speak_cards(self, cards, rate=1.0, prefer_caregiver=True, gap_ms=180):
        self.cards.append(([c.get("label") for c in cards], gap_ms))

    def play_file(self, path):
        pass

    def prewarm(self, *a, **k):
        pass


def _events(db, typ):
    return [json.loads(r["payload"] or "{}")
            for r in db.conn.execute("SELECT payload FROM events WHERE type=? ORDER BY id", (typ,))]


def _wait(qapp, cond, timeout=3.0):
    end = time.monotonic() + timeout
    while not cond() and time.monotonic() < end:
        qapp.processEvents()
        time.sleep(0.01)
    return cond()


# ---------- tempo ----------
def test_pace_from_profile_and_manual(db):
    from voxa.config import PACES, PROFILES, pace_of, pace_params
    assert all(p.get("pace") in PACES for p in PROFILES.values())
    assert pace_of({"profile": "spokojny"}) == "slow"
    assert pace_of({"profile": "wspomagajacy"}) == "normal"
    assert pace_of({"profile": "spokojny", "pace": "fast"}) == "fast"
    assert pace_of({"profile": "nieznany", "low_stim": 1}) == "slow"
    assert PACES["slow"]["post_ms"] > PACES["normal"]["post_ms"] > PACES["fast"]["post_ms"]
    assert PACES["normal"]["post_ms"] == 500           # „poczekaj 0,5 sekundy”
    assert pace_params({"profile": "asd"}) is PACES["slow"]
    cid = db.add_child("Tempo", "asd")
    assert db.get_child(cid)["pace"] == "auto"
    db.update_child(cid, pace="fast")
    assert db.get_child(cid)["pace"] == "fast"
    db.apply_profile(cid, "asd")
    assert db.get_child(cid)["pace"] == "auto"


def test_intake_pace_and_healthy_profile():
    from voxa import intake
    prof, s, _ = intake.recommend({"diagnoses": ["none"], "speech_now": "sentences", "understand": "good"})
    assert prof == "wspomagajacy" and s["praise"] == 1 and s["voice_games"] == 1
    assert intake.recommend({"diagnoses": ["none"], "speech_now": "none"})[0] != "wspomagajacy"
    assert intake.recommend({"diagnoses": ["none", "autism"]})[0] == "asd"
    assert intake.recommend({"temper": "excited"})[1]["pace"] == "slow"
    assert intake.recommend({"diagnoses": ["adhd"], "temper": "calm"})[1]["pace"] == "slow"
    assert intake.recommend({"diagnoses": ["none"], "temper": "calm"})[1]["pace"] == "fast"
    assert intake.recommend({"seizures": "active", "temper": "calm"})[1]["pace"] != "fast"
    assert intake.recommend({"temper": "balanced"})[1]["pace"] == "auto"


def test_speech_waiter_waits_until_speaker_is_quiet(qapp):
    from PySide6.QtWidgets import QWidget
    from voxa.ui.pacing import SpeechWaiter
    sp = FakeSp()
    sp.busy = True
    host = QWidget()
    w = SpeechWaiter(host, sp)
    fired = []
    w.then(lambda: fired.append(1), 50)
    assert not _wait(qapp, lambda: fired, 0.5)          # lektor jeszcze mówi
    sp.busy = False
    assert _wait(qapp, lambda: fired)
    w.then(lambda: fired.append(2), 0)
    w.cancel()
    time.sleep(0.3)
    qapp.processEvents()
    assert fired == [1]


# ---------- „Od nowa” ----------
def test_comprehension_restart_is_not_a_failure(qapp, db):
    from voxa.bridge.report import build_report, summary_rows
    from voxa.modules.comprehension.screen import ComprehensionScreen
    cid = db.list_children()[0]["id"]
    sp = FakeSp()
    cs = ComprehensionScreen(db, sp)
    cs.start(cid, "show", rng=random.Random(1))
    assert cs.trials and cs.b_restart.isVisibleTo(cs)
    trials = list(cs.trials)
    cs.restart_exercise()                               # nic nie zrobione: tylko powtórka polecenia
    assert not _events(db, "exercise_restart")
    t = cs.trials[0]
    wrong = next(tl for tl in cs.tiles if tl.card["label"] != t["target"]["label"])
    cs._tap(wrong.card, wrong)
    cs.restart_exercise()
    ev = _events(db, "exercise_restart")
    assert len(ev) == 1 and ev[0]["module"] == "comprehension" and ev[0]["after_mistake"]
    assert cs.idx == 0 and cs.results == [] and cs.trials == trials   # te same zadania od początku
    cs.restart_exercise()                               # drugie stuknięcie zaraz potem – ignorowane
    assert len(_events(db, "exercise_restart")) == 1
    for t in cs.trials:                                 # tym razem „idealnie”
        right = next(tl for tl in cs.tiles if tl.card["label"] == t["target"]["label"])
        cs._tap(right.card, right)
        cs._wait.cancel()
        cs._next()
    cs.stop()
    sess = _events(db, "comp_session")
    assert len(sess) == 1 and sess[0]["correct_first"] == sess[0]["trials"] == len(trials)
    assert sess[0]["restarts"] == 1
    rows = dict(summary_rows(build_report(db, cid)))
    assert rows["Rozumienie mowy – za pierwszym razem"].startswith("100%")
    assert rows["Ćwiczenia zaczęte od nowa przez dziecko (w tym po pomyłce)"] == "1 (1)"


def test_comprehension_waits_for_praise_before_next(qapp, db):
    from voxa.modules.comprehension.screen import ComprehensionScreen
    cid = db.list_children()[0]["id"]
    sp = FakeSp()
    cs = ComprehensionScreen(db, sp)
    cs.start(cid, "show", rng=random.Random(2))
    sp.busy = True
    t = cs.trials[0]
    right = next(tl for tl in cs.tiles if tl.card["label"] == t["target"]["label"])
    cs._tap(right.card, right)
    _wait(qapp, lambda: cs.idx > 0, 0.8)
    assert cs.idx == 0                                  # lektor mówi – nie ucinamy
    sp.busy = False
    assert _wait(qapp, lambda: cs.idx == 1)
    cs.stop()


def test_reading_find_letter_pause_and_build_word(qapp, db):
    from voxa.config import PACES
    from voxa.modules.reading.screen import ReadingScreen
    cid = db.add_child("Ola", "spokojny")
    db.set_json(f"reading:{cid}", {"trials": 3, "choices": 3})
    sp = FakeSp()
    rs = ReadingScreen(db, sp)
    rs.start(cid, "find_letter", rng=random.Random(3))
    labels, gap = sp.cards[-1]
    assert labels == ["Znajdź literę", rs.trials[0]["target"]] and gap == PACES["slow"]["pre_ms"]
    rs.stop()

    sp = FakeSp()
    rs = ReadingScreen(db, sp)
    rs.start(cid, "build_word", rng=random.Random(3))
    t = rs.trials[0]
    sp.busy = True
    for part in t["parts"]:
        b = next(b for b in rs.buttons if b.isEnabled() and b.property("value") == part)
        rs._piece(part, b)
    assert sp.said[-1].endswith(t["target"].rstrip("."))   # na końcu cały wyraz, nie ostatnia sylaba
    _wait(qapp, lambda: rs.idx > 0, 0.6)
    assert rs.idx == 0
    sp.busy = False
    assert _wait(qapp, lambda: rs.idx == 1)
    rs.restart_exercise()
    ev = _events(db, "exercise_restart")
    assert ev and ev[-1]["module"] == "reading" and ev[-1]["done"] == 1 and not ev[-1]["after_mistake"]
    assert rs.idx == 0 and rs.results == []
    rs.stop()
    assert _events(db, "reading_session")[-1]["restarts"] == 1


def test_syllables_restart(qapp, db):
    from voxa.modules.syllables.screen import LessonScreen
    cid = db.add_child("Ala", "spokojny")      # bez gier głosowych → lekcja bez mikrofonu
    lesson = db.list_lessons()[0]
    scr = LessonScreen(db, FakeSp())
    scr.start(cid, lesson["id"])
    scr.timer.stop()
    scr.next()
    assert scr.idx == 1
    scr.restart_exercise()
    assert scr.idx == 0 and not scr.finished
    ev = _events(db, "exercise_restart")
    assert ev[-1]["module"] == "syllables" and ev[-1]["done"] == 1
    scr.stop()
    runs = _events(db, "lesson_session")
    assert len(runs) == 1 and runs[0]["restarts"] == 1


def test_biofeedback_restart_new_board(qapp, db):
    from voxa.modules.biofeedback.screen import BiofeedbackScreen
    cid = db.add_child("Kuba", "afazja")
    scr = BiofeedbackScreen(db, FakeSp())
    scr.start(cid, "balloon")
    scr.timer.stop()
    first = scr.game
    first.rewards = 2
    scr.restart_exercise()                     # zaraz po starcie – ignorowane (przypadkowe stuknięcie)
    assert scr.game is first
    scr._started -= 5
    scr.restart_exercise()
    assert scr.game is not first and scr.game.rewards == 0
    ev = _events(db, "exercise_restart")
    assert ev[-1]["module"] == "biofeedback" and ev[-1]["done"] == 2
    scr.stop()
    s = _events(db, "bio_session")[-1]
    assert s["restarts"] == 1 and s["rewards_before_restart"] == 2


def test_restart_button_calm_profile(qapp):
    from voxa.config import PALETTE_GREY
    from voxa.ui.restart import announce_restart, restart_button
    b = restart_button(PALETTE_GREY, low=True)
    assert b.text().startswith("↺") and "🔁" not in b.text()
    sp = FakeSp()
    announce_restart(sp, {"low_stim": 1, "praise": 1})
    announce_restart(sp, {"low_stim": 0, "praise": 0})
    assert sp.said == []                       # profil spokojny / bez pochwał: restart w ciszy
    announce_restart(sp, {"low_stim": 0, "praise": 1, "speech_rate": 1.0})
    assert sp.said == ["Zaczynamy od nowa!"]
