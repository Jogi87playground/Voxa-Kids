"""Testy regresyjne dla poprawek niezawodności, bezpieczeństwa, i18n i UX."""
import json
import os
import random
import sqlite3
import threading
import time
import zipfile
from datetime import datetime

import pytest

from voxa import APP_VERSION, i18n, symbols
from voxa.bridge import backup, package, report
from voxa.db import Database
from voxa.security import PinResult
from voxa.speaker import Speaker
from voxa.tts import TTSEngine


def test_package_preserves_reading_schedule_action(tmp_path):
    gd, dd = tmp_path / "g", tmp_path / "d"
    gd.mkdir()
    dd.mkdir()
    g = Database(str(gd / "voxa.db"), data_dir=str(gd))
    d = Database(str(dd / "voxa.db"), data_dir=str(dd))
    try:
        kid_g = g.add_child("Ola", "asd")
        sch = g.save_schedule({
            "child_id": kid_g, "name": "Czytanie", "kind": "day",
            "steps": [
                {"label": "Sylaby", "emoji": "🧩", "action": {"type": "reading", "mode": "build_word"}},
                {"label": "Zdanie", "emoji": "✏️", "action": {"type": "reading", "mode": "nieistniejacy"}},
            ],
        })
        pkg = str(tmp_path / "czytanie.voxa")
        package.export_package(g, pkg, schedule_ids=[sch])
        kid_d = d.list_children()[0]["id"]
        res = package.import_package(d, pkg, kid_d)
        assert res["schedules"] == 1
        imported = d.list_schedules(kid_d)[0]
        assert imported["steps"][0]["action"] == {"type": "reading", "mode": "build_word"}
        assert imported["steps"][1]["action"] == {"type": "reading", "mode": "alphabet"}
    finally:
        g.close()
        d.close()


def test_delete_child_removes_reading_settings(db):
    cid = db.add_child("Kuba", "asd")
    db.set_json(f"reading:{cid}", {"trials": 10})
    db.set_json(f"bio:{cid}", {"demo": True})
    assert db.get_setting(f"reading:{cid}") is not None
    db.delete_child(cid)
    assert db.get_setting(f"reading:{cid}") is None
    assert db.get_setting(f"bio:{cid}") is None


def test_db_wal_close_and_level_words_practiced(tmp_path):
    d = Database(str(tmp_path / "wal.db"), data_dir=str(tmp_path))
    mode = d.conn.execute("PRAGMA journal_mode").fetchone()[0]
    assert mode.lower() == "wal"
    cid = d.list_children()[0]["id"]
    words = d.level_words(cid, 1)
    assert words
    target_id = words[0]["id"]
    d.log(cid, "card_tap", {"card_id": target_id, "label": words[0]["label"]})
    d.log(cid, "card_tap", {"card_id": target_id, "label": words[0]["label"]})
    updated = {w["id"]: w["practiced"] for w in d.level_words(cid, 1)}
    assert updated[target_id] == 2
    d.close()
    d.close()  # wielokrotne zamknięcie nie rzuca błędu
    assert d.conn is None


def test_backup_stage_restore_enforces_size_limits(tmp_path, monkeypatch):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    p = tmp_path / "big.zip"
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("voxa.db", b"x" * 2048)
    monkeypatch.setattr(backup, "MAX_TOTAL", 1024)
    with pytest.raises(backup.BackupError):
        backup.stage_restore(str(p), str(data_dir))
    assert not (data_dir / backup.PENDING).exists()


def test_report_includes_reading_in_daily_and_active_days(db, tmp_path):
    cid = db.list_children()[0]["id"]
    now = datetime(2026, 12, 12, 12, 0)
    ts = "2026-12-11T10:00:00"
    db.conn.execute(
        "INSERT INTO events(child_id, ts, type, payload) VALUES (?,?,?,?)",
        (cid, ts, "reading_session", json.dumps({"mode": "alphabet", "trials": 5, "correct_first": 4})),
    )
    db.conn.commit()
    rep = report.build_report(db, cid, 30, now)
    assert rep["active_days"] == 1
    assert rep["daily"][0]["reading"] == "4/5"
    html = report.to_html(rep)
    assert "<th>Czytanie</th>" in html and "<td>4/5</td>" in html
    csv_path = report.write_csv(rep, str(tmp_path / "rep.csv"))
    assert "Czytanie (dobrze/próby)" in open(csv_path, encoding="utf-8-sig").read()


def test_tts_atomic_write_and_sapi_env(tmp_path, monkeypatch):
    import voxa.tts as tts_mod
    monkeypatch.setattr(tts_mod, "TTS_CACHE_DIR", str(tmp_path))
    eng = TTSEngine(model_path=str(tmp_path / "missing.onnx"))
    monkeypatch.setattr(eng, "backend", lambda: "sapi")
    captured = {}

    def fake_run(cmd, check, timeout, creationflags, env):
        captured["cmd"] = cmd
        captured["env"] = env
        out = env["VOXA_TTS_OUT"]
        assert out.endswith(".part")
        with open(out, "wb") as f:
            f.write(b"RIFF" + b"0" * 200)

    monkeypatch.setattr(tts_mod.subprocess, "run", fake_run)
    i18n.set_language("en")
    try:
        wav = eng.synthesize("Hello 'world' $HOME\nnext", rate=0.8)
    finally:
        i18n.set_language("pl")
    assert wav and os.path.exists(wav) and not wav.endswith(".part")
    assert not list(tmp_path.glob("*.part"))
    assert captured["env"]["VOXA_TTS_TEXT"] == "Hello 'world' $HOME\nnext"
    assert captured["env"]["VOXA_TTS_LANG"] == "en-"
    assert "Hello" not in captured["cmd"][-1]


def test_speaker_cancels_superseded_batch():
    calls = []
    started = threading.Event()
    release = threading.Event()

    class SlowTTS:
        def synthesize(self, text, rate):
            calls.append(text)
            if text == "pierwsze":
                started.set()
                release.wait(2.0)
            return None

    sp = Speaker(SlowTTS())
    sp.player.play = lambda paths, gap_ms=180: None
    sp.speak_cards([{"label": "pierwsze"}, {"label": "drugie"}, {"label": "trzecie"}])
    assert started.wait(2.0)
    sp.speak_cards([{"label": "nowe"}])
    release.set()
    deadline = time.monotonic() + 2.0
    while sp.busy and time.monotonic() < deadline:
        time.sleep(0.01)
    assert "nowe" in calls
    assert "drugie" not in calls and "trzecie" not in calls


def test_screens_stop_cancels_next_timer(qapp, db):
    from voxa.modules.comprehension.screen import ComprehensionScreen
    from voxa.modules.reading.screen import ReadingScreen

    class FakePlayer:
        def stop(self):
            pass

    class FakeSp:
        player = FakePlayer()
        def speak_text(self, *a, **k): pass
        def speak_cards(self, *a, **k): pass

    cid = db.list_children()[0]["id"]
    cs = ComprehensionScreen(db, FakeSp())
    cs.start(cid, "show", rng=random.Random(1))
    cs._next_timer.start(5000)
    assert cs._next_timer.isActive()
    cs.stop()
    assert not cs._next_timer.isActive()

    rs = ReadingScreen(db, FakeSp())
    rs.start(cid, "alphabet", rng=random.Random(1))
    rs._next_timer.start(5000)
    assert rs._next_timer.isActive()
    rs.stop()
    assert not rs._next_timer.isActive()


def test_card_tile_caches_scaled_pixmap(qapp, tmp_path, monkeypatch):
    from PySide6.QtGui import QColor, QImage
    from voxa.config import PALETTE_NORMAL
    import voxa.ui.widgets as widgets_mod

    img_path = tmp_path / "pic.png"
    img = QImage(120, 120, QImage.Format_ARGB32)
    img.fill(QColor("#ff8800"))
    img.save(str(img_path))
    monkeypatch.setattr(widgets_mod, "abs_media", lambda p: str(img_path) if p else None)

    tile = widgets_mod.CardTile({"label": "kot", "image_path": "pic.png"}, PALETTE_NORMAL)
    tile.resize(200, 200)
    tile.grab()
    first_key, first_pm = tile._scaled_cache
    assert first_key is not None and first_pm is not None
    tile.grab()
    assert tile._scaled_cache[1] is first_pm


def test_caregiver_auto_saves_dirty_profile_on_launch(qapp, db):
    from voxa.ui.caregiver_mode import CaregiverMode

    class FakePlayer:
        def stop(self): pass

    class FakeTTS:
        model_path = ""
        def describe(self): return "test"

    class FakeSp:
        player = FakePlayer()
        tts = FakeTTS()
        def speak_text(self, *a, **k): pass

    cg = CaregiverMode(db, FakeSp())
    launched = []
    cg.startChild.connect(launched.append)
    cg.p_name.setText("Zosia")
    assert cg._profile_dirty is True
    assert "*" in cg.b_save_profile.text()
    cg.b_start.click()
    assert launched == [cg.child_id]
    assert cg._profile_dirty is False
    assert db.get_child(cg.child_id)["name"] == "Zosia"
    cg.close()


def test_symbols_and_pin_i18n():
    assert len(symbols.list_all()) >= 38
    i18n.set_language("en")
    try:
        assert "Incorrect PIN" in PinResult(False, attempts_left=4).message()
        assert "Try again in 30 s" in PinResult(False, locked_s=30, attempts_left=0).message()
    finally:
        i18n.set_language("pl")
