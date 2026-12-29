"""v0.9: wersje językowe (osobne pliki lang/*.json)."""
import json
import os
import random
import sys

import pytest

from voxa import i18n
from voxa.modules.reading import data

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture
def lang():
    yield i18n.set_language
    i18n.set_language("pl")


def test_available_and_fallback(lang):
    av = i18n.available()
    assert {"pl", "en", "ru", "zh"} <= set(av)
    assert lang("xx") == "pl" and i18n.tr("Anuluj") == "Anuluj"


def test_translate_and_format(lang):
    lang("en")
    assert i18n.tr("Anuluj") == "Cancel"
    assert i18n.tr("Cześć, {name}. Teraz ćwiczymy.", name="Ola") == "Hello, Ola. Now we practise."
    assert i18n.tr("tekst bez tłumaczenia") == "tekst bez tłumaczenia"


def test_every_language_file_is_complete():
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    import i18n_keys
    keys = [k for k in i18n_keys.all_keys() if any(c.isalpha() for c in k)]
    for code in ("en", "ru", "zh"):
        d = json.load(open(os.path.join(ROOT, "lang", f"{code}.json"), encoding="utf-8"))
        missing = [k for k in keys if k not in d["ui"]]
        assert not missing, (code, missing[:5])
        for k, v in d["ui"].items():   # te same pola {nazwa} co w oryginale
            assert sorted(__import__("re").findall(r"\{\w*\}", k)) == sorted(__import__("re").findall(r"\{\w*\}", v)), (code, k)


@pytest.mark.parametrize("code", ["en", "ru", "zh"])
def test_reading_content(lang, code):
    lang(code)
    pk = data.pack()
    modes = data.available_modes(pk)
    if code == "zh":
        assert "alphabet" not in modes and "read_word" in modes
    else:
        assert len(pk["alphabet"]) in (26, 33) and "alphabet" in modes
    for m in modes:
        assert data.make_trials(m, {"letters": "all", "trials": 6, "choices": 3}, random.Random(1))
    for m in ("alphabet", "find_letter", "first_letter"):
        if m not in modes:
            assert data.make_trials(m, {}, random.Random(1)) == []


def test_voice_meta(lang):
    assert i18n.lang_meta("en")["voice"].startswith("en_")
    assert i18n.lang_meta("pl")["code"] == "pl"
