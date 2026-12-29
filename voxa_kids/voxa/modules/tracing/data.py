"""Dane i wektorowe ścieżki pisania po śladzie (od prostych linii do liter, cyfr i słów).

Każdy wzór składa się z listy pociągnięć (strokes), a każde pociągnięcie to gęsta lista
punktów (x, y) znormalizowanych do kwadratu [0.0 .. 1.0] × [0.0 .. 1.0]. Dzięki temu ten sam
wzór działa na ekranie dotykowym o dowolnej rozdzielczości oraz na drukowanych kartach PDF A4.
"""
import math
import random

from ... import polish
from ...i18n import current, tr
from ..reading.data import ALPHABET

TRACING_LEVELS = {
    1: ("Poziom 1 · Pierwsze ślady (linie i szlaczki)",
        "Bardzo szeroki ślad: prosta droga, kropla deszczu, tęcza, fala i koło – małe kroczki dla ręki."),
    2: ("Poziom 2 · Cyfry 0–9",
        "Duże cyfry po śladzie z kropką startową, strzałką kierunku i obrazkową liczbą elementów."),
    3: ("Poziom 3 · Samogłoski i łatwe WIELKIE litery",
        "Najprostsze graficznie wielkie litery (I, L, T, O, A, E, U, M, P, K, B, D, S, Z)."),
    4: ("Poziom 4 · Cały alfabet i polskie znaki",
        "Wielkie i małe litery oraz znaki diakrytyczne (ą, ć, ę, ł, ń, ó, ś, ź, ż)."),
    5: ("Poziom 5 · Sylaby i pierwsze słowa po śladzie",
        "Łączenie poznanych liter w krótkie sylaby i słowa (MA, DOM, KOT, MAMA, TATA, AUTO)."),
}

MODES = {
    "lines": "〰️ Szlaczki i pierwsze ślady",
    "digits": "🔢 Cyfry 0–9 po śladzie",
    "upper": "🔠 WIELKIE litery po śladzie",
    "lower": "🔡 Małe litery po śladzie",
    "words": "✍️ Sylaby i słowa po śladzie",
}

MODE_HELP = {
    "lines": "Najprostsze ruchy ręką od lewej do prawej i z góry na dół: linie, łuki, fale i kółka.",
    "digits": "Pisanie cyfr 0–9 po dużym śladzie z kropką startową i podpowiedzią kierunku ruchu.",
    "upper": "Wielkie litery po śladzie – od najłatwiejszych kresek (I, L, T) po brzuszki i łuki.",
    "lower": "Małe litery i polskie znaki z ogonkami oraz kreseczkami po śladzie.",
    "words": "Pisanie po śladzie całych sylab i krótkich, bliskich dziecku słów.",
}

DEFAULT_TRACING = {
    "level": 1,
    "trials": 6,
    "wide_track": False,   # dodatkowy szeroki tunel dla dzieci z trudnościami motorycznymi
}


# ------------------------------------------------------------------ geometria pomocnicza
def _seg(p0, p1, steps=24):
    x0, y0 = p0
    x1, y1 = p1
    return [(x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps) for i in range(steps + 1)]


def _poly(pts, steps_per_seg=16):
    out = []
    for i in range(len(pts) - 1):
        chunk = _seg(pts[i], pts[i + 1], steps_per_seg)
        out.extend(chunk if i == 0 else chunk[1:])
    return out


def _arc(cx, cy, rx, ry, deg_start, deg_end, steps=32):
    out = []
    for i in range(steps + 1):
        ang = math.radians(deg_start + (deg_end - deg_start) * i / steps)
        out.append((cx + rx * math.cos(ang), cy + ry * math.sin(ang)))
    return out


def _wave(x0=0.14, x1=0.86, cy=0.50, amp=0.16, cycles=2.0, steps=56):
    out = []
    for i in range(steps + 1):
        t = i / steps
        x = x0 + (x1 - x0) * t
        y = cy - amp * math.sin(2 * math.pi * cycles * t)
        out.append((x, y))
    return out


# 8 szlaczków wstępnych (Poziom 1 – małe kroczki grafomotoryczne)
PREWRITING = [
    ("Prosta droga", "🚗 ➜ 🏠", [_seg((0.15, 0.50), (0.85, 0.50), 36)]),
    ("Kropla deszczu", "☁️ ➜ 🌷", [_seg((0.50, 0.18), (0.50, 0.82), 36)]),
    ("Rakieta w górę", "🚀", [_seg((0.20, 0.78), (0.80, 0.22), 36)]),
    ("Tęcza", "🌈", [_arc(0.50, 0.68, 0.34, 0.38, 180, 360, 40)]),
    ("Łódka na fali", "⛵", [_wave(0.14, 0.86, 0.52, 0.16, 1.5, 48)]),
    ("Górki", "⛰️", [_poly([(0.14, 0.72), (0.38, 0.28), (0.62, 0.72), (0.86, 0.28)], 18)]),
    ("Słoneczko", "☀️", [_arc(0.50, 0.50, 0.28, 0.28, -90, 270, 48)]),
    ("Okienko – krzyżyk", "🪟", [_seg((0.50, 0.20), (0.50, 0.80), 28), _seg((0.20, 0.50), (0.80, 0.50), 28)]),
]

# Cyfry 0–9 (w pudełku x: 0.25..0.75, y: 0.16..0.84)
DIGIT_STROKES = {
    "0": [_arc(0.50, 0.50, 0.22, 0.33, -90, 270, 44)],
    "1": [_poly([(0.36, 0.30), (0.52, 0.17), (0.52, 0.83)], 20)],
    "2": [_arc(0.50, 0.34, 0.20, 0.17, 200, 385, 24) + _poly([(0.68, 0.42), (0.28, 0.82), (0.72, 0.82)], 18)[1:]],
    "3": [_arc(0.48, 0.33, 0.19, 0.16, 205, 450, 24), _arc(0.48, 0.66, 0.21, 0.17, -90, 155, 24)],
    "4": [_poly([(0.62, 0.18), (0.28, 0.62), (0.74, 0.62)], 18), _seg((0.62, 0.18), (0.62, 0.83), 24)],
    "5": [_seg((0.68, 0.18), (0.34, 0.18), 16) + _seg((0.34, 0.18), (0.32, 0.46), 14)[1:]
          + _arc(0.48, 0.63, 0.22, 0.19, 235, 495, 26)],
    "6": [_arc(0.52, 0.52, 0.22, 0.33, -55, -200, 22) + _arc(0.50, 0.65, 0.20, 0.18, 180, 540, 30)[1:]],
    "7": [_poly([(0.28, 0.18), (0.72, 0.18), (0.42, 0.83)], 22)],
    "8": [_arc(0.50, 0.34, 0.18, 0.16, -90, 270, 32), _arc(0.50, 0.66, 0.21, 0.17, -90, 270, 32)],
    "9": [_arc(0.50, 0.35, 0.20, 0.18, 360, 0, 30) + _seg((0.70, 0.35), (0.48, 0.83), 22)[1:]],
}

DIGIT_ITEMS = [
    ("1", "1 jabłko", "🍎"), ("2", "2 kotki", "🐱🐱"), ("3", "3 gwiazdki", "⭐⭐⭐"),
    ("4", "4 motyle", "🦋🦋🦋🦋"), ("5", "5 piłek", "⚽⚽⚽⚽⚽"), ("0", "0 – puste gniazdko", "🪹"),
    ("6", "6 truskawek", "🍓🍓🍓🍓🍓🍓"), ("7", "7 rybek", "🐟🐟🐟🐟🐟🐟🐟"),
    ("8", "8 kwiatków", "🌷🌷🌷🌷🌷🌷🌷🌷"), ("9", "9 klocków", "🧱🧱🧱🧱🧱🧱🧱🧱🧱"),
]

# rzeczownik do cyfry: lektor mówi „dwa kotki”, „pięć piłek”
DIGIT_NOUNS = {
    "1": polish.APPLE, "2": polish.CAT, "3": polish.STAR, "4": polish.BUTTERFLY, "5": polish.BALL,
    "6": polish.STRAWBERRY, "7": polish.FISH, "8": polish.FLOWER, "9": polish.BLOCK,
}


def digit_say(digit: str) -> str:
    """Podpis cyfry słownie, po polsku: „1 jabłko” -> „jedno jabłko”."""
    noun = DIGIT_NOUNS.get(digit)
    return polish.count(int(digit), noun) if noun else "puste gniazdko"


# Bazowe wielkie litery łacińskie (x: 0.24..0.76, y: 0.16..0.84)
UPPER_BASE = {
    "A": [_seg((0.50, 0.17), (0.25, 0.83), 24), _seg((0.50, 0.17), (0.75, 0.83), 24), _seg((0.34, 0.58), (0.66, 0.58), 16)],
    "B": [_seg((0.30, 0.17), (0.30, 0.83), 24),
          _seg((0.30, 0.17), (0.52, 0.17), 10) + _arc(0.52, 0.33, 0.18, 0.16, -90, 90, 18)[1:] + _seg((0.52, 0.49), (0.30, 0.49), 10)[1:],
          _seg((0.30, 0.49), (0.54, 0.49), 10) + _arc(0.54, 0.66, 0.20, 0.17, -90, 90, 18)[1:] + _seg((0.54, 0.83), (0.30, 0.83), 10)[1:]],
    "C": [_arc(0.53, 0.50, 0.25, 0.33, -45, -315, 36)],
    "D": [_seg((0.30, 0.17), (0.30, 0.83), 24),
          _seg((0.30, 0.17), (0.48, 0.17), 10) + _arc(0.48, 0.50, 0.24, 0.33, -90, 90, 28)[1:] + _seg((0.48, 0.83), (0.30, 0.83), 10)[1:]],
    "E": [_seg((0.32, 0.17), (0.32, 0.83), 24), _seg((0.32, 0.17), (0.70, 0.17), 16),
          _seg((0.32, 0.50), (0.64, 0.50), 14), _seg((0.32, 0.83), (0.70, 0.83), 16)],
    "F": [_seg((0.32, 0.17), (0.32, 0.83), 24), _seg((0.32, 0.17), (0.70, 0.17), 16), _seg((0.32, 0.50), (0.64, 0.50), 14)],
    "G": [_arc(0.52, 0.50, 0.25, 0.33, -45, -330, 36) + _poly([(0.74, 0.65), (0.74, 0.52), (0.54, 0.52)], 12)],
    "H": [_seg((0.30, 0.17), (0.30, 0.83), 24), _seg((0.70, 0.17), (0.70, 0.83), 24), _seg((0.30, 0.50), (0.70, 0.50), 18)],
    "I": [_seg((0.50, 0.17), (0.50, 0.83), 28)],
    "J": [_seg((0.62, 0.17), (0.62, 0.65), 20) + _arc(0.46, 0.65, 0.16, 0.18, 0, 175, 20)[1:]],
    "K": [_seg((0.32, 0.17), (0.32, 0.83), 24), _seg((0.70, 0.17), (0.32, 0.52), 18), _seg((0.38, 0.47), (0.72, 0.83), 18)],
    "L": [_seg((0.32, 0.17), (0.32, 0.83), 24), _seg((0.32, 0.83), (0.70, 0.83), 18)],
    "M": [_seg((0.24, 0.83), (0.24, 0.17), 22), _poly([(0.24, 0.17), (0.50, 0.56), (0.76, 0.17), (0.76, 0.83)], 16)],
    "N": [_seg((0.28, 0.83), (0.28, 0.17), 22), _poly([(0.28, 0.17), (0.72, 0.83), (0.72, 0.17)], 20)],
    "O": [_arc(0.50, 0.50, 0.24, 0.33, -90, 270, 40)],
    "P": [_seg((0.32, 0.17), (0.32, 0.83), 24),
          _seg((0.32, 0.17), (0.54, 0.17), 10) + _arc(0.54, 0.34, 0.19, 0.17, -90, 90, 20)[1:] + _seg((0.54, 0.51), (0.32, 0.51), 10)[1:]],
    "Q": [_arc(0.50, 0.48, 0.24, 0.31, -90, 270, 40), _seg((0.56, 0.64), (0.76, 0.85), 14)],
    "R": [_seg((0.32, 0.17), (0.32, 0.83), 24),
          _seg((0.32, 0.17), (0.54, 0.17), 10) + _arc(0.54, 0.34, 0.19, 0.17, -90, 90, 20)[1:] + _seg((0.54, 0.51), (0.32, 0.51), 10)[1:],
          _seg((0.48, 0.51), (0.72, 0.83), 18)],
    "S": [_arc(0.52, 0.34, 0.20, 0.16, -30, -255, 22) + _arc(0.48, 0.66, 0.20, 0.17, -75, 155, 22)],
    "T": [_seg((0.24, 0.18), (0.76, 0.18), 22), _seg((0.50, 0.18), (0.50, 0.83), 26)],
    "U": [_seg((0.28, 0.17), (0.28, 0.63), 18) + _arc(0.50, 0.63, 0.22, 0.20, 180, 0, 22)[1:] + _seg((0.72, 0.63), (0.72, 0.17), 18)[1:]],
    "V": [_poly([(0.26, 0.17), (0.50, 0.83), (0.74, 0.17)], 24)],
    "W": [_poly([(0.18, 0.17), (0.34, 0.83), (0.50, 0.36), (0.66, 0.83), (0.82, 0.17)], 16)],
    "X": [_seg((0.26, 0.17), (0.74, 0.83), 26), _seg((0.74, 0.17), (0.26, 0.83), 26)],
    "Y": [_poly([(0.26, 0.17), (0.50, 0.50), (0.74, 0.17)], 16), _seg((0.50, 0.50), (0.50, 0.83), 16)],
    "Z": [_poly([(0.26, 0.18), (0.74, 0.18), (0.26, 0.82), (0.74, 0.82)], 20)],
}

# Małe litery łacińskie
LOWER_BASE = {
    "a": [_arc(0.47, 0.62, 0.18, 0.20, 0, 360, 32), _seg((0.65, 0.42), (0.65, 0.82), 18)],
    "b": [_seg((0.34, 0.18), (0.34, 0.82), 24), _arc(0.51, 0.63, 0.17, 0.19, -180, 180, 30)],
    "c": [_arc(0.54, 0.62, 0.19, 0.20, -45, -315, 28)],
    "d": [_arc(0.47, 0.63, 0.17, 0.19, 0, 360, 30), _seg((0.64, 0.18), (0.64, 0.82), 24)],
    "e": [_seg((0.32, 0.61), (0.68, 0.61), 14) + _arc(0.50, 0.62, 0.18, 0.20, 0, -315, 28)[1:]],
    "f": [_arc(0.56, 0.29, 0.12, 0.12, -20, -180, 14) + _seg((0.44, 0.29), (0.44, 0.82), 20)[1:], _seg((0.30, 0.48), (0.60, 0.48), 14)],
    "g": [_arc(0.48, 0.56, 0.17, 0.17, 0, 360, 28), _seg((0.65, 0.40), (0.65, 0.78), 16) + _arc(0.49, 0.78, 0.16, 0.14, 0, 165, 16)[1:]],
    "h": [_seg((0.34, 0.18), (0.34, 0.82), 24), _arc(0.50, 0.56, 0.16, 0.14, 180, 360, 16) + _seg((0.66, 0.56), (0.66, 0.82), 14)[1:]],
    "i": [_seg((0.50, 0.42), (0.50, 0.82), 18), _arc(0.50, 0.28, 0.03, 0.03, 0, 360, 10)],
    "j": [_seg((0.54, 0.42), (0.54, 0.78), 18) + _arc(0.42, 0.78, 0.12, 0.13, 0, 165, 14)[1:], _arc(0.54, 0.28, 0.03, 0.03, 0, 360, 10)],
    "k": [_seg((0.35, 0.18), (0.35, 0.82), 24), _seg((0.65, 0.42), (0.35, 0.64), 14), _seg((0.43, 0.58), (0.67, 0.82), 14)],
    "l": [_seg((0.50, 0.18), (0.50, 0.82), 24)],
    "m": [_seg((0.22, 0.42), (0.22, 0.82), 16),
          _arc(0.36, 0.54, 0.14, 0.12, 180, 360, 14) + _seg((0.50, 0.54), (0.50, 0.82), 12)[1:],
          _arc(0.64, 0.54, 0.14, 0.12, 180, 360, 14) + _seg((0.78, 0.54), (0.78, 0.82), 12)[1:]],
    "n": [_seg((0.33, 0.42), (0.33, 0.82), 16),
          _arc(0.50, 0.55, 0.17, 0.13, 180, 360, 16) + _seg((0.67, 0.55), (0.67, 0.82), 14)[1:]],
    "o": [_arc(0.50, 0.62, 0.19, 0.20, -90, 270, 32)],
    "p": [_seg((0.34, 0.42), (0.34, 0.92), 22), _arc(0.51, 0.60, 0.17, 0.18, -180, 180, 30)],
    "q": [_arc(0.47, 0.60, 0.17, 0.18, 0, 360, 30), _seg((0.64, 0.42), (0.64, 0.92), 22)],
    "r": [_seg((0.38, 0.42), (0.38, 0.82), 18), _arc(0.52, 0.54, 0.14, 0.12, 180, 330, 14)],
    "s": [_arc(0.51, 0.52, 0.15, 0.10, -30, -255, 18) + _arc(0.49, 0.72, 0.15, 0.10, -75, 155, 18)],
    "t": [_seg((0.50, 0.24), (0.50, 0.82), 22), _seg((0.34, 0.44), (0.66, 0.44), 14)],
    "u": [_seg((0.33, 0.42), (0.33, 0.68), 14) + _arc(0.50, 0.68, 0.17, 0.14, 180, 0, 16)[1:] + _seg((0.67, 0.42), (0.67, 0.82), 16)],
    "v": [_poly([(0.32, 0.42), (0.50, 0.82), (0.68, 0.42)], 18)],
    "w": [_poly([(0.22, 0.42), (0.36, 0.82), (0.50, 0.54), (0.64, 0.82), (0.78, 0.42)], 14)],
    "x": [_seg((0.32, 0.42), (0.68, 0.82), 18), _seg((0.68, 0.42), (0.32, 0.82), 18)],
    "y": [_poly([(0.32, 0.42), (0.50, 0.76)], 16), _seg((0.68, 0.42), (0.40, 0.92), 22)],
    "z": [_poly([(0.32, 0.42), (0.68, 0.42), (0.32, 0.82), (0.68, 0.82)], 16)],
}

EASY_UPPER = ["I", "L", "T", "O", "A", "E", "U", "M", "P", "K", "B", "D", "S", "Z"]

TRACE_WORDS = [
    ("MA", "mama", "👩"), ("TA", "tata", "👨"), ("LA", "lala", "🪆"),
    ("DOM", "dom", "🏠"), ("KOT", "kot", "🐱"), ("NOS", "nos", "👃"),
    ("LAS", "las", "🌲"), ("SOK", "sok", "🧃"), ("OKO", "oko", "👁️"),
    ("MAMA", "mama", "👩"), ("TATA", "tata", "👨"), ("WODA", "woda", "💧"),
    ("AUTO", "auto", "🚗"), ("SOWA", "sowa", "🦉"), ("RYBA", "ryba", "🐟"),
]


def _diacritic_strokes(ch: str) -> list:
    """Dodaje ogonek, kreskę lub kropkę do bazowej litery polskiej."""
    acute_u = [_seg((0.56, 0.06), (0.47, 0.14), 10)]
    acute_l = [_seg((0.56, 0.24), (0.47, 0.34), 10)]
    dot_u = [_arc(0.50, 0.09, 0.03, 0.03, 0, 360, 10)]
    dot_l = [_arc(0.50, 0.28, 0.03, 0.03, 0, 360, 10)]
    mapping = {
        "Ą": ("A", [_arc(0.73, 0.87, 0.06, 0.06, -90, 110, 12)]),
        "Ć": ("C", acute_u),
        "Ę": ("E", [_arc(0.68, 0.87, 0.06, 0.06, -90, 110, 12)]),
        "Ł": ("L", [_seg((0.22, 0.56), (0.46, 0.40), 12)]),
        "Ń": ("N", acute_u),
        "Ó": ("O", acute_u),
        "Ś": ("S", acute_u),
        "Ź": ("Z", acute_u),
        "Ż": ("Z", dot_u),
        "ą": ("a", [_arc(0.64, 0.86, 0.06, 0.06, -90, 110, 12)]),
        "ć": ("c", acute_l),
        "ę": ("e", [_arc(0.58, 0.86, 0.06, 0.06, -90, 110, 12)]),
        "ł": ("l", [_seg((0.38, 0.54), (0.62, 0.40), 12)]),
        "ń": ("n", acute_l),
        "ó": ("o", acute_l),
        "ś": ("s", acute_l),
        "ź": ("z", acute_l),
        "ż": ("z", dot_l),
    }
    if ch in mapping:
        base, extra = mapping[ch]
        src = UPPER_BASE.get(base) or LOWER_BASE.get(base)
        return [list(s) for s in src] + extra
    return []


def char_strokes(ch: str) -> list:
    """Zwraca listę pociągnięć (strokes) dla pojedynczego znaku."""
    if ch in DIGIT_STROKES:
        return [list(s) for s in DIGIT_STROKES[ch]]
    if ch in UPPER_BASE:
        return [list(s) for s in UPPER_BASE[ch]]
    if ch in LOWER_BASE:
        return [list(s) for s in LOWER_BASE[ch]]
    diac = _diacritic_strokes(ch)
    if diac:
        return diac
    # Zapasowy ślad (np. cyrylica w trybie RU): przyjazne koło lub pion-poziom
    return [_arc(0.50, 0.50, 0.24, 0.30, -90, 270, 36)]


def word_strokes(word: str) -> list:
    """Układa pociągnięcia kolejnych znaków słowa obok siebie w poziomie."""
    chars = list(word.strip())
    if not chars:
        return char_strokes("A")
    if len(chars) == 1:
        return char_strokes(chars[0])
    n = len(chars)
    margin = 0.07
    slot = (1.0 - 2 * margin) / n
    all_strokes = []
    for idx, ch in enumerate(chars):
        st_list = char_strokes(ch)
        x_start = margin + idx * slot
        for st in st_list:
            # Przeskaluj x z [0.18..0.82] do swojego slotu, y delikatnie wyśrodkuj
            mapped = []
            for x, y in st:
                nx = x_start + ((x - 0.16) / 0.68) * (slot * 0.88) + slot * 0.06
                ny = 0.50 + (y - 0.50) * 0.72
                mapped.append((max(0.04, min(0.96, nx)), max(0.10, min(0.90, ny))))
            all_strokes.append(mapped)
    return all_strokes


def make_trials(mode: str, cfg: dict = None, rng=random) -> list:
    """Tworzy listę zadań pisania po śladzie dopasowaną do poziomu 1–5."""
    cfg = dict(DEFAULT_TRACING, **(cfg or {}))
    level = max(1, min(5, int(cfg.get("level") or 1)))
    n = max(1, min(25, int(cfg.get("trials") or 6)))
    alpha_map = {l: (w, emo) for l, w, emo, _ in ALPHABET}
    out = []

    if mode == "lines":
        pool = PREWRITING[:4] if level == 1 else list(PREWRITING)
        for i in range(n):
            name, emo, strokes = pool[i % len(pool)]
            out.append({
                "target": name, "display": "", "word": tr(name), "emoji": emo,
                "strokes": [list(s) for s in strokes], "mode": mode,
            })
    elif mode == "digits":
        pool = DIGIT_ITEMS[:5] if level <= 1 else list(DIGIT_ITEMS)
        items = list(pool)
        if level >= 3:
            rng.shuffle(items)
        for i in range(n):
            d, desc, emo = items[i % len(items)]
            trial = {
                "target": d, "display": d, "word": tr(desc), "emoji": emo,
                "strokes": char_strokes(d), "mode": mode,
            }
            if current() == "pl":
                trial["say"], trial["display_say"] = digit_say(d), polish.number(int(d))
            out.append(trial)
    elif mode == "upper":
        if level <= 2:
            chars = EASY_UPPER[:6]
        elif level == 3:
            chars = list(EASY_UPPER)
        else:
            chars = [l.upper() for l, _, _, _ in ALPHABET]
        pool = list(chars)
        rng.shuffle(pool)
        for i in range(n):
            ch = pool[i % len(pool)]
            w, emo = alpha_map.get(ch.lower(), (ch, "✍️"))
            out.append({
                "target": ch, "display": ch, "word": w, "emoji": emo,
                "strokes": char_strokes(ch), "mode": mode,
            })
    elif mode == "lower":
        if level <= 2:
            chars = ["o", "i", "l", "a", "e", "u", "m", "t"]
        elif level == 3:
            chars = [c.lower() for c in EASY_UPPER]
        else:
            chars = [l for l, _, _, _ in ALPHABET]
        pool = list(chars)
        rng.shuffle(pool)
        for i in range(n):
            ch = pool[i % len(pool)]
            w, emo = alpha_map.get(ch, (ch, "✍️"))
            out.append({
                "target": ch, "display": ch, "word": w, "emoji": emo,
                "strokes": char_strokes(ch), "mode": mode,
            })
    else:  # words
        if level <= 2:
            pool = TRACE_WORDS[:3]        # 2-literowe sylaby MA, TA, LA
        elif level <= 4:
            pool = TRACE_WORDS[:9]        # 2–3-literowe słowa DOM, KOT, SOK…
        else:
            pool = list(TRACE_WORDS)      # także 4-literowe MAMA, TATA, AUTO…
        items = list(pool)
        rng.shuffle(items)
        for i in range(n):
            txt, spoken_w, emo = items[i % len(items)]
            out.append({
                "target": txt, "display": txt, "word": spoken_w, "emoji": emo,
                "strokes": word_strokes(txt), "mode": mode,
            })
    return out
