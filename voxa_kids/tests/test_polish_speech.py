"""Lektor mówi poprawną polszczyzną: liczebnik + rzeczownik, godziny, kwoty, bez czytania emoji."""
import random
import re

import pytest

from voxa import i18n, polish
from voxa.modules.lifeskills import data as life
from voxa.modules.logic import data as logic
from voxa.modules.math import data as math_data
from voxa.modules.tracing import data as tracing
from voxa.vocabulary import iter_vocab


class FakeSpeaker:
    """Zapisuje teksty zamiast je czytać."""

    def __init__(self):
        self.said = []
        self.busy = False
        self.player = type("P", (), {"stop": lambda s: None, "busy": False})()

    def speak_text(self, text, rate=1.0):
        self.said.append(text)

    def speak_cards(self, cards, rate=1.0, prefer_caregiver=True, gap_ms=180):
        self.said.append(" ".join(c["label"] for c in cards))


@pytest.fixture(autouse=True)
def _polish():
    i18n.set_language("pl")
    yield
    i18n.set_language("pl")


@pytest.mark.parametrize("n, noun, expected", [
    (1, polish.TULIP, "jeden tulipan"), (2, polish.TULIP, "dwa tulipany"), (4, polish.TULIP, "cztery tulipany"),
    (5, polish.TULIP, "pięć tulipanów"), (12, polish.TULIP, "dwanaście tulipanów"),
    (22, polish.TULIP, "dwadzieścia dwa tulipany"), (21, polish.TULIP, "dwadzieścia jeden tulipanów"),
    (1, polish.APPLE, "jedno jabłko"), (3, polish.APPLE, "trzy jabłka"), (6, polish.APPLE, "sześć jabłek"),
    (1, polish.BALL, "jedna piłka"), (2, polish.BALL, "dwie piłki"), (32, polish.BALL, "trzydzieści dwie piłki"),
    (112, polish.BALL, "sto dwanaście piłek"), (0, polish.FISH, "zero rybek"),
    (1, polish.ZLOTY, "jeden złoty"), (2, polish.ZLOTY, "dwa złote"), (14, polish.ZLOTY, "czternaście złotych"),
])
def test_count(n, noun, expected):
    assert polish.count(n, noun) == expected


def test_cases_with_one():
    assert polish.count_acc(1, polish.STRAWBERRY) == "jedną truskawkę"
    assert polish.count_acc(1, polish.BUTTERFLY) == "jednego motyla"
    assert polish.count_acc(1, polish.TULIP) == "jeden tulipan"
    assert polish.count_each(1, polish.APPLE) == "po jednym jabłku"
    assert polish.count_each(1, polish.FISH) == "po jednej rybce"
    assert polish.count_each(5, polish.STAR) == "po pięć gwiazdek"


def test_large_numbers():
    assert polish.number(200) == "dwieście"
    assert polish.number(1000) == "tysiąc"
    assert polish.number(2345, "f") == "dwa tysiące trzysta czterdzieści pięć"


def test_clock_and_duration():
    assert polish.clock(8, 30) == "ósma trzydzieści"
    assert polish.clock(8, 0, accusative=True) == "ósmą"
    assert polish.clock(22, 15, accusative=True) == "dwudziestą drugą piętnaście"
    assert polish.duration_acc(1, 30) == "jedną godzinę i trzydzieści minut"
    assert polish.duration_acc(2, 0) == "dwie godziny"


def test_story_sentences():
    say = lambda *a: math_data._story_pl(*a)[1]
    assert say("add", 2, 5, "🌷") == ("Na stole leżą dwa tulipany, a obok dokładamy jeszcze pięć tulipanów. "
                                     "Ile jest razem?")
    assert say("add", 1, 1, "🍎").startswith("Na stole leży jedno jabłko, a obok dokładamy jeszcze jedno jabłko.")
    assert say("sub", 5, 1, "🦋").startswith("W koszyku było pięć motyli. Zabieramy jednego motyla.")
    assert say("mul", 5, 2, "⚽").startswith("Mamy pięć pudełek, a w każdym pudełku po dwie piłki.")
    assert say("div", 6, 3, "🐟").startswith("Rozdziel po równo sześć rybek na trzy talerzyki.")


@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
def test_generated_stories_have_no_digits_or_emoji(level):
    for seed in range(30):
        for t in math_data.make_trials("story", {"level": level, "trials": 12}, random.Random(seed)):
            say = t["story_say"]
            assert not re.search(r"\d", say) and polish.strip_emoji(say) == say, say
            assert t["emoji"] in t["story"] and str(t["a"]) in t["story"]


def test_other_languages_keep_translated_story():
    i18n.set_language("en")
    t = math_data.make_trials("story", {"level": 2, "trials": 1}, random.Random(1))[0]
    assert t["story_say"] == t["story"] and "Na stole" not in t["story"]


def test_every_counted_picture_has_a_noun():
    assert {e for _, e in math_data.COUNT_ITEMS} <= set(polish.EMOJI_NOUNS)
    assert {n for n, _, _, _ in life.SHOP_PRODUCTS} <= set(polish.ACCUSATIVE)
    asked = {w for a in logic.ANALOGIES for w in (a[1][1], a[2][1])}
    assert asked <= set(polish.GENITIVE)
    assert polish.PLURAL_LABELS - {"okulary"} <= {label for _, _, label, _, _ in iter_vocab()}


def test_digit_captions():
    say = {d: tracing.digit_say(d) for d, _, _ in tracing.DIGIT_ITEMS}
    assert say["1"] == "jedno jabłko" and say["2"] == "dwa kotki" and say["5"] == "pięć piłek"
    for d, desc, _ in tracing.DIGIT_ITEMS:      # to samo słowo na ekranie i u lektora
        assert desc.split()[-1] == say[d].split()[-1]


def test_strip_emoji():
    assert polish.strip_emoji("🌅 Rano") == "Rano"
    assert polish.strip_emoji("Brawo! ☀️ Południe") == "Brawo! Południe"
    assert polish.strip_emoji("⭐") == "⭐"
    assert polish.strip_emoji("Ile to jest: 2 dodać 3?") == "Ile to jest: 2 dodać 3?"


@pytest.mark.parametrize("mode", list(life.MODES))
@pytest.mark.parametrize("level", [1, 3, 5])
def test_lifeskills_screen_speech(qapp, db, mode, level):
    from voxa.modules.lifeskills.screen import LifeSkillsScreen
    sp = FakeSpeaker()
    scr = LifeSkillsScreen(db, sp)
    scr.child, scr.mode = dict(db.list_children()[0], praise=1), mode
    scr.cfg, scr.pace = dict(life.DEFAULT_LIFE, level=level), {"pre_ms": 0, "post_ms": 0}
    for i, t in enumerate(life.make_trials(mode, dict(scr.cfg, trials=10), random.Random(level))):
        scr.trials, scr.idx, scr.results, scr._wrong = [t], 0, [], 0
        scr.say_prompt()
        scr._correct("x")
        scr._wait.cancel()
    assert len(sp.said) == 20
    for text in sp.said:
        text = polish.strip_emoji(text)
        assert not re.search(r"\d|zł\b|godz\.", text), text
    scr.close()


def test_plural_question(qapp, db):
    from voxa.modules.comprehension.screen import ComprehensionScreen
    scr = ComprehensionScreen(db, FakeSpeaker())
    scr.mode, scr.cfg = "show", {"prompt": "where"}
    assert scr._prompt_text("buty") == "Gdzie są buty?"
    assert scr._prompt_text("piłka") == "Gdzie jest piłka?"
    scr.close()
