"""Testy regresyjne dla poprawek z audytu (SyllablePanel, SchedulePanel, LevelsTab, ChildMode, log)."""
import logging
import os

from voxa.logging_setup import install_logging


def test_logging_setup_creates_rotating_log(tmp_path):
    import voxa.logging_setup as ls
    log_path = install_logging(str(tmp_path))
    assert log_path == str(tmp_path / "voxa.log")
    lg = logging.getLogger("voxa.test_audit")
    lg.warning("diagnostyka-testowa")
    logger = logging.getLogger("voxa")
    try:
        for h in logger.handlers:
            h.flush()
        text = open(log_path, encoding="utf-8").read()
        assert "diagnostyka-testowa" in text
    finally:
        for h in list(logger.handlers):
            logger.removeHandler(h)
            h.close()
        ls._installed_path = None


def test_schedule_panel_respects_voice_game_block(qapp, db, monkeypatch):
    from PySide6.QtWidgets import QInputDialog, QMessageBox
    from voxa.modules.schedule.panel import SchedulePanel

    cid = db.add_child("Alan", "spokojny")   # voice_games=0
    panel = SchedulePanel(db)
    panel.set_child(cid)

    # szablon nie dodaje zablokowanej gry „żabka”
    panel._preset()
    assert all((s.get("action") or {}).get("type") != "game" for s in panel.sch["steps"])

    # gry głosowe są zablokowane w profilu, ale ćwiczenia uspokajające (bez mikrofonu) są zawsze dozwolone
    offered = []
    monkeypatch.setattr(QInputDialog, "getItem", lambda parent, title, lbl, items, *a: (offered.extend(items) or ("", False)))
    panel._add_game()
    assert len(offered) >= 1 and any("Usypianie" in item for item in offered)
    assert all(any(w in item for w in ("Usypianie", "Oddychaj", "Jedna rzecz")) for item in offered)
    panel.close()


def test_levels_tab_toggle_updates_in_place_without_rebuild(qapp, db):
    from voxa.ui.levels_tab import LevelsTab

    cid = db.list_children()[0]["id"]
    tab = LevelsTab(db)
    tab.set_child(cid)
    first_widget = tab.table.cellWidget(0, 0)
    card_id = tab._rows[0]["id"]
    tab._toggle(card_id, True)
    # tabela nie została przebudowana – ten sam widżet wiersza 0, ale data i pasek zaktualizowane
    assert tab.table.cellWidget(0, 0) is first_widget
    assert tab.w_bar.value() == 1
    assert tab.table.item(0, 4).text() != ""
    assert "1/" in tab.levels.item(0).text()
    tab.close()


def test_child_mode_praise_timer_stops_on_stop(qapp, db):
    from voxa.ui.child_mode import ChildMode

    class FakePlayer:
        def stop(self): pass

    class FakeSp:
        player = FakePlayer()
        def speak_cards(self, *a, **k): pass
        def prewarm(self, *a, **k): pass

    cid = db.add_child("Ala", "asd")
    db.update_child(cid, praise=1, animations=0)
    cm = ChildMode(db, FakeSp())
    cm.start(cid)
    cm._show_praise()
    assert cm._praise_timer.isActive()
    cm.stop()
    assert not cm._praise_timer.isActive()
    assert cm._praise_fx.opacity() == 0.0
    cm.close()


def test_syllable_panel_rec_lock_and_hide_stops_recording(qapp, db, monkeypatch):
    from voxa.modules.syllables.panel import SyllablePanel

    class FakePlayer:
        def stop(self): pass

    class FakeSp:
        player = FakePlayer()
        def play_file(self, *a): pass
        def speak_cards(self, *a, **k): pass

    panel = SyllablePanel(db, FakeSp())
    panel.set_child(db.list_children()[0]["id"])
    panel.items.setCurrentRow(0)
    monkeypatch.setattr(panel._rec, "start", lambda: None)
    monkeypatch.setattr(panel._rec, "stop_and_save", lambda dst: False)

    panel.b_rec.setChecked(True)
    assert not panel.items.isEnabled()
    assert not panel.tree.isEnabled()
    # ukrycie zakładki zatrzymuje nagrywanie i odblokowuje listę
    from PySide6.QtGui import QHideEvent
    panel.hideEvent(QHideEvent())
    assert not panel.b_rec.isChecked()
    assert panel.items.isEnabled()
    assert panel.tree.isEnabled()
    panel.close()


def test_comp_del_pair_purges_orphan_media(qapp, db, data_dir):
    from voxa.modules.comprehension.panel import ComprehensionPanel

    img = data_dir / "media" / "photos" / "para_test.png"
    img.write_bytes(b"\x89PNG" + b"0" * 40)
    db.set_json("comp_pairs", [{
        "contrast": "a - b",
        "a": {"label": "alfa", "emoji": "🅰", "image_path": "media/photos/para_test.png"},
        "b": {"label": "beta", "emoji": "🅱"},
    }])
    panel = ComprehensionPanel(db)
    panel.set_child(db.list_children()[0]["id"])
    # zaznacz ostatnią (własną) parę i usuń
    panel.pairs.setCurrentRow(panel.pairs.count() - 1)
    panel._del_pair()
    assert not os.path.exists(img)
    panel.close()
