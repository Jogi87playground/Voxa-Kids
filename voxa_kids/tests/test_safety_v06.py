"""v0.6: bezpiecznik migania – żadna gra ani ekran Trybu Dziecka nie miga szybciej niż 3 razy na sekundę."""
import numpy as np
import pytest

from voxa.modules.biofeedback.analyzer import VoiceState
from voxa.safety import frames_safe, max_flashes_per_second

FPS = 30
SECONDS = 6


def test_detector_catches_strobe_and_passes_slow_blink():
    strobe = [0.1 if (i // 2) % 2 else 0.9 for i in range(FPS * 2)]   # 7,5 Hz
    assert max_flashes_per_second(strobe, FPS) > 3
    slow = [0.1 if (i // 15) % 2 else 0.9 for i in range(FPS * 4)]    # 1 Hz
    assert max_flashes_per_second(slow, FPS) <= 3
    small = [0.50 + (0.03 if i % 2 else 0) for i in range(FPS * 2)]    # drobne drganie < 10 %
    assert max_flashes_per_second(small, FPS) == 0


def _qimage_rgb(img):
    from PySide6.QtGui import QImage
    img = img.convertToFormat(QImage.Format_RGB888)
    w, h, bpl = img.width(), img.height(), img.bytesPerLine()
    buf = np.frombuffer(img.constBits(), dtype=np.uint8, count=bpl * h).reshape(h, bpl)
    return buf[:, :w * 3].reshape(h, w, 3).copy()


def _state(i):
    """Na zmianę: głos rosnący, cisza, syk, dmuchanie – tak, żeby gry dawały nagrody i iskierki."""
    phase = (i // 20) % 4
    if phase == 1:
        return VoiceState(level=0.0, active=False, kind="", f0=0.0, pitch=0.0, events=[])
    kind = {0: "voice", 2: "hiss", 3: "blow"}[phase]
    return VoiceState(level=0.45, active=True, kind=kind, f0=300.0, pitch=0.3 + (i % 20) * 0.03, events=[])


@pytest.mark.parametrize("low_stim", [False, True])
def test_games_do_not_flash(qapp, low_stim):
    from voxa.modules.biofeedback.catalog import GAME_CLASSES
    from voxa.modules.biofeedback.screen import DEFAULT_BIO
    bad = {}
    for key, cls in GAME_CLASSES.items():
        s = dict(DEFAULT_BIO, balloon_goal_s=0.5, wake_need_s=0.3, snake_need_s=0.5, blow_need_s=0.5,
                 mouse_need_s=0.5, train_need_s=0.5, train_wait_s=0.5, fog_need_s=0.5)
        g = cls(s, low_stim, True)
        g.resize(360, 240)
        try:
            g.bind({})
        except Exception:
            pass
        frames = []
        for i in range(FPS * SECONDS):
            try:
                g.tick(_state(i), 1.0 / FPS)
            except Exception:
                pass
            frames.append(_qimage_rgb(g.grab().toImage()))
        ok, worst = frames_safe(frames, FPS)
        if not ok:
            bad[key] = worst
    assert not bad, f"gry migają szybciej niż 3×/s: {bad}"
