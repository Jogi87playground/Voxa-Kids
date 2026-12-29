"""Testy nowych ćwiczeń alfabetowych, modułu matematyki i 9 metod liczenia ze świata oraz poprawek audytu."""
import json
import random

import pytest
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QMouseEvent

from voxa.bridge import package, report
from voxa.config import PALETTE_CONTRAST, PALETTE_GREY, PALETTE_LOWSTIM, PALETTE_NORMAL
from voxa.modules.math import data as mdata
from voxa.modules.math.screen import MathScreen
from voxa.modules.math.widgets import InteractiveSoroban, WorldMethodCanvas
from voxa.modules.reading import data as rdata


class _DummyPlayer:
    def stop(self):
        pass


class _DummySpeaker:
    def __init__(self):
        self.player = _DummyPlayer()
        self.said = []
        self.busy = False

    def speak_text(self, text, rate=1.0):
        self.said.append(text)

    def speak_cards(self, cards, rate=1.0, prefer_caregiver=True, gap_ms=180):
        self.said.append(" ".join(c.get("label", "") for c in cards))

    def play_file(self, path):
        pass

    def prewarm(self, *a, **k):
        pass


# ------------------------------------------------------------------ 1. Algorytmy kulturowe ze świata
def test_world_math_algorithms_exactness():
    # Japonia – Soroban (1×5 + 4×1)
    for n in (0, 4, 5, 7, 19, 86, 247):
        rods = mdata.soroban_digits(n, min_rods=2)
        reconstructed = 0
        for r in rods:
            val = (5 if r["heaven"] else 0) + r["earth"]
            assert val == r["digit"] and 0 <= r["earth"] <= 4
            reconstructed = reconstructed * 10 + val
        assert reconstructed == n

    # Korea – Chisanbop (0..99 na dwóch dłoniach + setki)
    for n in (0, 5, 9, 14, 50, 78, 99, 167):
        h = mdata.chisanbop_hands(n)
        hands_val = (
            h["hundreds"] * 100
            + (50 if h["left_thumb"] else 0)
            + h["left_fingers"] * 10
            + (5 if h["right_thumb"] else 0)
            + h["right_fingers"]
        )
        assert hands_val == n

    # Majowie – system dwudziestkowy (● = 1, ▬ = 5, 🐚 = 0)
    for n in (0, 3, 5, 19, 20, 37, 145, 405):
        lvls = mdata.maya_levels(n)
        total = 0
        for lv in lvls:
            assert lv["bars"] * 5 + lv["dots"] == lv["digit"]
            assert 0 <= lv["dots"] <= 4 and 0 <= lv["digit"] <= 19
            total += lv["place"] * lv["digit"]
        assert total == n

    # Austria – odejmowanie przez dopełnianie (skoki w górę bez pożyczania przez zera)
    for a, b in ((15, 7), (65, 39), (100, 37), (204, 86), (50, 50)):
        jumps = mdata.austrian_jumps(a, b)
        assert sum(d for _, _, d in jumps) == a - b
        if jumps:
            assert jumps[0][0] == b and jumps[-1][1] == a

    # Singapur – Make 10 & CPA
    sg = mdata.singapore_steps("add", 8, 5)
    assert sg["kind"] == "make10" and sg["need"] == 2 and sg["rest"] == 3 and sg["ans"] == 13
    sg_back = mdata.singapore_steps("sub", 15, 7)
    assert sg_back["kind"] == "back10" and sg_back["to_ten"] == 5 and sg_back["rest"] == 2 and sg_back["ans"] == 8

    # Japonia / Chiny – mnożenie liniami i kropkami
    for a, b in ((2, 3), (12, 13), (21, 14), (32, 23)):
        cl = mdata.japanese_line_clusters(a, b)
        val = 0
        for z in cl["final_zones"]:
            val = val * 10 + z
        assert val == a * b and cl["product"] == a * b

    # Indie / Persja / Europa – kratka Gelosia
    for a, b in ((14, 12), (25, 18), (37, 26)):
        gg = mdata.gelosia_grid(a, b)
        # Suma przekątnych ważona potęgami 10 daje dokładny iloczyn
        n_diags = len(gg["diag_raw"])
        total = sum(d * (10 ** (n_diags - 1 - idx)) for idx, d in enumerate(gg["diag_raw"]))
        assert total == a * b

    # Egipt i Ruś – podwajanie i połowienie (mnożenie i dzielenie)
    for a, b in ((13, 12), (19, 15), (24, 17)):
        rows = mdata.peasant_rows("mul", a, b)
        assert sum(r["right"] for r in rows if r["keep"]) == a * b
    for a, b in ((72, 6), (132, 6), (168, 7)):
        drows = mdata.peasant_rows("div", a, b)
        assert sum(r["val"] for r in drows if r["keep"]) == a
        assert sum(r["mult"] for r in drows if r["keep"]) == a // b

    # Holandia i Singapur – dzielenie kawałkami
    for a, b in ((12, 3), (72, 6), (156, 12), (216, 9)):
        chunks = mdata.dutch_division_chunks(a, b)
        assert chunks[-1]["left"] == 0
        assert sum(c["mult"] for c in chunks) == a // b


# ------------------------------------------------------------------ 2. Zadania i widżety matematyczne
@pytest.mark.parametrize("mode", list(mdata.MODES))
@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
def test_math_make_trials_all_modes_and_levels(mode, level):
    trials = mdata.make_trials(mode, {"level": level, "choices": 4, "trials": 6, "method": "auto"},
                               random.Random(10 + level))
    assert len(trials) == 6
    for t in trials:
        assert t["info"]["title"] and t["info"]["steps"]
        if t["op"] != "soroban_lab":
            assert t["target"] in t["options"]
            assert len(set(t["options"])) == len(t["options"])


def test_world_method_canvas_renders_every_method_and_palette(qapp):
    canvas = WorldMethodCanvas()
    canvas.resize(640, 240)
    trials = mdata.make_trials("world_tour", {"level": 4, "trials": 9}, random.Random(7))
    seen_methods = {t["method"] for t in trials}
    assert len(seen_methods) == 9
    for pal, low in ((PALETTE_NORMAL, False), (PALETTE_LOWSTIM, True),
                     (PALETTE_GREY, True), (PALETTE_CONTRAST, False)):
        for t in trials:
            canvas.set_trial(t, pal, low_stim=low, reveal=False)
            assert not canvas.grab().isNull()
            canvas.set_trial(t, pal, low_stim=low, reveal=True)
            assert not canvas.grab().isNull()


def test_interactive_soroban_beads_click_and_hint(qapp):
    sb = InteractiveSoroban()
    sb.resize(460, 260)
    sb.configure(2, PALETTE_NORMAL, low_stim=False)
    sb.grab()  # wylicza _hit_boxes
    assert sb.value() == 0 and sb._hit_boxes

    # Kliknięcie koralika nieba (5) na pręcie dziesiątek (rod 0) i 2 koralików ziemi na pręcie jedności (rod 1)
    h_box = next(r for r, rod, kind, _ in sb._hit_boxes if rod == 0 and kind == "heaven")
    e2_box = next(r for r, rod, kind, cnt in sb._hit_boxes if rod == 1 and kind == "earth" and cnt == 2)
    for rect in (h_box, e2_box):
        pt = rect.center()
        ev = QMouseEvent(QMouseEvent.MouseButtonPress, QPointF(pt), QPointF(pt),
                         Qt.LeftButton, Qt.LeftButton, Qt.NoModifier)
        sb.mousePressEvent(ev)
    assert sb.value() == 52
    sb.show_hint_for(74)
    assert not sb.grab().isNull()
    sb.reset_beads()
    assert sb.value() == 0


@pytest.mark.parametrize("mode", ["count", "compare", "bonds", "add", "sub", "mul", "div", "soroban_lab", "story", "world_tour"])
def test_math_screen_plays_through_errorless_and_logs(qapp, db, mode):
    cid = db.add_child("Tomek", "wspomagajacy")
    db.set_json(f"math:{cid}", {"level": 3, "trials": 3, "choices": 3, "method": "auto"})
    sp = _DummySpeaker()
    scr = MathScreen(db, sp)
    scr.resize(960, 700)
    scr.start(cid, mode, rng=random.Random(21))
    assert len(scr.trials) == 3

    # Sprawdź otwarcie i zamknięcie karty ciekawostki kulturowej
    scr.toggle_culture_card()
    assert scr.culture_card.isVisibleTo(scr)
    scr.toggle_culture_card()
    assert not scr.culture_card.isVisibleTo(scr)

    for _ in range(3):
        t = scr.trials[scr.idx]
        if t["op"] == "soroban_lab":
            scr.soroban.set_value((t["target"] + 1) % 100)
            scr._check_soroban()   # bezbłędna podpowiedź po pomyłce
            assert scr.soroban.hint_target == t["target"]
            scr.soroban.set_value(t["target"])
            scr._check_soroban()
        else:
            wrong = next(b for b in scr.buttons if b.property("value") != t["target"])
            scr._choose(wrong.property("value"), wrong)
            assert "💡" in scr.steps_lbl.text()
            right = next(b for b in scr.buttons if b.property("value") == t["target"])
            scr._choose(t["target"], right)
        scr._wait.cancel()
        scr._next()

    assert "Koniec" in scr.prompt.text()
    scr.stop()
    row = db.conn.execute("SELECT payload FROM events WHERE child_id=? AND type='math_session' ORDER BY id DESC LIMIT 1",
                          (cid,)).fetchone()
    assert row is not None
    payload = json.loads(row["payload"])
    assert payload["trials"] == 3 and payload["correct_first"] == 0  # w każdej próbie zrobiliśmy najpierw 1 pomyłkę
    assert db.exercise_stats(cid, f"math:{mode}")


def test_math_restart_schedule_package_report_and_cleanup(qapp, db, tmp_path):
    cid = db.add_child("Hania", "asd")
    db.set_json(f"math:{cid}", {"level": 4, "trials": 4, "choices": 3, "method": "japanese_lines"})
    sp = _DummySpeaker()
    scr = MathScreen(db, sp)
    scr.start(cid, "mul", rng=random.Random(5))
    t0 = scr.trials[0]
    wrong = next(b for b in scr.buttons if b.property("value") != t0["target"])
    scr._choose(wrong.property("value"), wrong)
    scr.restart_exercise()  # „Od nowa” po pomyłce
    assert scr.idx == 0 and scr.results == []
    for _ in range(len(scr.trials)):
        t = scr.trials[scr.idx]
        right = next(b for b in scr.buttons if b.property("value") == t["target"])
        scr._choose(t["target"], right)
        scr._wait.cancel()
        scr._next()
    scr.stop()

    # Raport PDF/HTML/CSV widzi sesję matematyczną i metodę japońskich linii
    rep = report.build_report(db, cid)
    rows = dict(report.summary_rows(rep))
    assert rows["Matematyka i metody świata (sesje, za pierwszym razem)"] == "1 · 4/4"
    assert "Japonia" in report.to_html(rep)
    csv_file = tmp_path / "math_rep.csv"
    report.write_csv(rep, str(csv_file))
    assert "Matematyka (dobrze/próby)" in csv_file.read_text(encoding="utf-8-sig")

    # Paczka .voxa przenosi krok matematyczny w Planie Dnia
    sch_id = db.save_schedule({
        "child_id": cid, "name": "Plan z matematyką", "kind": "first_then",
        "steps": [
            {"label": "Soroban", "emoji": "🧮", "action": {"type": "math", "mode": "soroban_lab"}},
            {"label": "Odpoczynek", "emoji": "🌿"},
        ],
    })
    pkg = str(tmp_path / "matma.voxa")
    package.export_package(db, pkg, schedule_ids=[sch_id])
    cid2 = db.add_child("Olek", "asd")
    package.import_package(db, pkg, cid2)
    imp_steps = db.list_schedules(cid2)[0]["steps"]
    assert imp_steps[0]["action"] == {"type": "math", "mode": "soroban_lab"}

    # Usunięcie profilu kasuje ustawienia math:<id>
    assert db.get_setting(f"math:{cid}") is not None
    db.delete_child(cid)
    assert db.get_setting(f"math:{cid}") is None


# ------------------------------------------------------------------ 3. Rozszerzone ćwiczenia alfabetu i poprawki audytu
def test_new_alphabet_modes_and_sets():
    assert len(rdata.MODES) == 12
    assert len(rdata.SYLLABLE_WORDS) >= 40
    assert {"diacritics", "similar"} <= set(rdata.LETTER_SETS)
    for m in ("pair_case", "word_for_letter", "last_letter", "missing_letter", "letter_order", "vowel_consonant"):
        trials = rdata.make_trials(m, {"letters": "diacritics", "trials": 8, "choices": 4}, random.Random(9))
        assert len(trials) == 8


def test_audit_fix_biofeedback_calm_no_cal_note_crash_and_sleep_mic_respects_profile(qapp, db, monkeypatch):
    from voxa.modules.biofeedback import screen as bio_scr_mod
    from voxa.modules.biofeedback.screen import BiofeedbackScreen

    sp = _DummySpeaker()
    # 1. Profil spokojny (voice_games=0, breath_game=0): brak otwarcia mikrofonu i brak crashu _cal_note w _tick()
    calm_cid = db.add_child("Leo", "spokojny")
    started_mics = []
    monkeypatch.setattr(bio_scr_mod.MicStream, "start", lambda self: (started_mics.append(1) or True))
    scr = BiofeedbackScreen(db, sp)
    scr.start(calm_cid, "sleep")
    scr.timer.stop()
    assert scr.calm is True and scr.mic is None and started_mics == []
    assert scr.game.guide_only is True
    for _ in range(10):
        scr._tick()  # dawniej rzucało AttributeError: '_cal_note'
    scr.stop()

    # 2. Profil z dozwolonym mikrofonem (voice_games=1): „Usypianie misia” otwiera mikrofon
    active_cid = db.add_child("Maja", "afazja")
    scr.start(active_cid, "sleep")
    scr.timer.stop()
    assert scr.calm is False and scr.mic is not None and len(started_mics) == 1
    assert scr.game.guide_only is False
    scr.stop()
    scr.close()
