"""🌙 Usypianie zwierzaka (v0.6.1): gra oddechowa, „oddech-uziemiacz”.

Dziecko usypia ulubione zwierzątko spokojnym oddechem: krótki wdech nosem, dłuższy, cichy
wydech ustami („fffff”). Mikrofon słyszy wydech jako szum (analizator: 'blow' albo 'hiss').
Wdech zwykle słychać słabo albo wcale – liczy się więc przerwa między wydechami.

Dobry oddech = wydech trwa co najmniej ~75 % ustawionej długości, a przerwa przed nim (wdech)
jest krótsza niż sam wydech. Kilka dobrych oddechów z rzędu i zwierzątko zasypia.
Głos, krzyk albo bardzo głośny dźwięk: zwierzątko lekko się porusza i trochę się wybudza.
Nie ma dźwięków błędu ani porażek. Zwierzątko nigdy nie budzi się gwałtownie.

Bezpieczeństwo: oddech ma być SPOKOJNY, nie głęboki i nie szybki – szybkie, głębokie oddychanie
(hiperwentylacja) może u części dzieci z padaczką wywołać napad. Dlatego tempo jest wolne,
a w profilu z blokadą gier głosowych gra jest wyłączona, dopóki opiekun świadomie jej nie włączy
(„Usypianie zwierzaka dozwolone” w profilu dziecka, po rozmowie z lekarzem).

Zwierzątka są własne, ogólne (miś, piesek, kotek…), bez postaci z bajek chronionych prawem autorskim.
"""
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen

from .games import BioGame

# Ulubione zwierzątka do usypiania (wybór w zakładce „Gry głosowe”).
PETS = {
    "bear": ("🐻", "Miś"),
    "dog": ("🐶", "Piesek"),
    "cat": ("🐱", "Kotek"),
    "rabbit": ("🐰", "Zajączek"),
    "hedgehog": ("🦔", "Jeżyk"),
    "owl": ("🦉", "Sówka"),
    "fox": ("🦊", "Lisek"),
    "sheep": ("🐑", "Owieczka"),
    "panda": ("🐼", "Panda"),
    "duck": ("🦆", "Kaczuszka"),
}
DEFAULT_PET = "bear"

# Tempo prowadzenia (wdech s, wydech s). Wydech zawsze dłuższy niż wdech.
PACES = {
    "young": (2.0, 3.0, "Maluch: wdech 2 s, wydech 3 s (12 oddechów/min)"),
    "kid": (2.0, 4.0, "Przedszkolak: wdech 2 s, wydech 4 s (10 oddechów/min)"),
    "school": (3.0, 5.0, "Szkolny: wdech 3 s, wydech 5 s (7–8 oddechów/min)"),
    "slow": (4.0, 6.0, "Starsze dziecko: wdech 4 s, wydech 6 s (6 oddechów/min)"),
}
DEFAULT_PACE = "kid"

EXHALE_KINDS = ("blow", "hiss")
GAP_END_S = 0.30          # tyle ciszy kończy wydech (krótkie przerwy w szumie nie przerywają)

# v0.6.2: sposób oddychania.
#  * „mouth” – wdech nosem, wydech ustami „fffff”: wydech dobrze słychać, dobry na początek.
#  * „nose”  – wdech i wydech nosem: cel na co dzień (nawyk oddychania nosem). Wydech nosem jest
#    cichszy, więc liczymy każdy bezdźwięczny szum co najmniej NOSE_MARGIN_DB ponad szumem tła,
#    a krótkie przerwy w szumie (do 0,5 s) nie kończą wydechu.
MODES = {
    "mouth": "Wdech nosem, wydech ustami (na początek – łatwiej usłyszeć)",
    "nose": "Wdech i wydech nosem (codzienny nawyk; mikrofon bliżej nosa, ok. 15–20 cm)",
}
DEFAULT_MODE = "mouth"
NOSE_MARGIN_DB = 4.0
NOSE_GAP_END_S = 0.50

BREATH_SAFETY_HTML = (
    "<h3>🌙 Zasady bezpieczeństwa gry oddechowej</h3>"
    "<ul>"
    "<li><b>Pozycja siedząca:</b> dziecko ćwiczy wygodnie na siedząco, w obecności dorosłego.</li>"
    "<li><b>Spokojny oddech — bez hiperwentylacji:</b> oddech ma być cichy i łagodny, bez głębokiego "
    "nabierania powietrza, bez pośpiechu i bez wstrzymywania oddechu.</li>"
    "<li><b>Natychmiast przerwij (■ STOP)</b>, jeśli pojawią się: zawroty głowy, mroczki przed oczami, "
    "duszność, niepokój, mrowienie lub zmęczenie.</li>"
    "<li><b>Przeciwwskazania i ostrożność:</b> przy padaczce, astmie, chorobach układu krążenia lub "
    "oddechowego ćwiczenie wolno prowadzić wyłącznie po zgodzie lekarza prowadzącego.</li>"
    "</ul>"
)


def breath_pace_of(settings: dict):
    """Tempo prowadzenia oddechu: (wdech s, wydech s).

    Uwaga: to NIE jest ``config.pace_of(child)`` – tamten zwraca klucz tempa sesji
    (slow / normal / fast) i steruje pauzami przed poleceniem. Dwie różne rzeczy,
    dlatego funkcja ma jednoznaczna nazwe.
    """
    key = settings.get("breath_pace", DEFAULT_PACE)
    return PACES.get(key, PACES[DEFAULT_PACE])[:2]


class SleepPetGame(BioGame):
    """Usypianie zwierzaka: spokojne wydechy usypiają, głos i krzyk lekko budzą."""
    praise_ok = False      # żadnego „Brawo!” – zwierzątko śpi

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.inhale_s, self.exhale_s = breath_pace_of(self.s)
        self.need = max(2, int(self.s.get("breath_need", 5)))
        self.loud = float(self.s.get("breath_loud", 0.65))
        self.mode = self.s.get("breath_mode", DEFAULT_MODE)
        if self.mode not in MODES:
            self.mode = DEFAULT_MODE
        self.gap_end = NOSE_GAP_END_S if self.mode == "nose" else GAP_END_S
        key = self.s.get("sleep_pet", DEFAULT_PET)
        self.pet = PETS.get(key, PETS[DEFAULT_PET])
        self.sleep = 0.0           # 0 = obudzone, 1 = śpi
        self.good = 0              # dobre oddechy w tej rundzie
        self.breaths = 0           # wszystkie wykryte wydechy
        self.exhaling = False
        self.ex_t = 0.0            # długość bieżącego wydechu
        self.gap_t = 0.0           # cisza od końca ostatniego wydechu (≈ wdech)
        self.quiet_in_ex = 0.0
        self.last_gap = None       # przerwa przed bieżącym wydechem
        self.stir = 0.0            # 1 → zwierzątko się poruszyło (powoli wraca do 0)
        self.rest = 0.0            # po zaśnięciu: chwila spokoju i nowa runda
        self.last_result = ""      # 'good' | 'short' | 'fast' | 'loud' – podpis dla dorosłego
        self.guide_t = 0.0
        self.guide_only = False    # True, gdy mikrofon jest zablokowany w profilu (usypia sam rytm koła)

    def bind(self, ctx):
        super().bind(ctx)
        child = (ctx or {}).get("child")
        if child is not None and ctx.get("mic") is None:
            from ...config import voice_games_allowed
            self.guide_only = not voice_games_allowed(child) and not bool(child.get("breath_game"))

    # ---------- logika ----------
    def guide_phase(self):
        """('in'|'out', postęp 0..1) prowadzącego koła."""
        cyc = self.inhale_s + self.exhale_s
        t = self.guide_t % cyc
        if t < self.inhale_s:
            return "in", t / self.inhale_s
        return "out", (t - self.inhale_s) / self.exhale_s

    def tick(self, st, dt):
        super().tick(st, dt)
        prev_t = self.guide_t
        self.guide_t += dt
        self.stir = max(0.0, self.stir - dt * 0.6)
        if self.rest > 0:
            self.rest -= dt
            if self.rest <= 0:
                self.sleep = 0.0
                self.good = 0
            return
        if self.guide_only:
            cyc = self.inhale_s + self.exhale_s
            if int(self.guide_t // cyc) > int(prev_t // cyc):
                self.good += 1
                self.breaths += 1
                self.last_result = "good"
                self.sleep = min(1.0, self.good / self.need)
                if self.good >= self.need:
                    self.rest = 5.0
                    self.reward(QPointF(self.width() * 0.5, self.height() * 0.3))
            return
        loud = st.active and (st.kind == "voice" or st.level > self.loud)
        if loud:
            self._stirred()
            self.exhaling = False
            self.ex_t = 0.0
            self.gap_t = 0.0
            return
        is_ex = self.is_exhale(st)
        if is_ex:
            if not self.exhaling:
                self.exhaling = True
                self.last_gap = self.gap_t if self.breaths else None
                self.ex_t = 0.0
            self.ex_t += dt
            self.quiet_in_ex = 0.0
        elif self.exhaling:
            self.quiet_in_ex += dt
            if self.quiet_in_ex >= self.gap_end:
                self._exhale_done()
                self.gap_t = self.quiet_in_ex
        else:
            self.gap_t += dt

    def is_exhale(self, st) -> bool:
        if st.kind == "voice":
            return False
        if st.active and st.kind in EXHALE_KINDS:
            return True
        if self.mode == "nose":
            # cichy wydech nosem: nie przekracza progu gier, ale wyraźnie wystaje ponad szum tła
            return (st.db - st.noise_db) >= NOSE_MARGIN_DB and st.f0 <= 0
        return False

    def _exhale_done(self):
        self.exhaling = False
        self.breaths += 1
        d = self.ex_t
        long_enough = d >= 0.75 * self.exhale_s
        calm_gap = self.last_gap is None or (0.5 <= self.last_gap <= max(d, self.inhale_s * 1.5))
        if long_enough and calm_gap:
            self.good += 1
            self.last_result = "good"
            self.sleep = min(1.0, self.good / self.need)
            if self.good >= self.need:
                self.rest = 5.0
                self.reward(QPointF(self.width() * 0.5, self.height() * 0.3))
        elif not long_enough:
            self.last_result = "short"          # nic nie tracimy, po prostu jeszcze nie ten
        else:
            self.last_result = "fast"           # wdech za krótki: oddech za szybki

    def _stirred(self):
        if self.stir < 0.5:
            self.sleep = max(0.0, self.sleep - 0.15)
            self.good = max(0, self.good - 1)
        self.stir = 1.0
        self.last_result = "loud"

    # ---------- rysowanie (spokojnie: bez migania, ruch wolniejszy niż oddech) ----------
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        low = self.low_stim
        # tło powoli ciemnieje, gdy zwierzątko zasypia (zmiana rozłożona na kilka oddechów)
        day_top, day_bot = ("#E4E6E8", "#D6DADD") if low else ("#DDE8F3", "#C9D8EA")
        night_top, night_bot = ("#B9BDC2", "#A9AEB4") if low else ("#9FB0C8", "#8C9DB8")
        s = self.sleep
        top = QColor(*[int(a + (b - a) * s) for a, b in zip(QColor(day_top).getRgb()[:3], QColor(night_top).getRgb()[:3])])
        bot = QColor(*[int(a + (b - a) * s) for a, b in zip(QColor(day_bot).getRgb()[:3], QColor(night_bot).getRgb()[:3])])
        self.sky(p, top.name(), bot.name())
        cx, cy = w * 0.5, h * 0.5
        R = min(w, h) * 0.22
        # koło prowadzące: rośnie przy wdechu, maleje przy wydechu
        phase, prog = self.guide_phase()
        k = (0.5 - 0.5 * math.cos(math.pi * prog))
        scale = 1.0 + 0.25 * (k if phase == "in" else 1 - k)
        ring = QColor("#8E959C" if low else "#7F9CC0")
        ring.setAlpha(120)
        p.setPen(QPen(ring, max(3.0, R * 0.05)))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(QPointF(cx, cy), R * 1.25 * scale, R * 1.25 * scale)
        # poduszka i kocyk
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#EDEDED" if low else "#F4EEE2"))
        p.drawEllipse(QPointF(cx, cy + R * 0.55), R * 1.15, R * 0.35)
        # zwierzątko (lekko „podskakuje”, gdy się poruszy; bez drgań)
        size = R * 1.25
        dy = -self.stir * R * 0.12
        self._pet(p, QPointF(cx, cy + dy), size)
        p.setBrush(QColor("#CFCFCF" if low else "#B9C9E6"))
        blanket = QRectF(cx - R * 1.05, cy + R * 0.25 + (1 - self.sleep) * R * 0.15, R * 2.1, R * 0.7)
        p.drawRoundedRect(blanket, R * 0.25, R * 0.25)
        # „z z z” – im głębszy sen, tym więcej, stoją w miejscu
        if self.sleep > 0.3:
            f = QFont("Segoe UI", 1, QFont.Bold)
            f.setPixelSize(int(R * 0.28))
            p.setFont(f)
            p.setPen(QColor(70, 70, 90, 150))
            n = 1 + int(self.sleep * 2.99)
            for i in range(n):
                p.drawText(QPointF(cx + R * (0.7 + i * 0.25), cy - R * (0.7 + i * 0.3)), "z")
        # kropki oddechów: ile dobrych z ilu potrzeba
        dot = max(8.0, R * 0.08)
        x0 = cx - (self.need - 1) * dot * 1.5
        for i in range(self.need):
            col = QColor("#6E6E6E" if low else "#5C7FA8")
            if i >= self.good:
                col.setAlpha(60)
            p.setBrush(col)
            p.setPen(Qt.NoPen)
            p.drawEllipse(QPointF(x0 + i * dot * 3, h * 0.14), dot, dot)
        name = self.pet[1]
        if self.rest > 0:
            f_win = QFont("Segoe UI Emoji", 1, QFont.Bold)
            f_win.setPixelSize(int(max(24.0, R * 0.42)))
            p.setFont(f_win)
            p.setPen(QColor(50, 60, 70))
            p.drawText(QRectF(cx - R * 2, cy - R * 1.35, R * 4, R * 0.9), Qt.AlignCenter, "👏  😊  👏")
            text = f"Wygrana! {name} śpi. Pięknie oddychasz! 👏 😊 👏"
        elif self.last_result == "loud" and self.stir > 0.2:
            text = f"Ciii… {name.lower()} się poruszył. Spokojnie, cichutko."
        elif phase == "in":
            text = "Wdech nosem…"
        elif self.mode == "nose":
            text = "Długi, powolny wydech nosem…"
        else:
            text = "Długi wydech ustami… fffff"
        self.caption(p, text)
        p.end()

    def _pet(self, p, c: QPointF, size):
        from ...ui.widgets import emoji_pixmap
        key = (int(size), self.low_stim)
        cache = getattr(self, "_pet_cache", None)
        if cache is None or cache[0] != key:
            self._pet_cache = (key, emoji_pixmap(self.pet[0], int(size), grey=self.low_stim))
        pm = self._pet_cache[1]
        p.save()
        p.setOpacity(1.0 - 0.25 * self.sleep)
        p.drawPixmap(int(c.x() - pm.width() / 2), int(c.y() - pm.height() / 2), pm)
        p.restore()


BREATH_CLASSES = {"sleep": SleepPetGame}
