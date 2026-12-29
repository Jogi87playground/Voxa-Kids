"""Dane i generator ćwiczeń szeregów, kategoryzacji i logiki lewopółkulowej (5 poziomów).

Od małych kroczków do dużych:
  * Poziom 1 – Proste pary i rytm 2-elementowy ABAB (2 odpowiedzi do wyboru)
  * Poziom 2 – Rytmy AABB / ABC i wyraźne „Co tu nie pasuje?”
  * Poziom 3 – Układanie po kolei (od najmniejszego / co było najpierw) i kategorie
  * Poziom 4 – Analogie semantyczne („A pasuje do B tak jak C do…?”) i dłuższe szeregi
  * Poziom 5 – Obrazkowe Sudoku 3×3 (siatka logiczna bez liczb) i rytmy rosnące
"""
import random

from ...i18n import tr

LOGIC_LEVELS = {
    1: ("Poziom 1 · Pierwsze rytmy ABAB i pary",
        "Najprostszy rytm naprzemienny (np. jabłko–banan–jabłko–?) oraz 2 wyraźne odpowiedzi."),
    2: ("Poziom 2 · Rytmy AABB / ABC i „Co nie pasuje?”",
        "Szeregi 3-elementowe oraz wykluczanie jednego elementu spoza kategorii (np. 3 owoce i auto)."),
    3: ("Poziom 3 · Kolejność (wielkość i czas)",
        "Układanie 3 kroków po kolei: co było najpierw, co potem (np. jajko → pisklak → kura)."),
    4: ("Poziom 4 · Analogie i skojarzenia",
        "Myślenie przez analogię (deszcz → parasol, więc śnieg → rękawiczki) i złożone szeregi."),
    5: ("Poziom 5 · Obrazkowe Sudoku 3×3 i rytmy rosnące",
        "Siatki logiczne 3×3 (w każdym wierszu i kolumnie symbol raz) oraz wzorce rosnące."),
}

MODES = {
    "patterns": "🔴🔵 Szeregi i rytmy: co będzie dalej?",
    "odd_one_out": "🔍 Co tu nie pasuje? (kategoryzacja)",
    "sequence_order": "📏 Ułóż po kolei (czas i wielkość)",
    "analogies": "🔗 Co do czego pasuje? (analogie)",
    "grid_sudoku": "🧩 Obrazkowe Sudoku (siatka logiczna)",
}

MODE_HELP = {
    "patterns": "Dziecko odkrywa regułę szeregu od lewej do prawej (trening lewopółkulowy) i dokłada następny element.",
    "odd_one_out": "Cztery obrazki na ekranie: trzy należą do jednej rodziny, a jeden jest z innej kategorii.",
    "sequence_order": "Układanie krok po kroku historyjki przyczynowo-skutkowej albo wielkości od najmniejszej.",
    "analogies": "Łączenie pojęć w pary funkcjonalne: jeśli A pasuje do B, to co pasuje do C?",
    "grid_sudoku": "Spokojna łamigłówka wzrokowa: w każdym rzędzie i w każdej kolumnie każdy obrazek występuje tylko raz.",
}

DEFAULT_LOGIC = {
    "level": 1,
    "choices": 3,
    "trials": 6,
}

PATTERN_TOKENS = [
    ("🍎", "jabłko"), ("🍌", "banan"), ("🍓", "truskawka"), ("🍐", "gruszka"),
    ("🔴", "czerwone koło"), ("🔵", "niebieskie koło"), ("🟢", "zielone koło"), ("🟡", "żółte koło"),
    ("🐱", "kot"), ("🐶", "pies"), ("🐸", "żaba"), ("🦉", "sowa"),
    ("☀️", "słońce"), ("🌙", "księżyc"), ("⭐", "gwiazdka"), ("☁️", "chmura"),
]

CATEGORY_GROUPS = {
    "owoce": [("🍎", "jabłko"), ("🍌", "banan"), ("🍓", "truskawka"), ("🍐", "gruszka"), ("🍊", "pomarańcza")],
    "zwierzęta": [("🐶", "pies"), ("🐱", "kot"), ("🐄", "krowa"), ("🐴", "koń"), ("🐸", "żaba")],
    "pojazdy": [("🚗", "auto"), ("🚂", "pociąg"), ("✈️", "samolot"), ("🚲", "rower"), ("🚌", "autobus")],
    "ubrania": [("🧢", "czapka"), ("🧥", "kurtka"), ("👖", "spodnie"), ("🧦", "skarpetki"), ("🧤", "rękawiczki")],
    "meble i dom": [("🪑", "krzesło"), ("🛏️", "łóżko"), ("🛋️", "kanapa"), ("🚪", "drzwi"), ("🪟", "okno")],
}

SEQUENCES = [
    ("Jak rośnie kwiatek?", [("🌱", "1. ziarenko"), ("🌿", "2. łodyga"), ("🌻", "3. kwiat")]),
    ("Skąd bierze się kura?", [("🥚", "1. jajko"), ("🐣", "2. pisklak"), ("🐔", "3. kura")]),
    ("Od najmniejszego do największego", [("🐜", "1. mrówka"), ("🐱", "2. kot"), ("🐘", "3. słoń")]),
    ("Poranek po kolei", [("😴", "1. pobudka"), ("🪥", "2. mycie zębów"), ("🎒", "3. wyjście")]),
    ("Robimy kanapkę", [("🍞", "1. chleb"), ("🧈", "2. masło"), ("🥪", "3. gotowa kanapka")]),
    ("Od małej kropli do morza", [("💧", "1. kropla"), ("🪣", "2. wiaderko"), ("🌊", "3. morze")]),
    ("Budujemy dom", [("🧱", "1. cegła"), ("🏗️", "2. ściana"), ("🏠", "3. dom")]),
    ("Jak powstaje motyl?", [("🥚", "1. jajeczko"), ("🐛", "2. gąsienica"), ("🦋", "3. motyl")]),
]

ANALOGIES = [
    (("🌧️", "deszcz"), ("☂️", "parasol"), ("❄️", "śnieg"), ("🧤", "rękawiczki"),
     [("🕶️", "okulary"), ("🍎", "jabłko"), ("🚲", "rower")]),
    (("🐶", "pies"), ("🦴", "kość"), ("🐱", "kot"), ("🥛", "mleko"),
     [("🧱", "klocki"), ("🧢", "czapka"), ("🚂", "pociąg")]),
    (("🦶", "stopa"), ("👟", "buty"), ("✋", "dłoń"), ("🧤", "rękawiczki"),
     [("🧢", "czapka"), ("🍲", "zupa"), ("🐟", "ryba")]),
    (("✏️", "ołówek"), ("📄", "kartka"), ("🪥", "szczoteczka"), ("🦷", "ząb"),
     [("🚗", "auto"), ("⚽", "piłka"), ("🍌", "banan")]),
    (("☀️", "dzień"), ("🛝", "zabawa"), ("🌙", "noc"), ("🛏️", "spać"),
     [("🚲", "rower"), ("🍓", "truskawka"), ("🎒", "plecak")]),
    (("🐦", "ptak"), ("☁️", "niebo"), ("🐟", "ryba"), ("💧", "woda"),
     [("🌲", "las"), ("🏠", "dom"), ("🍞", "chleb")]),
    (("👶", "maluszek"), ("🍼", "butelka"), ("🧒", "dziecko"), ("🥤", "kubek"),
     [("👟", "buty"), ("⏰", "zegar"), ("🐸", "żaba")]),
    (("🔑", "klucz"), ("🚪", "drzwi"), ("🥄", "łyżka"), ("🍲", "zupa"),
     [("✈️", "samolot"), ("🎩", "kapelusz"), ("🐱", "kot")]),
]


def make_trials(mode: str, cfg: dict = None, rng=random) -> list:
    cfg = dict(DEFAULT_LOGIC, **(cfg or {}))
    level = max(1, min(5, int(cfg.get("level") or 1)))
    k = 2 if level == 1 else max(2, min(4, int(cfg.get("choices") or 3)))
    n = max(1, min(25, int(cfg.get("trials") or 6)))
    out = []

    if mode == "patterns":
        for i in range(n):
            toks = rng.sample(PATTERN_TOKENS, 4)
            A, B, C, D = toks[0], toks[1], toks[2], toks[3]
            if level == 1:
                seq = [A, B, A, B, A]
                ans = B
            elif level == 2:
                if i % 2 == 0:
                    seq = [A, A, B, A, A]
                    ans = B
                else:
                    seq = [A, B, C, A, B]
                    ans = C
            elif level == 3:
                if i % 2 == 0:
                    seq = [A, B, B, A, B]
                    ans = B
                else:
                    seq = [A, B, C, A, B, C, A]
                    ans = B
            elif level == 4:
                seq = [A, B, C, B, A, B, C]
                ans = B
            else:
                # Poziom 5: rytm rosnący lub ABBCC
                if i % 2 == 0:
                    seq = [("●", "1"), ("●●", "2"), ("●●●", "3")]
                    ans = ("●●●●", "4")
                    distractors = [("●●", "2"), ("●●●●●", "5"), ("●", "1")]
                    opts = distractors[:k - 1] + [ans]
                    rng.shuffle(opts)
                    out.append({
                        "mode": mode, "sequence": [s[0] for s in seq],
                        "target": ans[0], "target_word": ans[1],
                        "options": [{"value": o[0], "label": o[0]} for o in opts],
                    })
                    continue
                seq = [A, B, B, C, C, A, B]
                ans = B
            others = [t for t in [A, B, C, D] if t[0] != ans[0]]
            opts = others[:max(1, k - 1)] + [ans]
            rng.shuffle(opts)
            out.append({
                "mode": mode, "sequence": [s[0] for s in seq],
                "target": ans[0], "target_word": tr(ans[1]),
                "options": [{"value": o[0], "label": f"{o[0]}  {tr(o[1])}" if level >= 3 else o[0]} for o in opts],
            })

    elif mode == "odd_one_out":
        cat_names = list(CATEGORY_GROUPS.keys())
        for i in range(n):
            main_cat = cat_names[i % len(cat_names)]
            other_cat = rng.choice([c for c in cat_names if c != main_cat])
            same_cnt = 2 if level == 1 else 3
            same_items = rng.sample(CATEGORY_GROUPS[main_cat], same_cnt)
            intruder = rng.choice(CATEGORY_GROUPS[other_cat])
            items = same_items + [intruder]
            rng.shuffle(items)
            out.append({
                "mode": mode,
                "category_hint": tr(main_cat),
                "target": intruder[0],
                "target_word": tr(intruder[1]),
                "options": [{"value": emo, "label": f"{emo}\n{tr(lbl)}"} for emo, lbl in items],
            })

    elif mode == "sequence_order":
        pool = list(SEQUENCES)
        rng.shuffle(pool)
        for i in range(n):
            title, steps = pool[i % len(pool)]
            parts = [f"{emo} {tr(lbl)}" for emo, lbl in steps]
            shuffled = parts[:]
            for _ in range(6):
                rng.shuffle(shuffled)
                if shuffled != parts:
                    break
            out.append({
                "mode": mode,
                "story_title": tr(title),
                "parts": parts,
                "shuffled": shuffled,
                "target": " ➜ ".join(parts),
            })

    elif mode == "analogies":
        pool = list(ANALOGIES)
        rng.shuffle(pool)
        for i in range(n):
            a, b, c, ans, dists = pool[i % len(pool)]
            opts = list(dists)[:max(1, k - 1)] + [ans]
            rng.shuffle(opts)
            out.append({
                "mode": mode,
                "pair_a": a, "pair_b": b, "ask_c": c,
                "target": ans[0], "target_word": tr(ans[1]),
                "options": [{"value": emo, "label": f"{emo}\n{tr(lbl)}"} for emo, lbl in opts],
            })

    else:  # grid_sudoku (2×2 na Poziomie 1–2, 3×3 na Poziomie 3–5)
        size = 2 if level <= 2 else 3
        for i in range(n):
            syms = rng.sample(PATTERN_TOKENS, size + 1)
            core = syms[:size]
            extra = syms[size]
            # Łaciński kwadrat size × size
            shift = rng.randint(0, size - 1)
            grid = []
            for r in range(size):
                row = [core[(r + c + shift) % size][0] for c in range(size)]
                grid.append(row)
            rng.shuffle(grid)
            mr, mc = (size - 1, size - 1) if level == 1 else (rng.randint(0, size - 1), rng.randint(0, size - 1))
            ans_emo = grid[mr][mc]
            ans_word = next(lbl for emo, lbl in core if emo == ans_emo)
            grid[mr][mc] = "❓"
            others = [t for t in (core + [extra]) if t[0] != ans_emo]
            opts = others[:max(1, min(k - 1, len(others)))] + [(ans_emo, ans_word)]
            rng.shuffle(opts)
            out.append({
                "mode": mode, "grid": grid, "size": size,
                "target": ans_emo, "target_word": tr(ans_word),
                "options": [{"value": emo, "label": emo} for emo, _ in opts],
            })
    return out
