"""Ekran „Zegar i Sklepik” w Trybie Dziecka (uczenie bezbłędne, interaktywny zegar i lada sklepowa)."""
import math
import random
import time

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QKeySequence, QPainter, QPen, QShortcut
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget

from ...config import is_low_stim, pace_params, palette_for
from ...exercise_log import log_screen
from ...progression import after_run, apply_step
from ... import polish
from ...i18n import current, tr
from ...ui.auto_next import AutoNext
from ...ui.pacing import SpeechWaiter
from ...ui.restart import MIN_GAP_S, RESTART_EVENT, restart_button, restart_payload, style_restart
from ...ui.widgets import close_button
from .data import DEFAULT_LIFE, MODES, format_time, make_trials


def life_settings(db, child_id):
    data = dict(DEFAULT_LIFE)
    data.update(db.get_json(f"life:{child_id}", {}) or {})
    return data


class AnalogClockWidget(QWidget):
    """Czytelna tarcza zegara analogowego (z opcją interaktywnego obracania wskazówek)."""
    timeChanged = Signal(int, int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.hour = 3
        self.minute = 0
        self.interactive = False
        self.pal = {"bg": "#FFF8EC", "tile": "#FFFFFF", "tile_border": "#F2B84B",
                    "text": "#3A2E1F", "accent": "#F28C38", "bar": "#FDE7C2"}
        self.low_stim = False
        self.hint_time = None   # (h, m) podpowiedzi po pomyłce
        self.setMinimumHeight(230)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def set_clock(self, h: int, m: int, palette: dict, low_stim: bool = False, interactive: bool = False):
        self.hour = int(h)
        self.minute = int(m) % 60
        self.pal = palette
        self.low_stim = low_stim
        self.interactive = interactive
        self.hint_time = None
        self.setCursor(Qt.PointingHandCursor if interactive else Qt.ArrowCursor)
        self.update()

    def step_minutes(self, delta_m: int):
        total = ((self.hour * 60 + self.minute + delta_m) % (12 * 60))
        h = (total // 60) or 12
        m = total % 60
        self.hour, self.minute = h, m
        self.timeChanged.emit(self.hour, self.minute)
        self.update()

    def mousePressEvent(self, ev):
        if not self.interactive:
            return super().mousePressEvent(ev)
        pos = QPointF(ev.position()) if hasattr(ev, "position") else QPointF(ev.pos())
        cx, cy = self.width() / 2, self.height() / 2
        R = min(self.width(), self.height()) * 0.42
        dx, dy = pos.x() - cx, pos.y() - cy
        dist = math.hypot(dx, dy)
        if dist < R * 0.12 or dist > R * 1.15:
            return
        ang = (math.degrees(math.atan2(dy, dx)) + 90.0) % 360.0
        if dist < R * 0.62:
            # Wewnętrzny krąg ustawia godzinę (1..12)
            h = int(round(ang / 30.0)) % 12 or 12
            self.hour = h
        else:
            # Zewnętrzny krąg ustawia minuty z przyciąganiem co 15 min
            m = (int(round(ang / 90.0)) * 15) % 60
            self.minute = m
        self.timeChanged.emit(self.hour, self.minute)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cx, cy = self.width() / 2, self.height() / 2
        R = min(self.width(), self.height()) * 0.42
        c_center = QPointF(cx, cy)

        # Obudowa i tarcza
        rim = QColor("#6E7F75" if self.low_stim else "#3B5998")
        p.setPen(QPen(rim, max(5.0, R * 0.06)))
        p.setBrush(QColor(self.pal["tile"]))
        p.drawEllipse(c_center, R, R)

        # Kreski minutowe i cyfry 1..12
        f_num = QFont("Segoe UI", max(11, int(R * 0.14)), QFont.Bold)
        p.setFont(f_num)
        for i in range(1, 13):
            rad = math.radians(i * 30 - 90)
            p1 = QPointF(cx + R * 0.88 * math.cos(rad), cy + R * 0.88 * math.sin(rad))
            p2 = QPointF(cx + R * 0.96 * math.cos(rad), cy + R * 0.96 * math.sin(rad))
            p.setPen(QPen(QColor(self.pal["text"]), 3 if i % 3 == 0 else 1.8))
            p.drawLine(p1, p2)
            tx = cx + R * 0.73 * math.cos(rad)
            ty = cy + R * 0.73 * math.sin(rad)
            p.drawText(QRectF(tx - 24, ty - 18, 48, 36), Qt.AlignCenter, str(i))

        # Łagodny cień podpowiedzi wskazówek (gdy dziecko potrzebuje pomocy)
        if self.hint_time is not None:
            hh, hm = self.hint_time
            self._draw_hands(p, c_center, R, hh, hm, ghost=True)

        self._draw_hands(p, c_center, R, self.hour, self.minute, ghost=False)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(self.pal["text"]))
        p.drawEllipse(c_center, max(5.0, R * 0.045), max(5.0, R * 0.045))
        p.end()

    def _draw_hands(self, p: QPainter, c: QPointF, R: float, h: int, m: int, ghost: bool = False):
        h12 = (h % 12) + (m / 60.0)
        h_rad = math.radians(h12 * 30.0 - 90.0)
        m_rad = math.radians(m * 6.0 - 90.0)
        h_col = QColor("#4F5D56" if self.low_stim else "#D35400")
        m_col = QColor("#6E7B85" if self.low_stim else "#1F618D")
        if ghost:
            h_col.setAlpha(95)
            m_col.setAlpha(95)
        pen_style = Qt.DashLine if ghost else Qt.SolidLine
        # Krótka, grubsza wskazówka godzinowa
        p.setPen(QPen(h_col, max(6.0, R * 0.065), pen_style, Qt.RoundCap))
        p.drawLine(c, QPointF(c.x() + R * 0.50 * math.cos(h_rad), c.y() + R * 0.50 * math.sin(h_rad)))
        # Długa, węższa wskazówka minutowa
        p.setPen(QPen(m_col, max(4.0, R * 0.042), pen_style, Qt.RoundCap))
        p.drawLine(c, QPointF(c.x() + R * 0.76 * math.cos(m_rad), c.y() + R * 0.76 * math.sin(m_rad)))


class MoneyVisualWidget(QWidget):
    """Rysuje czytelne polskie monety (1, 2, 5 zł) i banknoty (10, 20, 50, 100 zł) oraz oś reszty."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.coins = []
        self.jumps = []
        self.price_info = None   # (emoji, nazwa, cena, zapłacono)
        self.pal = {"bg": "#FFF8EC", "tile": "#FFFFFF", "tile_border": "#F2B84B",
                    "text": "#3A2E1F", "accent": "#F28C38", "bar": "#FDE7C2"}
        self.low_stim = False
        self.setMinimumHeight(185)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def set_money(self, coins: list, palette: dict, low_stim: bool = False, price_info=None, jumps=None):
        self.coins = list(coins)
        self.pal = palette
        self.low_stim = low_stim
        self.price_info = price_info
        self.jumps = list(jumps or [])
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        box = QRectF(self.rect()).adjusted(10, 6, -10, -6)
        p.setPen(QPen(QColor(self.pal["tile_border"]), 2.5))
        p.setBrush(QColor(self.pal["tile"]))
        p.drawRoundedRect(box, 18, 18)

        top_y = box.top() + 12
        if self.price_info:
            emo, prod, price, paid = self.price_info
            p.setFont(QFont("Segoe UI", 18, QFont.Bold))
            p.setPen(QColor(self.pal["text"]))
            tag = f"{emo}  {prod}  —  {tr('cena')}: {price} zł"
            if paid:
                tag += f"   |   {tr('płacisz')}: {paid} zł"
            p.drawText(QRectF(box.left() + 16, top_y, box.width() - 32, 34), Qt.AlignCenter, tag)
            top_y += 42

        if self.jumps:
            # Oś wydawania reszty metodą austriacką (skoki kupieckie)
            low_n = self.jumps[0][0]
            high_n = self.jumps[-1][1]
            span = max(1, high_n - low_n)
            y_line = box.bottom() - 36
            x0, x1 = box.left() + 44, box.right() - 44
            p.setPen(QPen(QColor(self.pal["text"]), 3))
            p.drawLine(QPointF(x0, y_line), QPointF(x1, y_line))
            arc_col = QColor("#6E7F75" if self.low_stim else "#27AE60")
            for val in [low_n] + [e for _, e, _ in self.jumps]:
                px = x0 + ((val - low_n) / span) * (x1 - x0)
                p.setPen(QPen(QColor(self.pal["text"]), 3))
                p.drawLine(QPointF(px, y_line - 6), QPointF(px, y_line + 6))
                p.setFont(QFont("Segoe UI", 12, QFont.Bold))
                p.drawText(QRectF(px - 34, y_line + 8, 68, 22), Qt.AlignCenter, f"{val} zł")
            for s, e, d in self.jumps:
                sx = x0 + ((s - low_n) / span) * (x1 - x0)
                ex = x0 + ((e - low_n) / span) * (x1 - x0)
                p.setPen(QPen(arc_col, 3))
                p.drawLine(QPointF(sx + 4, y_line - 18), QPointF(ex - 4, y_line - 18))
                p.setFont(QFont("Segoe UI", 12, QFont.Bold))
                p.drawText(QRectF((sx + ex) / 2 - 36, y_line - 44, 72, 22), Qt.AlignCenter, f"+{d} zł")
            p.end()
            return

        # Rysowanie monet i banknotów na ladzie
        if not self.coins:
            p.setFont(QFont("Segoe UI", 16))
            p.setPen(QColor("#888888"))
            p.drawText(QRectF(box.left(), top_y, box.width(), box.bottom() - top_y),
                       Qt.AlignCenter, tr("Kliknij monety poniżej, aby położyć je na ladzie"))
            p.end()
            return

        n = len(self.coins)
        avail_h = max(64.0, box.bottom() - top_y - 14)
        item_w = min(96.0, (box.width() - 36) / max(1, n) - 8)
        total_w = n * item_w + (n - 1) * 10
        x_cur = box.center().x() - total_w / 2
        cy = top_y + avail_h / 2

        for val in self.coins:
            if val < 10:
                # Moneta 1 zł (srebrna), 2 zł / 5 zł (dwukolorowa złoto-srebrna)
                r = min(38.0, item_w * 0.46, avail_h * 0.44)
                cc = QPointF(x_cur + item_w / 2, cy)
                outer = QColor("#BFC4C8") if (val in (1, 5) or self.low_stim) else QColor("#D4AC4C")
                inner = QColor("#D6D9DC") if (val == 1 or self.low_stim) else (QColor("#C0C5C9") if val == 2 else QColor("#D4AC4C"))
                p.setPen(QPen(QColor("#555555"), 2.2))
                p.setBrush(outer)
                p.drawEllipse(cc, r, r)
                if val in (2, 5):
                    p.setPen(QPen(QColor("#777777"), 1.2))
                    p.setBrush(inner)
                    p.drawEllipse(cc, r * 0.66, r * 0.66)
                p.setFont(QFont("Segoe UI", int(max(11, r * 0.44)), QFont.Bold))
                p.setPen(QColor("#222222"))
                p.drawText(QRectF(cc.x() - r, cc.y() - r, 2 * r, 2 * r), Qt.AlignCenter, f"{val} zł")
            else:
                # Banknot 10, 20, 50, 100 zł
                bw = min(94.0, item_w)
                bh = min(54.0, avail_h * 0.68)
                br = QRectF(x_cur + (item_w - bw) / 2, cy - bh / 2, bw, bh)
                note_colors = {10: "#A88B6E", 20: "#C98FA8", 50: "#7DA7C8", 100: "#85B88F"}
                bg = QColor("#C8CCC9" if self.low_stim else note_colors.get(val, "#9FB8A5"))
                p.setPen(QPen(QColor("#3E4A42"), 2.2))
                p.setBrush(bg)
                p.drawRoundedRect(br, 7, 7)
                p.setFont(QFont("Segoe UI", 14, QFont.Bold))
                p.setPen(QColor("#1E2420"))
                p.drawText(br, Qt.AlignCenter, f"{val} zł")
            x_cur += item_w + 10
        p.end()


class LifeSkillsScreen(QWidget):
    exitRequested = Signal()
    finished = Signal()

    def __init__(self, db, speaker, parent=None):
        super().__init__(parent)
        self.db = db
        self.speaker = speaker
        self.child = None
        self.trials = []
        self.buttons = []
        self._tray = []

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 10, 16, 14)
        head = QHBoxLayout()
        self.title = QLabel()
        self.title.setStyleSheet("font-size:22px; font-weight:bold;")
        self.dots = QLabel()
        self.dots.setStyleSheet("font-size:22px;")
        self.btn_close = close_button()
        self.btn_close.clicked.connect(self.exitRequested.emit)
        head.addWidget(self.title)
        head.addSpacing(18)
        head.addWidget(self.dots, 1)
        self.extra_head = QHBoxLayout()
        head.addLayout(self.extra_head)
        head.addWidget(self.btn_close)
        root.addLayout(head)

        self.prompt = QLabel()
        self.prompt.setAlignment(Qt.AlignCenter)
        self.prompt.setWordWrap(True)
        self.prompt.setStyleSheet("font-size:32px; font-weight:bold;")
        root.addWidget(self.prompt)

        self.scene_lbl = QLabel()
        self.scene_lbl.setAlignment(Qt.AlignCenter)
        self.scene_lbl.setWordWrap(True)
        root.addWidget(self.scene_lbl, 2)

        self.clock = AnalogClockWidget()
        self.clock.timeChanged.connect(self._clock_adjusted)
        self.clock.hide()
        root.addWidget(self.clock, 3)

        self.money = MoneyVisualWidget()
        self.money.hide()
        root.addWidget(self.money, 3)

        self.hint_lbl = QLabel()
        self.hint_lbl.setAlignment(Qt.AlignCenter)
        self.hint_lbl.setWordWrap(True)
        self.hint_lbl.setStyleSheet("font-size:20px;")
        root.addWidget(self.hint_lbl)

        self.grid_host = QWidget()
        self.grid = QGridLayout(self.grid_host)
        self.grid.setSpacing(16)
        root.addWidget(self.grid_host, 2)

        bottom = QHBoxLayout()
        self.b_again = QPushButton(tr("🔊  Posłuchaj jeszcze raz"))
        self.b_again.setFocusPolicy(Qt.NoFocus)
        self.b_again.setMinimumHeight(68)
        self.b_again.clicked.connect(self.say_prompt)
        self.b_restart = restart_button(height=68)
        self.b_restart.clicked.connect(self.restart_exercise)
        bottom.addWidget(self.b_again, 3)
        bottom.addWidget(self.b_restart, 1)
        root.addLayout(bottom)

        self._next_timer = QTimer(self)
        self._next_timer.setSingleShot(True)
        self._next_timer.timeout.connect(self._next)
        self._wait = SpeechWaiter(self, speaker)
        self._wait.auto = AutoNext(self, db, head, bottom, self.btn_close)
        QShortcut(QKeySequence("Ctrl+Shift+Q"), self, activated=self.exitRequested.emit)

    @property
    def rate(self):
        return float((self.child or {}).get("speech_rate") or 1.0)

    def start(self, child_id, mode="day_parts", rng=random):
        self._next_timer.stop()
        self._wait.cancel()
        self.child = self.db.get_child(child_id)
        self.pace = pace_params(self.child)
        self._wait.auto.load(self.child)
        self.mode = mode if mode in MODES else "day_parts"
        self.cfg = apply_step(self.db, child_id, "life", self.mode, life_settings(self.db, child_id))
        self.pal = p = palette_for(self.child)
        low = is_low_stim(self.child)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            LifeSkillsScreen {{ background:{p['bg']}; }}
            QLabel {{ color:{p['text']}; }}
            QPushButton {{ background:{p['tile']}; color:{p['text']}; border:3px solid {p['tile_border']};
                           border-radius:18px; font-size:26px; font-weight:bold; padding:0 14px; }}""")
        self.btn_close.setStyleSheet(close_button(p).styleSheet())
        style_restart(self.b_restart, p, low)
        self.title.setText(tr(MODES[self.mode]))
        self._rng = rng
        self.trials = make_trials(self.mode, self.cfg, self._rng)
        self.idx = 0
        self.results = []
        self._wrong = 0
        self.restarts = 0
        self._logged_runs = 0
        self._last_restart = 0.0
        self._started = time.monotonic()
        self.db.log(child_id, "session_start", {"module": "lifeskills", "mode": self.mode})
        self._show_trial()

    def stop(self):
        self._next_timer.stop()
        self._wait.cancel()
        self.speaker.player.stop()
        if self.child and self.trials:
            if self.results or not self._logged_runs:
                self._log_run()
            self.db.log(self.child["id"], "session_end", {"module": "lifeskills"})
        self.trials = []

    def _log_run(self):
        ok = sum(1 for r in self.results if r["ok"])
        self.db.log(self.child["id"], "life_session", {
            "mode": self.mode, "label": MODES.get(self.mode, self.mode),
            "level": int(self.cfg.get("level") or 1),
            "trials": len(self.results), "correct_first": ok,
            "seconds": round(time.monotonic() - self._started, 1),
            "items": self.results, "restarts": self.restarts,
        })
        self._logged_runs += 1
        self.restarts = 0

    def restart_exercise(self):
        if not self.child or not self.trials:
            return
        now = time.monotonic()
        if now - self._last_restart < MIN_GAP_S:
            return
        done = self.idx >= len(self.trials)
        if not done and not self.results and not self._wrong and not self._tray:
            self.say_prompt()
            return
        self._last_restart = now
        self._next_timer.stop()
        self._wait.cancel()
        self.speaker.player.stop()
        if done:
            self._log_run()
            # nowa runda = nowe zadania, od razu na poziomie, na którym dziecko jest teraz
            self.cfg = apply_step(self.db, self.child["id"], "life", self.mode, self.cfg)
            self.trials = make_trials(self.mode, self.cfg, self._rng)
        else:
            self.restarts += 1
            mistakes = sum(int(r["tries"]) - 1 for r in self.results) + self._wrong
            self.db.log(self.child["id"], RESTART_EVENT, restart_payload(
                "lifeskills", MODES.get(self.mode, self.mode), len(self.results), len(self.trials),
                mistakes, now - self._started, mode=self.mode))
        self.idx = 0
        self.results = []
        self._started = now
        self._show_trial()

    def _clear(self):
        while self.grid.count():
            w = self.grid.takeAt(0).widget()
            if w:
                w.setParent(None)
        self.buttons = []

    def _ok_color(self):
        return "#7D9483" if is_low_stim(self.child) else "#2ECC71"

    def _mark(self, btn, color):
        size = btn.property("font_px") or 30
        btn.setStyleSheet(f"font-size:{size}px; border:5px solid {color};")

    def _add_button(self, text, r, c, on_click, big=30, colspan=1):
        b = QPushButton(str(text))
        b.setFocusPolicy(Qt.NoFocus)
        b.setMinimumHeight(86)
        b.setStyleSheet(f"font-size:{big}px;")
        b.setProperty("font_px", big)
        if on_click:
            b.clicked.connect(on_click)
        self.grid.addWidget(b, r, c, 1, colspan)
        self.buttons.append(b)
        return b

    def _show_trial(self):
        self._clear()
        self._wrong = 0
        self._locked = False
        self._tray = []
        self.hint_lbl.setText("")
        self.scene_lbl.hide()
        self.clock.hide()
        self.money.hide()

        self.dots.setText(" ".join("⭐" if r["ok"] else "●" for r in self.results) + " " +
                          " ".join("○" for _ in range(len(self.trials) - len(self.results))))
        if not self.trials:
            return
        t = self.trials[self.idx]
        low = is_low_stim(self.child)
        m = self.mode

        if m == "day_parts":
            self.scene_lbl.show()
            self.prompt.setText(tr("Jaka to pora dnia?"))
            self.scene_lbl.setText(
                f"<div style='font-size:96px;'>{t['emoji']}</div>"
                f"<div style='font-size:30px; font-weight:bold; margin-top:8px;'>{t['scene']}</div>"
            )
            opts = t["options"]
            cols = 2 if len(opts) == 4 else len(opts)
            for i, o in enumerate(opts):
                b = self._add_button(o["label"], i // cols, i % cols, None, big=30)
                b.setProperty("value", o["value"])
                b.clicked.connect(lambda _=False, v=o["value"], b=b: self._choose(v, b))

        elif m == "clock_read":
            self.clock.show()
            self.clock.set_clock(t["h"], t["m"], self.pal, low_stim=low, interactive=False)
            if t["delta_text"]:
                self.prompt.setText(tr("Teraz jest {now}. Która godzina będzie za {delta}?",
                                       now=format_time(t["h"], t["m"]), delta=t["delta_text"]))
            else:
                self.prompt.setText(tr("Która jest godzina na zegarze?"))
            opts = t["options"]
            cols = 2 if len(opts) == 4 else len(opts)
            for i, val in enumerate(opts):
                b = self._add_button(val, i // cols, i % cols, None, big=38)
                b.setProperty("value", val)
                b.clicked.connect(lambda _=False, v=val, b=b: self._choose(v, b))

        elif m == "clock_set":
            self.clock.show()
            start_h = (t["ans_h"] % 12) + 1
            self.clock.set_clock(start_h, 0, self.pal, low_stim=low, interactive=True)
            self.prompt.setText(tr("Ustaw na zegarze godzinę:") + f"   <b>{t['target']}</b>")
            self._clock_adjusted(self.clock.hour, self.clock.minute)
            self._add_button("−1 godz.", 0, 0, lambda: self.clock.step_minutes(-60), big=24)
            self._add_button("+1 godz.", 0, 1, lambda: self.clock.step_minutes(60), big=24)
            step_m = 30 if int(self.cfg.get("level") or 1) <= 3 else 15
            self._add_button(f"+{step_m} min", 0, 2, lambda sm=step_m: self.clock.step_minutes(sm), big=24)
            b_ok = self._add_button("✓  " + tr("Gotowe! Sprawdź zegar"), 0, 3, self._check_clock_set, big=24)
            b_ok.setProperty("value", t["target"])

        elif m == "coins_know":
            self.money.show()
            self.money.set_money(t["coins"], self.pal, low_stim=low)
            self.prompt.setText(tr("Ile pieniędzy leży razem na stole?"))
            opts = t["options"]
            cols = 2 if len(opts) == 4 else len(opts)
            for i, val in enumerate(opts):
                b = self._add_button(val, i // cols, i % cols, None, big=38)
                b.setProperty("value", val)
                b.clicked.connect(lambda _=False, v=val, b=b: self._choose(v, b))

        elif m == "shop_pay":
            self.money.show()
            self.money.set_money([], self.pal, low_stim=low,
                                 price_info=(t["emoji"], t["product"], t["target"], None))
            self.prompt.setText(tr("Połóż na ladzie dokładnie {n} zł", n=t["target"]))
            self._update_tray_label()
            denoms = t["denoms"]
            for i, d in enumerate(denoms):
                b = self._add_button(f"+ {d} zł", 0, i, lambda _=False, d=d: self._add_coin(d), big=26)
                b.setProperty("denom", d)
            half = max(1, len(denoms) // 2)
            self._add_button("⌫  " + tr("Cofnij monetę"), 1, 0, self._pop_coin, big=24, colspan=half)
            b_pay = self._add_button("✓  " + tr("Zapłać!"), 1, half, self._check_shop_pay, big=26,
                                     colspan=max(1, len(denoms) - half))
            b_pay.setProperty("value", t["target"])

        else:  # shop_change
            self.money.show()
            self.money.set_money([t["paid"]], self.pal, low_stim=low,
                                 price_info=(t["emoji"], t["product"], t["price"], t["paid"]))
            self.prompt.setText(tr("Ile reszty wyda sprzedawca? ({paid} zł − {price} zł)",
                                   paid=t["paid"], price=t["price"]))
            opts = t["options"]
            cols = 2 if len(opts) == 4 else len(opts)
            for i, val in enumerate(opts):
                b = self._add_button(val, i // cols, i % cols, None, big=38)
                b.setProperty("value", val)
                b.clicked.connect(lambda _=False, v=val, b=b: self._choose(v, b))

        self.say_prompt()

    def _clock_adjusted(self, h: int, m: int):
        self.hint_lbl.setText(
            tr("Ustawiono na tarczy:") + f"  <b>{format_time(h, m)}</b>   ·   "
            + tr("Dotknij tarczy lub przycisków poniżej")
        )

    def _check_clock_set(self):
        if self._locked or not self.trials:
            return
        t = self.trials[self.idx]
        want_h12 = (t["ans_h"] % 12) or 12
        got_h12 = (self.clock.hour % 12) or 12
        if got_h12 == want_h12 and self.clock.minute == t["ans_m"]:
            self._correct(t["target"])
        else:
            self._wrong += 1
            self.clock.hint_time = (want_h12, t["ans_m"])
            self.clock.update()
            self.hint_lbl.setText("💡 " + tr("Popatrz na przerywane wskazówki – ustaw {t}", t=t["target"]))
            self.say_prompt()

    def _add_coin(self, denom: int):
        if self._locked or len(self._tray) >= 12:
            return
        self._tray.append(int(denom))
        t = self.trials[self.idx]
        self.money.set_money(self._tray, self.pal, low_stim=is_low_stim(self.child),
                             price_info=(t["emoji"], t["product"], t["target"], None))
        self._update_tray_label()

    def _pop_coin(self):
        if self._locked or not self._tray:
            return
        self._tray.pop()
        t = self.trials[self.idx]
        self.money.set_money(self._tray, self.pal, low_stim=is_low_stim(self.child),
                             price_info=(t["emoji"], t["product"], t["target"], None))
        self._update_tray_label()

    def _update_tray_label(self):
        s = sum(self._tray)
        self.hint_lbl.setText(tr("Na ladzie leży teraz:") + f"  <b>{s} zł</b>")

    def _check_shop_pay(self):
        if self._locked or not self.trials:
            return
        t = self.trials[self.idx]
        s = sum(self._tray)
        want = t["target"]
        if s == want:
            self._correct(f"{want} zł")
        else:
            self._wrong += 1
            if s < want:
                self.hint_lbl.setText("💡 " + tr("Masz {s} zł – dołóż jeszcze {d} zł", s=s, d=want - s))
            else:
                self.hint_lbl.setText("💡 " + tr("Masz {s} zł (za dużo o {d} zł) – cofnij monetę", s=s, d=s - want))
            self.say_prompt()

    def say_prompt(self):
        if not self.trials or self.idx >= len(self.trials):
            return
        t = self.trials[self.idx]
        m = self.mode
        if current() == "pl":
            self.speaker.speak_text(self._prompt_pl(t), self.rate)
        elif m == "day_parts":
            self.speaker.speak_text(f"{t['scene']}. {tr('Jaka to pora dnia?')}", self.rate)
        elif m == "clock_read":
            self.speaker.speak_text(self.prompt.text(), self.rate)
        elif m == "clock_set":
            self.speaker.speak_text(tr("Ustaw na zegarze godzinę") + f" {t['target']}", self.rate)
        elif m == "coins_know":
            self.speaker.speak_text(tr("Ile pieniędzy leży razem na stole?"), self.rate)
        elif m == "shop_pay":
            self.speaker.speak_text(tr("Kupujemy {p}. Cena to {n} złotych.", p=t["product"], n=t["target"]), self.rate)
        elif m == "shop_change":
            self.speaker.speak_text(
                tr("Cena to {p} złotych, płacisz {paid} złotych. Ile reszty dostaniesz?",
                   p=t["price"], paid=t["paid"]),
                self.rate,
            )

    def _prompt_pl(self, t: dict) -> str:
        """Polecenie dla lektora po polsku: godziny, kwoty i towary słownie, w dobrej formie."""
        m = self.mode
        if m == "day_parts":
            return f"{t['scene']}. Jaka to pora dnia?"
        if m == "clock_read":
            if not t["delta_text"]:
                return "Która jest godzina na zegarze?"
            return (f"Teraz jest {polish.clock(t['h'], t['m'])}. "
                    f"Która godzina będzie za {polish.duration_acc(t['dh'], t['dm'])}?")
        if m == "clock_set":
            return f"Ustaw na zegarze godzinę {polish.clock(t['ans_h'], t['ans_m'], accusative=True)}"
        if m == "coins_know":
            return "Ile pieniędzy leży razem na stole?"
        if m == "shop_pay":
            return f"Kupujemy {polish.accusative(t['product'])}. Cena to {polish.money(t['target'])}."
        return f"Cena to {polish.money(t['price'])}, płacisz {polish.money(t['paid'])}. Ile reszty dostaniesz?"

    def _answer_pl(self, t: dict) -> str:
        """Pochwała kończy się odpowiedzią: „ósma trzydzieści”, „dwa złote”, „Rano”."""
        m = self.mode
        if m in ("clock_read", "clock_set"):
            return polish.clock(t["ans_h"], t["ans_m"])
        if m == "coins_know":
            return polish.money(t["amount"])
        if m == "shop_pay":
            return polish.money(t["target"])
        if m == "shop_change":
            return polish.money(t["change"])
        return t["target_label"]

    def _choose(self, value, btn):
        if self._locked:
            return
        t = self.trials[self.idx]
        if value == t["target"]:
            self._mark(btn, self._ok_color())
            if self.mode == "shop_change":
                self.money.set_money([t["paid"]], self.pal, low_stim=is_low_stim(self.child),
                                     price_info=(t["emoji"], t["product"], t["price"], t["paid"]),
                                     jumps=t["jumps"])
            spoken = t.get("target_label") or str(t["target"])
            self._correct(spoken)
        else:
            self._wrong += 1
            if self.mode == "shop_change":
                self.money.set_money([t["paid"]], self.pal, low_stim=is_low_stim(self.child),
                                     price_info=(t["emoji"], t["product"], t["price"], t["paid"]),
                                     jumps=t["jumps"])
                j_txt = " + ".join(f"{d} zł" for _, _, d in t["jumps"])
                self.hint_lbl.setText(f"💡 {tr('Liczymy resztę w górę')}: {j_txt}")
            if self._wrong >= 2:
                for b in self.buttons:
                    if b.isEnabled() and b.property("value") == t["target"]:
                        self._mark(b, self.pal["accent"])
                        break
            self.say_prompt()

    def _correct(self, spoken_text: str):
        self._locked = True
        t = self.trials[self.idx]
        self.results.append({"target": str(t["target"]), "ok": self._wrong == 0, "tries": self._wrong + 1})
        if current() == "pl":
            spoken_text = self._answer_pl(t)
        praise = tr("Brawo!") + " " if self.child.get("praise") else ""
        self.speaker.speak_text(praise + str(spoken_text), self.rate)
        self._wait.then(self._next, self.pace["post_ms"])

    def _next(self):
        if not self.trials:
            return
        self.idx += 1
        if self.idx >= len(self.trials):
            self._finish()
        else:
            self._show_trial()

    def _finish(self):
        self._clear()
        self.clock.hide()
        self.money.hide()
        self.scene_lbl.show()
        ok = sum(1 for r in self.results if r["ok"])
        log_screen(self.db, self.child, f"life:{self.mode}", len(self.trials), ok,
                   {"mode": self.mode, "level": int(self.cfg.get("level") or 1)})
        after_run(self.db, self.child, "life", self.mode)
        self.dots.setText(" ".join("⭐" if r["ok"] else "●" for r in self.results))
        self.prompt.setText(tr("Wygrana!") + " 👏 😊 👏")
        self.scene_lbl.setText(
            f"<div style='font-size:74px;'>👏 😊 👏</div>"
            f"<div style='font-size:44px; font-weight:800;'>{tr('Wygrana! Brawo!')}</div>"
            f"<div style='font-size:26px;'>{tr('Koniec ćwiczenia')} ({ok}/{len(self.results)})</div>"
        )
        self.hint_lbl.setText("")
        if self.child.get("praise"):
            self.speaker.speak_text(tr("Brawo! Wygrana! Udało się!"), self.rate)
        self.finished.emit()
