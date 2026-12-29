"""VoiceAnalyzer na nagranych próbkach: cisza, szum tła, mowa dziecięca, syk, dmuchanie.

Próbki syntetyczne są w tests/fixtures/audio (generator: make_samples.py).
Prawdziwe nagrania z tests/fixtures/audio/real są testowane tak samo, jeśli ktoś je tam doda.
"""
import glob
import os
from collections import Counter

import numpy as np
import pytest

from voxa.audio import read_wav
from voxa.modules.biofeedback.analyzer import (FRAME, SR, VoiceAnalyzer, estimate_f0,
                                               zero_crossing_rate)

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "audio")


def load(path):
    data, sr = read_wav(path)
    x = data.astype(np.float32)
    if x.ndim > 1:
        x = x.mean(axis=1)
    x /= {np.dtype("int16"): 32768.0, np.dtype("int32"): 2 ** 31, np.dtype("uint8"): 128.0}.get(data.dtype, 1.0)
    if data.dtype == np.uint8:
        x -= 1.0
    if sr != SR:  # proste przepróbkowanie liniowe (wystarcza do testów)
        t = np.arange(0, len(x) / sr, 1 / SR)
        x = np.interp(t, np.arange(len(x)) / sr, x).astype(np.float32)
    return x


def run(path, sensitivity=10.0):
    x = load(path)
    an = VoiceAnalyzer(sensitivity_db=sensitivity)
    an.start_calibration(1.5)
    kinds, f0s, onsets = Counter(), [], 0
    for i in range(0, len(x) - FRAME + 1, FRAME):
        an.process(x[i:i + FRAME])
        if an.active and an.kind:
            kinds[an.kind] += 1
        if an.f0:
            f0s.append(an.f0)
        onsets += sum(1 for e in an.snapshot().events if e[0] == "onset")
    # domknięcie ostatniego dźwięku ciszą
    for _ in range(10):
        an.process(np.zeros(FRAME, dtype=np.float32))
    return an, kinds, f0s


def sample(name):
    return os.path.join(HERE, name)


# ------------------------------------------------------------------ próbki syntetyczne
def test_silence_gives_nothing():
    an, kinds, _ = run(sample("cisza.wav"))
    assert an.stats["sounds"] == 0 and an.stats["onsets"] == 0 and not kinds


def test_constant_background_noise_is_calibrated_away():
    an, kinds, _ = run(sample("szum_wentylator.wav"))
    assert an.stats["sounds"] == 0
    assert -50 < an.noise_db < -40


def test_child_syllables_pa_pa_pa():
    an, kinds, f0s = run(sample("mowa_pa_pa_pa.wav"))
    assert an.stats["sounds"] == 4
    assert an.stats["onsets"] == 4
    assert kinds.most_common(1)[0][0] == "voice"
    assert 260 < np.median(f0s) < 330          # F0 dziecka ok. 300 Hz
    assert 0.15 < an.summary()["mean_s"] < 0.4


def test_long_phonation_aaa():
    an, kinds, f0s = run(sample("mowa_aaa.wav"))
    assert an.stats["sounds"] == 1
    assert 1.7 < an.stats["longest_s"] < 2.3
    assert kinds["voice"] > 0.9 * sum(kinds.values())
    assert abs(an.summary()["f0_mean"] - 300) < 15


def test_rising_pitch_uuu_for_plane_game():
    an, kinds, f0s = run(sample("mowa_uuu_wznoszace.wav"))
    q = len(f0s) // 4
    assert np.median(f0s[:q]) < np.median(f0s[-q:]) * 0.75   # wyraźnie w górę
    assert 200 < min(f0s) and max(f0s) < 500
    an.pitch_range = (220, 440)
    assert an.pitch_of(220) == 0.0 and an.pitch_of(440) == 1.0 and 0.45 < an.pitch_of(311) < 0.55


def test_hiss_is_not_voice():
    an, kinds, f0s = run(sample("syk_sss.wav"))
    assert kinds.most_common(1)[0][0] == "hiss"
    assert not f0s
    assert an.stats["voice_s"] == 0


def test_blowing_is_clean_exhalation():
    an, kinds, f0s = run(sample("dmuchanie.wav"))
    assert kinds.most_common(1)[0][0] == "blow"
    assert an.stats["voice_s"] == 0


# ------------------------------------------------------------------ funkcje DSP
@pytest.mark.parametrize("f0", [110, 220, 300, 450, 700])
def test_estimate_f0_pure_harmonic(f0):
    t = np.arange(640) / SR
    x = sum(np.sin(2 * np.pi * f0 * k * t) / k for k in range(1, 6))
    est, voicing = estimate_f0(x)
    assert abs(est - f0) / f0 < 0.02 and voicing > 0.9


def test_estimate_f0_rejects_noise():
    rng = np.random.default_rng(1)
    _, voicing = estimate_f0(rng.standard_normal(640))
    assert voicing < 0.55


def test_zcr_ranges():
    t = np.arange(FRAME) / SR
    assert zero_crossing_rate(np.sin(2 * np.pi * 200 * t)) < 0.05
    assert zero_crossing_rate(np.sin(2 * np.pi * 6000 * t)) > 0.6


# ------------------------------------------------------------------ prawdziwe nagrania (opcjonalne)
REAL = sorted(glob.glob(os.path.join(HERE, "real", "*.wav")))


@pytest.mark.skipif(not REAL, reason="brak prawdziwych nagrań w tests/fixtures/audio/real")
@pytest.mark.parametrize("path", REAL, ids=[os.path.basename(p) for p in REAL])
def test_real_recordings(path):
    name = os.path.basename(path).lower()
    an, kinds, f0s = run(path)
    if name.startswith(("cisza", "szum")):
        assert an.stats["sounds"] == 0
    elif name.startswith("mowa"):
        assert an.stats["sounds"] >= 1
        assert kinds.most_common(1)[0][0] == "voice"
        assert 150 < np.median(f0s) < 700
    elif name.startswith("syk"):
        assert kinds.most_common(1)[0][0] == "hiss"
    elif name.startswith("dmuchanie"):
        assert kinds.most_common(1)[0][0] == "blow"
