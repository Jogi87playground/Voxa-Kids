"""v1.1: ćwiczenia wyciszające bez mikrofonu („oddech-uziemiacze”).

Dlaczego osobny moduł: ``games.py`` i ``games_breath.py`` w całości opierają się na mikrofonie.
Profil „spokojny” (padaczka, przebodźcowanie) ma ``voice_games=0``, a ``breath_game=0`` dopóki
opiekun świadomie tego nie zmieni — wtedy dziecku z celem „spokojniej / wyciszenie” nie zostaje
ANI JEDNO ćwiczenie. Te dwa są dostępne zawsze (``config.is_calm_exercise``) i nie otwierają
strumienia dźwięku, więc działają dokładnie tam, gdzie zakaz biofeedbacku jest zaleceniem lekarza.

Zasady wspólne:
- zero dźwięku błędu, zero punktacji, zero porażek,
- ``praise_ok = False`` – host nie mówi „Brawo!” po nagrodzie,
- wszystkie przejścia rozłożone na sekundy (bezpiecznik migania WCAG 2.3.1),
- ćwiczenie kończy się samo po kilku cyklach i zaczyna od nowa.

Uwaga o uczciwości miary: aplikacja NIE słucha oddechu. Bez mikrofonu nie da się go zmierzyć,
tedy liczymy tylko zakończone cykle prowadzenia. Jedyną miarą jest wspólny, spokojny rytm —
nie „wynik dziecka”. To samo piszemy w objaśnieniu pod przyciskiem (i).
"""
import math
import random

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPen

from .games import BioGame
from .games_breath import DEFAULT_PET, PETS, breath_pace_of

# Zapasowe, spokojne rzeczy — używane tylko wtedy, gdy słownik dziecka jest pusty.
CALM_FALLBACK = ("🌿", "💧", "☁️", "🌙", "🍃", "🐚", "⭐", "🕯️")

FADE_IN_S = 2.0        # powolne pojawianie się (0,5 Hz — daleko poniżej progu migania)
HOLD_S = 3.0
FADE_OUT_S = 2.5
REST_S = 5.0           # chwila spokoju po zakończeniu rundy


def _draw_dots(p, cx, y, total, done, low, unit):
    """Kropki postępu rundy: wypełnione = zrobione, wyblakłe = jeszcze przed nami."""
    dot = max(7.0, unit * 0.022)
    step = dot * 3.0
    x0 = cx - (total - 1) * step * 0.5
    for i in range(total):
        col = QColor("#6E6E6E" if low else "#5C7FA8")
        if i >= done:
            col.setAlpha(60)
        p.setBrush(col)
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(x0 + i * step, y), dot, dot)


class CalmBreathGame(BioGame):
    """Oddech prowadzony kołem — BEZ mikrofonu.

    Koło powoli rośnie (wdech) i maleje (wydech); dziecko oddycha razem z nim. Aplik nie słucha
    i nie ocenia oddechu: liczy tylko zakończone cykle prowadzenia. Po kilku cyklach chwila
    spokoju i runda zaczyna się od nowa.
    """
    praise_ok = False      # żadnego „Brawo!” – to ćwiczenie wyciszające, nie konkurs

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.inhale_s, self.exhale_s = breath_pace_of(self.s)
        self.need = max(2, int(self.s.get("calm_breath_need", 5)))
        self.pet = PETS.get(self.s.get("sleep_pet", DEFAULT_PET), PETS[DEFAULT_PET])
        self.t_cycle = 0.0
        self.done = 0               # zakończone cykle w tej rundzie
        self.rest = 0.0
        self.phase = "in"
        self.prog = 0.0
        self._pet_cache = None

    # ---------- logika ----------
    def tick(self, st, dt):
        super().tick(st, dt)
        if self.rest > 0:
            self.rest -= dt
            if self.rest <= 0:
                self.done = 0
            return
        self.t_cycle += dt
        cyc = self.inhale_s + self.exhale_s
        if self.t_cycle >= cyc:
            self.t_cycle -= cyc
            self.done += 1
            if self.done >= self.need:
                self.done = 0
                self.rest = REST_S
                self.reward(QPointF(self.width() * 0.5, self.height() * 0.35))
                return
        t = self.t_cycle
        if t < self.inhale_s:
            self.phase, self.prog = "in", t / self.inhale_s
        else:
            self.phase, self.prog = "out", (t - self.inhale_s) / self.exhale_s

    # ---------- rysowanie (spokojnie: bez migania, jedno ciągłe oddychanie koła) ----------
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        low = self.low_stim
        self.sky(p, "#E4E6E8" if low else "#DDE8F3", "#D6DADD" if low else "#C9D8EA")
        cx, cy = w * 0.5, h * 0.46
        R = min(w, h) * 0.20
        # ciągłe oddychanie koła: 1,00 → 1,22 → 1,00 (bez skoków na granicy faz)
        k = 0.5 - 0.5 * math.cos(math.pi * self.prog)
        scale = 1.0 + 0.22 * (k if self.phase == "in" else 1 - k)
        ring = QColor("#8E959C" if low else "#7F9CC0")
        ring.setAlpha(130)
        p.setPen(QPen(ring, max(3.0, R * 0.06)))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(QPointF(cx, cy), R * 1.3 * scale, R * 1.3 * scale)
        inner = QColor("#9FB6D0" if low else "#8FB4E0")
        inner.setAlpha(70)
        p.setPen(Qt.NoPen)
        p.setBrush(inner)
        p.drawEllipse(QPointF(cx, cy), R * 0.85 * scale, R * 0.85 * scale)
        self._pet(p, QPointF(cx, cy), R * 1.1)
        _draw_dots(p, cx, h * 0.13, self.need, self.done, low, min(w, h))
        if self.rest > 0:
            text = "Pięknie. Chwila spokoju…"
        elif self.phase == "in":
            text = "Wdech razem z kołem…"
        else:
            text = "Długi, cichy wydech razem z kołem…"
        self.caption(p, text)
        p.end()

    def _pet(self, p, c: QPointF, size):
        from ...ui.widgets import emoji_pixmap
        key = (int(size), self.low_stim)
        if self._pet_cache is None or self._pet_cache[0] != key:
            self._pet_cache = (key, emoji_pixmap(self.pet[0], int(size), grey=self.low_stim))
        pm = self._pet_cache[1]
        p.save()
        p.drawPixmap(int(c.x() - pm.width() / 2), int(c.y() - pm.height() / 2), pm)
        p.restore()


class CalmOneThingGame(BioGame):
    """„Jedna rzecz” — uziemianie bez mikrofonu.

    Pojawia się jedna, spokojna rzecz. Dziecko patrzy, aż zniknie, albo dotyka ekranu, gdy chce
    zobaczyć następną. Dotknięcie NIGDY nie jest błędem — po prostu idziemy dalej. Po kilku
    rzeczach chwila spokoju i runda zaczyna się od nowa.
    """
    praise_ok = False

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.need = max(2, int(self.s.get("calm_one_need", 4)))
        self.items = list(CALM_FALLBACK)
        self.idx = 0
        self.seen = 0
        self.phase = "in"
        self.t_phase = 0.0
        self.alpha = 0.0
        self.rest = 0.0

    def setup(self):
        """Rzeczy z bieżącego poziomu słownika dziecka; zapasowo spokojny zbiór wbudowany."""
        self.items = self._load_items()
        self.idx = 0
        self.seen = 0
        self.phase = "in"
        self.t_phase = 0.0
        self.alpha = 0.0
        self.rest = 0.0

    def _load_items(self):
        out = []
        try:
            db = self.ctx.get("db")
            child = self.ctx.get("child") or {}
            cid = child.get("id")
            if db is not None and cid:
                rows = db.conn.execute(
                    "SELECT emoji FROM cards WHERE active=1 AND emoji IS NOT NULL AND emoji<>'' "
                    "AND (child_id IS NULL OR child_id=?) AND level<=? "
                    "ORDER BY sort_order, id LIMIT 24",
                    (cid, int(child.get("current_level") or 1)))
                out = [r["emoji"] for r in rows]
        except Exception:
            out = []
        if len(out) < 2:
            out = list(CALM_FALLBACK)
        random.shuffle(out)
        return out

    # ---------- logika ----------
    def tick(self, st, dt):
        super().tick(st, dt)
        if self.rest > 0:
            self.rest -= dt
            if self.rest <= 0:
                self._restart_round()
            return
        self.t_phase += dt
        if self.phase == "in":
            self.alpha = min(1.0, self.t_phase / FADE_IN_S)
            if self.t_phase >= FADE_IN_S:
                self.phase, self.t_phase = "hold", 0.0
        elif self.phase == "hold":
            self.alpha = 1.0
            if self.t_phase >= HOLD_S:
                self.phase, self.t_phase = "out", 0.0
        else:
            self.alpha = max(0.0, 1.0 - self.t_phase / FADE_OUT_S)
            if self.t_phase >= FADE_OUT_S:
                self._advance()

    def mousePressEvent(self, e):
        """Dotknięcie = „zauważyłem”. Bez oceny: zawsze idziemy dalej."""
        if self.rest > 0:
            return
        self._advance()

    def _advance(self):
        self.seen += 1
        if self.seen >= self.need:
            self.reward(QPointF(self.width() * 0.5, self.height() * 0.4))
            self.rest = REST_S
            return
        self._next_item()

    def _next_item(self):
        if self.items:
            self.idx = (self.idx + 1) % len(self.items)
        self.phase, self.t_phase, self.alpha = "in", 0.0, 0.0

    def _restart_round(self):
        self.seen = 0
        if self.items:
            random.shuffle(self.items)
        self._next_item()

    # ---------- rysowanie ----------
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        low = self.low_stim
        self.sky(p, "#E7EAE7" if low else "#E3EEF2", "#EDEFEA" if low else "#CFE0E8")
        cx, cy = w * 0.5, h * 0.44
        R = min(w, h) * 0.22
        item = self.items[self.idx] if self.items else CALM_FALLBACK[0]
        p.save()
        p.setOpacity(max(0.0, min(1.0, self.alpha)))
        self.emoji(p, QPointF(cx, cy), R, item)
        p.restore()
        _draw_dots(p, cx, h * 0.13, self.need, self.seen, low, min(w, h))
        if self.rest > 0:
            text = "Wszystko już jest. Chwila spokoju…"
        else:
            text = "Patrz na jedną rzecz…"
        self.caption(p, text)
        p.end()


CALM_CLASSES = {"calm_breath": CalmBreathGame, "calm_one_thing": CalmOneThingGame}
