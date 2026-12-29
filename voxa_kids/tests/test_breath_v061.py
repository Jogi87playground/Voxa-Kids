"""v0.6.1: Usypianie zwierzaka – gra oddechowa (krótki wdech, długi wydech)."""
import pytest

from voxa.config import game_allowed
from voxa.modules.biofeedback.analyzer import VoiceState


def st(kind="", level=0.3):
    active = bool(kind)
    return VoiceState(level=level if active else 0.0, active=active, kind=kind, events=[])


def breathe(g, inhale, exhale, dt=0.05, kind="blow"):
    for _ in range(int(round(inhale / dt))):
        g.tick(st(), dt)
    for _ in range(int(round(exhale / dt))):
        g.tick(st(kind), dt)
    for _ in range(int(round(0.4 / dt))):      # koniec wydechu
        g.tick(st(), dt)


@pytest.fixture
def game(qapp):
    from voxa.modules.biofeedback.catalog import GAME_CLASSES
    from voxa.modules.biofeedback.screen import DEFAULT_BIO
    s = dict(DEFAULT_BIO, breath_pace="kid", breath_need=4)   # wdech 2 s, wydech 4 s
    g = GAME_CLASSES["sleep"](s, True, False)
    g.resize(400, 300)
    return g


def test_calm_breathing_puts_pet_to_sleep(game):
    for _ in range(4):
        breathe(game, 1.6, 3.6)
    assert game.rewards == 1 and game.sleep == 1.0 and game.rest > 0
    assert game.praise_ok is False           # bez „Brawo!”, zwierzątko śpi


def test_short_or_fast_breaths_do_not_count(game):
    for _ in range(6):
        breathe(game, 1.6, 1.0)              # za krótki wydech
    assert game.good == 0 and game.last_result == "short"
    breathe(game, 1.6, 3.6)
    breathe(game, 0.1, 3.6)                  # prawie bez wdechu: za szybko
    assert game.last_result == "fast" and game.good == 1


def test_voice_gently_stirs_pet(game):
    for _ in range(3):
        breathe(game, 1.6, 3.6)
    before = game.sleep
    game.tick(st("voice", 0.5), 0.05)
    assert game.sleep < before and game.stir == 1.0 and game.last_result == "loud"
    game.tick(st("blow", 0.9), 0.05)         # bardzo głośny wydech też budzi
    assert game.rewards == 0


def test_breath_game_allowed_regardless_of_profile():
    blocked = {"voice_games": 0}
    # Usypianie misia jest dozwolone bez względu na profil i blokadę gier głosowych
    assert game_allowed(blocked, "sleep")
    assert not game_allowed(blocked, "balloon")
    assert game_allowed({"profile": "spokojny", "voice_games": 0}, "sleep")
    assert game_allowed({"profile": "asd", "voice_games": 1}, "sleep")
    assert game_allowed({"voice_games": 1}, "balloon")


def test_pet_sleep_animation_is_flash_safe(qapp, game):
    from test_safety_v06 import FPS, _qimage_rgb
    from voxa.safety import frames_safe
    frames = []
    seq = ([st()] * 40 + [st("blow")] * 110 + [st()] * 12) * 4 + [st("voice", 0.6)] * 10 + [st()] * 120
    for s in seq:
        game.tick(s, 1.0 / FPS)
        frames.append(_qimage_rgb(game.grab().toImage()))
    assert game.rewards == 1
    ok, worst = frames_safe(frames, FPS)
    assert ok, worst


# ---------------- v0.6.2 ----------------
def quiet(db_over_noise):
    return VoiceState(level=0.0, active=False, kind="", db=-60.0 + db_over_noise, noise_db=-60.0, events=[])


def test_nose_mode_hears_quiet_nasal_exhale(qapp):
    from voxa.modules.biofeedback.catalog import GAME_CLASSES
    from voxa.modules.biofeedback.screen import DEFAULT_BIO
    for mode, expect in (("nose", 1), ("mouth", 0)):
        g = GAME_CLASSES["sleep"](dict(DEFAULT_BIO, breath_need=2, breath_mode=mode), True, False)
        g.resize(400, 300)
        for _ in range(2):
            for _ in range(32):
                g.tick(quiet(0), 0.05)          # wdech: cisza
            for _ in range(72):
                g.tick(quiet(6), 0.05)          # cichy wydech nosem: 6 dB ponad tłem, poniżej progu gier
            for _ in range(12):
                g.tick(quiet(0), 0.05)
        assert g.rewards == expect, mode


def test_wheel_does_not_change_unfocused_fields(qapp):
    from PySide6.QtCore import QPoint, QPointF, Qt
    from PySide6.QtGui import QWheelEvent
    from PySide6.QtWidgets import QApplication, QComboBox, QScrollArea, QSpinBox, QVBoxLayout, QWidget
    from voxa.ui import wheel_guard
    wheel_guard.install(qapp)
    host = QWidget()
    lay = QVBoxLayout(host)
    spin, combo = QSpinBox(), QComboBox()
    spin.setValue(5)
    combo.addItems(["a", "b", "c"])
    lay.addWidget(spin)
    lay.addWidget(combo)
    sa = QScrollArea()
    sa.setWidget(host)
    sa.show()
    QApplication.processEvents()

    def wheel(w):
        ev = QWheelEvent(QPointF(5, 5), QPointF(5, 5), QPoint(0, 0), QPoint(0, -120), Qt.NoButton,
                         Qt.NoModifier, Qt.NoScrollPhase, False)
        QApplication.sendEvent(w, ev)

    spin.clearFocus()
    combo.clearFocus()
    QApplication.processEvents()
    assert not spin.hasFocus()
    wheel(spin)
    wheel(combo)
    assert spin.value() == 5 and combo.currentIndex() == 0
    assert spin.focusPolicy() != Qt.WheelFocus
    spin.setFocus()
    QApplication.processEvents()
    if spin.hasFocus():                          # offscreen: fokus bywa niedostępny bez aktywnego okna
        wheel(spin)
        assert spin.value() != 5
    sa.close()
