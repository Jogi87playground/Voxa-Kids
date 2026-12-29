"""Dane i generator zadań modułu „Zegar i Sklepik” (5 poziomów od małych kroczków do dużych)."""
import random

from ...i18n import tr
from ..math.data import austrian_jumps

LIFE_LEVELS = {
    1: ("Poziom 1 · Pory dnia i pierwsze monety (1, 2, 5 zł)",
        "Odróżnianie pór dnia (rano, południe, wieczór, noc) oraz pojedynczych monet 1 zł, 2 zł i 5 zł."),
    2: ("Poziom 2 · Pełne godziny i zakupy do 5 zł",
        "Pełne godziny na zegarze (np. 3:00, 8:00) oraz składanie małych kwot z monet 1 zł i 2 zł."),
    3: ("Poziom 3 · Wpół do (:30) i zakupy do 15 zł",
        "Pełne godziny i połówki (:30) oraz płacenie monetami 1, 2, 5 zł i banknotem 10 zł."),
    4: ("Poziom 4 · Kwadrans (:15, :45), zegar 24h i reszta do 20 zł",
        "Kwadrans po i za kwadrans, godziny popołudniowe (14:00–20:00) oraz wydawanie reszty jak w sklepie."),
    5: ("Poziom 5 · Upływ czasu i zakupy kilku rzeczy do 100 zł",
        "Obliczanie „która będzie godzina za…” oraz suma koszyka i wydawanie reszty z 50 zł lub 100 zł."),
}

MODES = {
    "day_parts": "🌅 Pory dnia: rano, południe, wieczór, noc",
    "clock_read": "🕒 Która jest godzina? (odczytaj zegar)",
    "clock_set": "🕰️ Ustaw wskazówki zegara",
    "coins_know": "🪙 Policz monety i banknoty",
    "shop_pay": "🛒 Zabawa w sklepik: zapłać za zakupy",
    "shop_change": "💶 Sklepik: ile reszty dostaniesz?",
}

MODE_HELP = {
    "day_parts": "Łączenie codziennych czynności (śniadanie, obiad, kąpiel, sen) z porą dnia.",
    "clock_read": "Duża, czytelna tarcza zegara z kolorowymi wskazówkami – dziecko wskazuje właściwą godzinę.",
    "clock_set": "Interaktywny zegar: dziecko samo ustawia godzinę na tarczy lub wygodnymi przyciskami.",
    "coins_know": "Rozpoznawanie nominałów i dodawanie wartości monet (1, 2, 5 zł) oraz banknotów (10, 20, 50 zł).",
    "shop_pay": "Dziecko dokłada na ladę monety i banknoty, aż odliczy dokładną cenę zabawki lub owocu.",
    "shop_change": "Praktyczne wydawanie reszty w sklepie wsparte wizualnymi skokami metody austriackiej.",
}

DEFAULT_LIFE = {
    "level": 1,
    "choices": 3,
    "trials": 6,
}

DAY_PARTS = [
    ("morning", "🌅 Rano", [
        ("Wstajemy z łóżka i przeciągamy się", "🛏️☀️"),
        ("Jemy śniadanie i idziemy do przedszkola", "🥣🎒"),
        ("Myjemy zęby po przebudzeniu", "🪥🌅"),
    ]),
    ("noon", "☀️ Południe", [
        ("Słońce świeci wysoko i jemy ciepły obiad", "🍲☀️"),
        ("Bawimy się na placu zabaw w środku dnia", "🛝☀️"),
    ]),
    ("evening", "🌆 Wieczór", [
        ("Bierzemy ciepłą kąpiel i zakładamy piżamę", "🛁🩳"),
        ("Jemy kolację i słuchamy spokojnej bajki", "🥪📖"),
    ]),
    ("night", "🌙 Noc", [
        ("Na niebie są gwiazdy, a wszyscy śpią", "🌙😴"),
        ("W pokoju jest cicho i ciemno, miś śpi", "🧸🌌"),
    ]),
]

SHOP_PRODUCTS = [
    ("Jabłko", "🍎", 1, 3),
    ("Bułka", "🥐", 2, 4),
    ("Lody", "🍦", 3, 7),
    ("Soczek", "🧃", 2, 5),
    ("Piłka", "⚽", 4, 15),
    ("Kredki", "🖍️", 5, 16),
    ("Książka", "📖", 8, 28),
    ("Miś", "🧸", 10, 35),
    ("Klocki", "🧱", 14, 46),
    ("Pociąg", "🚂", 18, 64),
]

DENOMINATIONS_BY_LEVEL = {
    1: [1, 2, 5],
    2: [1, 2, 5],
    3: [1, 2, 5, 10],
    4: [1, 2, 5, 10, 20],
    5: [1, 2, 5, 10, 20, 50],
}


def format_time(h: int, m: int) -> str:
    return f"{int(h)}:{int(m):02d}"


def _time_choices(rng, target_str: str, level: int, k: int) -> list:
    th, tm = (int(x) for x in target_str.split(":"))
    mins_pool = [0] if level <= 2 else ([0, 30] if level == 3 else [0, 15, 30, 45])
    hours_pool = list(range(1, 13)) if level <= 3 else list(range(7, 21))
    cands = []
    for h in hours_pool:
        for m in mins_pool:
            s = format_time(h, m)
            if s != target_str:
                cands.append(s)
    # Bliskie godziny na początku (np. pomyłka o 1 godzinę lub pół godziny)
    near = [s for s in cands if abs(int(s.split(":")[0]) - th) <= 2]
    far = [s for s in cands if s not in near]
    rng.shuffle(near)
    rng.shuffle(far)
    pool = near + far
    opts = pool[:max(1, k - 1)] + [target_str]
    rng.shuffle(opts)
    return opts


def _money_choices(rng, target: int, k: int, unit: str = " zł") -> list:
    near = [x for x in range(max(1, target - 5), target + 6) if x != target]
    far = [x for x in range(1, max(12, target + 15)) if x != target and x not in near]
    rng.shuffle(near)
    rng.shuffle(far)
    nums = (near + far)[:max(1, k - 1)] + [target]
    rng.shuffle(nums)
    return [f"{v}{unit}" for v in nums]


def decompose_coins(amount: int, denoms: list, rng=random) -> list:
    """Rozkłada kwotę na realistyczny zestaw monet/banknotów z podanych nominałów."""
    rem = max(1, int(amount))
    coins = []
    avail = sorted(denoms, reverse=True)
    while rem > 0:
        valid = [d for d in avail if d <= rem]
        if not valid:
            coins.append(1)
            rem -= 1
            continue
        # Czasem bierzemy mniejszy nominał, aby dziecko miało co dodawać (maks. 6 monet/banknotów)
        pick = valid[0] if (len(coins) >= 4 or len(valid) == 1) else rng.choice(valid[:2])
        coins.append(pick)
        rem -= pick
    coins.sort(reverse=True)
    return coins


def make_trials(mode: str, cfg: dict = None, rng=random) -> list:
    cfg = dict(DEFAULT_LIFE, **(cfg or {}))
    level = max(1, min(5, int(cfg.get("level") or 1)))
    k = max(2, min(4, int(cfg.get("choices") or 3)))
    n = max(1, min(25, int(cfg.get("trials") or 6)))
    denoms = DENOMINATIONS_BY_LEVEL[level]
    out = []

    if mode == "day_parts":
        scenes = []
        for key, title, items in DAY_PARTS:
            for desc, emo in items:
                scenes.append((key, title, desc, emo))
        rng.shuffle(scenes)
        part_Pool = [(key, title) for key, title, _ in DAY_PARTS]
        if level == 1:
            # Małe kroczki: na Poziomie 1 tylko 2 wyraźnie różne opcje (np. Rano vs Noc)
            k_eff = 2
        else:
            k_eff = min(4, max(2, k))
        for i in range(n):
            key, title, desc, emo = scenes[i % len(scenes)]
            others = [p for p in part_Pool if p[0] != key]
            rng.shuffle(others)
            opts = [p for p in others[:k_eff - 1]] + [(key, title)]
            rng.shuffle(opts)
            out.append({
                "mode": mode, "target": key, "target_label": tr(title),
                "scene": tr(desc), "emoji": emo,
                "options": [{"value": ok_k, "label": tr(ok_t)} for ok_k, ok_t in opts],
            })

    elif mode in ("clock_read", "clock_set"):
        mins_pool = [0] if level <= 2 else ([0, 30] if level == 3 else [0, 15, 30, 45])
        hours_pool = [3, 6, 9, 12, 1, 2, 4, 8] if level == 1 else (
            list(range(1, 13)) if level <= 3 else list(range(7, 20))
        )
        last = None
        for i in range(n):
            h = rng.choice(hours_pool)
            m = rng.choice(mins_pool)
            if (h, m) == last:
                h = (h % 12) + 1
            last = (h, m)
            if level == 5 and mode == "clock_read":
                # Poziom 5: upływ czasu! Pokazujemy zegar startowy i pytamy o godzinę po upływie delta
                dh, dm = rng.choice([(1, 0), (2, 0), (0, 30), (1, 30)])
                total_m = (h * 60 + m + dh * 60 + dm) % (24 * 60)
                ans_h, ans_m = total_m // 60 or 12, total_m % 60
                if level < 4 and ans_h > 12:
                    ans_h -= 12
                t_str = format_time(ans_h, ans_m)
                delta_txt = (f"{dh} godz." if dm == 0 else (f"{dm} min" if dh == 0 else f"{dh} godz. {dm} min"))
                out.append({
                    "mode": mode, "h": h, "m": m, "ans_h": ans_h, "ans_m": ans_m,
                    "target": t_str, "delta_text": delta_txt, "dh": dh, "dm": dm,
                    "options": _time_choices(rng, t_str, level, k),
                })
            else:
                t_str = format_time(h, m)
                out.append({
                    "mode": mode, "h": h, "m": m, "ans_h": h, "ans_m": m,
                    "target": t_str, "delta_text": "",
                    "options": _time_choices(rng, t_str, level, k),
                })

    elif mode == "coins_know":
        for i in range(n):
            if level == 1:
                val = rng.choice([1, 2, 5])
                coins = [val]
            elif level == 2:
                val = rng.randint(2, 5)
                coins = decompose_coins(val, [1, 2], rng)
            elif level == 3:
                val = rng.randint(4, 15)
                coins = decompose_coins(val, [1, 2, 5, 10], rng)
            elif level == 4:
                val = rng.randint(8, 28)
                coins = decompose_coins(val, [1, 2, 5, 10, 20], rng)
            else:
                val = rng.randint(18, 75)
                coins = decompose_coins(val, [1, 2, 5, 10, 20, 50], rng)
            ans = f"{val} zł"
            out.append({
                "mode": mode, "coins": coins, "amount": val,
                "target": ans, "options": _money_choices(rng, val, k),
            })

    elif mode == "shop_pay":
        max_price = {1: 5, 2: 5, 3: 15, 4: 28, 5: 68}[level]
        min_price = {1: 1, 2: 2, 3: 4, 4: 7, 5: 15}[level]
        for i in range(n):
            prod_name, emo, lo_p, hi_p = SHOP_PRODUCTS[i % len(SHOP_PRODUCTS)]
            if level == 1:
                price = rng.choice([1, 2, 5])
            else:
                price = rng.randint(max(min_price, min(lo_p, max_price)), max(min_price, min(hi_p, max_price)))
            out.append({
                "mode": mode, "product": tr(prod_name), "emoji": emo,
                "target": price, "denoms": list(denoms),
            })

    else:  # shop_change (wydawanie reszty w sklepiku + skoki metody austriackiej)
        pairs = {
            1: [(1, 2), (2, 5), (3, 5), (4, 5)],
            2: [(1, 5), (2, 5), (3, 5), (4, 5), (2, 4)],
            3: [(4, 10), (6, 10), (7, 10), (8, 10), (12, 15)],
            4: [(11, 20), (13, 20), (14, 20), (16, 20), (7, 20)],
            5: [(23, 50), (34, 50), (37, 50), (62, 100), (74, 100), (48, 100)],
        }[level]
        pool = list(pairs)
        rng.shuffle(pool)
        for i in range(n):
            price, paid = pool[i % len(pool)]
            prod_name, emo, _, _ = SHOP_PRODUCTS[i % len(SHOP_PRODUCTS)]
            change = paid - price
            ans = f"{change} zł"
            out.append({
                "mode": mode, "product": tr(prod_name), "emoji": emo,
                "price": price, "paid": paid, "change": change,
                "jumps": austrian_jumps(paid, price),
                "target": ans, "options": _money_choices(rng, change, k),
            })
    return out
