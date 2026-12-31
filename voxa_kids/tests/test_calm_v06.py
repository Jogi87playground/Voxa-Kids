"""v0.6: profil spokojny, blokada gier głosowych, limit sesji, rytuał, ekran „Cisza”."""
import sqlite3

import pytest

from voxa.config import (PALETTE_GREY, PROFILES, THERAPY_NOTE, is_low_stim, palette_for,
                         voice_games_allowed)
from voxa.session import SessionGuard


class FakePlayer:
    def stop(self):
        pass


class FakeTTS:
    model_path = "brak.onnx"

    def describe(self):
        return "test"


class FakeSpeaker:
    def __init__(self):
        self.player = FakePlayer()
        self.tts = FakeTTS()
        self.said = []

    def speak_text(self, text, rate=1.0):
        self.said.append(text)

    def speak_cards(self, cards, rate=1.0, prefer_caregiver=True, gap_ms=180):
        self.said.append(" ".join(c.get("label", "") for c in cards))

    def prewarm(self, cards, rate):
        pass

    def play_file(self, path):
        pass

    def busy(self):
        return False


def test_calm_profile_defaults():
    p = PROFILES["spokojny"]
    assert p["grey"] and p["low_stim"] and not p["animations"] and not p["praise"]
    assert p["voice_games"] is False and p["ritual"] is True and p["tiles"] == 1
    assert "session_minutes" not in p          # długość sesji ustala rodzic z terapeutą
    assert "uzupełnia terapię" in THERAPY_NOTE


def test_new_child_in_calm_profile(db):
    cid = db.add_child("Alan", "spokojny")
    c = db.get_child(cid)
    assert c["grey"] == 1 and c["voice_games"] == 0 and c["ritual"] == 1
    assert c["session_minutes"] == 0 and c["dim"] == 100 and c["ritual_after"] == "odpoczynek"
    assert not voice_games_allowed(c) and is_low_stim(c)


def test_profile_never_reenables_blocked_voice_games(db):
    cid = db.add_child("Alan", "spokojny")
    db.apply_profile(cid, "asd")               # ktoś wczytuje inny profil
    assert db.get_child(cid)["voice_games"] == 0
    db.update_child(cid, voice_games=1)        # odblokowuje tylko człowiek, ręcznie
    db.apply_profile(cid, "asd")
    assert db.get_child(cid)["voice_games"] == 1
    db.apply_profile(cid, "spokojny")          # profil spokojny wyłącza
    assert db.get_child(cid)["voice_games"] == 0


def test_apply_profile_keeps_session_length(db):
    cid = db.add_child("Alan", "asd")
    db.update_child(cid, session_minutes=5)
    db.apply_profile(cid, "spokojny")
    assert db.get_child(cid)["session_minutes"] == 5


def test_grey_palette_and_dimming():
    assert palette_for({"grey": 1}) is PALETTE_GREY
    dim = palette_for({"grey": 1, "dim": 50})
    assert dim["bg"] != PALETTE_GREY["bg"] and dim["text"] == PALETTE_GREY["text"]
    assert int(dim["bg"][1:3], 16) < int(PALETTE_GREY["bg"][1:3], 16)
    assert palette_for({"high_contrast": 1, "dim": 50})["bg"] == "#FFFFFF"   # kontrast bez przyciemniania
    assert voice_games_allowed({}) and voice_games_allowed(None)


def test_migration_adds_v06_columns(tmp_path):
    path = tmp_path / "old.db"
    con = sqlite3.connect(path)
    con.executescript("CREATE TABLE children (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, "
                      "profile TEXT NOT NULL DEFAULT 'asd', tiles INTEGER NOT NULL DEFAULT 4, "
                      "speech_rate REAL NOT NULL DEFAULT 1.0, low_stim INTEGER NOT NULL DEFAULT 0, "
                      "high_contrast INTEGER NOT NULL DEFAULT 0, animations INTEGER NOT NULL DEFAULT 1, "
                      "praise INTEGER NOT NULL DEFAULT 1, prefer_caregiver_voice INTEGER NOT NULL DEFAULT 1, "
                      "created_at TEXT NOT NULL);"
                      "INSERT INTO children(name, created_at) VALUES ('Ola', '2026-01-01T00:00:00');")
    con.commit()
    con.close()
    from voxa.db import Database
    d = Database(str(path), data_dir=str(tmp_path))
    c = d.find_child("Ola")
    assert c["voice_games"] == 1 and c["session_minutes"] == 0 and c["grey"] == 0
    d.conn.close()


def test_session_guard():
    now = [100.0]
    g = SessionGuard(3, clock=lambda: now[0])
    assert g.limited and not g.expired()
    g.start()
    now[0] += 179
    assert not g.expired() and 0 < g.remaining() <= 1
    now[0] += 1
    assert g.expired()
    free = SessionGuard(0, clock=lambda: now[0])
    free.start()
    now[0] += 10_000
    assert not free.expired() and free.remaining() == float("inf")


def test_report_shows_session_settings_and_note(db):
    from voxa.bridge.report import build_report, summary_rows, to_html
    cid = db.add_child("Alan", "spokojny")
    db.update_child(cid, session_minutes=3)
    db.log(cid, "session_calm_end", {"reason": "limit"})
    db.log(cid, "session_calm_end", {"reason": "stop"})
    rep = build_report(db, cid)
    assert rep["ended_by_limit"] == 1 and rep["ended_by_stop"] == 1
    rows = dict(summary_rows(rep))
    assert rows["Długość sesji (ustawiona)"] == "3 min"
    assert rows["Gry głosowe"] == "zablokowane w profilu"
    assert "uzupełnia terapię" in to_html(rep)


@pytest.fixture
def win(qapp, db):
    from voxa.ui.main_window import MainWindow
    w = MainWindow(db, FakeSpeaker())
    yield w
    # Najpierw shutdown() (zatrzymuje ekran, timery i sounddevice.InputStream),
    # dopiero potem close() – inaczej mikrofon zostaje otwarty na resztę sesji testów.
    w.shutdown()
    w._in_child = False
    w.close()


def test_ritual_then_calm_screen_on_limit(win, db):
    cid = db.add_child("Alan", "spokojny")
    db.update_child(cid, session_minutes=3)
    now = [0.0]
    win.start_session(cid, lambda: win.enter_child(cid))
    assert win.stack.currentWidget() is win.ritual
    assert "Cześć, Alan" in win.ritual.big.text()
    win.ritual.go.click()
    assert win.stack.currentWidget() is win.child
    win.guard.clock = lambda: now[0]
    win.guard.start()
    now[0] = 181
    win._check_session()
    assert win.stack.currentWidget() is win.calm
    assert "odpoczynek" in win.calm.small.text()
    types = [r["type"] for r in db.conn.execute("SELECT type FROM events WHERE child_id=?", (cid,))]
    assert "ritual_start" in types and "session_calm_end" in types


def test_stop_button_ends_session(win, db):
    cid = db.add_child("Ola", "asd")
    db.update_child(cid, ritual=0)
    win.start_session(cid, lambda: win.enter_child(cid))
    assert win.stack.currentWidget() is win.child and win.b_stop.isVisibleTo(win)
    win.b_stop.click()
    assert win.stack.currentWidget() is win.calm and not win.b_stop.isVisibleTo(win)


def test_blocked_voice_games_cannot_start(win, db):
    from voxa.config import is_calm_exercise
    cid = db.add_child("Alan", "spokojny")
    assert win.enter_game(cid, "balloon") is False
    assert win.enter_game(cid, "sleep") is True      # ćwiczenia uspokajające są dozwolone bez względu na profil
    assert win.enter_game(cid, "calm_breath") is True
    win.caregiver.reload_children(cid)
    assert win.caregiver.bio.lock_note.isVisibleTo(win.caregiver.bio)
    for b in win.caregiver.bio._game_buttons:
        if is_calm_exercise(b.property("game_key")):
            assert b.isEnabled()
        else:
            assert not b.isEnabled()


def test_calm_screen_has_sleep_button(win, db):
    cid = db.add_child("Alan", "spokojny")
    win.enter_child(cid)
    assert win.child.btn_calm.isVisibleTo(win)
    win.end_session("stop")
    assert win.stack.currentWidget() is win.calm
    assert win.calm.b_calm_exercise.isVisibleTo(win)


def test_support_tab_and_brand(win):
    from voxa import APP_BRAND
    from voxa.ui.support_tab import LINKS, support_html
    assert APP_BRAND == "Aquarius Codex" and win.windowTitle().startswith("Aquarius Codex · AC Uklara Kids")
    tabs = win.caregiver.tabs
    assert tabs.tabText(tabs.count() - 1) == "Wsparcie"
    html = support_html()
    for _, _, url in LINKS:
        assert url in html
    assert "ko-fi.com/jogin87" in html and "aquariuscodex.com" in html


def test_license_files_v065():
    import pathlib
    from voxa.ui.support_tab import support_html
    root = pathlib.Path(__file__).resolve().parent.parent
    for name in ("LICENSE", "LICENCJA.txt"):
        text = (root / name).read_text(encoding="utf-8")
        assert "contact@aquariuscodex.com" in text and "assets/symbols" in text
    assert "LICENCJA.txt" in support_html() and "Source Available" in support_html()
    assert "LICENSE" in (root / "build_exe.bat").read_text(encoding="utf-8", errors="ignore")
