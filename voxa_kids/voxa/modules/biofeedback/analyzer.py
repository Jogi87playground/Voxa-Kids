"""Analiza sygnału z mikrofonu w czasie rzeczywistym.

Nie oceniamy wymowy. Wykrywamy tylko:
  * czy jest dźwięk (głos, dmuchnięcie, stuknięcie) ponad szumem tła,
  * jak długo trwa (fonacja / wydech),
  * krótkie impulsy, czyli sylaby „PA-PA-PA”, „BUM” (zdarzenie 'onset'),
  * znormalizowaną głośność 0..1.

DSP v2 (tylko NumPy, bez nowych bibliotek):
  * F0 – częstotliwość podstawowa głosu metodą NSDF (McLeod), z miarą dźwięczności 0..1,
  * ZCR – Zero-Crossing Rate (odsetek zmian znaku w ramce),
  * rodzaj dźwięku: 'voice' (głos, dźwięczne), 'hiss' (syczące s/sz/f), 'blow' (czysty wydech).
    Reguła: wyraźna okresowość = głos; brak okresowości i wysoki ZCR = syk; brak okresowości
    i niski ZCR = dmuchanie. Krzyk jest głosem, więc nie liczy się jako „czysty wydech”.

Logika (`VoiceAnalyzer.process`) jest niezależna od mikrofonu, więc da się ją
testować na sztucznych danych. `MicStream` podaje do niej ramki z sounddevice.
"""
import threading
import time
from collections import deque
from dataclasses import dataclass, field

import numpy as np

try:
    import sounddevice as sd
except Exception:
    sd = None

SR = 16000
FRAME = 320  # 20 ms
F0_MIN, F0_MAX = 75.0, 900.0          # zakres F0 (dorośli i dzieci, także pisk)
VOICING_ON = 0.55                     # NSDF powyżej = dźwięk dźwięczny (okresowy)
ZCR_HISS = 0.30                       # ZCR powyżej (przy braku okresowości) = syk
KINDS = {"voice": "głos", "hiss": "syk", "blow": "wydech", "": "cisza"}


def zero_crossing_rate(x: np.ndarray) -> float:
    x = np.asarray(x, dtype=np.float32).ravel()
    if x.size < 2:
        return 0.0
    s = np.signbit(x - np.mean(x))
    return float(np.count_nonzero(s[1:] != s[:-1])) / (x.size - 1)


def estimate_f0(x: np.ndarray, sr: int = SR, fmin: float = F0_MIN, fmax: float = F0_MAX):
    """(f0 Hz albo 0.0, dźwięczność 0..1). NSDF McLeoda + interpolacja paraboliczna."""
    x = np.asarray(x, dtype=np.float64).ravel()
    n = x.size
    tau_min = max(2, int(sr / fmax))
    tau_max = min(n - 2, int(sr / fmin))
    if n < 64 or tau_max <= tau_min:
        return 0.0, 0.0
    x = x - x.mean()
    energy = float(np.dot(x, x))
    if energy < 1e-10:
        return 0.0, 0.0
    size = 1 << int(np.ceil(np.log2(2 * n)))
    spec = np.fft.rfft(x, size)
    acf = np.fft.irfft(spec * np.conj(spec), size)[:tau_max + 2]
    cs = np.concatenate(([0.0], np.cumsum(x * x)))
    taus = np.arange(tau_max + 2)
    m = cs[n - taus] + (cs[n] - cs[taus])
    nsdf = np.where(m > 1e-12, 2.0 * acf / np.maximum(m, 1e-12), 0.0)
    # kluczowe maksima: po każdym przejściu przez zero w górę, najwyższy punkt do przejścia w dół
    seg = nsdf[:tau_max + 1]
    peaks = []
    i = 1
    while i < tau_max and seg[i] > 0:          # pomijamy główny listek wokół zera
        i += 1
    while i < tau_max:
        while i < tau_max and seg[i] <= 0:
            i += 1
        if i >= tau_max:
            break
        j = i
        best = i
        while j < tau_max and seg[j] > 0:
            if seg[j] > seg[best]:
                best = j
            j += 1
        if best >= tau_min:
            peaks.append(best)
        i = j
    if not peaks:
        return 0.0, 0.0
    top = max(seg[p] for p in peaks)
    tau = next(p for p in peaks if seg[p] >= 0.95 * top)
    a, b, c = nsdf[tau - 1], nsdf[tau], nsdf[tau + 1]
    den = a - 2 * b + c
    shift = 0.5 * (a - c) / den if abs(den) > 1e-12 else 0.0
    shift = max(-0.5, min(0.5, shift))
    return float(sr / (tau + shift)), float(max(0.0, min(1.0, b)))


@dataclass
class VoiceState:
    level: float = 0.0          # 0..1 względem progu i zakresu dynamiki
    db: float = -90.0
    active: bool = False        # jest dźwięk ponad progiem
    sustain: float = 0.0        # ile sekund trwa bieżący dźwięk
    noise_db: float = -60.0
    threshold_db: float = -50.0
    calibrating: bool = False
    events: list = field(default_factory=list)  # ('onset', t) / ('end', t, dur)
    # DSP v2
    f0: float = 0.0             # Hz; 0 = brak głosu dźwięcznego w tej chwili
    pitch: float = 0.0          # 0..1 w zakresie wysokości dziecka (ostatnia znana wartość)
    voicing: float = 0.0        # 0..1 okresowość sygnału
    zcr: float = 0.0
    kind: str = ""              # 'voice' | 'hiss' | 'blow' | '' (cisza)


class VoiceAnalyzer:
    def __init__(self, sensitivity_db: float = 10.0, frame_s: float = FRAME / SR,
                 pitch_range=(180.0, 500.0), sr: int = SR):
        self.frame_s = frame_s
        self.sr = sr
        self.pitch_range = pitch_range
        self._buf = np.zeros(0, dtype=np.float32)
        self._f0_hist = deque(maxlen=5)
        self._kind_hist = deque(maxlen=5)
        self.f0 = 0.0
        self.pitch = 0.0
        self.voicing = 0.0
        self.zcr = 0.0
        self.kind = ""
        self.sensitivity_db = sensitivity_db  # o ile dB ponad szum musi być dźwięk
        self.dynamic_db = 30.0                 # zakres od progu do „pełnej” głośności
        self.min_threshold_db = -58.0
        self.noise_db = -60.0
        self._cal = None
        self._cal_left = 0
        self.active = False
        self._sustain = 0.0
        self._silence = 0.0
        self._smooth_db = -90.0
        self._local_min = 0.0
        self._since_onset = 10.0
        self._events = []
        self._ring = None             # Papuga Echo: ostatnie sekundy dźwięku, tylko w RAM
        self.reset_stats()

    # ---------- statystyki sesji ----------
    def reset_stats(self):
        self.stats = {"onsets": 0, "sounds": 0, "voiced_s": 0.0, "longest_s": 0.0, "sum_dur_s": 0.0,
                      "voice_s": 0.0, "hiss_s": 0.0, "blow_s": 0.0, "f0_sum": 0.0, "f0_n": 0,
                      "f0_min": 0.0, "f0_max": 0.0}

    def summary(self) -> dict:
        """Statystyki sesji do dziennika i raportu."""
        st = self.stats
        out = {k: round(v, 2) if isinstance(v, float) else v for k, v in st.items()
               if k not in ("f0_sum", "f0_n", "sum_dur_s")}
        out["mean_s"] = round(st["sum_dur_s"] / st["sounds"], 2) if st["sounds"] else 0.0
        out["f0_mean"] = round(st["f0_sum"] / st["f0_n"], 1) if st["f0_n"] else 0.0
        return out

    def pitch_of(self, f0: float) -> float:
        lo, hi = self.pitch_range
        if f0 <= 0 or hi <= lo:
            return 0.0
        return float(min(1.0, max(0.0, np.log2(f0 / lo) / np.log2(hi / lo))))

    def _spectral(self, x, active):
        """F0, dźwięczność, ZCR i rodzaj dźwięku dla bieżącej ramki (okno 40 ms)."""
        self._buf = np.concatenate((self._buf, x))[-2 * len(x):] if len(x) else self._buf
        self.zcr = zero_crossing_rate(x)
        if not active:
            self.f0, self.voicing, self.kind = 0.0, 0.0, ""
            self._kind_hist.clear()
            return
        f0, v = estimate_f0(self._buf, self.sr)
        self.voicing = v
        if f0 and v >= VOICING_ON:
            self._f0_hist.append(f0)
            self.f0 = float(np.median(self._f0_hist))
            self.pitch = self.pitch_of(self.f0)
            raw = "voice"
        else:
            self.f0 = 0.0
            raw = "hiss" if self.zcr >= ZCR_HISS else "blow"
        self._kind_hist.append(raw)
        # większość z ostatnich ramek – bez migotania między „głos” i „syk”
        self.kind = max(set(self._kind_hist), key=list(self._kind_hist).count)

    # ---------- kalibracja ----------
    def start_calibration(self, seconds: float = 1.5):
        self._cal = []
        self._cal_left = int(seconds / self.frame_s)

    @property
    def calibrating(self):
        return self._cal is not None

    @property
    def threshold_db(self):
        return max(self.min_threshold_db, self.noise_db + self.sensitivity_db)

    # ---------- przetwarzanie ----------
    def process(self, frame: np.ndarray):
        x = np.asarray(frame, dtype=np.float32).ravel()
        rms = float(np.sqrt(np.mean(x * x))) if x.size else 0.0
        db = 20.0 * np.log10(rms + 1e-9)
        t = self.frame_s
        self._since_onset += t

        if self._cal is not None:
            self._buf = np.concatenate((self._buf, x))[-2 * len(x):]
            self._cal.append(db)
            self._cal_left -= 1
            if self._cal_left <= 0:
                # 70. percentyl: odporny na pojedyncze stuknięcia w trakcie kalibracji
                self.noise_db = float(np.percentile(self._cal, 70))
                self._cal = None
            self._smooth_db = db
            return

        # szybki atak, wolniejsze opadanie – płynna animacja
        a = 0.6 if db > self._smooth_db else 0.25
        self._smooth_db += a * (db - self._smooth_db)

        on = self.threshold_db
        off = on - 3.0  # histereza, żeby nie migało na granicy
        if not self.active:
            if db > on:
                self.active = True
                self._sustain = 0.0
                self._local_min = db
                self._onset()
            else:
                # powolne dopasowanie do zmiennego szumu tła (tylko w ciszy)
                if db < on - 2:
                    self.noise_db += 0.002 * (db - self.noise_db)
        else:
            if db < off:
                self._silence += t
                if self._silence >= 0.08:  # 80 ms ciszy kończy dźwięk
                    self.active = False
                    dur = self._sustain
                    self._events.append(("end", time.monotonic(), dur))
                    self.stats["sounds"] += 1
                    self.stats["sum_dur_s"] += dur
                    self.stats["longest_s"] = max(self.stats["longest_s"], dur)
                    self._silence = 0.0
            else:
                self._silence = 0.0
                self._sustain += t
                self.stats["voiced_s"] += t
                # kolejna sylaba w ciągłej mowie: wzrost o 8 dB od lokalnego minimum
                self._local_min = min(self._local_min, db)
                if db - self._local_min > 8.0 and self._since_onset > 0.15:
                    self._onset()
                    self._local_min = db
                else:
                    self._local_min += 0.05 * (db - self._local_min) if db > self._local_min else 0

        self._spectral(x, self.active)
        self._capture(x)
        if self.active and self.kind:
            self.stats[self.kind + "_s"] += t
            if self.kind == "voice" and self.f0:
                st = self.stats
                st["f0_sum"] += self.f0
                st["f0_n"] += 1
                st["f0_min"] = self.f0 if not st["f0_min"] else min(st["f0_min"], self.f0)
                st["f0_max"] = max(st["f0_max"], self.f0)

    # ---------- Papuga Echo: krótki bufor wypowiedzi wyłącznie w pamięci RAM ----------
    def enable_capture(self, max_s: float = 4.0, preroll_s: float = 0.12):
        """Włącza pierścieniowy bufor ostatnich sekund dźwięku. Nic nie trafia na dysk."""
        self._cap_max = max(1, int(max_s / self.frame_s))
        self._cap_pre = max(0, int(preroll_s / self.frame_s))
        self._ring = deque(maxlen=self._cap_max + self._cap_pre + int(2.0 / self.frame_s))
        self._ring_n = 0             # numer ostatniej ramki w buforze (rosnąco)
        self._utt_start = None       # numer ramki początku bieżącej wypowiedzi
        self._utt_last = None        # numer ostatniej ramki z dźwiękiem

    def disable_capture(self):
        """Wyłącza i czyści bufor (RODO: nagranie znika z pamięci)."""
        if self._ring is not None:
            self._ring.clear()
        self._ring = None

    def clear_capture(self):
        if self._ring is not None:
            self._ring.clear()
            self._utt_start = self._utt_last = None

    def _capture(self, x):
        if self._ring is None:
            return
        self._ring_n += 1
        self._ring.append(x.copy())
        if self.active:
            if self._utt_start is None:
                self._utt_start = self._ring_n
            self._utt_last = self._ring_n

    def take_utterance(self, pause_s: float = 0.8, min_s: float = 0.15):
        """Zwraca wypowiedź (np.ndarray), gdy po niej minęło `pause_s` ciszy; inaczej None.

        Bufor wypowiedzi jest od razu czyszczony. Zbyt krótkie dźwięki (stuknięcia) są pomijane."""
        if self._ring is None or self._utt_start is None or self.active:
            return None
        if (self._ring_n - self._utt_last) * self.frame_s < pause_s:
            return None
        first = max(self._utt_start - self._cap_pre, self._ring_n - len(self._ring) + 1)
        last = min(self._utt_last + 3, self._ring_n)
        frames = list(self._ring)
        off = self._ring_n - len(frames) + 1
        chunk = frames[first - off:last - off + 1][: self._cap_max + self._cap_pre]
        voiced_s = (self._utt_last - self._utt_start + 1) * self.frame_s
        self._utt_start = self._utt_last = None
        if voiced_s < min_s or not chunk:
            return None
        return np.concatenate(chunk).astype(np.float32)

    def _onset(self):
        self._since_onset = 0.0
        self.stats["onsets"] += 1
        self._events.append(("onset", time.monotonic()))

    def snapshot(self) -> VoiceState:
        lvl = (self._smooth_db - self.threshold_db) / self.dynamic_db
        ev, self._events = self._events, []
        return VoiceState(level=float(min(1.0, max(0.0, lvl))) if self.active else
                          float(min(0.25, max(0.0, lvl + 0.1))),
                          db=self._smooth_db, active=self.active,
                          sustain=self._sustain if self.active else 0.0,
                          noise_db=self.noise_db, threshold_db=self.threshold_db,
                          calibrating=self.calibrating, events=ev,
                          f0=self.f0, pitch=self.pitch, voicing=self.voicing, zcr=self.zcr, kind=self.kind)


class MicStream:
    """Strumień z mikrofonu (sounddevice) → VoiceAnalyzer, w wątku audio."""

    def __init__(self, analyzer: VoiceAnalyzer):
        self.analyzer = analyzer
        self._lock = threading.Lock()
        self._stream = None
        self.error = ""

    @staticmethod
    def available() -> bool:
        return sd is not None

    def start(self) -> bool:
        if sd is None:
            self.error = "Brak modułu sounddevice."
            return False

        def cb(indata, frames, t, status):
            with self._lock:
                self.analyzer.process(indata[:, 0])

        try:
            self._stream = sd.InputStream(samplerate=SR, blocksize=FRAME, channels=1,
                                          dtype="float32", latency="low", callback=cb)
            self._stream.start()
            return True
        except Exception as e:
            self.error = str(e)
            self._stream = None
            return False

    def stop(self):
        """Zwalnia strumień PortAudio. Idempotentne; close() zawsze, nawet gdy stop() zawiedzie."""
        stream, self._stream = self._stream, None
        if stream is None:
            return
        try:
            stream.stop()
        except Exception:
            pass
        try:
            stream.close()
        except Exception:
            pass

    def feed(self, frame):
        """Ręczne podanie ramki (symulacja klawiszem spacji lub testy)."""
        with self._lock:
            self.analyzer.process(frame)

    def snapshot(self) -> VoiceState:
        with self._lock:
            return self.analyzer.snapshot()

    def take_utterance(self, pause_s: float = 0.8):
        with self._lock:
            return self.analyzer.take_utterance(pause_s)

    def clear_capture(self):
        with self._lock:
            self.analyzer.clear_capture()
