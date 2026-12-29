"""Wizualne widżety metod liczenia ze świata oraz interaktywne japońskie liczydło Soroban.

Wszystkie rysunki są wektorowe (QPainter), nieruchome (0 błysków/s – pełna zgodność z WCAG 2.3.1),
czytelne w palecie zwykłej, Low-Stimulation, szarej i wysokiego kontrastu.
"""
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from ...i18n import tr
from .data import soroban_digits


class InteractiveSoroban(QWidget):
    """Interaktywne japońskie liczydło Soroban (1 górny koralik = 5, 4 dolne koraliki = 1).

    Dziecko dotyka/klika koralików na prętach, aby ustawić żądaną liczbę.
    """
    valueChanged = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.rods_count = 2
        self.heaven = [False, False]   # wartość 5 na pręcie
        self.earth = [0, 0]            # 0..4 koraliki ziemi dosunięte do belki
        self.pal = {"bg": "#FFF8EC", "tile": "#FFFFFF", "tile_border": "#F2B84B",
                    "text": "#3A2E1F", "accent": "#F28C38", "bar": "#FDE7C2"}
        self.low_stim = False
        self.hint_target = None        # liczba docelowa, gdy pokazujemy łagodną podpowiedź
        self._hit_boxes = []           # [(QRectF, rod_idx, kind, count)]
        self.setMinimumHeight(230)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setCursor(Qt.PointingHandCursor)

    def configure(self, rods: int, palette: dict, low_stim: bool = False):
        self.rods_count = max(1, min(3, int(rods)))
        self.heaven = [False] * self.rods_count
        self.earth = [0] * self.rods_count
        self.pal = palette
        self.low_stim = low_stim
        self.hint_target = None
        self.update()

    def value(self) -> int:
        total = 0
        for h_on, e_cnt in zip(self.heaven, self.earth):
            total = total * 10 + (5 if h_on else 0) + int(e_cnt)
        return total

    def set_value(self, val: int):
        digits = soroban_digits(val, self.rods_count)[-self.rods_count:]
        self.heaven = [bool(d["heaven"]) for d in digits]
        self.earth = [int(d["earth"]) for d in digits]
        self.valueChanged.emit(self.value())
        self.update()

    def reset_beads(self):
        self.set_value(0)

    def show_hint_for(self, target_val: int):
        self.hint_target = int(target_val)
        self.update()

    def mousePressEvent(self, ev):
        pos = QPointF(ev.position()) if hasattr(ev, "position") else QPointF(ev.pos())
        for rect, r_idx, kind, idx in self._hit_boxes:
            if rect.contains(pos):
                if kind == "heaven":
                    self.heaven[r_idx] = not self.heaven[r_idx]
                else:
                    # idx = 1..4 od belki w dół: kliknięcie dosuwa idx koralików (albo cofa do idx-1)
                    self.earth[r_idx] = (idx - 1) if self.earth[r_idx] == idx else idx
                self.valueChanged.emit(self.value())
                self.update()
                return
        super().mousePressEvent(ev)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        self._hit_boxes = []

        frame_w = min(w - 28, self.rods_count * 175 + 60)
        frame_h = min(h - 24, 290)
        fx = (w - frame_w) / 2
        fy = (h - frame_h) / 2 + 8
        frame = QRectF(fx, fy, frame_w, frame_h - 14)

        wood = QColor("#7A6E65" if self.low_stim else "#6D4C3D")
        bg_in = QColor(self.pal["tile"])
        p.setPen(QPen(wood, 7))
        p.setBrush(bg_in)
        p.drawRoundedRect(frame, 14, 14)

        beam_y = frame.top() + frame.height() * 0.31
        p.setPen(QPen(wood, 6))
        p.drawLine(QPointF(frame.left() + 4, beam_y), QPointF(frame.right() - 4, beam_y))

        hint_digits = soroban_digits(self.hint_target, self.rods_count)[-self.rods_count:] if self.hint_target is not None else None
        bead_active = QColor("#6E7F75" if self.low_stim else "#E67E22")
        bead_idle = QColor("#D5D8D6" if self.low_stim else "#E8D5B7")
        bead_border = QColor("#4A4A4A" if self.low_stim else "#5C3D2E")
        hint_pen = QPen(QColor(self.pal["accent"]), 4, Qt.DashLine)

        places = ["100", "10", "1"][-self.rods_count:]
        step_x = frame.width() / (self.rods_count + 1)
        bw = min(92.0, step_x * 0.64)
        bh = min(32.0, frame.height() * 0.115)

        f_lbl = QFont("Segoe UI", 11, QFont.Bold)
        p.setFont(f_lbl)

        for r in range(self.rods_count):
            cx = frame.left() + step_x * (r + 1)
            # Pręt
            p.setPen(QPen(QColor("#9E9E9E"), 4))
            p.drawLine(QPointF(cx, frame.top() + 6), QPointF(cx, frame.bottom() - 6))

            # Podpis rzędu nad ramką
            p.setPen(QColor(self.pal["text"]))
            cur_d = (5 if self.heaven[r] else 0) + self.earth[r]
            p.drawText(QRectF(cx - 55, fy - 24, 110, 22), Qt.AlignCenter, f"{places[r]} ({cur_d})")

            # Górny koralik „niebo” (wartość 5): aktywny = przy belce, nieaktywny = przy górnej ramce
            hy = (beam_y - bh - 6) if self.heaven[r] else (frame.top() + 12)
            h_rect = QRectF(cx - bw / 2, hy, bw, bh)
            self._draw_bead(p, h_rect, self.heaven[r], bead_active, bead_idle, bead_border, "5")
            if hint_digits and bool(hint_digits[r]["heaven"]) != self.heaven[r]:
                p.setPen(hint_pen)
                p.setBrush(Qt.NoBrush)
                p.drawRoundedRect(h_rect.adjusted(-4, -4, 4, 4), 10, 10)
            # Cała górna komora pręta reaguje na dotyk
            self._hit_boxes.append((QRectF(cx - bw * 0.65, frame.top() + 6, bw * 1.3, beam_y - frame.top() - 8),
                                    r, "heaven", 1))

            # 4 dolne koraliki „ziemia” (wartość 1 każdy)
            low_top = beam_y + 8
            low_bot = frame.bottom() - 12
            avail = low_bot - low_top - 4 * bh
            gap = max(6.0, avail)
            for idx in range(1, 5):
                is_up = idx <= self.earth[r]
                ey = (low_top + (idx - 1) * (bh + 2)) if is_up else (low_top + gap + (idx - 1) * (bh + 2))
                e_rect = QRectF(cx - bw / 2, ey, bw, bh)
                self._draw_bead(p, e_rect, is_up, bead_active, bead_idle, bead_border, "1")
                if hint_digits and ((idx <= hint_digits[r]["earth"]) != is_up):
                    p.setPen(hint_pen)
                    p.setBrush(Qt.NoBrush)
                    p.drawRoundedRect(e_rect.adjusted(-3, -2, 3, 2), 8, 8)
                self._hit_boxes.append((e_rect.adjusted(-10, -3, 10, 3), r, "earth", idx))

        p.end()

    @staticmethod
    def _draw_bead(p: QPainter, rect: QRectF, active: bool, col_on: QColor, col_off: QColor,
                   border: QColor, txt: str):
        path = QPainterPath()
        cx, cy = rect.center().x(), rect.center().y()
        # Kształt dwustożkowego koralika Sorobanu (sześciokąt zaokrąglony)
        inset = rect.width() * 0.16
        path.moveTo(rect.left() + inset, rect.top())
        path.lineTo(rect.right() - inset, rect.top())
        path.lineTo(rect.right(), cy)
        path.lineTo(rect.right() - inset, rect.bottom())
        path.lineTo(rect.left() + inset, rect.bottom())
        path.lineTo(rect.left(), cy)
        path.closeSubpath()
        p.setPen(QPen(border, 2))
        p.setBrush(col_on if active else col_off)
        p.drawPath(path)
        f = QFont("Segoe UI", 9, QFont.Bold)
        p.setFont(f)
        p.setPen(QColor("#FFFFFF" if active else "#3A2E1F"))
        p.drawText(rect, Qt.AlignCenter, txt)


class WorldMethodCanvas(QWidget):
    """Rysuje krok po kroku wizualny schemat aktualnej metody liczenia ze świata."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.trial = None
        self.pal = {"bg": "#FFF8EC", "tile": "#FFFFFF", "tile_border": "#F2B84B",
                    "text": "#3A2E1F", "accent": "#F28C38", "bar": "#FDE7C2"}
        self.low_stim = False
        self.reveal_answer = False
        self.setMinimumHeight(195)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def set_trial(self, trial: dict, palette: dict, low_stim: bool = False, reveal: bool = False):
        self.trial = trial
        self.pal = palette
        self.low_stim = low_stim
        self.reveal_answer = reveal
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(6, 4, -6, -4)
        p.setPen(QPen(QColor(self.pal["tile_border"]), 2))
        p.setBrush(QColor(self.pal["tile"]))
        p.drawRoundedRect(r, 16, 16)
        if not self.trial:
            p.end()
            return

        info = self.trial.get("info") or {}
        vis = info.get("visual") or {}
        m = vis.get("method", "singapore")
        op = self.trial.get("op", "add")
        inner = r.adjusted(16, 12, -16, -12)

        if op == "compare" and self.trial["a"] <= 15 and self.trial["b"] <= 15 and m != "maya":
            self._draw_compare_groups(p, inner)
        elif m == "soroban":
            self._draw_soroban_static(p, inner, vis)
        elif m == "chisanbop":
            self._draw_chisanbop(p, inner, vis)
        elif m == "maya":
            self._draw_maya(p, inner, vis)
        elif m == "austrian":
            self._draw_austrian(p, inner, vis)
        elif m == "japanese_lines":
            self._draw_japanese_lines(p, inner, vis)
        elif m == "gelosia":
            self._draw_gelosia(p, inner, vis)
        elif m == "peasant":
            self._draw_peasant(p, inner, vis)
        elif m == "dutch_chunks":
            self._draw_dutch(p, inner, vis)
        else:
            self._draw_singapore(p, inner, vis)
        p.end()

    # ---------- 1. Singapur (Ramka 10 / Model paskowy CPA) ----------
    def _draw_singapore(self, p: QPainter, box: QRectF, vis: dict):
        op = self.trial.get("op")
        a, b = int(self.trial.get("a", 0)), int(self.trial.get("b", 0))
        sg = vis.get("singapore") or {}
        c1 = QColor("#6E7F75" if self.low_stim else "#3498DB")
        c2 = QColor("#9AA79F" if self.low_stim else "#F39C12")
        txt_col = QColor(self.pal["text"])

        if op == "count" and a <= 20:
            self._draw_ten_frames(p, box, a, 0, c1, c2)
            return
        if sg.get("kind") in ("make10", "tenframe") and (a + b) <= 20 and op in ("add", "bonds"):
            fill2 = sg.get("b", b) if (op == "add" or self.reveal_answer) else 0
            total_cap = 10 if (op == "bonds" and b <= 10) else (20 if max(a + fill2, b) > 10 else 10)
            self._draw_ten_frames(p, box, a, fill2, c1, c2, cap=total_cap)
            return

        # Model paskowy CPA (część – część – całość)
        whole = a + b if op == "add" else (b if op == "bonds" else max(a, b))
        part1 = a if op in ("add", "bonds") else (b if op == "sub" else a)
        part2 = b if op == "add" else max(0, whole - part1)
        ratio1 = max(0.18, min(0.82, part1 / max(1, whole)))

        bar_w = min(box.width() * 0.84, 620)
        bx = box.center().x() - bar_w / 2
        bh = min(44.0, box.height() * 0.27)
        y_top = box.center().y() - bh - 10
        y_bot = box.center().y() + 12

        # Pasek całości na górze
        whole_lbl = str(whole) if (op != "add" or self.reveal_answer) else "?"
        p.setPen(QPen(txt_col, 2))
        p.setBrush(QColor(self.pal["bar"]))
        p.drawRoundedRect(QRectF(bx, y_top, bar_w, bh), 10, 10)
        p.setFont(QFont("Segoe UI", 14, QFont.Bold))
        p.drawText(QRectF(bx, y_top, bar_w, bh), Qt.AlignCenter, tr("Całość: ") + whole_lbl)

        # Dwie części na dole
        w1 = bar_w * ratio1
        w2 = bar_w - w1 - 4
        p.setBrush(c1)
        p.drawRoundedRect(QRectF(bx, y_bot, w1, bh), 10, 10)
        p.setPen(QColor("#FFFFFF"))
        p.drawText(QRectF(bx, y_bot, w1, bh), Qt.AlignCenter, str(part1))

        p2_lbl = str(part2) if (op == "add" or self.reveal_answer) else "?"
        p.setPen(QPen(txt_col, 2))
        p.setBrush(c2)
        p.drawRoundedRect(QRectF(bx + w1 + 4, y_bot, w2, bh), 10, 10)
        p.setPen(QColor("#FFFFFF" if (op == "add" or self.reveal_answer) else self.pal["text"]))
        p.drawText(QRectF(bx + w1 + 4, y_bot, w2, bh), Qt.AlignCenter, p2_lbl)

    def _draw_ten_frames(self, p: QPainter, box: QRectF, n1: int, n2: int, c1: QColor, c2: QColor, cap: int = None):
        total = n1 + n2
        frames = 2 if (cap or total) > 10 else 1
        cell = min(42.0, (box.width() - 40) / (5 * frames + (1 if frames == 2 else 0)), (box.height() - 20) / 2.4)
        fw = cell * 5
        fh = cell * 2
        total_w = fw * frames + (24 if frames == 2 else 0)
        x0 = box.center().x() - total_w / 2
        y0 = box.center().y() - fh / 2
        idx = 0
        for f in range(frames):
            fx = x0 + f * (fw + 24)
            p.setPen(QPen(QColor(self.pal["text"]), 2))
            p.setBrush(Qt.NoBrush)
            p.drawRect(QRectF(fx, y0, fw, fh))
            for r in range(2):
                for c in range(5):
                    cr = QRectF(fx + c * cell, y0 + r * cell, cell, cell)
                    p.setPen(QPen(QColor(self.pal["tile_border"]), 1))
                    p.setBrush(Qt.NoBrush)
                    p.drawRect(cr)
                    if idx < n1:
                        p.setBrush(c1)
                        p.setPen(Qt.NoPen)
                        p.drawEllipse(cr.adjusted(6, 6, -6, -6))
                    elif idx < n1 + n2:
                        p.setBrush(c2)
                        p.setPen(Qt.NoPen)
                        p.drawEllipse(cr.adjusted(6, 6, -6, -6))
                    idx += 1

    def _draw_compare_groups(self, p: QPainter, box: QRectF):
        a, b = int(self.trial["a"]), int(self.trial["b"])
        half = box.width() * 0.42
        c1 = QColor("#6E7F75" if self.low_stim else "#3498DB")
        c2 = QColor("#8D9992" if self.low_stim else "#E67E22")
        for side, val, col in ((0, a, c1), (1, b, c2)):
            sx = box.left() + (0 if side == 0 else box.width() - half)
            sub = QRectF(sx, box.top(), half, box.height())
            p.setPen(QPen(QColor(self.pal["tile_border"]), 2))
            p.setBrush(QColor(self.pal["bg"]))
            p.drawRoundedRect(sub, 12, 12)
            r = min(16.0, sub.width() / 13, sub.height() / 5.5)
            cols = 5
            gx = sub.center().x() - (min(val, cols) * r * 2.3) / 2
            gy = sub.center().y() - (((val - 1) // cols + 1) * r * 2.3) / 2 + 8
            p.setFont(QFont("Segoe UI", 13, QFont.Bold))
            p.setPen(QColor(self.pal["text"]))
            p.drawText(QRectF(sub.left(), sub.top() + 4, sub.width(), 22), Qt.AlignCenter, str(val))
            p.setBrush(col)
            p.setPen(Qt.NoPen)
            for i in range(val):
                cx = gx + (i % cols) * r * 2.3 + r
                cy = gy + (i // cols) * r * 2.3 + r
                p.drawEllipse(QPointF(cx, cy), r * 0.85, r * 0.85)
        p.setFont(QFont("Segoe UI", 26, QFont.Bold))
        p.setPen(QColor(self.pal["accent"]))
        mid = QRectF(box.left() + half, box.top(), box.width() - 2 * half, box.height())
        p.drawText(mid, Qt.AlignCenter, str(self.trial["target"]) if self.reveal_answer else "?")

    # ---------- 2. Japonia – Soroban (widok poglądowy) ----------
    def _draw_soroban_static(self, p: QPainter, box: QRectF, vis: dict):
        op = self.trial.get("op")
        if op == "count" or self.reveal_answer:
            groups = [(str(vis["ans"]) if self.reveal_answer or op == "count" else "?", vis.get("rods_ans") or [])]
        else:
            sym = "+" if op == "add" else "−"
            groups = [(str(vis["a"]), vis.get("rods_a") or []), (sym, None), (str(vis["b"]), vis.get("rods_b") or [])]

        slot_w = box.width() / max(1, len(groups))
        active_col = QColor("#6E7F75" if self.low_stim else "#E67E22")
        idle_col = QColor("#DCDCDC" if self.low_stim else "#EFE3CE")
        wood = QColor("#6E6E6E" if self.low_stim else "#6D4C3D")

        for gi, (lbl, rods) in enumerate(groups):
            gx = box.left() + gi * slot_w
            gbox = QRectF(gx + 6, box.top() + 4, slot_w - 12, box.height() - 8)
            if rods is None:
                p.setFont(QFont("Segoe UI", 28, QFont.Bold))
                p.setPen(QColor(self.pal["text"]))
                p.drawText(gbox, Qt.AlignCenter, lbl)
                continue
            fw = min(gbox.width() - 8, len(rods) * 58 + 20)
            fh = min(gbox.height() - 26, 145)
            fr = QRectF(gbox.center().x() - fw / 2, gbox.top() + 22, fw, fh)
            p.setPen(QPen(wood, 3))
            p.setBrush(QColor(self.pal["bg"]))
            p.drawRoundedRect(fr, 8, 8)
            beam = fr.top() + fr.height() * 0.30
            p.drawLine(QPointF(fr.left(), beam), QPointF(fr.right(), beam))
            p.setFont(QFont("Segoe UI", 12, QFont.Bold))
            p.setPen(QColor(self.pal["text"]))
            shown_lbl = "?" if (op == "count" and not self.reveal_answer) else lbl
            p.drawText(QRectF(fr.left(), gbox.top(), fr.width(), 20), Qt.AlignCenter, f"🇯🇵 {shown_lbl}")
            step = fr.width() / (len(rods) + 1)
            bw, bh = min(36.0, step * 0.68), min(14.0, fr.height() * 0.11)
            for ri, rd in enumerate(rods):
                cx = fr.left() + step * (ri + 1)
                p.setPen(QPen(QColor("#AAAAAA"), 2))
                p.drawLine(QPointF(cx, fr.top() + 3), QPointF(cx, fr.bottom() - 3))
                hy = (beam - bh - 3) if rd["heaven"] else (fr.top() + 5)
                p.setPen(QPen(wood, 1.4))
                p.setBrush(active_col if rd["heaven"] else idle_col)
                p.drawRoundedRect(QRectF(cx - bw / 2, hy, bw, bh), 5, 5)
                for ei in range(1, 5):
                    up = ei <= rd["earth"]
                    ey = (beam + 4 + (ei - 1) * (bh + 1.5)) if up else (fr.bottom() - 5 - (5 - ei) * (bh + 1.5))
                    p.setBrush(active_col if up else idle_col)
                    p.drawRoundedRect(QRectF(cx - bw / 2, ey, bw, bh), 5, 5)

    # ---------- 3. Korea – Chisanbop (liczenie na dwóch dłoniach 0..99) ----------
    def _draw_chisanbop(self, p: QPainter, box: QRectF, vis: dict):
        op = self.trial.get("op")
        hdata = vis["hand_ans"] if (op == "count" or self.reveal_answer) else vis["hand_a"]
        label_val = ("?" if (op == "count" and not self.reveal_answer)
                     else str(hdata["value"]) + (f"  (start przed {'+' if op == 'add' else '−'} {vis['b']})"
                                                 if op in ("add", "sub") and not self.reveal_answer else ""))
        p.setFont(QFont("Segoe UI", 13, QFont.Bold))
        p.setPen(QColor(self.pal["text"]))
        p.drawText(QRectF(box.left(), box.top(), box.width(), 22), Qt.AlignCenter,
                   f"🇰🇷 Chisanbop: {label_val}")

        on_col = QColor("#6E7F75" if self.low_stim else "#27AE60")
        off_col = QColor("#E0E0E0" if self.low_stim else "#F0E4D4")
        border = QColor(self.pal["text"])
        cy = box.center().y() + 18
        for side, title, thumb_on, f_cnt, f_val, t_val in (
            (-1, tr("Lewa dłoń (10–90)"), hdata["left_thumb"], hdata["left_fingers"], "10", "50"),
            (1, tr("Prawa dłoń (1–9)"), hdata["right_thumb"], hdata["right_fingers"], "1", "5"),
        ):
            hx = box.center().x() + side * min(165.0, box.width() * 0.24)
            palm = QRectF(hx - 48, cy - 10, 96, 56)
            p.setPen(QPen(border, 2))
            p.setBrush(off_col)
            p.drawRoundedRect(palm, 18, 18)
            p.setFont(QFont("Segoe UI", 9, QFont.Bold))
            p.drawText(palm, Qt.AlignCenter, title.split(" ")[0])
            # 4 palce (od wewnętrznego do zewnętrznego)
            for fi in range(4):
                active = fi < f_cnt
                fx = (hx + 24 - fi * 22) if side == -1 else (hx - 42 + fi * 22)
                fh = 48 if active else 24
                fr = QRectF(fx, palm.top() - fh + 4, 18, fh)
                p.setBrush(on_col if active else off_col)
                p.setPen(QPen(border, 1.8))
                p.drawRoundedRect(fr, 8, 8)
                if active:
                    p.setPen(QColor("#FFFFFF"))
                    p.drawText(fr, Qt.AlignCenter, f_val)
            # Kciuk (50 na lewej, 5 na prawej) skierowany do środka
            tw = 40 if thumb_on else 22
            tx = palm.right() - 4 if side == -1 else palm.left() - tw + 4
            tr_rect = QRectF(tx, cy + 2, tw, 22)
            p.setBrush(on_col if thumb_on else off_col)
            p.setPen(QPen(border, 1.8))
            p.drawRoundedRect(tr_rect, 9, 9)
            if thumb_on:
                p.setPen(QColor("#FFFFFF"))
                p.drawText(tr_rect, Qt.AlignCenter, t_val)

    # ---------- 4. Majowie – Kropki (1), kreski (5) i muszelka (0) ----------
    def _draw_maya(self, p: QPainter, box: QRectF, vis: dict):
        op = self.trial.get("op")
        if op == "count":
            cols = [("?", vis["maya_ans"]) if not self.reveal_answer else (str(vis["ans"]), vis["maya_ans"])]
        elif op == "compare":
            mid_sym = str(self.trial["target"]) if self.reveal_answer else "?"
            cols = [(str(vis["a"]), vis["maya_a"]), (mid_sym, None), (str(vis["b"]), vis["maya_b"])]
        else:
            sym = "+" if op == "add" else "−"
            cols = [(str(vis["a"]), vis["maya_a"]), (sym, None), (str(vis["b"]), vis["maya_b"]),
                    ("=", None), (str(vis["ans"]) if self.reveal_answer else "?", vis["maya_ans"] if self.reveal_answer else None)]

        sw = box.width() / len(cols)
        ink = QColor("#4F5D56" if self.low_stim else "#8C4A1C")
        stone = QColor(self.pal["bg"])

        for ci, (lbl, lvls) in enumerate(cols):
            cx_box = QRectF(box.left() + ci * sw + 4, box.top() + 4, sw - 8, box.height() - 8)
            if lvls is None:
                p.setFont(QFont("Segoe UI", 26, QFont.Bold))
                p.setPen(QColor(self.pal["text"]))
                p.drawText(cx_box, Qt.AlignCenter, lbl)
                continue
            p.setPen(QPen(QColor(self.pal["tile_border"]), 2))
            p.setBrush(stone)
            card = cx_box.adjusted(4, 22, -4, -4)
            p.drawRoundedRect(card, 12, 12)
            p.setFont(QFont("Segoe UI", 12, QFont.Bold))
            p.setPen(QColor(self.pal["text"]))
            p.drawText(QRectF(cx_box.left(), cx_box.top(), cx_box.width(), 20), Qt.AlignCenter, f"🇲🇽 {lbl}")
            lh = card.height() / max(1, len(lvls))
            for li, lv in enumerate(lvls):
                lrect = QRectF(card.left() + 6, card.top() + li * lh + 3, card.width() - 12, lh - 6)
                if li > 0:
                    p.setPen(QPen(QColor(self.pal["tile_border"]), 1, Qt.DotLine))
                    p.drawLine(QPointF(lrect.left(), lrect.top()), QPointF(lrect.right(), lrect.top()))
                if len(lvls) > 1:
                    p.setFont(QFont("Segoe UI", 9, QFont.Bold))
                    p.setPen(QColor(self.pal["text"]))
                    p.drawText(QRectF(lrect.left() + 2, lrect.top() + 1, 36, 16), Qt.AlignLeft | Qt.AlignVCenter, f"× {lv['place']}")
                if lv["zero"]:
                    p.setFont(QFont("Segoe UI Emoji", 18))
                    p.setPen(ink)
                    p.drawText(lrect, Qt.AlignCenter, "🐚 0")
                    continue
                bw = min(68.0, lrect.width() * 0.68, lrect.width() - 80 if len(lvls) > 1 else 68.0)
                bh = 8.0
                total_h = lv["bars"] * (bh + 4) + (16 if lv["dots"] else 0)
                y_cur = lrect.center().y() - total_h / 2
                p.setPen(Qt.NoPen)
                p.setBrush(ink)
                if lv["dots"]:
                    r_dot = 5.5
                    dx0 = lrect.center().x() - (lv["dots"] - 1) * 15 / 2
                    for di in range(lv["dots"]):
                        p.drawEllipse(QPointF(dx0 + di * 15, y_cur + r_dot), r_dot, r_dot)
                    y_cur += 16
                for _ in range(lv["bars"]):
                    p.drawRoundedRect(QRectF(lrect.center().x() - bw / 2, y_cur, bw, bh), 4, 4)
                    y_cur += bh + 4

    # ---------- 5. Austria – Skoki dopełniające na osi liczbowej ----------
    def _draw_austrian(self, p: QPainter, box: QRectF, vis: dict):
        jumps = vis.get("jumps") or []
        low_n, high_n = vis.get("low_n", 0), vis.get("high_n", 0)
        y_line = box.bottom() - 38
        x0, x1 = box.left() + 34, box.right() - 34
        p.setPen(QPen(QColor(self.pal["text"]), 3))
        p.drawLine(QPointF(x0, y_line), QPointF(x1, y_line))

        if not jumps or high_n <= low_n:
            p.setFont(QFont("Segoe UI", 16, QFont.Bold))
            p.drawText(box, Qt.AlignCenter, f"{low_n} + 0 = {high_n}")
            return

        span = max(1, high_n - low_n)
        arc_col = QColor("#6E7F75" if self.low_stim else "#D35400")
        pts = [low_n] + [e for _, e, _ in jumps]
        for val in pts:
            px = x0 + ((val - low_n) / span) * (x1 - x0)
            p.setPen(QPen(QColor(self.pal["text"]), 3))
            p.drawLine(QPointF(px, y_line - 6), QPointF(px, y_line + 6))
            p.setFont(QFont("Segoe UI", 12, QFont.Bold))
            p.drawText(QRectF(px - 28, y_line + 8, 56, 24), Qt.AlignCenter, str(val))

        for s, e, d in jumps:
            sx = x0 + ((s - low_n) / span) * (x1 - x0)
            ex = x0 + ((e - low_n) / span) * (x1 - x0)
            w_arc = max(24.0, ex - sx)
            h_arc = min(68.0, box.height() * 0.45)
            path = QPainterPath()
            path.moveTo(sx, y_line - 4)
            path.quadTo((sx + ex) / 2, y_line - h_arc, ex, y_line - 4)
            p.setPen(QPen(arc_col, 3))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
            p.setFont(QFont("Segoe UI", 12, QFont.Bold))
            p.setPen(arc_col)
            p.drawText(QRectF((sx + ex) / 2 - 36, y_line - h_arc * 0.78 - 18, 72, 22), Qt.AlignCenter, f"+{d}")

        sum_txt = " + ".join(str(d) for _, _, d in jumps)
        res_txt = f" = {high_n - low_n}" if self.reveal_answer else " = ?"
        p.setFont(QFont("Segoe UI", 13, QFont.Bold))
        p.setPen(QColor(self.pal["text"]))
        p.drawText(QRectF(box.left(), box.top(), box.width(), 24), Qt.AlignCenter,
                   f"🇦🇹 {tr('Skoki od')} {low_n} {tr('do')} {high_n}:   {sum_txt}{res_txt}")

    # ---------- 6. Japonia / Chiny – Mnożenie liniami i kropkami ----------
    def _draw_japanese_lines(self, p: QPainter, box: QRectF, vis: dict):
        cl = vis.get("clusters") or {}
        da, db = cl.get("da") or [1], cl.get("db") or [1]
        col_a = QColor("#5B6E64" if self.low_stim else "#E74C3C")
        col_b = QColor("#6E7B85" if self.low_stim else "#2980B9")
        dot_col = QColor(self.pal["text"])

        cx, cy = box.center().x(), box.center().y() - 6
        arm = min(box.width() * 0.24, box.height() * 0.44, 88.0)
        group_step = arm * 0.75 if max(len(da), len(db)) > 1 else 0.0
        line_gap = min(10.0, arm * 0.22)

        def _offsets(digits):
            out_grp = []
            center_shift = (len(digits) - 1) / 2.0
            for gi, cnt in enumerate(digits):
                base = (gi - center_shift) * group_step
                c_mid = (cnt - 1) / 2.0
                out_grp.append([base + (k - c_mid) * line_gap for k in range(cnt)])
            return out_grp

        offs_a = _offsets(da)   # linie nachylone „/” (u = x + y_rel)
        offs_b = _offsets(db)   # linie nachylone „\” (v = x - y_rel)

        # Rysujemy linie grupy A (ukośne /) i B (ukośne \)
        span = arm * 0.85
        p.setPen(QPen(col_a, 2.4))
        for grp in offs_a:
            for u in grp:
                # punkt środkowy dla u: (cx + u*0.7, cy + u*0.7), wektor wzdłuż / to (1, -1)
                mx, my = cx + u * 0.72, cy + u * 0.72
                p.drawLine(QPointF(mx - span, my + span), QPointF(mx + span, my - span))

        p.setPen(QPen(col_b, 2.4))
        for grp in offs_b:
            for v in grp:
                # punkt środkowy dla v: (cx + v*0.72, cy - v*0.72), wektor wzdłuż \ to (1, 1)
                mx, my = cx + v * 0.72, cy - v * 0.72
                p.drawLine(QPointF(mx - span, my - span), QPointF(mx + span, my + span))

        # Przecięcie linii (mx1 + t, my1 - t) == (mx2 + s, my2 + s):
        # x = cx + (u + v) * 0.72,  y = cy + (u - v) * 0.72
        p.setPen(Qt.NoPen)
        p.setBrush(dot_col)
        for grp_a in offs_a:
            for u in grp_a:
                for grp_b in offs_b:
                    for v in grp_b:
                        ix = cx + (u + v) * 0.72
                        iy = cy + (u - v) * 0.72
                        p.drawEllipse(QPointF(ix, iy), 4.0, 4.0)

        zones = cl.get("raw_zones") or []
        z_str = "  |  ".join(f"{tr('strefa')} {i + 1}: {z} ●" for i, z in enumerate(zones))
        p.setFont(QFont("Segoe UI", 12, QFont.Bold))
        p.setPen(QColor(self.pal["text"]))
        p.drawText(QRectF(box.left(), box.bottom() - 24, box.width(), 24), Qt.AlignCenter,
                   f"🇯🇵 {tr('Przecięcia (kropki)')}:   {z_str}")

    # ---------- 7. Indie / Persja / Europa – Kratka Gelosia ----------
    def _draw_gelosia(self, p: QPainter, box: QRectF, vis: dict):
        gg = vis.get("gelosia") or {}
        da, db, grid = gg.get("da") or [1], gg.get("db") or [1], gg.get("grid") or []
        rows, cols = len(db), len(da)
        cell = min(64.0, (box.width() - 90) / max(1, cols), (box.height() - 52) / max(1, rows))
        gw, gh = cols * cell, rows * cell
        x0 = box.center().x() - gw / 2
        y0 = box.center().y() - gh / 2 + 8

        p.setFont(QFont("Segoe UI", 14, QFont.Bold))
        p.setPen(QColor(self.pal["text"]))
        for c, d in enumerate(da):
            p.drawText(QRectF(x0 + c * cell, y0 - 26, cell, 24), Qt.AlignCenter, str(d))
        for r, d in enumerate(db):
            p.drawText(QRectF(x0 + gw + 8, y0 + r * cell, 28, cell), Qt.AlignVCenter | Qt.AlignLeft, str(d))

        diag_col = QColor("#8E959C" if self.low_stim else "#D35400")
        for r in range(rows):
            for c in range(cols):
                cr = QRectF(x0 + c * cell, y0 + r * cell, cell, cell)
                p.setPen(QPen(QColor(self.pal["text"]), 2))
                p.setBrush(QColor(self.pal["bg"]))
                p.drawRect(cr)
                p.setPen(QPen(diag_col, 1.8))
                p.drawLine(cr.topRight(), cr.bottomLeft())
                cel = grid[r][c]
                p.setFont(QFont("Segoe UI", 11, QFont.Bold))
                p.setPen(QColor(self.pal["text"]))
                p.drawText(QRectF(cr.left() + 5, cr.top() + 3, cell * 0.5, cell * 0.45), Qt.AlignLeft | Qt.AlignTop,
                           str(cel["tens"]))
                p.drawText(QRectF(cr.left() + cell * 0.45, cr.top() + cell * 0.5, cell * 0.5, cell * 0.45),
                           Qt.AlignRight | Qt.AlignBottom, str(cel["ones"]))

        p.setFont(QFont("Segoe UI", 12, QFont.Bold))
        p.setPen(QColor(self.pal["text"]))
        p.drawText(QRectF(box.left(), box.top(), box.width(), 20), Qt.AlignLeft,
                   f"🇮🇳 Kratka Gelosia ({'×'.join([ ''.join(map(str, da)), ''.join(map(str, db)) ])})")

    # ---------- 8. Starożytny Egipt i Ruś – Podwajanie i połowienie ----------
    def _draw_peasant(self, p: QPainter, box: QRectF, vis: dict):
        rows = vis.get("peasant") or []
        op = self.trial.get("op")
        p.setFont(QFont("Segoe UI", 12, QFont.Bold))
        p.setPen(QColor(self.pal["text"]))
        head = (f"🇪🇬 {tr('Metoda egipsko-ruska')}:  ÷2  |  ×2" if op == "mul"
                else f"🇪🇬 {tr('Egipskie podwajanie dzielnika')} ({vis['b']})")
        p.drawText(QRectF(box.left(), box.top(), box.width(), 22), Qt.AlignCenter, head)
        if not rows:
            return
        max_show = min(6, len(rows))
        rh = min(25.0, (box.height() - 30) / max_show)
        tw = min(340.0, box.width() * 0.72)
        tx = box.center().x() - tw / 2
        ty = box.top() + 26
        keep_bg = QColor("#DCE4DF" if self.low_stim else "#D5F5E3")

        for idx, row in enumerate(rows[:max_show]):
            ry = ty + idx * rh
            rrect = QRectF(tx, ry, tw, rh - 2)
            keep = row["keep"]
            p.setPen(QPen(QColor(self.pal["tile_border"]), 1))
            p.setBrush(keep_bg if keep else QColor(self.pal["bg"]))
            p.drawRoundedRect(rrect, 6, 6)
            if op == "mul":
                l_txt, r_txt = str(row["left"]), str(row["right"])
            else:
                l_txt, r_txt = f"{row['mult']} × {vis['b']}", str(row["val"])
            p.setFont(QFont("Segoe UI", 11, QFont.Bold if keep else QFont.Normal))
            col = QColor(self.pal["text"])
            if not keep:
                col.setAlpha(120)
            p.setPen(col)
            mark = "✓ +" if keep else "✕"
            p.drawText(QRectF(tx + 12, ry, tw * 0.42, rh - 2), Qt.AlignVCenter | Qt.AlignLeft, l_txt)
            p.drawText(QRectF(tx + tw * 0.45, ry, tw * 0.35, rh - 2), Qt.AlignVCenter | Qt.AlignRight, r_txt)
            p.drawText(QRectF(tx + tw * 0.82, ry, tw * 0.16, rh - 2), Qt.AlignCenter, mark)

    # ---------- 9. Holandia i Singapur – Równe talerzyki / Dzielenie kawałkami ----------
    def _draw_dutch(self, p: QPainter, box: QRectF, vis: dict):
        a, b, ans = vis["a"], max(1, vis["b"]), vis["ans"]
        if a <= 20 and b <= 5:
            # Wizualne talerzyki równego podziału
            pw = min(130.0, (box.width() - 20) / b - 10)
            ph = min(96.0, box.height() - 36)
            total_w = b * pw + (b - 1) * 10
            x0 = box.center().x() - total_w / 2
            y0 = box.center().y() - ph / 2 + 10
            dot_col = QColor("#6E7F75" if self.low_stim else "#E67E22")
            p.setFont(QFont("Segoe UI", 12, QFont.Bold))
            p.setPen(QColor(self.pal["text"]))
            p.drawText(QRectF(box.left(), box.top(), box.width(), 22), Qt.AlignCenter,
                       f"🇳🇱 {tr('Równy podział')}: {a} {tr('na')} {b} {tr('talerzyki')}")
            for pi in range(b):
                pr = QRectF(x0 + pi * (pw + 10), y0, pw, ph)
                p.setPen(QPen(QColor(self.pal["tile_border"]), 2.5))
                p.setBrush(QColor(self.pal["bg"]))
                p.drawEllipse(pr)
                if self.reveal_answer or a <= 12:
                    cols = min(3, max(1, ans))
                    for di in range(ans):
                        dx = pr.center().x() + ((di % cols) - (cols - 1) / 2) * 20
                        dy = pr.center().y() + ((di // cols) - ((ans - 1) // cols) / 2) * 20
                        p.setPen(Qt.NoPen)
                        p.setBrush(dot_col)
                        p.drawEllipse(QPointF(dx, dy), 7.0, 7.0)
                else:
                    p.setPen(QColor(self.pal["accent"]))
                    p.drawText(pr, Qt.AlignCenter, "?")
            return

        # Dzielenie kawałkami (Partial Quotients)
        chunks = vis.get("chunks") or []
        p.setFont(QFont("Segoe UI", 12, QFont.Bold))
        p.setPen(QColor(self.pal["text"]))
        p.drawText(QRectF(box.left(), box.top(), box.width(), 22), Qt.AlignCenter,
                   f"🇳🇱 {tr('Dzielenie kawałkami')}: {a} ÷ {b}")
        bar_w = min(560.0, box.width() * 0.86)
        bx = box.center().x() - bar_w / 2
        by = box.center().y() - 14
        bh = 46.0
        colors = ["#3498DB", "#2ECC71", "#F39C12", "#9B59B6"] if not self.low_stim else ["#6E7F75", "#8B9990"]
        cur_x = bx
        for idx, ch in enumerate(chunks):
            cw = max(44.0, bar_w * (ch["sub"] / max(1, a)))
            if idx == len(chunks) - 1:
                cw = max(44.0, bx + bar_w - cur_x)
            cr = QRectF(cur_x, by, cw - 3, bh)
            p.setPen(QPen(QColor(self.pal["text"]), 1.5))
            p.setBrush(QColor(colors[idx % len(colors)]))
            p.drawRoundedRect(cr, 8, 8)
            p.setPen(QColor("#FFFFFF"))
            p.setFont(QFont("Segoe UI", 11, QFont.Bold))
            lbl = f"{ch['sub']} ({ch['mult']}×{b})" if (self.reveal_answer or len(chunks) > 1) else f"{ch['sub']}"
            p.drawText(cr, Qt.AlignCenter, lbl)
            cur_x += cw
        parts_txt = " + ".join(str(c["mult"]) for c in chunks)
        res = f" = {ans}" if self.reveal_answer else " = ?"
        p.setPen(QColor(self.pal["text"]))
        p.setFont(QFont("Segoe UI", 12, QFont.Bold))
        p.drawText(QRectF(box.left(), by + bh + 8, box.width(), 24), Qt.AlignCenter,
                   f"{tr('Kawałki razem')}: {parts_txt}{res}")
