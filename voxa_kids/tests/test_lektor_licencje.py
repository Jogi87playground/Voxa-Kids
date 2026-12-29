"""Piper (GPL) jest osobnym programem, a pliki licencji są komplet w 7 językach."""
import pathlib
import re
import sys
import wave

import pytest

import voxa.tts as tts_mod
from voxa import i18n, lang_packs

ROOT = pathlib.Path(__file__).resolve().parent.parent
FAKE = """
import json, sys, wave
for line in sys.stdin:
    job = json.loads(line)
    if job["text"] == "padnij":
        sys.exit(1)
    if job["text"] == "blad":
        print("error: zly tekst", flush=True); continue
    with wave.open(job["output_file"], "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(b"\\0\\0" * int(4000 * job["length_scale"]))
    print("ok", flush=True)
"""


@pytest.fixture
def engine(tmp_path, monkeypatch):
    script = tmp_path / "fake.py"
    script.write_text(FAKE, encoding="utf-8")
    model = tmp_path / "głos.onnx"
    model.write_bytes(b"x")
    monkeypatch.setattr(tts_mod, "TTS_CACHE_DIR", str(tmp_path))
    monkeypatch.setattr(tts_mod, "piper_command", lambda: [sys.executable, str(script)])
    eng = tts_mod.TTSEngine(str(model))
    yield eng
    eng.close()


def test_osobny_proces_zyje_miedzy_slowami(engine):
    assert engine.backend() == "piper"
    a = engine.synthesize("dwie truskawki", 1.0)
    proc = engine._piper_proc
    b = engine.synthesize("zażółć gęślą jaźń", 0.5)
    assert engine._piper_proc is proc and proc.alive()
    with wave.open(a) as wa, wave.open(b) as wb:
        assert wb.getnframes() == 2 * wa.getnframes()


def test_blad_i_padniecie_nie_psuja_lektora(engine):
    assert engine.synthesize("blad") is None and "zly tekst" in engine.last_error
    assert engine.synthesize("padnij") is None
    assert engine.synthesize("mama")


def test_close_konczy_proces(engine):
    engine.synthesize("mama")
    proc = engine._piper_proc
    engine.close()
    proc._proc.wait(timeout=5)
    assert engine.synthesize("tata") is None and engine._piper_proc is None


def test_voxa_nie_zawiera_pipera():
    for p in [ROOT / "main.py", *(ROOT / "voxa").rglob("*.py")]:
        assert not re.search(r"^\s*(import|from) (piper|onnxruntime)", p.read_text(encoding="utf-8"), re.M), p
    spec = (ROOT / "VoxaKids.spec").read_text(encoding="utf-8")
    assert "piper" in spec.split("excludes = [")[1].split("]")[0]
    assert "piper" not in spec.split("for pkg in (")[1].split("):")[0]


def test_glosy_z_wolna_licencja():
    names = {c: m["voice"] for c, m in lang_packs.LANGUAGE_MODULES.items()}
    assert names == {"pl": "pl_PL-gosia-medium", "en": "en_US-ljspeech-medium", "ru": "ru_RU-denis-medium", "zh": ""}
    for code in ("en", "ru", "zh"):
        assert (i18n.lang_meta(code).get("voice") or "") == names[code]
    assert lang_packs.download_language_module("zh")["files"] == []


def test_teksty_licencji_w_7_jezykach():
    for lang in ("de", "en", "es", "pl", "pt", "ru", "zh"):
        lic = {"en": "LICENSE", "pl": "LICENCJA.txt"}.get(lang, f"LICENSE_{lang}.txt")
        text = (ROOT / lic).read_text(encoding="utf-8")
        assert len(re.findall(r"^\d+\. ", text, re.M)) == 12 and "LGPL" in text and "contact@aquariuscodex.com" in text
        tp = "THIRD_PARTY_LICENSES.txt" if lang == "en" else f"THIRD_PARTY_LICENSES_{lang}.txt"
        listed = (ROOT / tp).read_text(encoding="utf-8")
        assert "piper1-gpl/tree/v1.9.0" in listed
        for name in re.findall(r"licenses/([\w.-]+\.txt)", listed):
            assert (ROOT / "licenses" / name).is_file(), name
