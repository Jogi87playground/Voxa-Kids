"""Bezpiecznik migania (v0.6) wg WCAG 2.3.1 „Three Flashes or Below Threshold”.

Ekran nie może migać więcej niż 3 razy na sekundę. Błysk = para przeciwnych zmian jasności
względnej o co najmniej 10 %, gdy ciemniejszy stan ma jasność poniżej 0,80.
Liczymy osobno w każdym z 9 pól siatki 3×3 – jedno pole to w przybliżeniu obszar, od którego
WCAG uznaje błysk za groźny (25 % pola widzenia 10° przy typowej odległości od ekranu).

Używane w testach (tests/test_safety_v06.py): każda gra i ekran Trybu Dziecka jest renderowana
klatka po klatce, a wynik musi zmieścić się w progu. Źródło: https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html
"""
import numpy as np

MAX_FLASHES_PER_S = 3
DELTA = 0.10
DARK_MAX = 0.80


def relative_luminance(rgb: np.ndarray) -> np.ndarray:
    """sRGB (0–255, ostatnia oś = R,G,B) → jasność względna 0–1."""
    c = rgb.astype(np.float64) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return lin[..., 0] * 0.2126 + lin[..., 1] * 0.7152 + lin[..., 2] * 0.0722


def grid_luminance(rgb: np.ndarray, n: int = 3) -> np.ndarray:
    """Średnia jasność względna w polach siatki n×n (spłaszczona)."""
    lum = relative_luminance(rgb)
    h, w = lum.shape
    out = []
    for i in range(n):
        for j in range(n):
            out.append(lum[i * h // n:(i + 1) * h // n, j * w // n:(j + 1) * w // n].mean())
    return np.array(out)


def transitions(series) -> list:
    """Indeksy klatek, w których kończy się zmiana jasności liczona do błysku."""
    out = []
    ref = series[0]
    direction = 0
    lo = hi = ref
    for i, v in enumerate(series[1:], start=1):
        if direction >= 0 and v < hi - DELTA and min(v, hi) < DARK_MAX:
            out.append(i)
            direction, lo = -1, v
            hi = v
        elif direction <= 0 and v > lo + DELTA and min(v, lo) < DARK_MAX:
            out.append(i)
            direction, hi = 1, v
            lo = v
        hi = max(hi, v)
        lo = min(lo, v)
    return out


def max_flashes_per_second(series, fps: float) -> float:
    """Największa liczba błysków (= par przejść) w dowolnym oknie 1 s."""
    tr = transitions(list(series))
    best = 0
    win = int(round(fps))
    for k, start in enumerate(tr):
        n = sum(1 for t in tr[k:] if t - start < win)
        best = max(best, n)
    return best / 2.0


def frames_safe(frames, fps: float) -> tuple:
    """frames: lista tablic RGB. Zwraca (czy_bezpiecznie, najgorsza_liczba_błysków_na_s)."""
    grid = np.array([grid_luminance(f) for f in frames])
    worst = max(max_flashes_per_second(grid[:, k], fps) for k in range(grid.shape[1]))
    return worst <= MAX_FLASHES_PER_S, worst


def battery_status():
    """Zwraca {'ac_online': bool, 'percent': int|None} na Windows lub None, gdy niedostępne."""
    import os
    if os.name != "nt":
        return None
    try:
        import ctypes

        class _PowerStatus(ctypes.Structure):
            _fields_ = [
                ("ACLineStatus", ctypes.c_byte),
                ("BatteryFlag", ctypes.c_byte),
                ("BatteryLifePercent", ctypes.c_byte),
                ("SystemStatusFlag", ctypes.c_byte),
                ("BatteryLifeTime", ctypes.c_ulong),
                ("BatteryFullLifeTime", ctypes.c_ulong),
            ]

        st = _PowerStatus()
        if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(st)):
            return None
        # BatteryFlag == 128 oznacza brak baterii (komputer stacjonarny)
        no_battery = (st.BatteryFlag & 128) != 0
        pct = None if (no_battery or st.BatteryLifePercent > 100 or st.BatteryLifePercent < 0) else int(st.BatteryLifePercent)
        return {"ac_online": st.ACLineStatus == 1 or no_battery, "percent": pct}
    except Exception:
        return None
