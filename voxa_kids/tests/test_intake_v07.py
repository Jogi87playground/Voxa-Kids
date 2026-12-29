"""v0.7: wywiad „Poznajmy dziecko”."""
import pytest

from voxa import intake


def _db(tmp_path):
    from voxa.db import Database
    return Database(str(tmp_path / "t.db"), data_dir=str(tmp_path))


def test_epilepsy_goes_calm_and_blocks_voice():
    profile, s, reasons = intake.recommend({"seizures": "active", "goals": ["breathing"]})
    assert profile == "spokojny"
    assert s["voice_games"] == 0 and s["breath_game"] == 0
    assert any("neurolog" in r for r in reasons)


def test_light_sensitivity_dims_and_greys():
    _, s, _ = intake.recommend({"light": "yes"})
    assert s["grey"] == 1 and s["dim"] == 70 and s["animations"] == 0


def test_media_and_adhd_low_stim():
    _, s, reasons = intake.recommend({"tv": "gt2h", "cartoons": "fast", "diagnoses": ["adhd"]})
    assert s["low_stim"] == 1 and s["animations"] == 0 and s["ritual"] == 1 and s["tiles"] <= 4
    assert any("30 minut" in r for r in reasons)


def test_profiles_by_diagnosis():
    assert intake.recommend({"diagnoses": ["autism"]})[0] == "asd"
    assert intake.recommend({"diagnoses": ["speech"]})[0] == "afazja"
    assert intake.recommend({"diagnoses": ["environment"]})[0] == "deprywacja"


def test_vision_hearing_understanding():
    _, s, _ = intake.recommend({"sight": "weak", "diagnoses": ["hearing"], "understand": "weak", "age": "5_6"})
    assert s["high_contrast"] == 1 and s["tiles"] <= 2
    assert s["prefer_caregiver_voice"] == 1 and s["speech_rate"] <= 0.75


def test_session_only_from_parent():
    assert intake.recommend({})[1]["session_minutes"] == 0
    assert intake.recommend({"session": "5"})[1]["session_minutes"] == 5


def test_every_answer_combination_is_valid():
    for qid, _, opts, multi, _ in intake.QUESTIONS:
        for key, _ in opts:
            profile, s, reasons = intake.recommend({qid: [key] if multi else key})
            assert profile in ("asd", "afazja", "deprywacja", "spokojny", "wspomagajacy")
            assert s["tiles"] >= 1 and 0.5 <= s["speech_rate"] <= 1.2 and reasons


def test_apply_intake_never_reenables_voice(tmp_path):
    db = _db(tmp_path)
    cid = db.add_child("Ala", "asd")
    db.apply_intake(cid, {"seizures": "active"})
    assert db.get_child(cid)["voice_games"] == 0
    db.apply_intake(cid, {"seizures": "no"})          # powtórzony wywiad bez padaczki
    c = db.get_child(cid)
    assert c["voice_games"] == 0                       # blokadę zdejmuje tylko człowiek
    assert intake.loads(c["intake"]) == {"seizures": "no"} and c["intake_at"]


def test_report_has_intake(tmp_path):
    from voxa.bridge.report import build_report, to_html
    db = _db(tmp_path)
    cid = db.add_child("Ola", "asd")
    db.apply_intake(cid, {"age": "3_4", "tv": "1_2h"})
    html = to_html(build_report(db, cid))
    assert "Poznajmy dziecko" in html and "1–2 godziny" in html


def test_intake_dialog_flow(qtbot=None):
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from voxa.ui.intake_dialog import IntakeDialog
    dlg = IntakeDialog(name="")
    assert not dlg.b_next.isEnabled()
    dlg.name_edit.setText("Wiktor")
    combo = dlg._inputs["seizures"]
    combo.setCurrentIndex(combo.findData("controlled"))
    dlg._inputs["diagnoses"]["autism"].setChecked(True)
    dlg._show_summary()
    assert dlg.stack.currentIndex() == 1 and "Spokojny" in dlg.summary.text()
    dlg._apply()
    assert dlg.name == "Wiktor" and dlg.answers == {"seizures": "controlled", "diagnoses": ["autism"]}
    pre = IntakeDialog(name="Wiktor", answers=dlg.answers, ask_name=False)
    assert pre.collect() == dlg.answers
