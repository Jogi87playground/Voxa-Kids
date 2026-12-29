"""Nagrywanie głosu opiekuna i odtwarzanie WAV (sounddevice, fallback: winsound)."""
import atexit
import logging
import os
import queue
import threading
import weakref
import wave

import numpy as np
from .i18n import tr

_log = logging.getLogger("voxa.audio")

# Żyjące odtwarzacze: przy wyłączaniu programu (i przy kończeniu testów) trzeba je zamknąć,
# bo wątek PortAudio zostawiony „sam na sobie" potrafi wywrócić proces przy wyjściu.
_LIVE_PLAYERS = weakref.WeakSet()
_LIVE_LOCK = threading.Lock()

try:
    import sounddevice as sd
except Exception:  # brak PortAudio / pakietu
    sd = None

SAMPLE_RATE = 22050


def audio_available() -> bool:
    return sd is not None


def read_wav(path):
    with wave.open(path, "rb") as w:
        sr, ch, sw = w.getframerate(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(w.getnframes())
    dtype = {1: np.uint8, 2: np.int16, 4: np.int32}[sw]
    data = np.frombuffer(raw, dtype=dtype)
    if ch > 1:
        data = data.reshape(-1, ch)
    return data, sr


def write_wav(path, data: np.ndarray, sr=SAMPLE_RATE):
    data = np.asarray(data)
    if data.dtype != np.int16:
        data = np.clip(data, -1.0, 1.0)
        data = (data * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(data.tobytes())


def trim_and_normalize(x: np.ndarray, sr=SAMPLE_RATE, thresh=0.02, pad_ms=120) -> np.ndarray:
    """Obcina ciszę na początku i końcu, normalizuje głośność do ~-3 dBFS."""
    x = x.astype(np.float32).flatten()
    if x.size == 0:
        return x
    peak = float(np.max(np.abs(x)))
    if peak < 1e-4:
        return x
    env = np.abs(x) / peak
    idx = np.where(env > thresh)[0]
    if idx.size:
        pad = int(sr * pad_ms / 1000)
        x = x[max(0, idx[0] - pad): min(x.size, idx[-1] + pad)]
    return x / peak * 0.7


class Recorder:
    """Nagrywanie z mikrofonu; level_cb(float 0..1) do wskaźnika poziomu."""

    def __init__(self, level_cb=None, sr=SAMPLE_RATE):
        self.sr = sr
        self.level_cb = level_cb
        self._chunks = []
        self._stream = None

    def start(self):
        if sd is None:
            raise RuntimeError(tr("Brak modułu sounddevice – nie można nagrywać."))
        self._chunks = []

        def cb(indata, frames, t, status):
            self._chunks.append(indata.copy())
            if self.level_cb:
                self.level_cb(float(np.sqrt(np.mean(indata ** 2))) * 4)

        self._stream = sd.InputStream(samplerate=self.sr, channels=1, dtype="float32", callback=cb)
        self._stream.start()

    def stop(self) -> np.ndarray:
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        if not self._chunks:
            return np.zeros(0, dtype=np.float32)
        return np.concatenate(self._chunks).flatten()

    def stop_and_save(self, path) -> bool:
        x = trim_and_normalize(self.stop(), self.sr)
        if x.size < self.sr * 0.15:
            return False
        write_wav(path, x, self.sr)
        return True


class Player:
    """Odtwarza kolejkę plików WAV w tle. Nowe play() przerywa poprzednie."""

    def __init__(self):
        self._q = queue.Queue()
        self._gen = 0
        self.busy = False
        self._closed = False
        self._stop_evt = threading.Event()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        with _LIVE_LOCK:
            _LIVE_PLAYERS.add(self)

    def play(self, paths, gap_ms=180):
        if isinstance(paths, str):
            paths = [paths]
        if self._closed:
            return
        self._gen += 1
        if sd is not None:
            try:
                sd.stop()
            except Exception:
                pass
        files = [p for p in paths if p and os.path.exists(p)]
        if files:
            self.busy = True
        self._q.put((self._gen, files, gap_ms))

    def stop(self):
        self.play([])

    def close(self):
        """Kończy pracę odtwarzacza: przerywa bieżący plik i zwalnia urządzenie audio.

        Wołane przy zamykaniu programu (Speaker.shutdown), żeby wątek nie trzymał otwartego
        PortAudio i nie powodował trzasku / blokady przy zamykaniu okna.
        """
        self._closed = True
        self._stop_evt.set()
        self._gen += 1
        self.busy = False
        try:
            while not self._q.empty():
                self._q.get_nowait()
        except Exception:
            pass
        if sd is not None:
            try:
                sd.stop()          # przerywa bieżące sd.wait() w wątku odtwarzającym
            except Exception:
                pass
        try:
            self._q.put_nowait((-1, [], 0))   # budzi wątek zablokowany na queue.get()
        except Exception:
            pass
        with _LIVE_LOCK:
            _LIVE_PLAYERS.discard(self)

    def _loop(self):
        while not self._stop_evt.is_set():
            gen, paths, gap_ms = self._q.get()
            if self._closed:
                break
            self.busy = bool(paths)
            for p in paths:
                if gen != self._gen:
                    break
                try:
                    self._play_one(p)
                except Exception as e:
                    _log.warning("Błąd odtwarzania WAV: %s", type(e).__name__)
                    print("[audio] błąd odtwarzania:", e)
                if gen != self._gen:
                    break
                threading.Event().wait(gap_ms / 1000)
            if self._q.empty():
                self.busy = False

    def _play_one(self, path):
        if sd is not None:
            data, sr = read_wav(path)
            sd.play(data, sr)
            sd.wait()
            return
        if os.name == "nt":
            import winsound
            winsound.PlaySound(path, winsound.SND_FILENAME)


def shutdown_all_players(timeout: float = 2.0) -> int:
    """Kończy wszystkie żyjące odtwarzacze i czeka na wygaśnięcie ich wątków.

    Wołane przy zamykaniu programu oraz na końcu sesji testów. Wątek daemon z PortAudio
    pozostawiony przy wyłączaniu interpretera bywa zabijany w połowie ``sd.wait()``,
    co kończy proces kodem 0xC0000005 / 0xC0000409 zamiast czystego exit 0.
    """
    with _LIVE_LOCK:
        players = list(_LIVE_PLAYERS)
    for p in players:
        try:
            p.close()
        except Exception:
            pass
    stopped = 0
    for p in players:
        t = getattr(p, "_thread", None)
        if t is not None and t.is_alive():
            t.join(timeout)
            stopped += 1
    return stopped


# Wątek PortAudio pozostawiony przy końcu interpretera bywa zabijany w środku sd.wait(),
# co wywala proces kodem 0xC0000005 / 0xC0000409. atexit gwarantuje czyste zakończenie.
atexit.register(shutdown_all_players)
