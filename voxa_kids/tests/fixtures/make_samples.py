"""Generuje próbki WAV (16 kHz, mono) do testów VoiceAnalyzer.

To są próbki SYNTETYCZNE, odtwarzalne (stałe ziarno losowania):
  cisza.wav           – cisza cyfrowa + szum wzmacniacza ok. -75 dBFS
  szum_wentylator.wav – stały szum tła (różowy, ok. -45 dBFS), jak laptop/wentylator
  mowa_pa_pa_pa.wav   – 4 sylaby „pa” głosem dziecka (F0 ok. 300 Hz, formanty /a/ dziecka)
  mowa_aaa.wav        – długie „aaaa” 2 s (fonacja)
  mowa_uuu_wznoszace.wav – „uuuu” z F0 rosnącym 220 → 440 Hz (gra „samolot”)
  syk_sss.wav         – „sssss” 1,5 s (szum 4–8 kHz)
  dmuchanie.wav       – dmuchnięcie w mikrofon 1,5 s (szum niskoczęstotliwościowy)

Prawdziwe nagrania można dołożyć do tests/fixtures/audio/real/ (patrz README w tym folderze).
Uruchomienie:  python tests/fixtures/make_samples.py
"""
import os
import sys
import wave

import numpy as np

SR = 16000
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "audio")
rng = np.random.default_rng(20261210)


def write(name, x):
    os.makedirs(OUT, exist_ok=True)
    x = np.clip(x, -1, 1)
    with wave.open(os.path.join(OUT, name), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def db(x, level_db):
    rms = np.sqrt(np.mean(x ** 2)) + 1e-12
    return x / rms * 10 ** (level_db / 20)


def pink(n):
    w = rng.standard_normal(n)
    f = np.fft.rfft(w)
    k = np.arange(len(f))
    k[0] = 1
    return np.fft.irfft(f / np.sqrt(k), n)


def resonator(x, freq, bw):
    """Rezonator 2. rzędu (formant)."""
    r = np.exp(-np.pi * bw / SR)
    a1, a2 = -2 * r * np.cos(2 * np.pi * freq / SR), r * r
    y = np.zeros_like(x)
    y1 = y2 = 0.0
    g = 1 - r
    for i in range(len(x)):
        y0 = g * x[i] - a1 * y1 - a2 * y2
        y[i] = y0
        y2, y1 = y1, y0
    return y


def glottal(f0_track):
    """Ciąg impulsów krtaniowych o zmiennej F0 (z lekkim jitterem)."""
    phase = np.cumsum(f0_track * (1 + 0.004 * rng.standard_normal(len(f0_track))) / SR)
    saw = phase % 1.0
    return (np.diff(np.concatenate(([0], (saw < 0.4) * np.sin(np.pi * saw / 0.4) ** 2))))


def vowel(f0_track, formants):
    src = glottal(f0_track)
    y = sum(resonator(src, f, bw) * g for f, bw, g in formants)
    return y


A_CHILD = [(1100, 120, 1.0), (1750, 150, 0.6), (3400, 250, 0.25)]   # /a/ dziecka
U_CHILD = [(450, 80, 1.0), (1000, 120, 0.4), (3200, 250, 0.1)]       # /u/ dziecka


def env(n, attack=0.03, release=0.06):
    e = np.ones(n)
    a, r = int(attack * SR), int(release * SR)
    e[:a] = np.linspace(0, 1, a)
    e[-r:] = np.linspace(1, 0, r)
    return e


def room(n):
    return db(pink(n), -62)


def main():
    write("cisza.wav", db(rng.standard_normal(SR * 3), -75))
    write("szum_wentylator.wav", db(pink(SR * 3), -45))

    # „pa-pa-pa-pa”: 0,25 s sylaby, 0,3 s przerwy, burst „p” na początku
    x = room(int(SR * 4.2))
    t0 = int(SR * 1.6)   # najpierw 1,6 s tła na kalibrację
    for k in range(4):
        n = int(SR * 0.25)
        f0 = np.linspace(310, 280, n)
        s = vowel(f0, A_CHILD)
        s = db(s, -20) * env(n)
        burst = db(rng.standard_normal(int(SR * 0.012)), -24)
        start = t0 + k * int(SR * 0.55)
        x[start:start + burst.size] += burst
        x[start + burst.size:start + burst.size + n] += s
    write("mowa_pa_pa_pa.wav", x)

    x = room(int(SR * 4.0))
    n = int(SR * 2.0)
    f0 = 300 + 8 * np.sin(2 * np.pi * 4 * np.arange(n) / SR)
    x[int(SR * 1.6):int(SR * 1.6) + n] += db(vowel(f0, A_CHILD), -18) * env(n)
    write("mowa_aaa.wav", x)

    x = room(int(SR * 4.2))
    n = int(SR * 2.2)
    f0 = 220 * 2 ** (np.arange(n) / n)            # oktawa w górę
    x[int(SR * 1.6):int(SR * 1.6) + n] += db(vowel(f0, U_CHILD), -20) * env(n)
    write("mowa_uuu_wznoszace.wav", x)

    x = room(int(SR * 3.4))
    n = int(SR * 1.5)
    hiss = np.fft.irfft(np.fft.rfft(rng.standard_normal(n)) *
                        ((np.fft.rfftfreq(n, 1 / SR) > 4000) & (np.fft.rfftfreq(n, 1 / SR) < 7800)), n)
    x[int(SR * 1.6):int(SR * 1.6) + n] += db(hiss, -24) * env(n, 0.05, 0.1)
    write("syk_sss.wav", x)

    x = room(int(SR * 3.4))
    n = int(SR * 1.5)
    freqs = np.fft.rfftfreq(n, 1 / SR)
    blow = np.fft.irfft(np.fft.rfft(rng.standard_normal(n)) / (1 + (freqs / 300) ** 2), n)
    blow *= 1 + 0.3 * np.sin(2 * np.pi * 7 * np.arange(n) / SR)   # turbulencje
    x[int(SR * 1.6):int(SR * 1.6) + n] += db(blow, -20) * env(n, 0.08, 0.15)
    write("dmuchanie.wav", x)
    print("Zapisano próbki w", OUT)


if __name__ == "__main__":
    sys.exit(main())
