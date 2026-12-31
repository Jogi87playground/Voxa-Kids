"""Lokalny lektor: Piper TTS (CPU, offline). Fallback: Windows SAPI przez PowerShell.

Piper jest na licencji GPL, dlatego działa jako osobny program (folder ``lektor_piper``, w wydaniu
``lektor\\VoxaLektor.exe``). Tutaj go tylko uruchamiamy – nie importuj ``piper_tts`` w pakiecie ``voxa``.

Wygenerowane WAV-y trafiają do cache (data/cache/tts), więc każde słowo
syntezujemy tylko raz.
"""
import hashlib
import importlib.util
import json
import logging
import os
import queue
import subprocess
import sys
import threading

from .config import BASE_DIR, DEFAULT_VOICE, TTS_CACHE_DIR
from .i18n import tr

_log = logging.getLogger("voxa.tts")

NO_WINDOW = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW
PIPER_TIMEOUT = 60  # sekundy; pierwsze słowo czeka też na wczytanie modelu


def piper_command() -> list | None:
    """Polecenie uruchamiające osobny program lektora albo None, gdy go nie ma."""
    if getattr(sys, "frozen", False):
        exe = os.path.join(BASE_DIR, "lektor", "VoxaLektor.exe")
        return [exe] if os.path.isfile(exe) else None
    script = os.path.join(BASE_DIR, "lektor_piper", "voxa_lektor.py")
    if os.path.isfile(script) and importlib.util.find_spec("piper_tts"):
        return [sys.executable, script]
    return None


class PiperProcess:
    """Uruchomiony program lektora z wczytanym jednym modelem głosu."""

    def __init__(self, command: list, model_path: str):
        self._answers = queue.Queue()
        self._proc = subprocess.Popen(
            [*command, "--model", model_path], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, encoding="utf-8", creationflags=NO_WINDOW)
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        for line in self._proc.stdout:
            self._answers.put(line.strip())
        self._answers.put("error: program lektora zakończył działanie")

    def alive(self) -> bool:
        return self._proc.poll() is None

    def say(self, text: str, out: str, length_scale: float):
        job = {"text": text, "output_file": os.path.abspath(out), "length_scale": length_scale}
        self._proc.stdin.write(json.dumps(job) + "\n")
        self._proc.stdin.flush()
        try:
            answer = self._answers.get(timeout=PIPER_TIMEOUT)
        except queue.Empty:
            self.stop()
            raise TimeoutError("program lektora nie odpowiada") from None
        if answer != "ok":
            raise RuntimeError(answer)

    def stop(self):
        self._proc.kill()


class TTSEngine:
    def __init__(self, model_path: str = DEFAULT_VOICE):
        self.model_path = model_path
        self._piper_proc = None
        self._closed = False
        self._lock = threading.Lock()
        self.last_error = ""

    # ---------- stan ----------
    def backend(self) -> str:
        if piper_command() and os.path.exists(self.model_path):
            return "piper"
        if os.name == "nt":
            return "sapi"
        return "none"

    def describe(self) -> str:
        b = self.backend()
        if b == "piper":
            return f"Piper TTS – {os.path.basename(self.model_path)}"
        if b == "sapi":
            why = tr("brak programu lektora") if piper_command() is None else tr("brak modelu głosu")
            return tr("Windows SAPI (zastępczo: {why})", why=why)
        return tr("Brak lektora – zainstaluj piper-tts i pobierz model głosu")

    def set_model(self, path):
        with self._lock:
            self.model_path = path
            self._stop_piper()

    def close(self):
        """Kończy program lektora przy zamykaniu AC Uklara Kids. Nie czeka na trwającą syntezę."""
        self._closed = True
        self._stop_piper()

    def _stop_piper(self):
        proc, self._piper_proc = self._piper_proc, None
        if proc is not None:
            proc.stop()

    # ---------- synteza ----------
    @staticmethod
    def _sapi_lang_prefix() -> str:
        from . import i18n
        code = i18n.current()
        return {"pl": "pl-", "en": "en-", "ru": "ru-", "zh": "zh-"}.get(code, f"{code}-")

    def cache_path(self, text: str, rate: float) -> str:
        b = self.backend()
        model_id = self._sapi_lang_prefix() if b == "sapi" else os.path.basename(self.model_path)
        key = f"{b}|{model_id}|{rate:.2f}|{text.strip().lower()}"
        h = hashlib.sha1(key.encode("utf-8")).hexdigest()[:20]
        return os.path.join(TTS_CACHE_DIR, f"{h}.wav")

    def synthesize(self, text: str, rate: float = 1.0) -> str | None:
        """Zwraca ścieżkę do WAV albo None. rate < 1.0 = wolniej (bez zniekształceń)."""
        text = (text or "").strip()
        if not text:
            return None
        out = self.cache_path(text, rate)
        if os.path.exists(out) and os.path.getsize(out) > 100:
            return out
        tmp = f"{out}.{threading.get_ident()}.part"
        try:
            b = self.backend()
            if b == "piper":
                self._piper(text, rate, tmp)
            elif b == "sapi":
                self._sapi(text, rate, tmp)
            else:
                return None
            if os.path.exists(tmp) and os.path.getsize(tmp) > 100:
                os.replace(tmp, out)
                return out
            if os.path.exists(tmp):
                os.remove(tmp)
            return None
        except Exception as e:
            self.last_error = str(e)
            _log.warning("Błąd syntezy TTS (%s): %s", self.backend(), type(e).__name__)
            print("[tts] błąd:", e, file=sys.stderr)
            if os.path.exists(tmp):
                try:
                    os.remove(tmp)
                except OSError:
                    pass
            return None

    def _piper(self, text, rate, out):
        length_scale = 1.0 / max(0.4, min(rate, 2.0))
        with self._lock:
            if self._closed:
                raise RuntimeError("lektor jest już zamknięty")
            proc = self._piper_proc
            if proc is None or not proc.alive():
                proc = self._piper_proc = PiperProcess(piper_command(), self.model_path)
            proc.say(text, out, length_scale)

    def _sapi(self, text, rate, out):
        sapi_rate = max(-10, min(10, int(round((rate - 1.0) * 10))))  # -10..10
        prefix = self._sapi_lang_prefix()
        ps = (
            "Add-Type -AssemblyName System.Speech;"
            "$s=New-Object System.Speech.Synthesis.SpeechSynthesizer;"
            "$v=$s.GetInstalledVoices()|Where-Object{$_.VoiceInfo.Culture.Name -like ($env:VOXA_TTS_LANG+'*')}|Select-Object -First 1;"
            "if($v){$s.SelectVoice($v.VoiceInfo.Name)};"
            "$s.Rate=[int]$env:VOXA_TTS_RATE;"
            "$s.SetOutputToWaveFile($env:VOXA_TTS_OUT);"
            "$s.Speak($env:VOXA_TTS_TEXT);"
            "$s.Dispose()"
        )
        env = dict(os.environ, VOXA_TTS_TEXT=text, VOXA_TTS_OUT=out,
                   VOXA_TTS_LANG=prefix, VOXA_TTS_RATE=str(sapi_rate))
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True,
                       timeout=30, creationflags=NO_WINDOW, env=env)
