"""v1.0: tempo ćwiczeń – „najpierw lektor kończy, potem pauza, potem następne zadanie”.

Wcześniej następne zadanie przychodziło po stałym czasie i potrafiło uciąć lektorowi pochwałę
albo przeczytany wyraz. SpeechWaiter czeka, aż lektor skończy mówić, odczekuje pauzę z tempa
dziecka (config.PACES: wolne / zwykłe / szybsze) i dopiero wtedy wywołuje następny krok.
"""
import time

from PySide6.QtCore import QObject, QTimer

MIN_WAIT_MS = 150       # chwila na start syntezy (zanim speaker.busy zdąży się ustawić)
MAX_WAIT_MS = 10000     # bezpiecznik: gdyby dźwięk się zawiesił, ćwiczenie i tak pójdzie dalej


class SpeechWaiter(QObject):
    def __init__(self, parent, speaker):
        super().__init__(parent)
        self.speaker = speaker
        self._fn = None
        self.auto = None        # AutoNext: przy ⏸ zamiast czekać na lektora pokazuje „Dalej ▶”
        self._pause = 0
        self._t0 = 0.0
        self._poll = QTimer(self, interval=60)
        self._poll.timeout.connect(self._tick)
        self._pause_timer = QTimer(self)
        self._pause_timer.setSingleShot(True)
        self._pause_timer.timeout.connect(self._fire)

    @property
    def pending(self) -> bool:
        return self._fn is not None

    def then(self, fn, pause_ms):
        """Wywoła fn, gdy lektor skończy mówić i minie pause_ms (poprzednie oczekiwanie znika)."""
        self.cancel()
        if self.auto is not None and not self.auto.on:
            self.auto.ask(fn)
            return
        self._fn = fn
        self._pause = max(0, int(pause_ms))
        self._t0 = time.monotonic()
        self._poll.start()

    def cancel(self):
        self._poll.stop()
        self._pause_timer.stop()
        self._fn = None
        if self.auto is not None:
            self.auto.hide()

    def _busy(self):
        return bool(getattr(self.speaker, "busy", False))

    def _tick(self):
        ms = (time.monotonic() - self._t0) * 1000
        if ms < MIN_WAIT_MS or (self._busy() and ms < MAX_WAIT_MS):
            return
        self._poll.stop()
        self._pause_timer.start(self._pause)

    def _fire(self):
        fn, self._fn = self._fn, None
        if fn:
            fn()
