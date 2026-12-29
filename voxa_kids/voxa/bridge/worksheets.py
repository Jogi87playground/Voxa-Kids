"""Generator drukowanych kart pracy PDF A4 (300 DPI) – ćwiczenia przy stoliku bez ekranu.

Rodzaje kart pracy (każda dostosowana do wybranego poziomu trudności 1–5):
  * tracing_letters – szlaczki, litery i słowa po śladzie (przerywany wzór + liniatura)
  * tracing_digits  – cyfry 0–9 po śladzie + ramki dziesiątkowe do pokolorowania
  * math_world      – matematyka metodami ze świata (Soroban, Majowie, oś austriacka, kratka Gelosia)
  * clock_money     – tarcze zegarów do odczytania / dorysowania wskazówek + sklepik z monetami
  * logic_patterns  – szeregi lewopółkulowe i kategoryzacja („otocz pętlą to, co nie pasuje”)
"""
import math

from PySide6.QtCore import QMarginsF, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPageLayout, QPageSize, QPainter, QPainterPath, QPdfWriter, QPen

from .. import APP_NAME, APP_VERSION
from ..i18n import tr
from ..modules.math.data import gelosia_grid, maya_levels, soroban_digits
from ..modules.tracing.data import EASY_UPPER, PREWRITING, TRACE_WORDS, char_strokes, word_strokes

DPI = 300
MM = DPI / 25.4

WORKSHEET_TYPES = {
    "tracing_letters": "✍️ Szlaczki i litery po śladzie (A4)",
    "tracing_digits": "🔢 Cyfry 0–9 po śladzie i ramki 10 do pokolorowania (A4)",
    "math_world": "🌍 Matematyka metodami ze świata – Soroban, Majowie, kratki (A4)",
    "clock_money": "🕒 Zegar i zabawa w sklepik z monetami (A4)",
    "logic_patterns": "🧠 Szeregi, rytmy i logika lewopółkulowa (A4)",
}


def render_worksheet_pdf(kind: str, path: str, level: int = 1, child_name: str = "") -> int:
    """Generuje jednostronicową (lub wielostronicową) kartę pracy PDF A4. Zwraca liczbę stron."""
    level = max(1, min(5, int(level or 1)))
    w = QPdfWriter(path)
    w.setPageSize(QPageSize(QPageSize.A4))
    w.setPageMargins(QMarginsF(0, 0, 0, 0), QPageLayout.Millimeter)
    w.setResolution(DPI)
    title = tr(WORKSHEET_TYPES.get(kind, WORKSHEET_TYPES["tracing_letters"]))
    w.setTitle(f"{APP_NAME} – {title}")
    w.setCreator(f"{APP_NAME} {APP_VERSION}")

    p = QPainter(w)
    p.setRenderHint(QPainter.Antialiasing)

    _draw_header_footer(p, title, level, child_name)
    body = QRectF(14 * MM, 32 * MM, 182 * MM, 246 * MM)

    if kind == "tracing_digits":
        _draw_tracing_digits(p, body, level)
    elif kind == "math_world":
        _draw_math_world(p, body, level)
    elif kind == "clock_money":
        _draw_clock_money(p, body, level)
    elif kind == "logic_patterns":
        _draw_logic_patterns(p, body, level)
    else:
        _draw_tracing_letters(p, body, level)

    p.end()
    return 1


def _draw_header_footer(p: QPainter, title: str, level: int, child_name: str):
    p.setPen(QColor("#222222"))
    f_h = QFont("Segoe UI")
    f_h.setBold(True)
    f_h.setPixelSize(int(4.8 * MM))
    p.setFont(f_h)
    p.drawText(QRectF(14 * MM, 10 * MM, 125 * MM, 8 * MM), Qt.AlignLeft | Qt.AlignVCenter, title)

    f_sub = QFont("Segoe UI")
    f_sub.setPixelSize(int(3.3 * MM))
    p.setFont(f_sub)
    shown_name = child_name if child_name else "............................"
    meta = f"{tr('Imię')}: {shown_name}     {tr('Poziom')}: {level}     {tr('Data')}: ...................."
    p.drawText(QRectF(14 * MM, 19 * MM, 182 * MM, 7 * MM), Qt.AlignLeft | Qt.AlignVCenter, meta)
    p.setPen(QPen(QColor("#BBBBBB"), 0.35 * MM))
    p.drawLine(QPointF(14 * MM, 27.5 * MM), QPointF(196 * MM, 27.5 * MM))

    f_foot = QFont("Segoe UI")
    f_foot.setPixelSize(int(2.6 * MM))
    p.setFont(f_foot)
    p.setPen(QColor("#666666"))
    p.drawText(
        QRectF(14 * MM, 282 * MM, 182 * MM, 8 * MM),
        Qt.AlignCenter,
        f"{APP_NAME} {APP_VERSION} · Karta pracy offline do ćwiczeń przy stoliku (uzupełnienie terapii)",
    )


def _draw_stroke_box(p: QPainter, rect: QRectF, strokes: list, dashed: bool = True, show_start: bool = True):
    for s in strokes:
        if len(s) < 2:
            continue
        path = QPainterPath()
        path.moveTo(rect.left() + s[0][0] * rect.width(), rect.top() + s[0][1] * rect.height())
        for x, y in s[1:]:
            path.lineTo(rect.left() + x * rect.width(), rect.top() + y * rect.height())
        pen = QPen(QColor("#666666" if dashed else "#CCCCCC"),
                   (0.85 if dashed else 0.45) * MM,
                   Qt.DashLine if dashed else Qt.DotLine,
                   Qt.RoundCap, Qt.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        if show_start:
            sx = rect.left() + s[0][0] * rect.width()
            sy = rect.top() + s[0][1] * rect.height()
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#333333"))
            p.drawEllipse(QPointF(sx, sy), 1.1 * MM, 1.1 * MM)


def _draw_tracing_letters(p: QPainter, body: QRectF, level: int):
    rows = 5
    rh = body.height() / rows
    if level == 1:
        items = [(name, strokes, 3) for name, _, strokes in PREWRITING[:5]]
    elif level <= 3:
        chars = EASY_UPPER[:5] if level == 2 else EASY_UPPER[5:10]
        items = [(ch, char_strokes(ch), 4) for ch in chars]
    elif level == 4:
        chars = ["Ą", "Ł", "Ś", "Ż", "ą"]
        items = [(ch, char_strokes(ch), 4) for ch in chars]
    else:
        words = [w for w, _, _ in TRACE_WORDS[3:8]]
        items = [(w, word_strokes(w), 2) for w in words]

    for i, (lbl, strokes, copies) in enumerate(items[:rows]):
        ry = body.top() + i * rh
        rbox = QRectF(body.left(), ry + 2 * MM, body.width(), rh - 4 * MM)
        # Liniatura zeszytowa
        p.setPen(QPen(QColor("#DDDDDD"), 0.28 * MM))
        for fy in (0.20, 0.50, 0.82):
            ly = rbox.top() + fy * rbox.height()
            p.drawLine(QPointF(rbox.left(), ly), QPointF(rbox.right(), ly))
        p.setPen(QPen(QColor("#AAAAAA"), 0.35 * MM))
        p.drawRoundedRect(rbox, 2 * MM, 2 * MM)

        slot_w = min(44 * MM if copies <= 2 else 32 * MM, (rbox.width() - 10 * MM) / (copies + 1))
        for c in range(copies):
             cell = QRectF(rbox.left() + 4 * MM + c * slot_w, rbox.top() + 1 * MM, slot_w - 2 * MM, rbox.height() - 2 * MM)
             _draw_stroke_box(p, cell, strokes, dashed=(c == 0), show_start=(c <= 1))


def _draw_tracing_digits(p: QPainter, body: QRectF, level: int):
    digits = [1, 2, 3, 4, 5] if level == 1 else ([5, 6, 7, 8, 9] if level == 2 else [0, 2, 4, 7, 9])
    rows = len(digits)
    rh = body.height() / rows
    for i, d in enumerate(digits):
        ry = body.top() + i * rh
        rbox = QRectF(body.left(), ry + 2 * MM, body.width(), rh - 4 * MM)
        p.setPen(QPen(QColor("#AAAAAA"), 0.35 * MM))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(rbox, 2 * MM, 2 * MM)

        # 3 cyfry po śladzie po lewej
        for c in range(3):
            cell = QRectF(rbox.left() + (3 + c * 28) * MM, rbox.top() + 2 * MM, 26 * MM, rbox.height() - 4 * MM)
            _draw_stroke_box(p, cell, char_strokes(str(d)), dashed=(c == 0), show_start=True)

        # Ramka dziesiątkowa po prawej: „Pokoloruj tyle kółek, ile mówi cyfra”
        fx = rbox.right() - 78 * MM
        fy = rbox.center().y() - 12 * MM
        cs = 12 * MM
        f_sm = QFont("Segoe UI")
        f_sm.setPixelSize(int(2.9 * MM))
        p.setFont(f_sm)
        p.setPen(QColor("#333333"))
        p.drawText(QRectF(fx, rbox.top() + 2 * MM, 72 * MM, 6 * MM), Qt.AlignLeft,
                   f"Pokoloruj {d} kółek w ramce singapurskiej:")
        for r in range(2):
            for c in range(5):
                cr = QRectF(fx + c * cs, fy + r * cs + 2 * MM, cs, cs)
                p.setPen(QPen(QColor("#555555"), 0.35 * MM))
                p.drawRect(cr)
                p.drawEllipse(cr.adjusted(2 * MM, 2 * MM, -2 * MM, -2 * MM))


def _draw_math_world(p: QPainter, body: QRectF, level: int):
    f_sec = QFont("Segoe UI")
    f_sec.setBold(True)
    f_sec.setPixelSize(int(3.7 * MM))
    f_norm = QFont("Segoe UI")
    f_norm.setPixelSize(int(3.4 * MM))

    # Sekcja 1: Japonia – Soroban (pokoloruj koraliki dla podanych liczb)
    s1 = QRectF(body.left(), body.top(), body.width(), 76 * MM)
    p.setPen(QPen(QColor("#888888"), 0.35 * MM))
    p.drawRoundedRect(s1, 2 * MM, 2 * MM)
    p.setFont(f_sec)
    p.setPen(QColor("#222222"))
    p.drawText(QRectF(s1.left() + 4 * MM, s1.top() + 3 * MM, s1.width() - 8 * MM, 7 * MM),
               Qt.AlignLeft, "1. Japonia (Soroban): zamaluj koraliki (górny = 5, dolne = 1), aby ułożyć liczbę")
    nums = [3, 5, 7, 9] if level <= 2 else ([14, 27, 56, 83] if level <= 4 else [126, 254, 308, 475])
    sw = (s1.width() - 12 * MM) / len(nums)
    for idx, num in enumerate(nums):
        rods = soroban_digits(num, 2 if num < 100 else 3)
        fx = s1.left() + 6 * MM + idx * sw
        fr = QRectF(fx + 3 * MM, s1.top() + 18 * MM, sw - 8 * MM, 52 * MM)
        p.setFont(f_sec)
        p.drawText(QRectF(fr.left(), s1.top() + 11 * MM, fr.width(), 6 * MM), Qt.AlignCenter, str(num))
        p.setPen(QPen(QColor("#333333"), 0.5 * MM))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(fr, 1.5 * MM, 1.5 * MM)
        beam = fr.top() + fr.height() * 0.30
        p.drawLine(QPointF(fr.left(), beam), QPointF(fr.right(), beam))
        step = fr.width() / (len(rods) + 1)
        for ri in range(len(rods)):
            cx = fr.left() + step * (ri + 1)
            p.setPen(QPen(QColor("#888888"), 0.3 * MM))
            p.drawLine(QPointF(cx, fr.top()), QPointF(cx, fr.bottom()))
            p.setPen(QPen(QColor("#444444"), 0.35 * MM))
            p.drawEllipse(QRectF(cx - 4.5 * MM, fr.top() + 3 * MM, 9 * MM, 5.5 * MM))
            for ei in range(4):
                p.drawEllipse(QRectF(cx - 4.5 * MM, beam + (3 + ei * 8) * MM, 9 * MM, 5.5 * MM))

    # Sekcja 2: Majowie – Kropki (1) i kreski (5)
    s2 = QRectF(body.left(), s1.bottom() + 5 * MM, body.width(), 74 * MM)
    p.setPen(QPen(QColor("#888888"), 0.35 * MM))
    p.drawRoundedRect(s2, 2 * MM, 2 * MM)
    p.setFont(f_sec)
    p.setPen(QColor("#222222"))
    p.drawText(QRectF(s2.left() + 4 * MM, s2.top() + 3 * MM, s2.width() - 8 * MM, 7 * MM),
               Qt.AlignLeft, "2. Majowie (● = 1, ▬ = 5): odczytaj liczbę Majów i wpisz wynik w kratkę")
    m_nums = [2, 5, 6, 8] if level <= 2 else [7, 11, 14, 18]
    for idx, mn in enumerate(m_nums):
        lv = maya_levels(mn)[-1]
        cx = s2.left() + 6 * MM + idx * sw + sw / 2
        card = QRectF(cx - 15 * MM, s2.top() + 13 * MM, 30 * MM, 36 * MM)
        p.setPen(QPen(QColor("#444444"), 0.4 * MM))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(card, 2 * MM, 2 * MM)
        y_cur = card.top() + 8 * MM
        p.setBrush(QColor("#222222"))
        if lv["dots"]:
            dx0 = cx - (lv["dots"] - 1) * 4.5 * MM / 2
            for di in range(lv["dots"]):
                p.drawEllipse(QPointF(dx0 + di * 4.5 * MM, y_cur), 1.4 * MM, 1.4 * MM)
            y_cur += 6 * MM
        for _ in range(lv["bars"]):
            p.drawRoundedRect(QRectF(cx - 9 * MM, y_cur, 18 * MM, 2.4 * MM), 1 * MM, 1 * MM)
            y_cur += 4.5 * MM
        ans_box = QRectF(cx - 9 * MM, card.bottom() + 4 * MM, 18 * MM, 14 * MM)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor("#333333"), 0.45 * MM))
        p.drawRect(ans_box)

    # Sekcja 3: Austria (odejmowanie skokami) albo Indie/Persja (Kratka Gelosia)
    s3 = QRectF(body.left(), s2.bottom() + 5 * MM, body.width(), body.bottom() - s2.bottom() - 5 * MM)
    p.setPen(QPen(QColor("#888888"), 0.35 * MM))
    p.drawRoundedRect(s3, 2 * MM, 2 * MM)
    p.setFont(f_sec)
    p.setPen(QColor("#222222"))
    if level >= 4:
        p.drawText(QRectF(s3.left() + 4 * MM, s3.top() + 3 * MM, s3.width() - 8 * MM, 7 * MM),
                   Qt.AlignLeft, "3. Indie i Persja (Kratka Gelosia): uzupełnij trójkąty i dodaj po skosie")
        pairs = [(14, 12), (23, 15), (32, 24)]
        gw = (s3.width() - 12 * MM) / len(pairs)
        for idx, (a, b) in enumerate(pairs):
            gg = gelosia_grid(a, b)
            gx = s3.left() + 12 * MM + idx * gw
            gy = s3.top() + 22 * MM
            cell = 16 * MM
            p.setFont(f_norm)
            for c, da in enumerate(gg["da"]):
                p.drawText(QRectF(gx + c * cell, gy - 8 * MM, cell, 7 * MM), Qt.AlignCenter, str(da))
            for r, db in enumerate(gg["db"]):
                p.drawText(QRectF(gx + 2 * cell + 2 * MM, gy + r * cell, 8 * MM, cell), Qt.AlignVCenter, str(db))
            for r in range(2):
                for c in range(2):
                    cr = QRectF(gx + c * cell, gy + r * cell, cell, cell)
                    p.setPen(QPen(QColor("#333333"), 0.4 * MM))
                    p.drawRect(cr)
                    p.drawLine(cr.topRight(), cr.bottomLeft())
            p.drawText(QRectF(gx - 2 * MM, gy + 2 * cell + 4 * MM, 44 * MM, 9 * MM),
                       Qt.AlignLeft, f"{a} × {b} = ............")
    else:
        p.drawText(QRectF(s3.left() + 4 * MM, s3.top() + 3 * MM, s3.width() - 8 * MM, 7 * MM),
                   Qt.AlignLeft, "3. Austria („jak w sklepie”): skacz w górę po osi i policz, ile trzeba dodać")
        tasks = [(5, 2), (10, 6), (15, 8)] if level <= 2 else [(20, 13), (50, 36), (100, 64)]
        th = (s3.height() - 14 * MM) / len(tasks)
        for idx, (hi, lo) in enumerate(tasks):
            ty = s3.top() + 14 * MM + idx * th
            p.setFont(f_norm)
            p.setPen(QColor("#222222"))
            p.drawText(QRectF(s3.left() + 6 * MM, ty, 48 * MM, 10 * MM), Qt.AlignVCenter, f"{hi} − {lo} = ........")
            lx0, lx1, ly = s3.left() + 62 * MM, s3.right() - 12 * MM, ty + 11 * MM
            p.setPen(QPen(QColor("#444444"), 0.45 * MM))
            p.drawLine(QPointF(lx0, ly), QPointF(lx1, ly))
            p.drawLine(QPointF(lx0, ly - 2 * MM), QPointF(lx0, ly + 2 * MM))
            p.drawLine(QPointF(lx1, ly - 2 * MM), QPointF(lx1, ly + 2 * MM))
            p.drawText(QRectF(lx0 - 8 * MM, ly + 2 * MM, 16 * MM, 7 * MM), Qt.AlignCenter, str(lo))
            p.drawText(QRectF(lx1 - 8 * MM, ly + 2 * MM, 16 * MM, 7 * MM), Qt.AlignCenter, str(hi))


def _draw_clock_money(p: QPainter, body: QRectF, level: int):
    f_sec = QFont("Segoe UI")
    f_sec.setBold(True)
    f_sec.setPixelSize(int(3.7 * MM))
    f_num = QFont("Segoe UI")
    f_num.setBold(True)
    f_num.setPixelSize(int(3.0 * MM))

    # Górna połowa: 4 tarcze zegarów (2 do odczytania, 2 do narysowania wskazówek)
    s1 = QRectF(body.left(), body.top(), body.width(), 126 * MM)
    p.setPen(QPen(QColor("#888888"), 0.35 * MM))
    p.drawRoundedRect(s1, 2 * MM, 2 * MM)
    p.setFont(f_sec)
    p.setPen(QColor("#222222"))
    p.drawText(QRectF(s1.left() + 4 * MM, s1.top() + 3 * MM, s1.width() - 8 * MM, 7 * MM),
               Qt.AlignLeft, "1. Zegar: wpisz godzinę pod pierwszymi zegarami, a na dwóch kolejnych dorysuj wskazówki")
    times = [(3, 0), (8, 0), (5, 0), (10, 0)] if level <= 2 else [(2, 30), (7, 30), (4, 15), (9, 45)]
    cw = (s1.width() - 8 * MM) / 4
    for idx, (h, m) in enumerate(times):
        cx = s1.left() + 4 * MM + idx * cw + cw / 2
        cy = s1.top() + 56 * MM
        R = 19 * MM
        p.setPen(QPen(QColor("#333333"), 0.55 * MM))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(QPointF(cx, cy), R, R)
        p.setFont(f_num)
        for num in range(1, 13):
            rad = math.radians(num * 30 - 90)
            tx = cx + R * 0.76 * math.cos(rad)
            ty = cy + R * 0.76 * math.sin(rad)
            p.drawText(QRectF(tx - 4 * MM, ty - 3 * MM, 8 * MM, 6 * MM), Qt.AlignCenter, str(num))
        if idx < 2:
            h_rad = math.radians(((h % 12) + m / 60.0) * 30 - 90)
            m_rad = math.radians(m * 6 - 90)
            p.setPen(QPen(QColor("#222222"), 0.9 * MM, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(cx, cy), QPointF(cx + R * 0.48 * math.cos(h_rad), cy + R * 0.48 * math.sin(h_rad)))
            p.setPen(QPen(QColor("#444444"), 0.55 * MM, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(cx, cy), QPointF(cx + R * 0.72 * math.cos(m_rad), cy + R * 0.72 * math.sin(m_rad)))
            lbl = "Godzina:  [     :     ]"
        else:
            p.setBrush(QColor("#222222"))
            p.drawEllipse(QPointF(cx, cy), 0.9 * MM, 0.9 * MM)
            lbl = f"Narysuj:  {h}:{m:02d}"
        p.setPen(QColor("#222222"))
        p.drawText(QRectF(cx - cw / 2, cy + R + 6 * MM, cw, 12 * MM), Qt.AlignCenter, lbl)

    # Dolna połowa: Sklepik z monetami
    s2 = QRectF(body.left(), s1.bottom() + 6 * MM, body.width(), body.bottom() - s1.bottom() - 6 * MM)
    p.setPen(QPen(QColor("#888888"), 0.35 * MM))
    p.setBrush(Qt.NoBrush)
    p.drawRoundedRect(s2, 2 * MM, 2 * MM)
    p.setFont(f_sec)
    p.setPen(QColor("#222222"))
    p.drawText(QRectF(s2.left() + 4 * MM, s2.top() + 3 * MM, s2.width() - 8 * MM, 7 * MM),
               Qt.AlignLeft, "2. Zabawa w sklepik: otocz pętlą monety, których potrzebujesz, aby zapłacić za zakup")
    items = [("Jabłko – 3 zł", [1, 1, 2, 2, 5]), ("Lody – 6 zł", [1, 2, 2, 5, 5]), ("Kredki – 9 zł", [1, 2, 2, 5, 5])]
    if level >= 3:
        items = [("Książka – 14 zł", [2, 2, 5, 5, 10]), ("Piłka – 17 zł", [1, 2, 5, 10, 10]), ("Miś – 26 zł", [1, 5, 10, 10, 20])]
    rh = (s2.height() - 14 * MM) / len(items)
    for idx, (tag, coins) in enumerate(items):
        ry = s2.top() + 14 * MM + idx * rh
        p.setFont(f_sec)
        p.setPen(QColor("#222222"))
        p.drawText(QRectF(s2.left() + 6 * MM, ry, 58 * MM, rh), Qt.AlignVCenter | Qt.AlignLeft, tag)
        for ci, val in enumerate(coins):
            cx = s2.left() + 74 * MM + ci * 21 * MM
            cy = ry + rh / 2
            p.setPen(QPen(QColor("#333333"), 0.45 * MM))
            if val < 10:
                p.drawEllipse(QPointF(cx, cy), 7.5 * MM, 7.5 * MM)
                p.drawText(QRectF(cx - 7.5 * MM, cy - 7.5 * MM, 15 * MM, 15 * MM), Qt.AlignCenter, f"{val} zł")
            else:
                br = QRectF(cx - 9 * MM, cy - 5.5 * MM, 18 * MM, 11 * MM)
                p.drawRoundedRect(br, 1.2 * MM, 1.2 * MM)
                p.drawText(br, Qt.AlignCenter, f"{val} zł")


def _draw_logic_patterns(p: QPainter, body: QRectF, level: int):
    f_sec = QFont("Segoe UI")
    f_sec.setBold(True)
    f_sec.setPixelSize(int(3.7 * MM))
    f_sym = QFont("Segoe UI Symbol")
    f_sym.setPixelSize(int(8.0 * MM))

    s1 = QRectF(body.left(), body.top(), body.width(), 145 * MM)
    p.setPen(QPen(QColor("#888888"), 0.35 * MM))
    p.drawRoundedRect(s1, 2 * MM, 2 * MM)
    p.setFont(f_sec)
    p.setPen(QColor("#222222"))
    p.drawText(QRectF(s1.left() + 4 * MM, s1.top() + 3 * MM, s1.width() - 8 * MM, 7 * MM),
               Qt.AlignLeft, "1. Szeregi od lewej do prawej: narysuj w pustym okienku kształt, który będzie następny")
    rows = [
        ["○", "△", "○", "△", "○", ""],
        ["□", "□", "○", "□", "□", ""],
        ["△", "○", "□", "△", "○", ""],
        ["★", "○", "○", "★", "○", ""],
    ] if level <= 3 else [
        ["○", "△", "□", "△", "○", ""],
        ["★", "★", "□", "□", "★", ""],
        ["●", "●●", "●●●", "", "", ""],
        ["△", "□", "□", "○", "△", ""],
    ]
    rh = (s1.height() - 16 * MM) / len(rows)
    for r_idx, seq in enumerate(rows):
        ry = s1.top() + 14 * MM + r_idx * rh
        active_cells = [s for s in seq if s != ""] + [""]
        cw = 23 * MM
        for c_idx, sym in enumerate(active_cells):
            bx = QRectF(s1.left() + 8 * MM + c_idx * (cw + 4 * MM), ry + 2 * MM, cw, rh - 5 * MM)
            p.setPen(QPen(QColor("#222222" if sym == "" else "#888888"), (0.6 if sym == "" else 0.35) * MM))
            p.drawRoundedRect(bx, 2 * MM, 2 * MM)
            if sym:
                p.setFont(f_sym)
                p.drawText(bx, Qt.AlignCenter, sym)

    s2 = QRectF(body.left(), s1.bottom() + 6 * MM, body.width(), body.bottom() - s1.bottom() - 6 * MM)
    p.setPen(QPen(QColor("#888888"), 0.35 * MM))
    p.drawRoundedRect(s2, 2 * MM, 2 * MM)
    p.setFont(f_sec)
    p.setPen(QColor("#222222"))
    p.drawText(QRectF(s2.left() + 4 * MM, s2.top() + 3 * MM, s2.width() - 8 * MM, 7 * MM),
               Qt.AlignLeft, "2. Kategoryzacja: przekreśl lub otocz kółkiem jeden element w każdym rzędzie, który nie pasuje")
    odd_rows = [
        ["jabłko", "banan", "auto", "gruszka"],
        ["pies", "kot", "czapka", "krowa"],
    ]
    orh = (s2.height() - 16 * MM) / len(odd_rows)
    f_word = QFont("Segoe UI")
    f_word.setBold(True)
    f_word.setPixelSize(int(4.2 * MM))
    for r_idx, words in enumerate(odd_rows):
        ry = s2.top() + 14 * MM + r_idx * orh
        bw = (s2.width() - 24 * MM) / len(words)
        for c_idx, w_txt in enumerate(words):
            bx = QRectF(s2.left() + 6 * MM + c_idx * (bw + 4 * MM), ry + 3 * MM, bw, orh - 7 * MM)
            p.setPen(QPen(QColor("#555555"), 0.4 * MM))
            p.drawRoundedRect(bx, 2.5 * MM, 2.5 * MM)
            p.setFont(f_word)
            p.drawText(bx, Qt.AlignCenter, w_txt)
