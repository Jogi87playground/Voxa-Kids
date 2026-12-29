"""v1.1: dostęp do ćwiczeń wyciszających.

Blokada mikrofonu (np. zalecenie neurologa przy padaczce) nie może odbierać dziecku
jedynej dostępnej formy pracy – ćwiczenia wyciszające są dostępne zawsze.
"""
import pytest

from voxa.config import ALWAYS_ALLOWED, CALM_PREFIX, game_allowed, is_calm_exercise

BLOCKED = {"voice_games": 0, "profile": "spokojny"}
ALLOWED = {"voice_games": 1, "profile": "asd"}


def test_sleep_is_always_allowed():
    assert game_allowed(BLOCKED, "sleep") is True


@pytest.mark.parametrize("key", ["calm_breath", "calm_one_thing", "calm_crisis", "calm_senses"])
def test_calm_exercises_bypass_mic_block(key):
    assert game_allowed(BLOCKED, key) is True


@pytest.mark.parametrize("key", ["balloon", "frog", "plane", "snake", "rainbow", "woodpecker"])
def test_voice_games_stay_blocked(key):
    assert game_allowed(BLOCKED, key) is False


@pytest.mark.parametrize("key", ["balloon", "frog", "sleep", "calm_breath"])
def test_nothing_is_blocked_when_mic_allowed(key):
    assert game_allowed(ALLOWED, key) is True


def test_is_calm_exercise_survives_garbage():
    assert is_calm_exercise(None) is False
    assert is_calm_exercise("") is False
    assert is_calm_exercise("sleep") is True
    assert is_calm_exercise("calm_breath") is True


def test_every_calm_key_is_a_real_calm_exercise():
    """Klucz „calm_*” w katalogu musi odpowiadać prawdziwemu ćwiczeniu wyciszającemu.

    Prefiks omija blokadę mikrofonu, więc nie może trafić na klucz przypadkowy: każdy taki
    klucz musi być zarejestrowany w CALM_CLASSES (i odwrotnie – każde ćwiczenie wyciszające
    musi mieć klucz z tym prefiksem).
    """
    from voxa.modules.biofeedback.catalog import CALM_CLASSES, GAMES
    calm_keys = {k for k in GAMES if str(k).startswith(CALM_PREFIX)}
    assert calm_keys, "brak ćwiczeń wyciszających w katalogu"
    assert calm_keys == set(CALM_CLASSES)


def test_calm_keys_are_not_silently_blocked_by_profile():
    """Każdy profil (także „spokojny” z voice_games=False) wpuszcza ćwiczenie wyciszające."""
    from voxa.config import PROFILES
    for name, p in PROFILES.items():
        child = {"voice_games": int(p.get("voice_games", True)), "profile": name}
        assert game_allowed(child, "calm_breath") is True, name
