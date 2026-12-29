"""Testy 6 nowych modułów v1.3, kart pracy PDF A4, Switch Access oraz modułowego systemu językowego."""
import io
import json
import os
import random

import pytest
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QKeyEvent

from voxa import i18n, lang_packs
from voxa.bridge import package, report, worksheets
from voxa.config import PALETTE_GREY, PALETTE_NORMAL
from voxa.modules.lifeskills import data as ldata
from voxa.modules.lifeskills.screen import LifeSkillsScreen
from voxa.modules.logic import data as lgdata
from voxa.modules.logic.screen import LogicScreen
from voxa.modules.stories.screen import StoriesScreen
from voxa.modules.tracing import data as tdata
from voxa.modules.tracing.screen import TracingScreen
from voxa.ui.child_mode import ChildMode
from voxa.ui.lang_dialog import LanguageWelcomeDialog
from voxa.ui.main_window import MainWindow


class _DummyPlayer:
    def stop(self):
        pass


class _DummySpeaker:
    def __init__(self):
        self.player = _DummyPlayer()
        self.said = []
        self.busy = False
        self.tts = type(
            "_T",
            (),
            {
                "lang": "pl",
                "model_path": "",
                "ready": lambda s: True,
                "describe": lambda s: "DummyTTS",
            },
        )()

    def speak_text(self, text, rate=1.0):
        self.said.append(text)

    def speak_card(self, card, rate=1.0, prefer_caregiver=True):
        self.said.append(card.get("label", ""))

    def speak_cards(self, cards, rate=1.0, prefer_caregiver=True, gap_ms=180):
        self.said.append(" ".join(c.get("label", "") for c in cards))

    def play_file(self, path):
        self.said.append(f"FILE:{os.path.basename(path)}")

    def prewarm(self, *a, **k):
        pass


# ------------------------------------------------------------------ 1. Pisanie po śladzie
@pytest.mark.parametrize("mode", list(tdata.MODES.keys()))
@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
def test_tracing_generator_all_modes_and_levels(mode, level):
    trials = tdata.make_trials(mode, {"level": level, "trials": 5}, rng=random.Random(100 + level))
    assert len(trials) == 5
    for t in trials:
        assert t["strokes"] and all(len(s) >= 2 for s in t["strokes"])
        for s in t["strokes"]:
            for x, y in s:
                assert 0.0 <= x <= 1.0 and 0.0 <= y <= 1.0


def test_tracing_polish_diacritics_and_screen_playthrough(qapp, db):
    for ch in "ĄĆĘŁŃÓŚŹŻąćęłńóśźż":
        st = tdata.char_strokes(ch)
        assert len(st) >= 2  # litera bazowa + ogonek/kreska/kropka

    cid = db.add_child("Zuzia", "asd")
    db.set_json(f"tracing:{cid}", {"level": 2, "trials": 2, "wide_track": True})
    sp = _DummySpeaker()
    scr = TracingScreen(db, sp)
    scr.resize(1024, 720)
    scr.start(cid, "digits", rng=random.Random(7))
    qapp.processEvents()

    # Próba 1: samodzielne przejechanie śladu punkt po punkcie (ok = True)
    for stroke in scr.canvas.strokes:
        for pt in stroke:
            scr.canvas._feed_point(scr.canvas._to_px(pt))
    assert len(scr.results) == 1 and scr.results[0]["ok"] is True
    scr._next_timer.stop()
    scr._wait.cancel()
    scr._next()

    # Próba 2: użycie przycisku pomocy jednym dotknięciem (uczenie bezbłędne, ok = False)
    while not scr.canvas.is_complete():
        scr._assist_clicked()
    assert len(scr.results) == 2 and scr.results[1]["ok"] is False
    scr._wait.cancel()
    scr._next()
    scr.stop()

    rep = report.build_report(db, cid, days=7)
    assert rep["tracing_sessions"] == 1
    assert rep["tracing_trials"] == 2
    assert rep["tracing_correct"] == 1


# ------------------------------------------------------------------ 2. Zegar, pory dnia i sklepik
@pytest.mark.parametrize("mode", list(ldata.MODES.keys()))
@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
def test_lifeskills_generator_all_modes_and_levels(mode, level):
    trials = ldata.make_trials(mode, {"level": level, "choices": 3, "trials": 4}, rng=random.Random(200 + level))
    assert len(trials) == 4
    for t in trials:
        if mode == "shop_pay":
            assert t["target"] >= 1 and 1 in t["denoms"]
        else:
            vals = [o["value"] if isinstance(o, dict) else o for o in t["options"]]
            assert t["target"] in vals


def test_lifeskills_screen_clock_and_shop_playthrough(qapp, db):
    cid = db.add_child("Kuba", "afazja")
    db.set_json(f"life:{cid}", {"level": 2, "choices": 3, "trials": 2})
    sp = _DummySpeaker()
    scr = LifeSkillsScreen(db, sp)
    scr.resize(1024, 768)

    # 1) Interaktywne ustawianie wskazówek zegara
    scr.start(cid, "clock_set", rng=random.Random(11))
    t0 = scr.trials[0]
    scr.clock.hour, scr.clock.minute = t0["ans_h"], t0["ans_m"]
    scr._check_clock_set()
    assert len(scr.results) == 1 and scr.results[0]["ok"] is True
    scr.stop()

    # 2) Zabawa w sklepik – dokładanie i cofanie monet na ladzie
    scr.start(cid, "shop_pay", rng=random.Random(19))
    price = scr.trials[0]["target"]
    scr._add_coin(price + 1)
    assert sum(scr._tray) == price + 1
    scr._pop_coin()
    assert scr._tray == []
    for _ in range(price):
        scr._add_coin(1)
    scr._check_shop_pay()
    assert len(scr.results) == 1 and scr.results[0]["ok"] is True
    scr.stop()

    rep = report.build_report(db, cid, days=7)
    assert rep["life_sessions"] == 2
    assert rep["life_correct"] == 2


# ------------------------------------------------------------------ 3. Szeregi i logika lewopółkulowa
@pytest.mark.parametrize("mode", list(lgdata.MODES.keys()))
@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
def test_logic_generator_all_modes_and_levels(mode, level):
    trials = lgdata.make_trials(mode, {"level": level, "choices": 3, "trials": 4}, rng=random.Random(300 + level))
    assert len(trials) == 4
    for t in trials:
        if mode == "sequence_order":
            assert len(t["parts"]) == 3 and set(t["shuffled"]) == set(t["parts"])
        else:
            vals = [o["value"] for o in t["options"]]
            assert t["target"] in vals


def test_logic_screen_sequence_and_sudoku(qapp, db):
    cid = db.add_child("Tomek", "wspomagajacy")
    db.set_json(f"logic:{cid}", {"level": 3, "choices": 3, "trials": 1})
    sp = _DummySpeaker()
    scr = LogicScreen(db, sp)
    scr.resize(1024, 720)

    # Układanie historyjki 3-krokowej po kolei
    scr.start(cid, "sequence_order", rng=random.Random(5))
    parts = scr.trials[0]["parts"]
    for step_txt in parts:
        btn = next(b for b in scr.buttons if b.property("value") == step_txt)
        btn.click()
    assert len(scr.results) == 1 and scr.results[0]["ok"] is True
    scr.stop()

    # Obrazkowe Sudoku 3×3
    scr.start(cid, "grid_sudoku", rng=random.Random(9))
    target = scr.trials[0]["target"]
    btn = next(b for b in scr.buttons if b.property("value") == target)
    btn.click()
    assert len(scr.results) == 1 and scr.results[0]["ok"] is True
    scr.stop()


# ------------------------------------------------------------------ 4. Historyjki społeczne i paczki .voxa
def test_stories_crud_screen_and_voxa_package(qapp, db, tmp_path):
    stories = db.list_stories()
    assert len(stories) >= 7  # 7 wbudowanych historyjek P1–P3

    # Własna historyjka ze zdjęciem – RODO purge po usunięciu
    rel_img = "media/photos/story_custom_test.png"
    abs_img = os.path.join(db.data_dir, *rel_img.split("/"))
    os.makedirs(os.path.dirname(abs_img), exist_ok=True)
    # Poprawny nagłówek PNG 1x1
    png_bytes = (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
        b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0"
        b"\x00\x00\x03\x01\x01\x00\x18\xdd\x8d\xb0\x00\x00\x00\x00IEND\xaeB`\x82"
    )
    with open(abs_img, "wb") as f:
        f.write(png_bytes)

    custom_id = db.save_story({
        "title": "Idziemy na basen",
        "emoji": "🏊",
        "level": 2,
        "slides": [
            {"emoji": "🎒", "text": "Pakujemy ręcznik i klapki do plecaka.", "image_path": rel_img},
            {"emoji": "🚿", "text": "Przed wejściem do wody bierzemy prysznic."},
        ],
        "question": {
            "prompt": "Co robimy przed wejściem do basenu?",
            "target": "Bierzemy prysznic",
            "options": [
                {"label": "Bierzemy prysznic", "emoji": "🚿"},
                {"label": "Jemy lody", "emoji": "🍦"},
            ],
        },
    })

    # Odtworzenie historyjki z pytaniem utrwalającym
    cid = db.add_child("Maja", "asd")
    sp = _DummySpeaker()
    scr = StoriesScreen(db, sp)
    scr.start(cid, custom_id)
    assert scr.idx == 0
    scr.next_slide()
    assert scr.idx == 1
    scr.next_slide()
    assert scr.in_question is True
    ok_btn = next(b for b in scr.buttons if b.property("value") == "Bierzemy prysznic")
    ok_btn.click()
    scr._wait.cancel()
    scr._show_finish()
    assert scr.is_finished is True
    scr.stop()

    # Eksport i import paczki .voxa z własną historyjką i nowymi akcjami planu dnia
    sch_id = db.save_schedule({
        "child_id": cid, "name": "Plan pełny v1.3", "kind": "day",
        "steps": [
            {"label": "pisanie", "emoji": "✍️", "action": {"type": "tracing", "mode": "digits"}},
            {"label": "zegar", "emoji": "🕒", "action": {"type": "lifeskills", "mode": "clock_read"}},
            {"label": "logika", "emoji": "🧩", "action": {"type": "logic", "mode": "patterns"}},
            {"label": "basen", "emoji": "🏊", "action": {"type": "story", "id": custom_id}},
        ],
    })
    pkg_path = str(tmp_path / "v13_story.voxa")
    counts = package.export_package(db, pkg_path, schedule_ids=[sch_id], story_ids=[custom_id], title="Basen")
    assert counts["stories"] == 1 and counts["schedules"] == 1

    cid2 = db.add_child("Olek", "afazja")
    imp = package.import_package(db, pkg_path, cid2)
    assert imp["stories"] == 1 and imp["schedules"] == 1
    imp_plans = db.list_schedules(cid2)
    types = [st["action"]["type"] for st in imp_plans[0]["steps"]]
    assert types == ["tracing", "lifeskills", "logic", "story"]

    # RODO: usunięcie pierwszej własnej historyjki (gdy media nie są już nigdzie używane)
    # (zaimportowana kopia ma osobny plik imp_*.png, więc oryginał story_custom_test.png jest usuwany!)
    purged = db.delete_story(custom_id)
    assert rel_img in purged and not os.path.exists(abs_img)


# ------------------------------------------------------------------ 5. Karty pracy PDF A4 (300 DPI)
@pytest.mark.parametrize("kind", list(worksheets.WORKSHEET_TYPES.keys()))
@pytest.mark.parametrize("level", [1, 5])
def test_printable_a4_worksheets_all_types(qapp, tmp_path, kind, level):
    out = tmp_path / f"ws_{kind}_P{level}.pdf"
    pages = worksheets.render_worksheet_pdf(kind, str(out), level=level, child_name="Maja")
    assert pages == 1
    raw = out.read_bytes()
    assert raw.startswith(b"%PDF-") and len(raw) > 1500


# ------------------------------------------------------------------ 6. Skanowanie jednym przyciskiem (Switch Access)
def test_switch_access_scanning_excludes_pin_and_triggers_tile(qapp, db):
    cid = db.add_child("Leo", "asd")
    db.update_child(cid, switch_scan=1800, ritual=0)
    sp = _DummySpeaker()
    win = MainWindow(db, sp)
    try:
        win.enter_logic(cid, "patterns")
        qapp.processEvents()
        targets = win.scanner.collect_targets()
        assert len(targets) >= 2
        # Bezpieczeństwo: ani przycisk zamknięcia z PIN-em, ani awaryjny STOP nie mogą być w pętli switcha
        assert win.logic.btn_close not in targets
        assert win.b_stop not in targets

        win.scanner.advance()
        cur = win.scanner.current_target()
        assert cur in targets

        # Naciśnięcie Spacji przez eventFilter aktywuje podświetlony przycisk
        ev = QKeyEvent(QEvent.KeyPress, Qt.Key_Space, Qt.NoModifier)
        handled = win.scanner.eventFilter(win, ev)
        assert handled is True
    finally:
        win.scanner.stop()
        win._in_child = False
        win.shutdown()
        win.close()


# ------------------------------------------------------------------ 7. Języki startowe (PL/EN/RU/ZH) i moduły głosowe
def test_modular_language_packs_sapi_fallback_and_offline_zip(qapp, db, tmp_path):
    voices_dir = tmp_path / "voices_store"
    voices_dir.mkdir()

    # 1) Pobieranie modułu z mockowanego serwera HTTP (>= 200 bajtów zgodnie z walidacją _download_stream)
    fake_onnx = b"ONNX_FAKE_MODEL_" * 64
    fake_json = json.dumps({
        "audio": {"sample_rate": 22050, "quality": "medium"},
        "espeak": {"voice": "ru"},
        "inference": {"noise_scale": 0.667, "length_scale": 1.0, "noise_w": 0.8},
        "phoneme_id_map": {str(i): [i] for i in range(40)},
    }).encode("utf-8")

    class _Resp:
        def __init__(self, data: bytes):
            self._bio = io.BytesIO(data)
            self.headers = {"Content-Length": str(len(data))}

        def read(self, n=-1):
            return self._bio.read(n)

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    progress_steps = []
    res_dl = lang_packs.download_language_module(
        "ru",
        voices_dir=str(voices_dir),
        data_dir=str(tmp_path),
        on_progress=lambda done, tot, label: progress_steps.append((done, tot, label)),
        opener=lambda req, timeout=30: _Resp(fake_json if req.full_url.endswith(".json") else fake_onnx),
    )
    onnx_path = next(p for p in res_dl["files"] if p.endswith(".onnx"))
    assert os.path.isfile(onnx_path) and os.path.isfile(onnx_path + ".json")
    assert progress_steps

    # 2) Zanim RU zostanie wgrany do domyślnego katalogu aplikacji, resolve_voice_model dla RU
    # NIE może zwracać polskiego modelu Gosia (musi zwrócić "" dla systemowego głosu SAPI RU!)
    resolved_ru = lang_packs.resolve_voice_model(db, "ru")
    assert "pl_PL" not in os.path.basename(resolved_ru)

    # 3) Budowa i instalacja paczki offline .zip (np. na komputer bez internetu w poradni)
    zip_pack = str(tmp_path / "voxa_lang_ru.zip")
    lang_packs.create_offline_pack("ru", zip_pack, voice_path=onnx_path)
    install_data = tmp_path / "installed_data"
    res_inst = lang_packs.install_offline_pack(zip_pack, data_dir=str(install_data))
    assert any(p.endswith(".onnx") for p in res_inst["files"])
    assert any(p.endswith("ru.json") for p in res_inst["files"])

    # 4) Okno wyboru języka przy pierwszym starcie + tłumaczenie kart AAC w EN/RU/ZH
    dlg = LanguageWelcomeDialog(current_code="pl")
    dlg._on_select("ru")
    assert dlg.selected_code == "ru"

    try:
        i18n.set_language("ru")
        assert i18n.tr("chcę") == "хочу"
        assert i18n.tr("Zegar i sklepik") == "Часы и магазин"
        cid = db.add_child("Аня", "asd")
        cm = ChildMode(db, _DummySpeaker())
        cm.resize(1024, 768)
        cm.start(cid)
        # Pasek Core Vocabulary wyświetla rosyjskie etykiety, zachowując polskie klucze w bazie
        core_texts = [b.text() for b in cm._core_buttons]
        assert any("хочу" in txt or "да" in txt or "нет" in txt for txt in core_texts)
        cm.stop()
        cm.close()

        i18n.set_language("zh")
        assert i18n.tr("chcę") == "我想要"
        assert i18n.tr("Pisanie po śladzie") == "描红书写"
    finally:
        i18n.set_language("pl")
        dlg.close()


# ------------------------------------------------------------------ 8. Poradniki HTML w \docks oraz silnik instalatora
def test_multilingual_html_guides_in_docks_and_support_tab(qapp):
    import pathlib
    from voxa.ui.support_tab import GUIDE_FILES, SupportTab, guide_path

    root = pathlib.Path(__file__).resolve().parent.parent
    docks = root / "docks"
    assert (docks / "index.html").is_file()

    expected_markers = {
        "pl": ("poradnik_pl.html", "Scenariusz 1", "Scenariusz 8"),
        "en": ("guide_en.html", "Scenario 1", "Scenario 8"),
        "ru": ("rukovodstvo_ru.html", "Сценарий 1", "Сценарий 8"),
        "zh": ("zhinan_zh.html", "场景 1", "场景 8"),
    }
    for code, (fname, m1, m8) in expected_markers.items():
        assert GUIDE_FILES[code] == fname
        resolved = pathlib.Path(guide_path(code))
        assert resolved.is_file() and resolved.name == fname
        text = resolved.read_text(encoding="utf-8")
        assert "<!DOCTYPE html>" in text and "</html>" in text
        assert m1 in text and m8 in text
        assert "https://aquariuscodex.com" in text and "https://ko-fi.com/jogin87" in text

    tab = SupportTab()
    assert hasattr(tab, "b_guide") and tab.b_guide.text()
    tab.close()


def test_installer_setup_wizard_extracts_payload_and_creates_uninstaller(tmp_path):
    import zipfile
    from installer import setup_wizard

    fake_payload = tmp_path / "payload.zip"
    with zipfile.ZipFile(fake_payload, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("VoxaKids.exe", b"MZ_FAKE_EXE")
        zf.writestr("portable.txt", b"")  # musi zostac pominiety w trybie instalacyjnym!
        zf.writestr("lang/en.json", '{"_meta":{"code":"en"},"ui":{}}')
        zf.writestr("docks/index.html", "<!DOCTYPE html><html></html>")
        zf.writestr("docks/poradnik_pl.html", "<!DOCTYPE html><html>PL</html>")

    target_dir = tmp_path / "ProgramTarget"
    rc = setup_wizard.main([
        "--silent",
        f"--dir={target_dir}",
        f"--payload={fake_payload}",
        "--no-shortcuts",
        "--no-registry",
    ])
    assert rc == 0
    assert (target_dir / "VoxaKids.exe").is_file()
    assert not (target_dir / "portable.txt").exists()
    assert (target_dir / "lang" / "en.json").is_file()
    assert (target_dir / "docks" / "poradnik_pl.html").is_file()
    assert (target_dir / "Uninstall_VoxaKids.bat").is_file()
