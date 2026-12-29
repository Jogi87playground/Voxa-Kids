"""Most „Gabinet ↔ Dom”: paczki .voxa, raport, karty PECS, kopia zapasowa."""
import json
import os
import random
import sqlite3
import zipfile
from datetime import datetime, timedelta

import pytest

from voxa.bridge import backup, package, report
from voxa.db import Database

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 100
WAV = b"RIFF" + b"0" * 100


def put(data_dir, rel, data):
    p = data_dir / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)


@pytest.fixture
def gabinet(tmp_path):
    d = tmp_path / "gabinet"
    for s in ("media/photos", "media/recordings", "media/arasaac/img"):
        (d / s).mkdir(parents=True)
    db = Database(str(d / "voxa.db"), data_dir=str(d))
    yield db, d
    db.conn.close()


@pytest.fixture
def dom(tmp_path):
    d = tmp_path / "dom"
    for s in ("media/photos", "media/recordings", "media/arasaac/img"):
        (d / s).mkdir(parents=True)
    db = Database(str(d / "voxa.db"), data_dir=str(d))
    yield db, d
    db.conn.close()


def test_package_roundtrip(gabinet, dom, tmp_path):
    g, gd = gabinet
    kid_g = g.add_child("Ola (gabinet)", "asd")
    put(gd, "media/photos/kubek.png", PNG)
    put(gd, "media/recordings/kubek.wav", WAV)
    put(gd, "media/recordings/pa.wav", WAV + b"pa")
    cat = g.list_categories()[0]["id"]
    card = g.save_card({"label": "mój kubek", "category_id": cat, "child_id": kid_g, "pos": "noun",
                        "image_path": "media/photos/kubek.png", "audio_path": "media/recordings/kubek.wav"})
    les = g.save_lesson({"name": "Głoska P", "stage": 3, "items": [{"display": "pa", "audio": "media/recordings/pa.wav"},
                                                                  {"display": "po"}]})
    sch = g.save_schedule({"child_id": kid_g, "name": "Rano", "kind": "first_then", "steps": [
        {"label": "lekcja", "emoji": "🔤", "action": {"type": "lesson", "id": les}},
        {"label": "żabka", "emoji": "🐸", "action": {"type": "game", "key": "frog"}}]})
    g.set_json("comp_pairs", [{"contrast": "z – s", "a": {"label": "koza", "emoji": "🐐"},
                               "b": {"label": "kosa", "emoji": "🌾"}}])
    g.log(kid_g, "card_tap", {"label": "tajne"})
    path = str(tmp_path / "zadanie.voxa")
    n = package.export_package(g, path, [card], [les], [sch], True, "Tydzień 1", "10 minut dziennie")
    assert n == {"cards": 1, "lessons": 1, "schedules": 1, "pairs": 1}

    # w paczce nie ma danych dziecka
    with zipfile.ZipFile(path) as zf:
        raw = zf.read("manifest.json").decode()
        assert "Ola" not in raw and "tajne" not in raw
        assert len([n for n in zf.namelist() if n.startswith("media/")]) == 3

    d, dd = dom
    kid = d.list_children()[0]["id"]
    s = package.import_package(d, path, kid)
    assert s == {"cards": 1, "skipped": 0, "lessons": 1, "schedules": 1, "pairs": 1}
    c = [c for c in d.list_cards(child_id=kid, include_inactive=True) if c["label"] == "mój kubek"][0]
    assert c["child_id"] == kid and c["pos"] == "noun"
    assert (dd / c["image_path"]).read_bytes() == PNG and (dd / c["audio_path"]).read_bytes() == WAV
    imp_les = [l for l in d.list_lessons() if l["name"] == "Głoska P"][0]
    assert imp_les["items"][0]["audio"].startswith("media/recordings/imp_")
    plan = d.list_schedules(kid)[0]
    assert plan["steps"][0]["action"] == {"type": "lesson", "id": imp_les["id"]}
    assert d.get_json("comp_pairs")[0]["a"]["label"] == "koza"
    # ponowny import: karty i pary się nie dublują, lekcja dostaje nową nazwę
    s2 = package.import_package(d, path, kid)
    assert s2["cards"] == 0 and s2["skipped"] == 1 and s2["pairs"] == 0
    assert any(l["name"] == "Głoska P (zadanie domowe)" for l in d.list_lessons())
    assert d.list_events(kid)[0]["type"] == "package_imported"


def test_package_rejects_unsafe_entries(dom, tmp_path):
    d, dd = dom
    evil = tmp_path / "evil.voxa"
    man = {"format": "voxa-package", "version": 1, "categories": [], "lessons": [], "schedules": [], "pairs": [],
           "cards": [{"label": "x", "image": "../../voxa.db"},
                     {"label": "y", "image": "media/" + "a" * 40 + ".png"}]}
    with zipfile.ZipFile(evil, "w") as zf:
        zf.writestr("manifest.json", json.dumps(man))
        zf.writestr("../../voxa.db", b"zle")
        zf.writestr("media/" + "a" * 40 + ".png", b"to nie png")
    kid = d.list_children()[0]["id"]
    package.import_package(d, str(evil), kid)
    cards = {c["label"]: c for c in d.list_cards(child_id=kid, include_inactive=True)}
    assert cards["x"]["image_path"] is None and cards["y"]["image_path"] is None
    assert not (dd.parent / "voxa.db").exists()


def test_package_rejects_non_voxa(tmp_path, dom):
    p = tmp_path / "x.voxa"
    p.write_bytes(b"not a zip")
    with pytest.raises(package.PackageError):
        package.read_manifest(str(p))
    with zipfile.ZipFile(p, "w") as zf:
        zf.writestr("manifest.json", json.dumps({"format": "inne"}))
    with pytest.raises(package.PackageError):
        package.read_manifest(str(p))


def _seed_events(db, kid, now):
    def at(days, h, m=0):
        return (now - timedelta(days=days)).replace(hour=h, minute=m, second=0, microsecond=0).isoformat()
    ev = [
        (at(2, 10), "session_start", None), (at(2, 10, 1), "card_tap", {"label": "pić"}),
        (at(2, 10, 2), "card_tap", {"label": "pić"}), (at(2, 10, 3), "card_tap", {"label": "mama"}),
        (at(2, 10, 4), "sentence_spoken", {"labels": ["mama", "pić"]}), (at(2, 10, 20), "session_end", None),
        (at(1, 17), "session_start", None),
        (at(1, 17, 5), "bio_session", {"label": "Balon", "sounds": 4, "longest_s": 2.5, "mean_s": 1.5, "f0_mean": 300}),
        (at(1, 17, 10), "session_end", None),
        (at(1, 18), "comp_session", {"trials": 4, "correct_first": 3,
                                     "items": [{"target": "kasza", "ok": False}, {"target": "kasa", "ok": True}]}),
        (at(1, 18, 5), "word_mastered", {"label": "pić"}),
        (at(1, 18, 6), "lesson_session", {"label": "P", "finished": True}),
        (at(40, 10), "card_tap", {"label": "stare"}),
    ]
    for ts, typ, p in ev:
        db.conn.execute("INSERT INTO events(child_id, ts, type, payload) VALUES (?,?,?,?)",
                        (kid, ts, typ, json.dumps(p, ensure_ascii=False) if p else None))
    db.conn.commit()


def test_report_numbers_and_csv(db, tmp_path):
    kid = db.list_children()[0]["id"]
    now = datetime(2026, 12, 10, 20, 0)
    _seed_events(db, kid, now)
    rep = report.build_report(db, kid, 30, now)
    assert rep["total_minutes"] == 30.0
    assert rep["active_days"] == 2
    assert rep["taps"] == 3 and rep["sentences"] == 1
    assert rep["top_cards"][0] == ("pić", 2)
    assert rep["words_mastered"] == ["pić"]
    assert rep["mean_phonation_s"] == 1.5 and rep["longest_phonation_s"] == 2.5 and rep["f0_mean"] == 300
    assert rep["comp_accuracy"] == 75 and rep["comp_hard"] == [("kasza", 1)]
    assert rep["lesson_finished"] == 1
    out = report.write_csv(rep, str(tmp_path / "r.csv"))
    text = open(out, encoding="utf-8-sig").read()
    assert "Łączny czas ćwiczeń (min);30,0" in text and "stare" not in text


def test_report_pdf_and_pecs(db, tmp_path, qapp):
    from voxa.bridge import pecs
    kid = db.list_children()[0]["id"]
    _seed_events(db, kid, datetime.now())
    rep = report.build_report(db, kid, 30)
    pdf = report.write_pdf(rep, str(tmp_path / "r.pdf"))
    assert open(pdf, "rb").read(5) == b"%PDF-" and os.path.getsize(pdf) > 2000
    cards = db.list_cards(child_id=kid)[:30]
    n = pecs.render_pdf(cards, str(tmp_path / "pecs.pdf"), size_cm=5, fitz_mode="border")
    assert n == 2                                   # 5 cm: 3 × 5 = 15 kart na stronę
    assert open(tmp_path / "pecs.pdf", "rb").read(5) == b"%PDF-"
    assert pecs.layout(5) == (3, 5) and pecs.layout(4) == (4, 6)


@pytest.mark.parametrize("password", [None, "tajne123"])
def test_backup_and_restore(db, data_dir, tmp_path, password):
    if password and not backup.password_supported():
        pytest.skip("brak pyzipper")
    kid = db.add_child("Ola", "asd")
    put(data_dir, "media/photos/ola.png", PNG)
    db.save_card({"label": "Ola", "child_id": kid, "image_path": "media/photos/ola.png"})
    path = backup.create_backup(db, str(tmp_path / backup.backup_name()), password)
    assert backup.is_encrypted(path) == bool(password)
    with zipfile.ZipFile(path) as zf:
        assert {"voxa.db", "media/photos/ola.png"} <= set(zf.namelist())
    # zmiany po kopii…
    db.delete_child(kid)
    assert not (data_dir / "media/photos/ola.png").exists()
    if password:
        with pytest.raises(backup.BackupError):
            backup.stage_restore(path, str(data_dir), "zle-haslo")
    backup.stage_restore(path, str(data_dir), password)
    db.conn.close()
    old = backup.apply_pending_restore(str(data_dir))
    assert old and os.path.exists(os.path.join(old, "voxa.db"))
    db2 = Database(str(data_dir / "voxa.db"), data_dir=str(data_dir))
    assert db2.find_child("Ola") is not None
    assert (data_dir / "media/photos/ola.png").read_bytes() == PNG
    assert backup.apply_pending_restore(str(data_dir)) == ""      # nic więcej do zrobienia
    db2.conn.close()
    db.conn = sqlite3.connect(":memory:")   # fixture zamknie to połączenie


def test_restore_rejects_foreign_zip(tmp_path, data_dir):
    p = tmp_path / "x.zip"
    with zipfile.ZipFile(p, "w") as zf:
        zf.writestr("cos.txt", "x")
    with pytest.raises(backup.BackupError):
        backup.stage_restore(str(p), str(data_dir))
