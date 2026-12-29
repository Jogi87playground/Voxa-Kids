"""v0.8: Litery i czytanie."""
import random

import pytest

from voxa.modules.reading import data
from voxa.modules.reading.data import MODES, make_trials


def test_alphabet_data():
    assert len(data.ALPHABET) == 32
    assert sorted(data.EASY_FIRST) == sorted(data.LETTERS)
    for l, w, e, first in data.ALPHABET:
        assert l in w and w.startswith(l) == first
    for w, syl, e in data.SYLLABLE_WORDS:
        assert "".join(syl) == w


@pytest.mark.parametrize("mode", list(MODES))
def test_trials_every_mode(mode):
    for letters in data.LETTER_SETS:
        tr = make_trials(mode, {"letters": letters, "choices": 4, "trials": 8}, random.Random(1))
        assert tr
        for t in tr:
            if "options" in t:
                vals = [o["label"] if isinstance(o, dict) else o for o in t["options"]]
                assert t["target"] in vals and len(set(vals)) == len(vals)
            if "parts" in t:
                assert sorted(t["parts"]) == sorted(t["shuffled"])


def test_first_letter_only_initial():
    for t in make_trials("first_letter", {"letters": "all", "trials": 30}, random.Random(2)):
        assert data.entry(t["target"])[3]


def test_show_letter_case():
    assert data.show_letter("ł", "both") == "Łł"
    assert data.show_letter("ż", "upper") == "Ż"


@pytest.fixture
def env(tmp_path):
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from voxa.db import Database
    db = Database(str(tmp_path / "t.db"), data_dir=str(tmp_path))
    cid = db.add_child("Ola", "spokojny")

    class P:
        def stop(self):
            pass

    class S:
        player = P()
        said = []

        def speak_text(self, t, rate=1.0):
            self.said.append(t)

        def speak_cards(self, cards, rate=1.0, prefer_caregiver=True, gap_ms=180):
            self.said.append(" ".join(c.get("label", "") for c in cards))

    return app, db, cid, S()


@pytest.mark.parametrize("mode", list(MODES))
def test_screen_plays_through(env, mode):
    from voxa.modules.reading.screen import ReadingScreen
    app, db, cid, sp = env
    db.set_json(f"reading:{cid}", {"trials": 3, "choices": 3})
    scr = ReadingScreen(db, sp)
    scr.start(cid, mode, rng=random.Random(3))
    n = len(scr.trials)
    for _ in range(n):
        t = scr.trials[scr.idx]
        if mode == "alphabet":
            scr._correct(None)
        elif mode in ("build_word", "sentence"):
            wrong = [b for b in scr.buttons if b.property("value") != t["parts"][0]]
            if wrong:
                scr._piece(wrong[0].property("value"), wrong[0])
            for part in t["parts"]:
                b = next(b for b in scr.buttons if b.isEnabled() and b.property("value") == part)
                scr._piece(part, b)
        else:
            wrong = next(b for b in scr.buttons if b.property("value") != t["target"])
            scr._choose(wrong.property("value"), wrong)
            right = next(b for b in scr.buttons if b.property("value") == t["target"])
            scr._choose(t["target"], right)
        scr._next()
    assert len(scr.results) == n and "Koniec" in scr.prompt.text()
    if mode not in ("alphabet",):
        assert not scr.results[0]["ok"]
    scr.stop()
    row = db.conn.execute("SELECT payload FROM events WHERE type='reading_session'").fetchone()
    assert row is not None
    from voxa.bridge.report import build_report, summary_rows
    rows = dict(summary_rows(build_report(db, cid)))
    assert rows["Litery i czytanie (sesje, za pierwszym razem)"] != "–"
