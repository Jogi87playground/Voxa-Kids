"""Testy własnej biblioteki symboli AAC (offline SVG), Kodu Odzyskiwania PIN i karty bezpieczeństwa oddechu."""
import os
import zipfile

import pytest

from voxa import security, symbols
from voxa.bridge import package, pecs
from voxa.modules.biofeedback.games_breath import BREATH_SAFETY_HTML


SVG_SAMPLE = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><circle cx="32" cy="32" r="24" fill="#6EA8D8"/></svg>'


def test_builtin_level1_symbols_complete_and_assigned(db, qapp):
    all_sym = symbols.list_all(db.data_dir)
    assert len(all_sym) == 38
    # każde z 38 słów Poziomu 1 ma automatycznie przypisany autorski symbol SVG
    lvl1 = db.list_cards(only_level=1)
    assert len(lvl1) == 38
    for c in lvl1:
        assert c["image_path"] and c["image_path"].startswith("symbols/")
        p = symbols.resolve(c["image_path"], db.data_dir)
        assert p and os.path.isfile(p)
        pm = symbols.load_pixmap(p, size=64, grey=True)
        assert pm is not None and not pm.isNull()


def test_symbols_offline_search_polish_diacritics(db):
    res = symbols.search("pomoz", data_dir=db.data_dir)
    assert res and res[0]["label"] == "pomóż"
    res2 = symbols.search("pilka", data_dir=db.data_dir)
    assert res2 and res2[0]["label"] == "piłka"
    assert symbols.find_best("pić", db.data_dir) == "symbols/pic.svg"


def test_symbols_import_pack_and_override(tmp_path):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    pack = tmp_path / "moje_symbole.zip"
    with zipfile.ZipFile(pack, "w") as zf:
        zf.writestr("rower.svg", SVG_SAMPLE)
        zf.writestr("pic.svg", SVG_SAMPLE)          # nadpisanie wbudowanego symbolu
        zf.writestr("../../zly.svg", SVG_SAMPLE)    # path traversal → bezpieczna nazwa lub pominięty
        zf.writestr("falszywy.png", b"to nie jest png")
    res = symbols.import_pack(str(pack), str(data_dir))
    assert res["added"] == 3 and res["skipped"] == 1
    assert not (tmp_path / "zly.svg").exists()
    # nadpisanie ma pierwszeństwo przed wbudowanym assets/symbols/pic.svg
    resolved = symbols.resolve("symbols/pic.svg", str(data_dir))
    assert str(data_dir) in resolved
    # wyszukiwarka znajduje nowy symbol
    found = symbols.search("rower", data_dir=str(data_dir))
    assert any(it["label"] == "rower" for it in found)


def test_svg_symbols_work_in_pdf_and_voxa_package(db, tmp_path, qapp):
    kid = db.list_children()[0]["id"]
    lvl1 = db.list_cards(only_level=1)[:6]
    pdf = tmp_path / "karty_aac.pdf"
    pages = pecs.render_pdf(lvl1, str(pdf), size_cm=6)
    assert pages == 1 and pdf.read_bytes()[:5] == b"%PDF-"

    # eksport i import paczki .voxa z kartą SVG
    pkg = str(tmp_path / "svg_pkg.voxa")
    package.export_package(db, pkg, card_ids=[lvl1[0]["id"]])
    from voxa.db import Database
    dom_dir = tmp_path / "dom"
    dom_dir.mkdir()
    dom = Database(str(dom_dir / "voxa.db"), data_dir=str(dom_dir))
    try:
        dkid = dom.list_children()[0]["id"]
        s = package.import_package(dom, pkg, dkid)
        assert s["cards"] == 1
        imported = [c for c in dom.list_cards(child_id=dkid) if c["child_id"] == dkid][0]
        assert imported["image_path"].endswith(".svg")
    finally:
        dom.close()


def test_recovery_code_roundtrip_and_single_use(db):
    assert not db.has_recovery_code()
    code = db.create_recovery_code()
    assert code.startswith("VOXA-") and db.has_recovery_code()
    # błędny kod nie resetuje PIN-u
    assert not db.reset_pin_with_recovery("VOXA-0000-0000", "9876")
    assert db.check_pin("1234")
    # poprawny kod (nawet małymi literami bez myślników) ustawia nowy PIN i zużywa kod
    assert db.reset_pin_with_recovery(code.lower().replace("-", " "), "9876")
    assert not db.has_recovery_code()
    assert db.check_pin("9876")
    assert not db.check_pin("1234")
    # ponowne użycie tego samego kodu nie działa
    assert not db.reset_pin_with_recovery(code, "5555")


def test_breath_safety_card_and_cleanup(db):
    assert "hiperwentylacji" in BREATH_SAFETY_HTML and "padaczce" in BREATH_SAFETY_HTML
    cid = db.add_child("Tomek", "asd")
    db.set_setting(f"breath_safety_ack:{cid}", "1")
    db.delete_child(cid)
    assert db.get_setting(f"breath_safety_ack:{cid}") is None
