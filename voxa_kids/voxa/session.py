"""Limit sesji w Trybie Dziecka (v0.6), bez Qt – łatwy do testów.

Długość sesji wybiera rodzic z terapeutą w profilu dziecka (0 = bez limitu). Program jej nie narzuca.
Po upływie czasu Tryb Dziecka przechodzi na spokojny ekran „Cisza” (zob. voxa/ui/calm.py).
"""
import time


class SessionGuard:
    def __init__(self, minutes: int = 0, clock=time.monotonic):
        self.minutes = max(0, int(minutes or 0))
        self.clock = clock
        self.started = None

    @property
    def limited(self) -> bool:
        return self.minutes > 0

    def start(self):
        self.started = self.clock()

    def elapsed(self) -> float:
        return 0.0 if self.started is None else max(0.0, self.clock() - self.started)

    def remaining(self) -> float:
        """Sekundy do końca sesji; float('inf'), gdy bez limitu."""
        if not self.limited:
            return float("inf")
        return max(0.0, self.minutes * 60 - self.elapsed())

    def expired(self) -> bool:
        return self.started is not None and self.limited and self.remaining() <= 0
