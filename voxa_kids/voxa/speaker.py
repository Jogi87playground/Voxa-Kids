"""Łączy lektora (TTS) i nagrania opiekuna w jedną kolejkę mowy."""
import os
import threading

from .audio import Player
from .config import APP_DATA_DIR, BUNDLED_DIR, DATA_DIR
from .i18n import current
from .polish import strip_emoji
from .tts import TTSEngine


def abs_media(rel):
    """Ścieżka bezwzględna pliku media/symbolu: najpierw folder danych, potem zasoby programu."""
    if not rel:
        return None
    if os.path.isabs(rel):
        return rel if os.path.exists(rel) else None
    from . import symbols
    sym = symbols.resolve(rel)
    if sym:
        return sym
    for root in (DATA_DIR, BUNDLED_DIR, APP_DATA_DIR):
        p = os.path.join(root, rel)
        if os.path.exists(p):
            return p
    return None


class Speaker:
    def __init__(self, tts: TTSEngine):
        self.tts = tts
        self.player = Player()
        self._lock = threading.Lock()
        self._gen = 0
        self._pending = 0
        self._prewarm_next = None
        self._prewarm_running = False

    def wav_for(self, card: dict, rate: float, prefer_caregiver=True):
        rec = abs_media(card.get("audio_path"))
        if prefer_caregiver and rec:
            return rec
        return self.tts.synthesize(card["label"], rate) or rec

    @property
    def busy(self) -> bool:
        """True, gdy trwa synteza albo odtwarzanie (np. żeby mikrofon nie słyszał lektora)."""
        with self._lock:
            pending = self._pending
        return pending > 0 or self.player.busy

    def speak_cards(self, cards, rate=1.0, prefer_caregiver=True, gap_ms=180):
        """Syntezuje w tle (żeby nie blokować GUI) i odtwarza po kolei."""
        with self._lock:
            self._gen += 1
            gen = self._gen
            self._pending += 1

        def work():
            try:
                paths = []
                for c in cards:
                    with self._lock:
                        if gen != self._gen:
                            return
                    p = self.wav_for(c, rate, prefer_caregiver)
                    if p:
                        paths.append(p)
                with self._lock:
                    same = (gen == self._gen)
                if same:
                    self.player.play(paths, gap_ms)
            finally:
                with self._lock:
                    self._pending -= 1

        threading.Thread(target=work, daemon=True).start()

    def speak_text(self, text, rate=1.0):
        if current() == "pl":
            text = strip_emoji(text)     # syntezator czyta obrazek jego nazwą („🌅 Rano” -> „wschód słońca rano”)
        self.speak_cards([{"label": text}], rate, prefer_caregiver=False)

    def play_file(self, path):
        with self._lock:
            self._gen += 1
        self.player.play(path)

    def shutdown(self):
        """Zwalnia audio przy zamykaniu programu: przerywa kolejkę i zamyka strumień PortAudio.

        Wołane z ``finally`` w main.py – bez tego wątek odtwarzania trzymałby otwarte urządzenie
        audio do momentu wyjścia z procesu (a przy --child potrafiło dać trzask przy zamknięciu).
        """
        try:
            with self._lock:
                self._gen += 1
                self._pending = 0
                self._prewarm_next = None
                self._prewarm_running = False
        except Exception:
            pass
        try:
            self.player.stop()
        except Exception:
            pass
        try:
            self.player.close()
        except Exception:
            pass
        try:
            self.tts.close()
        except Exception:
            pass

    def prewarm(self, cards, rate):
        """Wstępnie generuje WAV-y dla widocznych kart (cache), maksymalnie jednym wątkiem naraz."""
        with self._lock:
            self._prewarm_next = (list(cards), rate)
            if self._prewarm_running:
                return
            self._prewarm_running = True

        def work():
            while True:
                with self._lock:
                    job = self._prewarm_next
                    self._prewarm_next = None
                    if job is None:
                        self._prewarm_running = False
                        return
                batch, r = job
                for c in batch:
                    with self._lock:
                        if self._prewarm_next is not None:
                            break
                    if not abs_media(c.get("audio_path")):
                        self.tts.synthesize(c["label"], r)

        threading.Thread(target=work, daemon=True).start()
