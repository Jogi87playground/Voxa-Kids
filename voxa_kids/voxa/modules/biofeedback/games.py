"""Spokojne mikrogry sterowane głosem. Każda próba się liczy, nie ma porażek.

Każda gra dostaje co klatkę stan z analizatora (`VoiceState`) i rysuje się QPainterem.
Profil Low-Stimulation: stonowane kolory, wolniejszy ruch, brak efektów cząsteczkowych.
"""
import math
import random

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QBrush, QPixmap
from PySide6.QtWidgets import QWidget

GAMES = {
    "balloon": ("🎈 Wiatrak i balon",
                "Długie „aaaa”, „uuuu” albo dmuchnięcie kręci wiatrakiem i unosi balon do chmurki. "
                "Ćwiczy długość fonacji i wydechu."),
    "frog": ("🐸 Skacząca żabka",
             "Każdy krótki dźwięk („pa”, „bum”, klaśnięcie) to jeden skok żabki po liściach. "
             "Ćwiczy sylaby i rytm."),
    "wake": ("🐻 Obudź zwierzątko",
             "Dowolny dźwięk powoli budzi śpiącego misia. Dla dzieci, które dopiero zaczynają "
             "wydawać dźwięki."),
    # ---- DSP v2: wysokość głosu i rodzaj dźwięku ----
    "plane": ("✈️ Samolot (wysokość głosu)",
              "Samolot leci wyżej przy wyższym „uuuu” i niżej przy niższym. Zbiera gwiazdki na różnych "
              "wysokościach. Ćwiczy kontrolę tonu głosu (intonację)."),
    "snake": ("🐍 Wąż i pszczoła",
              "Syczące „sss”/„szsz” prowadzi węża, dźwięczne „zzz”/„bzz”/„uuu” – pszczołę. Ćwiczy "
              "różnicowanie głosek bezdźwięcznych i dźwięcznych."),
    "dandelion": ("🌼 Dmuchawiec",
                  "Tylko czysty wydech (dmuchanie bez głosu) rozwiewa nasionka. Krzyk i „aaa” nie działają. "
                  "Ćwiczy ukierunkowany, cichy wydech."),
    # ---- v0.5 ----
    "mouse": ("🐭 Cicha myszka i śpiący kotek",
              "Myszka idzie po ser, gdy głos jest spokojny, w zielonej strefie. Za głośno: kotek leniwie "
              "otwiera oko, myszka czeka. Ćwiczy siłę głosu („złoty środek”)."),
    "parrot": ("🦜 Papuga Echo",
               "Dziecko mówi, robi krótką pauzę, a papuga powtarza to zabawnym głosem. Ćwiczy naprzemienność "
               "„moja kolej, twoja kolej”. Głos zostaje tylko w pamięci, nic nie jest zapisywane."),
    "train": ("🚂 Pociąg na światłach",
              "Zielone światło: głos napędza lokomotywę. Czerwone na stacji: chwila ciszy, żeby zwierzątka "
              "wsiadły. Ćwiczy start i stop mowy na sygnał."),
    "fog": ("🪟 Zaparowane okno",
            "Każdy dźwięk lub dmuchnięcie ściera mgłę z karty dziecka. Na koniec lektor nazywa obrazek. "
            "Ćwiczy fonację i utrwala słownictwo z bieżącego poziomu."),
    "woodpecker": ("🥁 Dzięcioł i bębenek",
                   "Dzięcioł wystukuje rytm (● krótki, ━ długi), a dziecko powtarza go głosem. Ćwiczy pamięć "
                   "słuchową, sekwencje i długość sylab."),
    "rainbow": ("🌈 Zjeżdżalnia na tęczy",
                "Kropelka wjeżdża po tęczy, gdy głos płynnie idzie w górę („uuuUUU”), i zjeżdża, gdy idzie "
                "w dół. Ćwiczy melodię mowy (prozodię)."),
}


def _mix(c1, c2, t):
    a, b = QColor(c1), QColor(c2)
    return QColor(int(a.red() + (b.red() - a.red()) * t), int(a.green() + (b.green() - a.green()) * t),
                  int(a.blue() + (b.blue() - a.blue()) * t))


class RewardIcon:
    """Rysuje ulubioną nagrodę dziecka: gwiazdkę, emoji (🚂 🦖 🐱 …) albo okrągłe zdjęcie."""

    def __init__(self, kind="stars", emoji="⭐", photo_path=None):
        self.kind = kind
        self.emoji = emoji
        self.photo = QPixmap(photo_path) if (kind == "photo" and photo_path) else None
        if self.photo is not None and self.photo.isNull():
            self.photo = None
        self._cache = {}

    @classmethod
    def for_child(cls, child):
        from ...rewards import REWARDS, reward_kind
        from ...speaker import abs_media
        k = reward_kind(child)
        return cls(k, REWARDS[k][1], abs_media((child or {}).get("reward_photo")) if k == "photo" else None)

    @property
    def is_star(self):
        return self.kind == "stars" or (self.kind == "photo" and self.photo is None)

    def _pix(self, size):
        size = max(8, int(size) // 4 * 4)
        if size in self._cache:
            return self._cache[size]
        pm = QPixmap(size, size)
        pm.fill(Qt.transparent)
        q = QPainter(pm)
        q.setRenderHint(QPainter.Antialiasing)
        q.setRenderHint(QPainter.SmoothPixmapTransform)
        if self.photo is not None:
            clip = QPainterPath()
            clip.addEllipse(QRectF(1, 1, size - 2, size - 2))
            q.setClipPath(clip)
            src = self.photo.scaled(size, size, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            q.drawPixmap((size - src.width()) // 2, (size - src.height()) // 2, src)
            q.setClipping(False)
            q.setPen(QPen(QColor("#FFFFFF"), max(2, size // 16)))
            q.setBrush(Qt.NoBrush)
            q.drawEllipse(QRectF(1, 1, size - 2, size - 2))
        else:
            f = QFont("Segoe UI Emoji")
            f.setPixelSize(int(size * 0.8))
            q.setFont(f)
            q.drawText(QRectF(0, 0, size, size), Qt.AlignCenter, self.emoji)
        q.end()
        self._cache[size] = pm
        return pm

    def draw(self, p, c: QPointF, r, color=None, alpha=1.0):
        if self.is_star:
            p.setPen(Qt.NoPen)
            col = QColor(color or "#FFC93C")
            col.setAlphaF(max(0.0, min(1.0, alpha)))
            p.setBrush(col)
            BioGame._star(p, c, r)
            return
        pm = self._pix(r * 2.2)
        p.save()
        p.setOpacity(max(0.0, min(1.0, alpha)))
        p.drawPixmap(int(c.x() - pm.width() / 2), int(c.y() - pm.height() / 2), pm)
        p.restore()


class BioGame(QWidget):
    rewarded = Signal()   # cel osiągnięty – host może pochwalić
    praise_ok = True      # czy host może po nagrodzie mówić „Brawo!” (Papuga i Dzięcioł same mówią)

    def __init__(self, settings: dict, low_stim: bool, animations: bool, parent=None):
        super().__init__(parent)
        self.s = settings
        self.low_stim = low_stim
        self.anim = animations and not low_stim
        self.rewards = 0
        self.t = 0.0
        self.state = None
        self._sparks = []
        self.ctx = {}
        self.icon = RewardIcon()
        self.setAttribute(Qt.WA_OpaquePaintEvent, True)

    def bind(self, ctx: dict):
        """Kontekst od ekranu: db, child, speaker, mic. Gry, które go potrzebują, nadpisują `setup`."""
        self.ctx = ctx or {}
        self.icon = RewardIcon.for_child(self.ctx.get("child"))
        self.setup()

    def setup(self):
        pass

    def caption(self, p, text, y=0.88, alpha=170):
        if not text:
            return
        w, h = self.width(), self.height()
        f = QFont("Segoe UI", 1, QFont.Bold)
        f.setPixelSize(max(18, int(h * 0.04)))
        p.setFont(f)
        p.setPen(QColor(40, 40, 40, alpha))
        p.drawText(QRectF(0, h * y, w, h * 0.1), Qt.AlignCenter, text)

    def emoji(self, p, c: QPointF, size, text):
        f = QFont("Segoe UI Emoji")
        f.setPixelSize(max(8, int(size)))
        p.setFont(f)
        p.setPen(QColor("#000000"))
        p.drawText(QRectF(c.x() - size, c.y() - size, size * 2, size * 2), Qt.AlignCenter, text)

    # --- do nadpisania ---
    def tick(self, state, dt):
        self.t += dt
        self.state = state
        self._sparks = [(x, y, vx, vy - 30 * dt, life - dt) for x, y, vx, vy, life in self._sparks if life > 0]
        self._sparks = [(x + vx * dt, y - vy * dt, vx, vy, life) for x, y, vx, vy, life in self._sparks]

    def reward(self, at: QPointF):
        self.rewards += 1
        self.rewarded.emit()
        if self.anim:
            for _ in range(18):
                a = random.uniform(0, 2 * math.pi)
                v = random.uniform(60, 180)
                self._sparks.append((at.x(), at.y(), math.cos(a) * v, math.sin(a) * v + 60, 1.4))

    def draw_sparks(self, p):
        p.setPen(Qt.NoPen)
        star = self.icon.is_star
        for i, (x, y, _, _, life) in enumerate(self._sparks):
            if not star and i % 3:          # mniej obrazków niż gwiazdek – spokojniej i lżej
                continue
            self.icon.draw(p, QPointF(x, y), 9 if star else 16, alpha=life)

    @staticmethod
    def _star(p, c: QPointF, r):
        path = QPainterPath()
        for i in range(10):
            rr = r if i % 2 == 0 else r * 0.45
            a = -math.pi / 2 + i * math.pi / 5
            pt = QPointF(c.x() + rr * math.cos(a), c.y() + rr * math.sin(a))
            path.moveTo(pt) if i == 0 else path.lineTo(pt)
        path.closeSubpath()
        p.drawPath(path)

    def sky(self, p, top, bottom):
        g = QLinearGradient(0, 0, 0, self.height())
        g.setColorAt(0, QColor(top))
        g.setColorAt(1, QColor(bottom))
        p.fillRect(self.rect(), g)

    def draw_score(self, p, color):
        if not self.rewards:
            return
        col = "#F2B84B" if not self.low_stim else "#9AA79F"
        step = 34 if self.icon.is_star else 40
        for i in range(min(self.rewards, 10)):
            self.icon.draw(p, QPointF(30 + i * step, 30), 13 if self.icon.is_star else 17, color=col)


# ======================================================================== balon
class BalloonGame(BioGame):
    """Wiatrak kręci się z bieżącą głośnością, balon rośnie z czasem trwania dźwięku."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.angle = 0.0
        self.spin = 0.0
        self.progress = 0.0     # 0..1 wysokość balonu
        self.celebrate = 0.0
        self.goal = float(self.s.get("balloon_goal_s", 3.0))

    def tick(self, st, dt):
        super().tick(st, dt)
        target = (0.25 + st.level) * 720 if st.active else 0.0
        k = 2.0 if not self.low_stim else 1.0
        self.spin += (target - self.spin) * min(1.0, k * dt)
        self.angle = (self.angle + self.spin * dt) % 360
        if self.celebrate > 0:
            self.celebrate -= dt
            if self.celebrate <= 0:
                self.progress = 0.0
            return
        if st.active:
            self.progress += dt / self.goal
        else:
            self.progress = max(0.0, self.progress - dt / (self.goal * 6))  # bardzo powoli w dół
        if self.progress >= 1.0:
            self.progress = 1.0
            self.celebrate = 2.5
            self.reward(self._balloon_center())

    def _balloon_center(self):
        w, h = self.width(), self.height()
        top, bottom = h * 0.2, h * 0.72
        return QPointF(w * 0.66, bottom - (bottom - top) * self.progress)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        if self.low_stim:
            self.sky(p, "#E4EAEE", "#EEF0EE")
            grass, balloon_c, cloud_c = QColor("#C9D3CB"), QColor("#C99A9A"), QColor("#F7F7F5")
        else:
            self.sky(p, "#8FD3FF", "#E9F7FF")
            grass, balloon_c, cloud_c = QColor("#8BD17C"), QColor("#FF6B6B"), QColor("#FFFFFF")

        # chmurka-cel
        p.setPen(Qt.NoPen)
        p.setBrush(cloud_c)
        cx, cy = w * 0.66, h * 0.13
        for dx, dy, r in ((-50, 8, 38), (0, -6, 50), (52, 8, 40), (0, 22, 40)):
            p.drawEllipse(QPointF(cx + dx, cy + dy), r * 1.2, r)
        # trawa
        p.setBrush(grass)
        p.drawRect(QRectF(0, h * 0.8, w, h * 0.2))

        # wiatrak
        bx, by = w * 0.24, h * 0.42
        p.setBrush(QColor("#E9D8B4") if not self.low_stim else QColor("#D9D6CF"))
        p.drawPolygon([QPointF(bx - 26, h * 0.8), QPointF(bx + 26, h * 0.8), QPointF(bx + 10, by),
                       QPointF(bx - 10, by)])
        p.save()
        p.translate(bx, by)
        p.rotate(self.angle)
        blade_cols = (["#FFD166", "#06D6A0", "#118AB2", "#EF476F"] if not self.low_stim
                      else ["#B7C4BB", "#C9D1CB", "#B7C4BB", "#C9D1CB"])
        L = min(w, h) * 0.2
        for i in range(4):
            p.setBrush(QColor(blade_cols[i]))
            p.drawPolygon([QPointF(0, 0), QPointF(L * 0.25, -L * 0.18), QPointF(L, -L * 0.12),
                           QPointF(L, L * 0.05)])
            p.rotate(90)
        p.restore()
        p.setBrush(QColor("#555"))
        p.drawEllipse(QPointF(bx, by), 8, 8)

        # balon na sznurku
        c = self._balloon_center()
        r = min(w, h) * 0.085
        p.setPen(QPen(QColor("#666"), 2))
        sway = math.sin(self.t * 1.3) * 6 if self.anim else 0
        p.drawLine(QPointF(c.x() + sway * 0.3, c.y() + r * 1.2), QPointF(c.x() + sway, c.y() + r * 3.2))
        p.setPen(Qt.NoPen)
        p.setBrush(balloon_c)
        p.drawEllipse(QPointF(c.x(), c.y()), r, r * 1.2)
        p.setBrush(QColor(255, 255, 255, 110))
        p.drawEllipse(QPointF(c.x() - r * 0.35, c.y() - r * 0.45), r * 0.22, r * 0.32)

        # pasek postępu (wysokość) – delikatny
        p.setBrush(QColor(0, 0, 0, 25))
        p.drawRoundedRect(QRectF(w * 0.9, h * 0.2, 18, h * 0.52), 9, 9)
        p.setBrush(QColor("#F28C38") if not self.low_stim else QColor("#7D9483"))
        hh = h * 0.52 * self.progress
        p.drawRoundedRect(QRectF(w * 0.9, h * 0.72 - hh, 18, hh), 9, 9)

        self.draw_sparks(p)
        self.draw_score(p, None)
        p.end()


# ======================================================================== żabka
class FrogGame(BioGame):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.n = int(self.s.get("frog_leaves", 6))
        self.pos = 0
        self.queue = 0
        self.jump_t = None      # postęp bieżącego skoku 0..1
        self.jump_dur = 0.38 if not self.low_stim else 0.55
        self.rest = 0.0

    def tick(self, st, dt):
        super().tick(st, dt)
        for e in st.events:
            if e[0] == "onset":
                self.queue = min(self.queue + 1, 3)
        if self.rest > 0:
            self.rest -= dt
            if self.rest <= 0:
                self.pos = 0
            return
        if self.jump_t is None and self.queue > 0:
            self.queue -= 1
            self.jump_t = 0.0
        if self.jump_t is not None:
            self.jump_t += dt / self.jump_dur
            if self.jump_t >= 1.0:
                self.jump_t = None
                self.pos += 1
                if self.pos >= self.n - 1:
                    self.pos = self.n - 1
                    self.queue = 0
                    self.rest = 2.5
                    self.reward(self._leaf(self.pos))

    def _leaf(self, i):
        w, h = self.width(), self.height()
        margin = w * 0.1
        x = margin + (w - 2 * margin) * i / max(1, self.n - 1)
        y = h * 0.62 + math.sin(i * 1.7) * h * 0.06
        return QPointF(x, y)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        if self.low_stim:
            self.sky(p, "#E8ECEA", "#DCE4E2")
            water, leaf_c, frog_c = QColor("#C8D6D6"), QColor("#AFC2B3"), QColor("#8FA897")
        else:
            self.sky(p, "#BDE8FF", "#E9F7FF")
            water, leaf_c, frog_c = QColor("#5DADE2"), QColor("#58C46A"), QColor("#2ECC71")
        p.setPen(Qt.NoPen)
        p.setBrush(water)
        p.drawRect(QRectF(0, h * 0.45, w, h * 0.55))
        lr = min(w / (self.n * 2.6), h * 0.09)
        for i in range(self.n):
            c = self._leaf(i)
            p.setBrush(leaf_c.darker(108) if i == self.n - 1 else leaf_c)
            p.drawEllipse(c, lr * 1.35, lr * 0.55)
        # mucha/słoneczko na mecie
        goal = self._leaf(self.n - 1)
        p.setBrush(QColor("#FFD166") if not self.low_stim else QColor("#D8D2BE"))
        p.drawEllipse(QPointF(goal.x(), goal.y() - lr * 2.6), lr * 0.5, lr * 0.5)

        # żabka
        a = self._leaf(self.pos)
        if self.jump_t is not None and self.pos + 1 < self.n:
            b = self._leaf(self.pos + 1)
            t = self.jump_t
            fx = a.x() + (b.x() - a.x()) * t
            fy = a.y() + (b.y() - a.y()) * t - math.sin(math.pi * t) * h * 0.18
        else:
            fx, fy = a.x(), a.y()
        bob = math.sin(self.t * 2.0) * 2 if self.anim and self.jump_t is None else 0
        fr = lr * 0.75
        fy = fy - fr * 0.6 + bob
        p.setBrush(frog_c)
        p.drawEllipse(QPointF(fx, fy), fr * 1.15, fr * 0.9)
        for dx in (-0.5, 0.5):
            p.setBrush(frog_c)
            p.drawEllipse(QPointF(fx + dx * fr, fy - fr * 0.75), fr * 0.36, fr * 0.36)
            p.setBrush(QColor("white"))
            p.drawEllipse(QPointF(fx + dx * fr, fy - fr * 0.75), fr * 0.24, fr * 0.24)
            p.setBrush(QColor("#222"))
            p.drawEllipse(QPointF(fx + dx * fr, fy - fr * 0.72), fr * 0.11, fr * 0.11)
        p.setPen(QPen(QColor("#1E6B3A"), 3))
        p.drawArc(QRectF(fx - fr * 0.45, fy - fr * 0.25, fr * 0.9, fr * 0.6), 200 * 16, 140 * 16)

        self.draw_sparks(p)
        self.draw_score(p, None)
        p.end()


# ======================================================================== miś
class WakeGame(BioGame):
    COLORS = ["#B9825A", "#C9A27E", "#9C7B63", "#D4A373"]
    LOW = ["#B8ADA3", "#C2BAB2", "#AFA79F", "#BDB5AD"]

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.wake = 0.0
        self.awake_t = 0.0
        self.color_i = 0
        self.need = float(self.s.get("wake_need_s", 1.5))  # sekundy dźwięku do pełnego obudzenia

    def tick(self, st, dt):
        super().tick(st, dt)
        if self.awake_t > 0:
            self.awake_t -= dt
            if self.awake_t <= 0:
                self.wake = 0.0
                self.color_i = (self.color_i + 1) % len(self.COLORS)
            return
        if st.active:
            self.wake += dt / self.need * (0.6 + st.level)
        else:
            self.wake = max(0.0, self.wake - dt * 0.08)
        for e in st.events:
            if e[0] == "onset":
                self.wake += 0.12  # nawet krótki dźwięk coś zmienia
        if self.wake >= 1.0:
            self.wake = 1.0
            self.awake_t = 3.5
            self.reward(QPointF(self.width() / 2, self.height() * 0.35))

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        night = 1.0 - self.wake
        if self.low_stim:
            self.sky(p, _mix("#E6E9EC", "#C9CED6", night * 0.6).name(), "#EEF0EE")
            body = QColor(self.LOW[self.color_i])
        else:
            self.sky(p, _mix("#FFF3C4", "#2B3A67", night).name(), _mix("#FFF8EC", "#4A5A8C", night).name())
            body = QColor(self.COLORS[self.color_i])
        p.setPen(Qt.NoPen)
        # słońce wschodzi razem z budzeniem
        if not self.low_stim:
            p.setBrush(_mix("#F6F1D5", "#FFD166", self.wake))
            p.drawEllipse(QPointF(w * 0.82, h * (0.5 - 0.32 * self.wake)), 45, 45)
        cx, cy = w / 2, h * 0.58
        R = min(w, h) * 0.2
        breathe = math.sin(self.t * 1.4) * R * 0.02 if self.wake < 1 else 0
        # uszy
        p.setBrush(body)
        for dx in (-0.75, 0.75):
            p.drawEllipse(QPointF(cx + dx * R, cy - R * 0.8), R * 0.32, R * 0.32)
        p.setBrush(body.lighter(125))
        for dx in (-0.75, 0.75):
            p.drawEllipse(QPointF(cx + dx * R, cy - R * 0.8), R * 0.17, R * 0.17)
        # głowa
        p.setBrush(body)
        p.drawEllipse(QPointF(cx, cy), R + breathe, R * 0.92 + breathe)
        # pyszczek
        p.setBrush(body.lighter(135))
        p.drawEllipse(QPointF(cx, cy + R * 0.32), R * 0.42, R * 0.3)
        p.setBrush(QColor("#3B2A20"))
        p.drawEllipse(QPointF(cx, cy + R * 0.2), R * 0.11, R * 0.08)
        # oczy: od kreski do otwartych
        open_ = max(0.0, min(1.0, (self.wake - 0.3) / 0.7))
        for dx in (-0.38, 0.38):
            ex, ey = cx + dx * R, cy - R * 0.18
            if open_ < 0.08:
                p.setPen(QPen(QColor("#3B2A20"), max(3, R * 0.04)))
                p.setBrush(Qt.NoBrush)
                p.drawArc(QRectF(ex - R * 0.13, ey - R * 0.08, R * 0.26, R * 0.16), 200 * 16, 140 * 16)
                p.setPen(Qt.NoPen)
            else:
                p.setBrush(QColor("white"))
                p.drawEllipse(QPointF(ex, ey), R * 0.13, R * 0.13 * open_)
                p.setBrush(QColor("#3B2A20"))
                p.drawEllipse(QPointF(ex, ey), R * 0.07, R * 0.07 * open_)
        # uśmiech po obudzeniu
        if self.awake_t > 0:
            p.setPen(QPen(QColor("#3B2A20"), max(3, R * 0.035)))
            p.setBrush(Qt.NoBrush)
            p.drawArc(QRectF(cx - R * 0.2, cy + R * 0.25, R * 0.4, R * 0.25), 200 * 16, 140 * 16)
            p.setPen(Qt.NoPen)
        # Zzz
        if self.wake < 0.5:
            f = QFont("Segoe UI", 1, QFont.Bold)
            p.setPen(QColor(255, 255, 255, int(200 * (1 - self.wake * 2))) if not self.low_stim
                     else QColor(90, 100, 95, int(160 * (1 - self.wake * 2))))
            for i, s in enumerate((0.9, 1.2, 1.5)):
                f.setPixelSize(int(R * 0.18 * s))
                p.setFont(f)
                drift = (self.t * 0.4 + i * 0.33) % 1.0 if self.anim else i * 0.3
                p.drawText(QPointF(cx + R * (0.9 + i * 0.25), cy - R * (0.9 + drift * 0.9)), "z")
        # pasek budzenia
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 30))
        p.drawRoundedRect(QRectF(w * 0.3, h * 0.9, w * 0.4, 16), 8, 8)
        p.setBrush(QColor("#FFD166") if not self.low_stim else QColor("#9AA79F"))
        p.drawRoundedRect(QRectF(w * 0.3, h * 0.9, w * 0.4 * self.wake, 16), 8, 8)

        self.draw_sparks(p)
        self.draw_score(p, None)
        p.end()


# ======================================================================== samolot (F0)
class PlaneGame(BioGame):
    """Wysokość samolotu = wysokość głosu (pitch 0..1). Gwiazdki pojawiają się na różnych wysokościach."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.y = 0.5            # 0 = dół, 1 = góra
        self.scroll = 0.0
        self.stars = []         # [x (0..1 szerokości), wysokość 0..1]
        self._spawn = 0.0
        self.collected = 0

    def tick(self, st, dt):
        super().tick(st, dt)
        if st.kind == "voice" and st.f0:
            target = st.pitch
            self.y += (target - self.y) * min(1.0, (5.0 if not self.low_stim else 3.0) * dt)
        elif not st.active:
            self.y += (0.15 - self.y) * min(1.0, 0.4 * dt)     # powolne lądowanie, bez kary
        speed = 0.12 if st.active else 0.04
        self.scroll += speed * dt
        self._spawn -= dt
        if self._spawn <= 0 and len(self.stars) < 3:
            # na zmianę nisko / wysoko, żeby ćwiczyć oba kierunki
            h = (0.2, 0.8, 0.5)[len(self.stars) % 3] if not self.stars else \
                (0.8 if self.stars[-1][1] < 0.5 else 0.2)
            self.stars.append([1.05, h])
            self._spawn = 3.5
        px = 0.22
        keep = []
        for sx, sy in self.stars:
            sx -= speed * dt * 1.6
            if abs(sx - px) < 0.04 and abs(sy - self.y) < 0.14:
                self.collected += 1
                self.reward(QPointF(sx * self.width(), self._yy(sy)))
                continue
            if sx > -0.05:
                keep.append([sx, sy])
        self.stars = keep

    def _yy(self, v):
        h = self.height()
        return h * 0.85 - v * h * 0.7

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        if self.low_stim:
            self.sky(p, "#E4EAEE", "#EEF0EE")
            plane_c, star_c, cloud_c = QColor("#8C9AA3"), QColor("#B9B49E"), QColor("#F4F5F3")
        else:
            self.sky(p, "#7EC8F5", "#E3F4FF")
            plane_c, star_c, cloud_c = QColor("#E74C3C"), QColor("#FFC93C"), QColor("#FFFFFF")
        p.setPen(Qt.NoPen)
        p.setBrush(cloud_c)
        for i in range(5):
            cx = ((i * 0.27 - self.scroll * 0.5) % 1.3 - 0.15) * w
            cy = h * (0.15 + 0.15 * (i % 3))
            p.drawEllipse(QPointF(cx, cy), 60, 22)
            p.drawEllipse(QPointF(cx + 30, cy - 10), 40, 20)
        # skala wysoko/nisko
        f = QFont("Segoe UI", 1, QFont.Bold)
        f.setPixelSize(max(14, int(h * 0.035)))
        p.setFont(f)
        p.setPen(QColor(0, 0, 0, 90))
        p.drawText(QPointF(12, self._yy(1.0)), "wysoko ⬆")
        p.drawText(QPointF(12, self._yy(0.0) + 20), "nisko ⬇")
        p.setPen(Qt.NoPen)
        for sx, sy in self.stars:
            p.setBrush(star_c)
            self._star(p, QPointF(sx * w, self._yy(sy)), max(16, h * 0.035))
        # samolot
        x, y = w * 0.22, self._yy(self.y)
        r = max(28, h * 0.05)
        p.setBrush(plane_c)
        body = QPainterPath()
        body.addRoundedRect(QRectF(x - r * 1.6, y - r * 0.35, r * 3.2, r * 0.7), r * 0.35, r * 0.35)
        p.drawPath(body)
        wing = QPainterPath()
        wing.moveTo(x - r * 0.2, y)
        wing.lineTo(x - r * 0.9, y + r * 1.0)
        wing.lineTo(x + r * 0.3, y)
        wing.closeSubpath()
        p.drawPath(wing)
        tail = QPainterPath()
        tail.moveTo(x - r * 1.4, y - r * 0.2)
        tail.lineTo(x - r * 1.8, y - r * 0.9)
        tail.lineTo(x - r * 1.0, y - r * 0.2)
        tail.closeSubpath()
        p.drawPath(tail)
        p.setBrush(QColor("white"))
        for i in range(3):
            p.drawEllipse(QPointF(x + r * (0.2 + i * 0.4), y - r * 0.05), r * 0.12, r * 0.12)
        self.draw_sparks(p)
        self.draw_score(p, None)
        p.end()


# ======================================================================== wąż i pszczoła (ZCR + dźwięczność)
class SnakeBeeGame(BioGame):
    """Syk (hiss) prowadzi węża do jabłka, głos dźwięczny (voice) prowadzi pszczołę do kwiatka."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.snake = 0.0
        self.bee = 0.0
        self.need = float(self.s.get("snake_need_s", 2.5))   # sekundy dźwięku do mety
        self.rest = 0.0
        self.last_kind = ""

    def tick(self, st, dt):
        super().tick(st, dt)
        self.last_kind = st.kind if st.active else ""
        if self.rest > 0:
            self.rest -= dt
            if self.rest <= 0:
                self.snake = self.bee = 0.0
            return
        if st.active and st.kind == "hiss":
            self.snake = min(1.0, self.snake + dt / self.need)
            if self.snake >= 1.0:
                self.rest = 2.5
                self.reward(QPointF(self.width() * 0.88, self.height() * 0.72))
        elif st.active and st.kind == "voice":
            self.bee = min(1.0, self.bee + dt / self.need)
            if self.bee >= 1.0:
                self.rest = 2.5
                self.reward(QPointF(self.width() * 0.88, self.height() * 0.3))

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        low = self.low_stim
        self.sky(p, "#E8EEE9" if low else "#C9F0FF", "#DDE6DF" if low else "#E8FFE0")
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#CBD8CC" if low else "#9BDB7E"))
        p.drawRect(QRectF(0, h * 0.55, w, h * 0.45))
        x0, x1 = w * 0.1, w * 0.85
        # meta: kwiatek (pszczoła) i jabłko (wąż)
        p.setBrush(QColor("#E3C6D2" if low else "#FF7AB6"))
        fx, fy = w * 0.88, h * 0.3
        for i in range(6):
            a = i * math.pi / 3
            p.drawEllipse(QPointF(fx + math.cos(a) * 22, fy + math.sin(a) * 22), 16, 16)
        p.setBrush(QColor("#E8DDB0" if low else "#FFD166"))
        p.drawEllipse(QPointF(fx, fy), 14, 14)
        p.setBrush(QColor("#D9B3B3" if low else "#E63946"))
        p.drawEllipse(QPointF(w * 0.88, h * 0.72), 26, 24)
        # pszczoła
        bx = x0 + (x1 - x0) * self.bee
        by = h * 0.3 + (math.sin(self.t * 6) * 6 if self.anim else 0)
        p.setBrush(QColor("#E0D7A8" if low else "#FFD43B"))
        p.drawEllipse(QPointF(bx, by), 34, 24)
        p.setBrush(QColor("#5B5B5B" if low else "#222"))
        for dx in (-10, 6):
            p.drawRect(QRectF(bx + dx, by - 23, 7, 46))
        p.setBrush(QColor(255, 255, 255, 170))
        p.drawEllipse(QPointF(bx - 4, by - 30), 16, 12)
        p.drawEllipse(QPointF(bx + 12, by - 28), 14, 10)
        # wąż: falujące segmenty
        sx = x0 + (x1 - x0) * self.snake
        sy = h * 0.72
        col = QColor("#A7BFA9" if low else "#2FBF71")
        p.setBrush(col)
        for i in range(10):
            ph = self.t * 4 if (self.anim and self.last_kind == "hiss") else 0
            p.drawEllipse(QPointF(sx - i * 18, sy + math.sin(i * 0.8 + ph) * 8), 16 - i * 0.6, 16 - i * 0.6)
        p.setBrush(QColor("white"))
        p.drawEllipse(QPointF(sx + 6, sy - 6), 5, 5)
        # podpowiedź, co teraz słychać (bez oceniania)
        f = QFont("Segoe UI", 1, QFont.Bold)
        f.setPixelSize(max(18, int(h * 0.04)))
        p.setFont(f)
        p.setPen(QColor(40, 40, 40, 160))
        label = {"hiss": "sssss… wąż pełznie", "voice": "bzzz… pszczoła leci",
                 "blow": "fffu… dmuchanie"}.get(self.last_kind, "„sss” dla węża, „zzz” dla pszczoły")
        p.drawText(QRectF(0, h * 0.88, w, h * 0.1), Qt.AlignCenter, label)
        self.draw_sparks(p)
        self.draw_score(p, None)
        p.end()


# ======================================================================== dmuchawiec (czysty wydech)
class DandelionGame(BioGame):
    """Nasionka odlatują tylko przy wydechu bez głosu ('blow'). Krzyk/„aaa” nic nie robi."""
    SEEDS = 24

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.need = float(self.s.get("blow_need_s", 2.0))
        self.blown = 0.0          # 0..1 ile nasion odleciało
        self.flying = []          # [x, y, vx, vy]
        self.rest = 0.0
        self.hint = ""

    def tick(self, st, dt):
        super().tick(st, dt)
        w, h = self.width(), self.height()
        self.flying = [[x + vx * dt, y + vy * dt, vx, vy - 4 * dt] for x, y, vx, vy in self.flying
                       if x < w + 30 and y > -30]
        self.hint = ""
        if self.rest > 0:
            self.rest -= dt
            if self.rest <= 0:
                self.blown = 0.0
            return
        if st.active and st.kind == "blow":
            before = int(self.blown * self.SEEDS)
            self.blown = min(1.0, self.blown + dt / self.need * (0.6 + st.level))
            after = int(self.blown * self.SEEDS)
            cx, cy = w * 0.4, h * 0.38
            for i in range(before, after):
                a = 2 * math.pi * i / self.SEEDS
                self.flying.append([cx + math.cos(a) * 60, cy + math.sin(a) * 60,
                                    random.uniform(120, 260), random.uniform(-60, -10)])
            if self.blown >= 1.0:
                self.rest = 3.0
                self.reward(QPointF(cx, cy))
        elif st.active and st.kind == "voice":
            self.hint = "Dmuchnij bez głosu: fffuuu"

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        low = self.low_stim
        self.sky(p, "#E6ECEE" if low else "#A8DBFF", "#EEF0EE" if low else "#F2FBFF")
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#CDD8CE" if low else "#7CCB6A"))
        p.drawRect(QRectF(0, h * 0.8, w, h * 0.2))
        cx, cy = w * 0.4, h * 0.38
        p.setPen(QPen(QColor("#8FA390" if low else "#3E8E41"), 6))
        p.drawLine(QPointF(cx, cy + 20), QPointF(cx, h * 0.82))
        p.setPen(QPen(QColor(160, 160, 160, 200), 2))
        left = self.SEEDS - int(self.blown * self.SEEDS)
        for i in range(left):
            a = 2 * math.pi * (i + int(self.blown * self.SEEDS)) / self.SEEDS
            ex, ey = cx + math.cos(a) * 60, cy + math.sin(a) * 60
            p.drawLine(QPointF(cx, cy), QPointF(ex, ey))
            p.setBrush(QColor("white"))
            p.drawEllipse(QPointF(ex, ey), 7, 7)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#B9A98A" if low else "#A47148"))
        p.drawEllipse(QPointF(cx, cy), 12, 12)
        p.setPen(QPen(QColor(150, 150, 150, 200), 2))
        for x, y, _, _ in self.flying:
            p.drawLine(QPointF(x, y), QPointF(x - 10, y + 10))
            p.setBrush(QColor("white"))
            p.drawEllipse(QPointF(x, y), 6, 6)
        if self.hint:
            f = QFont("Segoe UI", 1, QFont.Bold)
            f.setPixelSize(max(18, int(h * 0.04)))
            p.setFont(f)
            p.setPen(QColor(60, 60, 60, 170))
            p.drawText(QRectF(0, h * 0.86, w, h * 0.1), Qt.AlignCenter, self.hint)
        self.draw_sparks(p)
        self.draw_score(p, None)
        p.end()


GAME_CLASSES = {"balloon": BalloonGame, "frog": FrogGame, "wake": WakeGame,
                "plane": PlaneGame, "snake": SnakeBeeGame, "dandelion": DandelionGame}
