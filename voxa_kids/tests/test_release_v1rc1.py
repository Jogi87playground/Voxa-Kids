"""Testy funkcji domykających wydanie v1.0.0-rc1:
- tryb --demo (izolacja ścieżki, 3 profile z 14-dniową historią, idempotentność),
- stały pasek Core Vocabulary i Motor Planning (kolejność kart po odblokowaniu poziomu),
- spokojne przyciski pierwszej potrzeby na ekranie „Cisza”,
- pseudonimizacja raportu PDF/CSV (ID-001 bez imienia dziecka),
- 1-kliknięciowa paczka .voxa z trudnych słów,
- dziennik audytowy Panelu Opiekuna oraz pomocnik battery_status().
"""
from datetime import datetime

import pytest

from voxa import APP_VERSION, config, demo, safety
from voxa.bridge import package, report
from voxa.ui.calm import CALM_NEEDS, CalmScreen
from voxa.ui.child_mode import CORE_WORDS, ChildMode


class _DummyPlayer:
    def stop(self):
        pass


class _DummySpeaker:
    def __init__(self):
        self.player = _DummyPlayer()
        self.spoken = []

    def speak_card(self, card, rate=1.0, prefer_caregiver=True):
        self.spoken.append(card["label"])

    def speak_text(self, text, rate=1.0):
        self.spoken.append(text)

    def prewarm(self, cards, rate=1.0):
        pass


def test_version_and_demo_data_dir(tmp_path):
    assert APP_VERSION == "1.0.1"
    d_demo, m_demo = config.resolve_data_dir(argv=["VoxaKids.exe", "--demo"], base_dir=str(tmp_path),
                                             environ={"LOCALAPPDATA": str(tmp_path / "local")}, platform="win32")
    assert m_demo == "demo"
    assert d_demo.endswith("demo")
    d_port, m_port = config.resolve_data_dir(argv=["VoxaKids.exe", "--demo", "--portable"], base_dir=str(tmp_path),
                                             environ={}, platform="win32")
    assert m_port == "demo"
    assert d_port.endswith("data_demo")


def test_seed_demo_profiles_and_idempotency(db):
    now = datetime(2026, 5, 10, 16, 0, 0)
    assert demo.seed_demo(db, now=now) is True
    assert demo.seed_demo(db, now=now) is False   # idempotentne

    kids = db.list_children()
    names = [k["name"] for k in kids]
    assert len(kids) == 3
    assert any("Maja" in n for n in names)
    assert any("Leoś" in n for n in names)
    assert any("Zosia" in n for n in names)

    maja = next(k for k in kids if "Maja" in k["name"])
    leos = next(k for k in kids if "Leoś" in k["name"])
    assert leos["profile"] == "spokojny"
    assert leos["voice_games"] == 0
    assert leos["core_bar"] == 0

    rep = report.build_report(db, maja["id"], days=30, now=now)
    assert rep["active_days"] >= 8
    assert rep["taps"] > 20
    assert rep["comp_hard"], "Profil demo Mai powinien mieć trudne słowa do przetestowania raportu"
    assert rep["intake"], "Profil demo powinien mieć wypełniony wywiad"


def test_motor_planning_card_order_and_core_bar(qapp, db):
    silent_speaker = _DummySpeaker()
    cid = db.add_child("Ala", "asd")
    # Motor Planning: po awansie na poziom 2 karty poziomu 1 pozostają na początku w niezmienionej kolejności
    cats = db.list_categories()
    need_cat = next(c for c in cats if "Chcę" in c["name"])
    lvl1 = [c["id"] for c in db.list_cards(need_cat["id"], cid, max_level=1)]
    lvl2 = [c["id"] for c in db.list_cards(need_cat["id"], cid, max_level=2)]
    assert lvl2[:len(lvl1)] == lvl1

    cm = ChildMode(db, silent_speaker)
    cm.start(cid)
    assert len(cm._core_buttons) == len(CORE_WORDS)
    assert not cm.core_host.isHidden()
    cm._core_buttons[0].click()
    assert len(cm.bar.cards) == 1
    assert cm.bar.cards[0]["label"].lower() == CORE_WORDS[0]

    # Wyłączenie paska słów rdzeniowych ukrywa pasek
    db.update_child(cid, core_bar=0)
    cm.start(cid)
    assert cm.core_host.isHidden()
    cm.stop()
    cm.close()


def test_calm_screen_crisis_buttons(qapp, db):
    silent_speaker = _DummySpeaker()
    cid = db.add_child("Staś", "spokojny")
    scr = CalmScreen(db, silent_speaker)
    scr.start(cid, "stop")
    assert not scr.needs_host.isHidden()
    assert len(scr.need_buttons) == len(CALM_NEEDS)

    lbl, btn = scr.need_buttons[0]
    btn.click()
    events = db.list_events(cid, 20)
    assert any(e["type"] == "calm_need" and lbl in (e["payload"] or "") for e in events)

    # Gdy rodzic wyłączy przyciski na ekranie Cisza, zostaje sam tekst
    db.update_child(cid, calm_cards=0)
    scr.start(cid, "limit")
    assert scr.needs_host.isHidden()
    scr.stop()
    scr.close()


def test_pseudonymized_report_and_hard_words_package(db, tmp_path):
    now = datetime(2026, 5, 10, 16, 0, 0)
    demo.seed_demo(db, now=now)
    maja = next(k for k in db.list_children() if "Maja" in k["name"])

    rep = report.build_report(db, maja["id"], days=30, now=now, pseudonymize=True)
    expected_id = f"ID-{maja['id']:03d}"
    assert rep["child"] == expected_id
    assert rep["pseudonymized"] is True

    html_out = report.to_html(rep)
    assert expected_id in html_out
    assert "Maja" not in html_out

    csv_path = tmp_path / "raport_pseudo.csv"
    report.write_csv(rep, str(csv_path))
    csv_txt = csv_path.read_text(encoding="utf-8-sig")
    assert expected_id in csv_txt
    assert "Maja" not in csv_txt

    # Paczka .voxa z trudnych słów
    pkg_path = tmp_path / "trudne.voxa"
    res = package.export_hard_words_package(db, maja["id"], str(pkg_path), days=30, now=now)
    assert res["cards"] >= 1
    assert pkg_path.exists()
    zf, man = package.read_manifest(str(pkg_path))
    zf.close()
    assert len(man["cards"]) == res["cards"]
    assert "Maja" not in (man.get("note") or "")


def test_audit_log_records_security_and_admin_actions(db):
    db.set_pin("2468")
    code = db.create_recovery_code()
    assert db.reset_pin_with_recovery(code, "1357") is True
    cid = db.add_child("DoUsuniecia", "asd")
    db.delete_child(cid)

    actions = [r["action"] for r in db.list_audit(50)]
    for expected in ("pin_changed", "recovery_code_created", "pin_reset_with_recovery", "child_added", "child_deleted"):
        assert expected in actions


def test_battery_status_safe_return():
    st = safety.battery_status()
    assert st is None or (isinstance(st, dict) and "ac_online" in st and "percent" in st)
