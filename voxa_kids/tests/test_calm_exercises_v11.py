"""v1.1: ćwiczenia wyciszające bez mikrofonu (calm_breath, calm_one_thing).

Sprawdzamy to, co jest dla nich najważniejsze:
- są zarejestrowane i opisane (bez tego ekran pokazałby pusty tytuł),
- są dostępne ZAWSZE, także gdy gry głosowe są zablokowane zaleceniem lekarza,
- działają bez strumienia dźwięku (tick z pustym VoiceState),
- nie mówią „Brawo!” po nagrodzie — to ćwiczenie wyciszające, nie konkurs.
"""
import pytest

from voxa.config import game_allowed, is_calm_exercise
from voxa.modules.biofeedback.analyzer import VoiceState
from voxa.modules.biofeedback.catalog import CALM_CLASSES, GAME_CLASSES, GAMES, help_html

CALM_KEYS = ("calm_breath", "calm_one_thing")


def test_calm_keys_registered_everywhere():
    for k in CALM_KEYS:
        assert k in CALM_CLASSES
        assert k in GAME_CLASSES
        assert k in GAMES
        assert GAMES[k][0] and GAMES[k][1]


def test_help_html_explains_no_microphone():
    for k in CALM_KEYS:
        html = help_html(k)
        assert "Jak grać" in html
        assert "mikrofonu" in html


def test_calm_always_allowed_when_voice_blocked():
    blocked = {"voice_games": 0, "profile": "spokojny"}
    for k in CALM_KEYS:
        assert is_calm_exercise(k)
        assert game_allowed(blocked, k) is True
    assert game_allowed(blocked, "balloon") is False


@pytest.fixture
def calm_games(qapp):
    settings = {"sleep_pet": "bear", "breath_pace": "kid",
                "calm_breath_need": 3, "calm_one_need": 2}
    out = {}
    for key, cls in CALM_CLASSES.items():
        g = cls(settings, False, True)
        g.bind({"db": None, "child": None, "speaker": None, "mic": None})
        out[key] = g
    return out


def test_calm_games_have_no_praise(calm_games):
    for g in calm_games.values():
        assert g.praise_ok is False


def test_calm_breath_counts_cycles_without_microphone(calm_games):
    g = calm_games["calm_breath"]
    st = VoiceState()
    for _ in range(70):          # 7 s: jeden pełny cykl (wdech 2 s + wydech 4 s)
        g.tick(st, 0.1)
    assert g.done >= 1


def test_calm_breath_restarts_round_after_need(calm_games):
    g = calm_games["calm_breath"]
    st = VoiceState()
    for _ in range(190):         # 3 cykle przy calm_breath_need=3 + zapas na błędy zmiennoprzecinkowe
        g.tick(st, 0.1)
    assert g.rest > 0
    assert g.done == 0


def test_calm_one_thing_advances_and_restarts(calm_games):
    g = calm_games["calm_one_thing"]
    st = VoiceState()
    for _ in range(160):         # 2 rzeczy × 7,5 s (pojawienie + zatrzymanie + znikanie)
        g.tick(st, 0.1)
    assert g.rest > 0


def test_calm_one_thing_falls_back_without_dictionary(calm_games):
    g = calm_games["calm_one_thing"]
    assert len(g.items) >= 2     # pusty słownik dziecka → spokojny zbiór zapasowy


def test_calm_games_render_without_crash(calm_games):
    for g in calm_games.values():
        g.resize(400, 300)
        assert not g.grab().isNull()
