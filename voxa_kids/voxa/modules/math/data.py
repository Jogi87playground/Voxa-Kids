"""Treści, poziomy trudności i metody liczenia z różnych krajów i kultur.

Moduł łączy naukę liczenia, porównywania oraz czterech działań (dodawanie, odejmowanie,
mnożenie, dzielenie) z autentycznymi, wizualnymi metodami używanymi przez dzieci i kultury
na całym świecie:
  * 🇸🇬 Singapur – Ramka dziesiątkowa (Make 10) i model paskowy CPA (część–część–całość)
  * 🇯🇵 Japonia – Soroban (liczydło: 1 górny koralik = 5, 4 dolne koraliki = 1)
  * 🇰🇷 Korea – Chisanbop (liczenie od 0 do 99 na palcach dwóch dłoni)
  * 🇲🇽 Majowie – Kropki (● = 1), kreski (▬ = 5) i muszelka (🐚 = 0)
  * 🇦🇹 Austria i Europa – Odejmowanie przez dopełnianie („jak wydawanie reszty w sklepie”)
  * 🇯🇵 Japonia / Chiny – Mnożenie liniami i kropkami na przecięciach
  * 🇮🇳 Indie / Persja / Europa – Kratka Gelosia (siatka przekątnych)
  * 🇪🇬 Starożytny Egipt i Ruś – Mnożenie i dzielenie przez podwajanie i połowienie
  * 🇳🇱 Holandia i Singapur – Dzielenie cząstkowe „kawałkami” oraz równy podział na talerzyki
"""
import random

from ... import polish
from ...i18n import current, tr

MATH_LEVELS = {
    1: ("Poziom 1 · Pierwsze liczby (do 5)",
        "Liczenie konkretów 1–5, porównywanie zbiorów, pierwsze dodawanie, odejmowanie i podział na 2 talerzyki."),
    2: ("Poziom 2 · Liczby do 10",
        "Ramka dziesiątkowa, dodawanie i odejmowanie w zakresie 10, podwajanie i równy podział."),
    3: ("Poziom 3 · Przekraczanie 10 (do 20)",
        "Dopełnianie do pełnej dziesiątki, działania do 20 oraz mnożenie i dzielenie przez 2, 3, 4, 5, 10."),
    4: ("Poziom 4 · Tabliczka i dziesiątki (do 100)",
        "Dodawanie i odejmowanie dwucyfrowe do 100, pełna tabliczka mnożenia i dzielenia oraz proste mnożenie 2-cyfrowe."),
    5: ("Poziom 5 · Mistrz metod świata (duże liczby)",
        "Odejmowanie przez zera do 200+, mnożenie dwucyfrowe (linie japońskie, kratka Gelosia, metoda egipska) i dzielenie kawałkami."),
}

MODES = {
    "count": "🍎 Policz i wskaż liczbę",
    "compare": "⚖️ Porównaj: więcej, mniej, równo",
    "bonds": "🔟 Dopełnij do pełnej liczby",
    "add": "➕ Dodawanie",
    "sub": "➖ Odejmowanie",
    "mul": "✖️ Mnożenie",
    "div": "➗ Dzielenie",
    "soroban_lab": "🧮 Pracownia Sorobanu (ułóż koraliki)",
    "story": "📖 Historyjki matematyczne",
    "world_tour": "🌍 Wyprawa po metodach świata",
}

MODE_HELP = {
    "count": "Dziecko liczy przedmioty albo odczytuje zapis kulturowy (Soroban, Majowie, dłonie Chisanbop) i wskazuje liczbę.",
    "compare": "Dwa zbiory lub dwa działania obok siebie: dziecko wybiera znak >, = albo < (gdzie jest więcej, mniej lub po równo).",
    "bonds": "Ile brakuje do 5, 10, 20 albo 100? Buduje intuicję dopełniania znaną z metody singapurskiej i austriackiej.",
    "add": "Dodawanie na 5 poziomach z wizualnym pokazem wybranej metody ze świata (Singapur, Soroban, Chisanbop, Majowie).",
    "sub": "Odejmowanie z pokazem metody austriackiej („dopełnianie jak w sklepie”), pasków singapurskich, Sorobanu lub Majów.",
    "mul": "Mnożenie wizualne: japońskie przecięcia linii, indyjsko-perska kratka Gelosia oraz egipsko-ruskie podwajanie.",
    "div": "Dzielenie bez stresu: równy podział na talerzyki oraz holendersko-singapurskie odejmowanie wygodnych „kawałków”.",
    "soroban_lab": "Interaktywne japońskie liczydło Soroban: dziecko samo przesuwa koraliki nieba (5) i ziemi (1), aby ułożyć wynik!",
    "story": "Krótkie zadania z życia z obrazkami czytane przez lektora (jabłka, misie, klocki, pociągi).",
    "world_tour": "Podróż edukacyjna przez 9 metod liczenia z różnych krajów i epok – przy każdym zadaniu poznajemy inny kraj!",
}

WORLD_METHODS = {
    "auto": ("🌍 Automatycznie najlepsza metoda (Podróż po świecie)",
             "Program sam dobiera i urozmaica najczytelniejszą metodę z różnych krajów do każdego zadania."),
    "singapore": ("🇸🇬 Singapur – Ramka 10 i model paskowy (CPA)",
                  "Dopełnianie do 10 i wizualne paski część–część–całość używane w szkołach w Singapurze."),
    "soroban": ("🇯🇵 Japonia – Soroban (liczydło 1×5 + 4×1)",
                "Japońskie liczydło: 1 górny koralik nieba = 5 oraz 4 dolne koraliki ziemi = 1 na każdym pręcie."),
    "chisanbop": ("🇰🇷 Korea – Chisanbop (liczenie do 99 na dłoniach)",
                  "Prawa dłoń pokazuje jedności (kciuk = 5, palce = 1), lewa dłoń dziesiątki (kciuk = 50, palce = 10)."),
    "maya": ("🇲🇽 Majowie – Kropki i kreski (● = 1, ▬ = 5, 🐚 = 0)",
             "Starożytna matematyka Majów: 5 kropek zamienia się w jedną poziomą kreskę, a muszelka oznacza zero."),
    "austrian": ("🇦🇹 Austria i Europa – Dopełnianie („jak w sklepie”)",
                 "Zamiast pożyczania przez zera pytamy: ile trzeba dodać do mniejszej liczby, by dojść do większej?"),
    "japanese_lines": ("🇯🇵 Japonia / Chiny – Mnożenie liniami i kropkami",
                       "Rysujemy ukośne linie dla cyfr obu liczb i liczymy kropki na ich przecięciach."),
    "gelosia": ("🇮🇳 Indie / Persja / Europa – Kratka Gelosia",
                "Siatka z przekątnymi: każde okienko to proste mnożenie cyfr, a na końcu dodajemy po skosie."),
    "peasant": ("🇪🇬 Starożytny Egipt i Ruś – Podwajanie i połowienie",
                "Metoda z Papirusu Rhinda (~1650 p.n.e.): wystarczy umieć dzielić przez 2 i podwajać – jak komputer!"),
    "dutch_chunks": ("🇳🇱 Holandia i Singapur – Dzielenie kawałkami i talerzyki",
                     "Rozkładanie po równo na talerzyki oraz odejmowanie wygodnych kawałków (10×, 5×, 2×)."),
}

METHOD_META = {
    "singapore": {
        "country": "Singapur",
        "flag": "🇸🇬",
        "ops": ("count", "compare", "bonds", "add", "sub"),
        "culture": "W Singapurze dzieci najpierw układają klocki i ramki dziesiątkowe, potem rysują paski całości i części, a dopiero na końcu piszą wzory.",
    },
    "soroban": {
        "country": "Japonia",
        "flag": "🇯🇵",
        "ops": ("count", "bonds", "add", "sub", "soroban_lab"),
        "culture": "Na japońskim liczydle Soroban jeden górny koralik („niebo”) ma wartość 5, a cztery dolne („ziemia”) po 1. Mistrzowie liczą na nim w wyobraźni!",
    },
    "chisanbop": {
        "country": "Korea",
        "flag": "🇰🇷",
        "ops": ("count", "add", "sub"),
        "culture": "Koreańska metoda Chisanbop pozwala policzyć aż do 99 na dziesięciu palcach! Prawa dłoń to jedności (kciuk = 5), a lewa to dziesiątki (kciuk = 50).",
    },
    "maya": {
        "country": "Kultura Majów (Meksyk i Gwatemala)",
        "flag": "🇲🇽",
        "ops": ("count", "compare", "add", "sub"),
        "culture": "Starożytni Majowie jako jedni z pierwszych na świecie wymyślili znak zera (muszelkę 🐚), a liczby zapisywali kropkami (1) i kreskami (5).",
    },
    "austrian": {
        "country": "Austria i Europa Środkowa",
        "flag": "🇦🇹",
        "ops": ("sub", "bonds"),
        "culture": "Metoda austriacka powstała z praktyki kupców wydających resztę: zamiast trudnego „pożyczania” skaczemy w górę od mniejszej liczby do większej!",
    },
    "japanese_lines": {
        "country": "Japonia i Chiny",
        "flag": "🇯🇵",
        "ops": ("mul",),
        "culture": "W tej wizualnej metodzie z Azji Wschodniej liczby zamieniamy w równoległe linie, a wynik odczytujemy, licząc kropki na ich skrzyżowaniach.",
    },
    "gelosia": {
        "country": "Indie, Persja i Włochy",
        "flag": "🇮🇳",
        "ops": ("mul",),
        "culture": "Metoda kratkowa powstała w Indiach i świecie arabskim, a do Europy trafiła w średniowieczu jako „Gelosia” – przypominała weneckie kratki okienne.",
    },
    "peasant": {
        "country": "Starożytny Egipt i Ruś",
        "flag": "🇪🇬",
        "ops": ("mul", "div"),
        "culture": "Skrybowie w Egipcie ponad 3600 lat temu (Papirus Rhinda) i dawni kupcy na Rusi mnożyli i dzielili duże liczby wyłącznie przez podwajanie!",
    },
    "dutch_chunks": {
        "country": "Holandia i Singapur",
        "flag": "🇳🇱",
        "ops": ("div",),
        "culture": "W holenderskiej edukacji realistycznej (RME) dzieci dzielą duże liczby, odkrawając od nich przyjazne, znane „kawałki” (np. po 10 albo po 5).",
    },
}

COUNT_ITEMS = [
    ("jabłka", "🍎"), ("truskawki", "🍓"), ("gwiazdki", "⭐"), ("klocki", "🧱"),
    ("piłki", "⚽"), ("motyle", "🦋"), ("rybki", "🐟"), ("tulipany", "🌷"),
]

DEFAULT_MATH = {
    "level": 2,
    "method": "auto",
    "choices": 3,
    "trials": 8,
    "show_visual": True,
    "adaptive": False,
}


# ------------------------------------------------------------------ algorytmy kulturowe
def soroban_digits(n: int, min_rods: int = 2) -> list:
    """Rozkład liczby n >= 0 na pręty Sorobanu od najwyższego rzędu do jedności.

    Zwraca listę słowników: {"place": "100"|"10"|"1", "digit": 0..9, "heaven": bool, "earth": 0..4}.
    """
    n = max(0, int(n))
    s = str(n)
    if len(s) < min_rods:
        s = s.zfill(min_rods)
    places_names = {0: "1", 1: "10", 2: "100", 3: "1000"}
    total = len(s)
    out = []
    for i, ch in enumerate(s):
        d = int(ch)
        pwr = total - 1 - i
        out.append({
            "place": places_names.get(pwr, f"10^{pwr}"),
            "digit": d,
            "heaven": d >= 5,
            "earth": d % 5,
        })
    return out


def chisanbop_hands(n: int) -> dict:
    """Rozkład liczby na dłonie koreańskiej metody Chisanbop (0..99 na 2 dłoniach, >99 z setkami)."""
    n = max(0, int(n))
    hundreds = n // 100
    rem = n % 100
    tens = rem // 10
    ones = rem % 10
    return {
        "value": n,
        "hundreds": hundreds,
        "tens": tens,
        "ones": ones,
        "left_thumb": tens >= 5,       # 50
        "left_fingers": tens % 5,      # 0..4 × 10
        "right_thumb": ones >= 5,      # 5
        "right_fingers": ones % 5,     # 0..4 × 1
    }


def maya_levels(n: int) -> list:
    """Rozkład liczby n >= 0 w systemie dwudziestkowym Majów (od najwyższego piętra do jedności)."""
    n = max(0, int(n))
    if n == 0:
        return [{"place": 1, "digit": 0, "bars": 0, "dots": 0, "zero": True}]
    digits = []
    place = 1
    cur = n
    while cur > 0:
        d = cur % 20
        digits.append({
            "place": place,
            "digit": d,
            "bars": d // 5,
            "dots": d % 5,
            "zero": d == 0,
        })
        cur //= 20
        place *= 20
    digits.reverse()
    return digits


def austrian_jumps(a: int, b: int) -> list:
    """Skoki dopełniające od b w górę do a (metoda austriacka: b + ? = a).

    Zwraca listę krotek (start, cel, skok), których suma skoków == a - b.
    """
    a, b = int(a), int(b)
    if a <= b:
        return []
    jumps = []
    cur = b
    # 1. Skok do najbliższej pełnej dziesiątki (jeśli nie jesteśmy już na dziesiątce i to nie przekroczy a)
    if cur % 10 != 0:
        next_ten = ((cur // 10) + 1) * 10
        if next_ten <= a:
            jumps.append((cur, next_ten, next_ten - cur))
            cur = next_ten
    # 2. Skok po pełnych dziesiątkach / setkach
    target_ten = (a // 10) * 10
    if cur < target_ten:
        jumps.append((cur, target_ten, target_ten - cur))
        cur = target_ten
    # 3. Skok o pozostałe jedności
    if cur < a:
        jumps.append((cur, a, a - cur))
    return jumps


def singapore_steps(op: str, a: int, b: int) -> dict:
    """Dane do wizualizacji metody singapurskiej (ramka 10 / dopełnianie do 10 / model paskowy CPA)."""
    a, b = int(a), int(b)
    if op == "add":
        ans = a + b
        if a < 10 and b < 10 and ans > 10:
            need = 10 - a
            rest = b - need
            return {"kind": "make10", "a": a, "b": b, "need": need, "rest": rest, "ans": ans}
        if ans <= 20:
            return {"kind": "tenframe", "a": a, "b": b, "ans": ans}
        return {"kind": "bar", "op": "add", "part1": a, "part2": b, "whole": ans,
                "tens_sum": (a // 10 + b // 10) * 10, "ones_sum": (a % 10) + (b % 10)}
    if op == "sub":
        ans = max(0, a - b)
        if 10 < a < 20 and b > (a - 10):
            to_ten = a - 10
            rest = b - to_ten
            return {"kind": "back10", "a": a, "b": b, "to_ten": to_ten, "rest": rest, "ans": ans}
        return {"kind": "bar", "op": "sub", "part1": ans, "part2": b, "whole": a}
    if op == "bonds":
        # a + ? = b  (gdzie b to całość, a to znana część)
        ans = max(0, b - a)
        return {"kind": "tenframe" if b <= 20 else "bar", "op": "bonds",
                "part1": a, "part2": ans, "whole": b, "a": a, "b": ans, "ans": ans}
    return {"kind": "tenframe", "a": a, "b": b, "ans": a}


def japanese_line_clusters(a: int, b: int) -> dict:
    """Przecięcia linii w metodzie japońskiej dla a × b."""
    da = [int(c) for c in str(max(0, int(a)))]
    db = [int(c) for c in str(max(0, int(b)))]
    zones = [0] * (len(da) + len(db) - 1)
    cells = []
    for i, x in enumerate(da):
        for j, y in enumerate(db):
            zones[i + j] += x * y
            cells.append({"i": i, "j": j, "da": x, "db": y, "dots": x * y, "zone": i + j})
    # Przeniesienia od prawej (jedności) do lewej
    final_zones = list(zones)
    carries = [0] * len(zones)
    for z in range(len(final_zones) - 1, 0, -1):
        if final_zones[z] >= 10:
            c = final_zones[z] // 10
            carries[z] = c
            final_zones[z] %= 10
            final_zones[z - 1] += c
    return {"da": da, "db": db, "raw_zones": zones, "final_zones": final_zones,
            "carries": carries, "cells": cells, "product": int(a) * int(b)}


def gelosia_grid(a: int, b: int) -> dict:
    """Siatka kratkowa Gelosia (Indie / Persja / Europa) dla a × b."""
    da = [int(c) for c in str(max(0, int(a)))]
    db = [int(c) for c in str(max(0, int(b)))]
    rows, cols = len(db), len(da)
    # W klasycznej kratce Gelosia: mnożna (a) na górze (kolumny), mnożnik (b) po prawej (wiersze)
    grid = []
    diag_sums = [0] * (rows + cols)
    for r, y in enumerate(db):
        row_cells = []
        for c, x in enumerate(da):
            p = x * y
            tens, ones = p // 10, p % 10
            row_cells.append({"tens": tens, "ones": ones, "prod": p})
            diag_sums[r + c] += tens
            diag_sums[r + c + 1] += ones
        grid.append(row_cells)
    return {"da": da, "db": db, "grid": grid, "diag_raw": diag_sums, "product": int(a) * int(b)}


def peasant_rows(op: str, a: int, b: int) -> list:
    """Wiersze metody egipsko-ruskiej (podwajanie i połowienie) dla mnożenia lub dzielenia."""
    a, b = int(a), int(b)
    if op == "mul":
        if a <= 0 or b <= 0:
            return []
        rows = []
        left, right = a, b
        while left >= 1:
            rows.append({"left": left, "right": right, "keep": (left % 2 == 1)})
            left //= 2
            right *= 2
        return rows
    # op == "div": egipskie podwajanie dzielnika b aż do <= a
    if b <= 0 or a < b:
        return []
    table = []
    mult, val = 1, b
    while val <= a:
        table.append({"mult": mult, "val": val, "keep": False})
        mult *= 2
        val *= 2
    rem = a
    for row in reversed(table):
        if row["val"] <= rem:
            row["keep"] = True
            rem -= row["val"]
    return table


def dutch_division_chunks(a: int, b: int) -> list:
    """Holendersko-singapurskie dzielenie kawałkami (Partial Quotients) dla a ÷ b."""
    a, b = int(a), int(b)
    if b <= 0 or a < b:
        return []
    friendly = (100, 50, 20, 10, 5, 2, 1)
    rem = a
    chunks = []
    while rem >= b:
        picked = 1
        for m in friendly:
            if m * b <= rem:
                picked = m
                break
        sub = picked * b
        chunks.append({"from": rem, "mult": picked, "sub": sub, "left": rem - sub})
        rem -= sub
    return chunks


def resolve_method(op: str, level: int, chosen: str = "auto", step_idx: int = 0) -> str:
    """Dobiera metodę kulturową pasującą do danego typu zadania."""
    if chosen and chosen != "auto":
        allowed_ops = METHOD_META.get(chosen, {}).get("ops", ())
        if op in allowed_ops:
            return chosen
    if op == "soroban_lab":
        return "soroban"
    if op == "count":
        cycle = ("singapore", "soroban", "maya", "chisanbop") if level >= 2 else ("singapore", "maya", "soroban")
        return cycle[step_idx % len(cycle)]
    if op == "compare":
        return ("singapore", "maya")[step_idx % 2]
    if op == "bonds":
        return "singapore" if level <= 3 or step_idx % 2 == 0 else "austrian"
    if op == "add":
        cycle = ("singapore", "soroban", "maya", "chisanbop") if level <= 2 else ("singapore", "soroban", "chisanbop", "maya")
        return cycle[step_idx % len(cycle)]
    if op == "sub":
        cycle = ("austrian", "singapore", "soroban", "maya") if level >= 2 else ("singapore", "maya", "austrian")
        return cycle[step_idx % len(cycle)]
    if op == "mul":
        cycle = ("japanese_lines", "peasant") if level <= 2 else ("japanese_lines", "gelosia", "peasant")
        return cycle[step_idx % len(cycle)]
    if op == "div":
        return "dutch_chunks" if (level <= 2 or step_idx % 2 == 0) else "peasant"
    return "singapore"


def explain_trial(trial: dict) -> dict:
    """Zwraca pełny opis krok po kroku i dane wizualne metody ze świata dla bieżącego zadania."""
    op = trial.get("op", "add")
    m = trial.get("method") or "singapore"
    a = int(trial.get("a", 0))
    b = int(trial.get("b", 0))
    ans = trial.get("target")
    ans_num = int(ans) if isinstance(ans, int) or (isinstance(ans, str) and ans.lstrip("-").isdigit()) else 0
    meta = METHOD_META.get(m, METHOD_META["singapore"])
    title = f"{meta['flag']} {tr(meta['country'])} · {tr(WORLD_METHODS[m][0].split('–', 1)[-1].strip())}"
    culture = tr(meta["culture"])
    steps = []
    vis = {"method": m, "op": op, "a": a, "b": b, "ans": ans_num}

    if m == "soroban":
        target_val = ans_num if op in ("count", "soroban_lab") else a
        rods_a = soroban_digits(a, 2 if max(a, b, ans_num) < 100 else 3)
        rods_ans = soroban_digits(ans_num, 2 if max(a, b, ans_num) < 100 else 3)
        vis["rods_a"] = rods_a
        vis["rods_b"] = soroban_digits(b, len(rods_a))
        vis["rods_ans"] = rods_ans
        desc_parts = []
        for r in rods_ans:
            if r["digit"] == 0 and len(rods_ans) > 1 and r["place"] != "1":
                continue
            part = f"rząd {r['place']}: "
            if r["heaven"] and r["earth"]:
                part += f"1 niebo (5) + {r['earth']} ziemia ({r['earth']}) = {r['digit']}"
            elif r["heaven"]:
                part += "1 koralik nieba = 5"
            else:
                part += (f"{r['earth']} {polish.plural(r['earth'], 'koralik', 'koraliki', 'koralików')} ziemi"
                         f" = {r['digit']}")
            desc_parts.append(part)
        if op in ("add", "sub"):
            sym = "+" if op == "add" else "−"
            steps.append(f"1. Najpierw ustawiamy na prętach liczbę {a}, a potem wykonujemy {sym} {b}.")
        steps.append("2. Układ koralików wyniku (" + str(ans_num) + "): " + "; ".join(desc_parts) + ".")
    elif m == "chisanbop":
        ha, hb, hans = chisanbop_hands(a), chisanbop_hands(b), chisanbop_hands(ans_num)
        vis.update(hand_a=ha, hand_b=hb, hand_ans=hans)
        steps.append(
            f"1. Prawa dłoń to jedności (kciuk = 5, palce po 1), lewa dłoń to dziesiątki (kciuk = 50, palce po 10)."
        )
        l_txt = (f"kciuk (50) + {hans['left_fingers']}×10" if hans["left_thumb"] else f"{hans['left_fingers']}×10")
        r_txt = (f"kciuk (5) + {hans['right_fingers']}×1" if hans["right_thumb"] else f"{hans['right_fingers']}×1")
        extra_h = f"{hans['hundreds']}×100 + " if hans["hundreds"] else ""
        steps.append(f"2. Liczba {ans_num} na dłoniach: {extra_h}lewa [{l_txt}], prawa [{r_txt}].")
    elif m == "maya":
        ma, mb, mans = maya_levels(a), maya_levels(b), maya_levels(ans_num)
        vis.update(maya_a=ma, maya_b=mb, maya_ans=mans)
        steps.append("1. U Majów kropka ● to 1, pozioma kreska ▬ to 5, a muszelka 🐚 to 0.")
        low_lvl = mans[-1]
        steps.append(
            f"2. Każde 5 kropek łączymy w 1 kreskę! W rzędzie jedności wyniku ({ans_num}): "
            + ("🐚 (0)" if low_lvl["zero"] else f"{low_lvl['bars']}×▬ (po 5) i {low_lvl['dots']}×● (po 1).")
        )
        if len(mans) > 1:
            steps.append("3. " + " + ".join(f"{x['digit']} × {x['place']}" for x in mans) + " = "
                         + " + ".join(str(x["digit"] * x["place"]) for x in mans) + f" = {ans_num}")
    elif m == "austrian":
        low_n, high_n = (a, b) if op == "bonds" else (b, a)
        jumps = austrian_jumps(high_n, low_n)
        vis["jumps"] = jumps
        vis["low_n"], vis["high_n"] = low_n, high_n
        steps.append(f"1. Pytamy jak w sklepie: ile trzeba DODAĆ do {low_n}, żeby dojść do {high_n}?")
        if jumps:
            j_txt = ", potem ".join(f"z {s} do {e} (+{d})" for s, e, d in jumps)
            d_sum = " + ".join(str(d) for _, _, d in jumps)
            steps.append(f"2. Skaczemy po kolei: {j_txt}. Razem dodaliśmy: {d_sum} = {high_n - low_n}!")
        else:
            steps.append(f"2. Obie liczby są równe ({low_n}), więc różnica wynosi 0.")
    elif m == "japanese_lines":
        cl = japanese_line_clusters(a, b)
        vis["clusters"] = cl
        steps.append(f"1. Rysujemy ukośne linie dla cyfr liczby {a} ({', '.join(map(str, cl['da']))}) "
                     f"oraz przecinające je linie dla {b} ({', '.join(map(str, cl['db']))}).")
        z_txt = " | ".join(str(z) for z in cl["raw_zones"])
        steps.append(f"2. Liczymy kropki na skrzyżowaniach w strefach od lewej do prawej: [{z_txt}] → wynik {cl['product']}!")
    elif m == "gelosia":
        gg = gelosia_grid(a, b)
        vis["gelosia"] = gg
        steps.append(f"1. Wpisujemy cyfry {a} nad kolumnami i cyfry {b} obok wierszy siatki z przekątnymi.")
        steps.append(f"2. W każdym polu mnożymy pojedyncze cyfry (dziesiątki w górnym trójkącie, jedności w dolnym) "
                     f"i dodajemy po ukośnych pasach → {gg['product']}!")
    elif m == "peasant":
        rows = peasant_rows("mul" if op == "mul" else "div", a, b)
        vis["peasant"] = rows
        if op == "mul":
            kept = [str(r["right"]) for r in rows if r["keep"]]
            steps.append(f"1. Lewą kolumnę ({a}) dzielimy na pół (bez reszty), a prawą ({b}) podwajamy.")
            steps.append(f"2. Skreślamy wiersze z parzystą liczbą po lewej i dodajemy pozostałe z prawej: "
                         f"{' + '.join(kept)} = {a * b}!")
        else:
            kept_m = [str(r["mult"]) for r in rows if r["keep"]]
            kept_v = [str(r["val"]) for r in rows if r["keep"]]
            steps.append(f"1. Podwajamy dzielnik {b}: 1×={b}, 2×={2 * b}, 4×={4 * b}… tak jak egipscy skrybowie.")
            steps.append(f"2. Składamy liczbę {a} z tych kawałków ({' + '.join(kept_v)} = {a}), "
                         f"więc wynik to {' + '.join(kept_m)} = {ans_num}!")
    elif m == "dutch_chunks":
        chunks = dutch_division_chunks(a, b)
        vis["chunks"] = chunks
        if a <= 20 and b <= 5:
            steps.append(f"1. Rozdzielamy po równo {a} {polish.form(a, polish.ITEM)} "
                         f"na {b} {polish.form(b, polish.PLATE)}.")
            steps.append(f"2. Na każdym talerzyku leży dokładnie {ans_num} (bo {b} × {ans_num} = {a}).")
        else:
            c_txt = "; ".join(f"{c['from']} − {c['sub']} ({c['mult']}×{b}) = {c['left']}" for c in chunks)
            m_sum = " + ".join(str(c["mult"]) for c in chunks)
            steps.append(f"1. Odkrawamy od {a} wygodne wielokrotności liczby {b}: {c_txt}.")
            steps.append(f"2. Dodajemy odkrojone kawałki: {m_sum} = {ans_num}!")
    else:  # singapore
        sg = singapore_steps(op, a, b)
        vis["singapore"] = sg
        if sg["kind"] == "make10":
            steps.append(f"1. Dopełniamy {a} do pełnej dziesiątki: {a} + {sg['need']} = 10.")
            steps.append(f"2. Z liczby {b} zostało jeszcze {sg['rest']}, więc 10 + {sg['rest']} = {sg['ans']}!")
        elif sg["kind"] == "back10":
            steps.append(f"1. Cofamy się z {a} do 10: {a} − {sg['to_ten']} = 10.")
            steps.append(f"2. Odejmujemy pozostałe {sg['rest']}: 10 − {sg['rest']} = {sg['ans']}!")
        elif sg["kind"] == "bar":
            if op == "add":
                steps.append(f"1. Model paskowy: łączymy część {a} i część {b} w jeden pasek całości.")
                steps.append(f"2. Dziesiątki i jedności razem: {sg.get('tens_sum', 0)} + {sg.get('ones_sum', 0)} = {ans_num}.")
            else:
                steps.append(f"1. Cały pasek ma długość {sg['whole']}, a znana część ma {b if op == 'sub' else a}.")
                steps.append(f"2. Brakująca część paska to {ans_num}.")
        else:
            if op == "count":
                steps.append(f"1. Układamy elementy w ramce piątkami (górny rząd 5, dolny rząd 5).")
                steps.append(f"2. Łatwo policzyć wzrokiem: razem jest {ans_num}.")
            elif op == "compare":
                rel = "więcej po lewej (>)" if a > b else ("więcej po prawej (<)" if a < b else "po równo (=)")
                steps.append(f"1. Porównujemy paski: po lewej {a}, po prawej {b} → {rel}.")
            else:
                steps.append(f"1. Na ramce dziesiątkowej widzimy obie części działania → wynik to {ans_num}.")

    return {"method": m, "title": title, "culture": culture, "steps": steps, "visual": vis}


# ------------------------------------------------------------------ generowanie zadań na 5 poziomach
def _num_choices(rng, target: int, lo: int, hi: int, k: int) -> list:
    """Dobiera k różnych nieujemnych liczb zawierających target, z bliskimi dystraktorami."""
    lo = max(0, min(lo, target))
    hi = max(hi, target + k + 2)
    near = [x for x in range(max(0, target - 5), target + 6) if x != target and lo <= x <= hi]
    far = [x for x in range(lo, hi + 1) if x != target and x not in near]
    rng.shuffle(near)
    rng.shuffle(far)
    pool = near + far
    need = max(1, min(k - 1, len(pool)))
    opts = pool[:need] + [target]
    rng.shuffle(opts)
    return opts


def _gen_add(rng, level: int) -> tuple:
    if level == 1:
        a = rng.randint(1, 4)
        b = rng.randint(1, 5 - a)
    elif level == 2:
        a = rng.randint(1, 8)
        b = rng.randint(1, 10 - a)
    elif level == 3:
        a = rng.randint(5, 12)
        b = rng.randint(3, 20 - a)
    elif level == 4:
        a = rng.randint(12, 58)
        b = rng.randint(11, 99 - a)
    else:
        a = rng.randint(45, 165)
        b = rng.randint(28, 150)
    return a, b, a + b


def _gen_sub(rng, level: int) -> tuple:
    if level == 1:
        a = rng.randint(2, 5)
        b = rng.randint(1, a - 1)
    elif level == 2:
        a = rng.randint(3, 10)
        b = rng.randint(1, a - 1)
    elif level == 3:
        a = rng.randint(11, 20)
        lo_b = max(2, a - 10)
        hi_b = max(lo_b, min(12, a - 2))
        b = rng.randint(lo_b, hi_b)
    elif level == 4:
        a = rng.randint(31, 98)
        b = rng.randint(12, a - 8)
    else:
        # Poziom 5: często odejmowanie przez zera, gdzie błyszczy metoda austriacka!
        a = rng.choice([100, 100, 120, 150, 200, rng.randint(101, 240)])
        b = rng.randint(24, a - 13)
    return a, b, a - b


def _gen_mul(rng, level: int, method: str) -> tuple:
    if level == 1:
        a = rng.randint(1, 3)
        b = rng.randint(1, 2)
    elif level == 2:
        a = rng.randint(2, 5)
        b = 2
    elif level == 3:
        a = rng.choice([2, 3, 4, 5, 10])
        b = rng.randint(2, 6)
    elif level == 4:
        if method == "japanese_lines":
            a = rng.choice([11, 12, 13, 14, 21, 22, 23])
            b = rng.choice([11, 12, 13, 21])
        else:
            a = rng.randint(3, 10)
            b = rng.randint(3, 10)
    else:
        if method == "japanese_lines":
            a = rng.choice([12, 13, 14, 21, 22, 23, 31, 32])
            b = rng.choice([12, 13, 14, 21, 22, 23, 31])
        else:
            a = rng.randint(12, 28)
            b = rng.randint(11, 24)
    return a, b, a * b


def _gen_div(rng, level: int) -> tuple:
    if level == 1:
        b = 2
        q = rng.randint(1, 2)
    elif level == 2:
        b = rng.choice([2, 3, 5])
        q = rng.randint(1, 10 // b)
    elif level == 3:
        b = rng.choice([2, 3, 4, 5])
        q = rng.randint(2, 6)
    elif level == 4:
        b = rng.randint(3, 9)
        q = rng.randint(3, 10)
    else:
        b = rng.choice([4, 6, 7, 8, 9, 12])
        q = rng.randint(11, 24)
    return b * q, b, q


def _story_pl(op: str, a: int, b: int, emo: str) -> tuple:
    """Polska treść historyjki: (napis z obrazkami, zdanie dla lektora z odmienionymi słowami)."""
    noun = polish.EMOJI_NOUNS[emo]
    if op == "add":
        lies = polish.lies(a, noun)
        return (f"Na stole {lies} {a} {emo}, a obok dokładamy jeszcze {b} {emo}. Ile jest razem?",
                f"Na stole {lies} {polish.count(a, noun)}, a obok dokładamy jeszcze "
                f"{polish.count_acc(b, noun)}. Ile jest razem?")
    if op == "sub":
        was = polish.was(a, noun)
        return (f"W koszyku {was} {a} {emo}. Zabieramy {b} {emo}. Ile zostało w koszyku?",
                f"W koszyku {was} {polish.count(a, noun)}. Zabieramy {polish.count_acc(b, noun)}. "
                f"Ile zostało w koszyku?")
    if op == "mul":
        return (f"Mamy {a} {polish.form(a, polish.BOX)}, a w każdym pudełku po {b} {emo}. "
                f"Ile jest wszystkich razem?",
                f"Mamy {polish.count_acc(a, polish.BOX)}, a w każdym pudełku {polish.count_each(b, noun)}. "
                f"Ile jest wszystkich razem?")
    return (f"Rozdziel po równo {a} {emo} na {b} {polish.form(b, polish.PLATE)}. "
            f"Ile będzie na każdym talerzyku?",
            f"Rozdziel po równo {polish.count_acc(a, noun)} na {polish.count_acc(b, polish.PLATE)}. "
            f"Ile będzie na każdym talerzyku?")


def _story_trial(rng, level: int, k: int, chosen_method: str, step_idx: int) -> dict:
    ops = ["add", "sub"] if level <= 1 else ["add", "sub", "mul", "div"]
    op = ops[step_idx % len(ops)]
    method = resolve_method(op, level, chosen_method, step_idx)
    if op == "add":
        a, b, ans = _gen_add(rng, min(level, 4))
        item_name, emo = rng.choice(COUNT_ITEMS)
        text = tr("Na stole leżą {a} {emo}, a obok dokładamy jeszcze {b} {emo}. Ile jest razem?",
                  a=a, b=b, emo=emo)
        expr = f"{a} + {b} = ?"
    elif op == "sub":
        a, b, ans = _gen_sub(rng, min(level, 4))
        _, emo = rng.choice(COUNT_ITEMS)
        text = tr("W koszyku było {a} {emo}. Zabieramy {b} {emo}. Ile zostało w koszyku?",
                  a=a, b=b, emo=emo)
        expr = f"{a} − {b} = ?"
    elif op == "mul":
        a, b, ans = _gen_mul(rng, min(level, 3), method)
        _, emo = rng.choice(COUNT_ITEMS)
        text = tr("Mamy {a} pudełka, a w każdym pudełku po {b} {emo}. Ile jest wszystkich razem?",
                  a=a, b=b, emo=emo)
        expr = f"{a} × {b} = ?"
    else:
        a, b, ans = _gen_div(rng, min(level, 3))
        _, emo = rng.choice(COUNT_ITEMS)
        text = tr("Rozdziel po równo {a} {emo} na {b} talerzyki. Ile będzie na każdym talerzyku?",
                  a=a, b=b, emo=emo)
        expr = f"{a} ÷ {b} = ?"
    say = text
    if current() == "pl":
        text, say = _story_pl(op, a, b, emo)
    return {
        "op": op, "mode": "story", "a": a, "b": b, "target": ans,
        "emoji": emo, "story": text, "story_say": say, "expr": expr, "method": method,
        "options": _num_choices(rng, ans, 0, max(10, ans + 8), k),
    }


def make_trials(mode: str, cfg: dict = None, rng=random) -> list:
    """Tworzy listę zadań matematycznych dla wybranego trybu, poziomu i metody ze świata."""
    cfg = dict(DEFAULT_MATH, **(cfg or {}))
    level = max(1, min(5, int(cfg.get("level") or 2)))
    k = max(2, min(4, int(cfg.get("choices") or 3)))
    n = max(1, min(30, int(cfg.get("trials") or 8)))
    chosen_method = cfg.get("method") or "auto"
    out = []
    last_sig = None

    tour_sequence = [
        ("count", "maya"),
        ("add", "singapore"),
        ("add", "soroban"),
        ("add", "chisanbop"),
        ("sub", "austrian"),
        ("mul", "japanese_lines"),
        ("mul", "gelosia"),
        ("mul", "peasant"),
        ("div", "dutch_chunks"),
    ]

    for i in range(n):
        cur_mode = mode
        cur_chosen = chosen_method
        if mode == "world_tour":
            cur_mode, cur_chosen = tour_sequence[i % len(tour_sequence)]

        for _attempt in range(8):
            if cur_mode == "count":
                hi = {1: 5, 2: 10, 3: 20, 4: 50, 5: 99}[level]
                lo = 1 if level <= 2 else (6 if level == 3 else 12)
                val = rng.randint(lo, hi)
                _, emo = COUNT_ITEMS[i % len(COUNT_ITEMS)]
                m = resolve_method("count", level, cur_chosen, i)
                trial = {
                    "op": "count", "mode": mode, "a": val, "b": 0, "target": val,
                    "emoji": emo, "expr": "?", "method": m,
                    "options": _num_choices(rng, val, 0, hi + 2, k),
                }
            elif cur_mode == "compare":
                hi = {1: 5, 2: 10, 3: 20, 4: 60, 5: 150}[level]
                if i % 3 == 2:
                    a = b = rng.randint(1, hi)
                else:
                    a = rng.randint(1, hi)
                    b = rng.choice([x for x in range(1, hi + 1) if x != a] or [a])
                ans = ">" if a > b else ("<" if a < b else "=")
                _, emo = COUNT_ITEMS[i % len(COUNT_ITEMS)]
                m = resolve_method("compare", level, cur_chosen, i)
                trial = {
                    "op": "compare", "mode": mode, "a": a, "b": b, "target": ans,
                    "emoji": emo, "expr": f"{a}   ?   {b}", "method": m,
                    "options": [">", "=", "<"],
                }
            elif cur_mode == "bonds":
                whole = {1: 5, 2: 10, 3: 20, 4: 100, 5: 100}[level]
                step = 5 if (level == 4 and i % 2 == 0) else 1
                if step == 5:
                    a = rng.randrange(5, whole, 5)
                else:
                    a = rng.randint(1, whole - 1)
                ans = whole - a
                m = resolve_method("bonds", level, cur_chosen, i)
                trial = {
                    "op": "bonds", "mode": mode, "a": a, "b": whole, "target": ans,
                    "expr": f"{a} + ? = {whole}", "method": m,
                    "options": _num_choices(rng, ans, 0, whole, k),
                }
            elif cur_mode == "add":
                m = resolve_method("add", level, cur_chosen, i)
                a, b, ans = _gen_add(rng, level)
                trial = {
                    "op": "add", "mode": mode, "a": a, "b": b, "target": ans,
                    "expr": f"{a} + {b} = ?", "method": m,
                    "options": _num_choices(rng, ans, 0, max(10, ans + 10), k),
                }
            elif cur_mode == "sub":
                m = resolve_method("sub", level, cur_chosen, i)
                a, b, ans = _gen_sub(rng, level)
                trial = {
                    "op": "sub", "mode": mode, "a": a, "b": b, "target": ans,
                    "expr": f"{a} − {b} = ?", "method": m,
                    "options": _num_choices(rng, ans, 0, max(10, a), k),
                }
            elif cur_mode == "mul":
                t_level = max(level, 3) if (mode == "world_tour" and cur_chosen == "gelosia") else level
                m = resolve_method("mul", t_level, cur_chosen, i)
                a, b, ans = _gen_mul(rng, t_level, m)
                trial = {
                    "op": "mul", "mode": mode, "a": a, "b": b, "target": ans,
                    "expr": f"{a} × {b} = ?", "method": m,
                    "options": _num_choices(rng, ans, 0, max(12, ans + 12), k),
                }
            elif cur_mode == "div":
                m = resolve_method("div", level, cur_chosen, i)
                a, b, ans = _gen_div(rng, level)
                trial = {
                    "op": "div", "mode": mode, "a": a, "b": b, "target": ans,
                    "expr": f"{a} ÷ {b} = ?", "method": m,
                    "options": _num_choices(rng, ans, 1, max(10, ans + 6), k),
                }
            elif cur_mode == "soroban_lab":
                if level == 1:
                    val = rng.randint(1, 5)
                    expr = f"{val}"
                    a, b = val, 0
                elif level == 2:
                    val = rng.randint(1, 9)
                    expr = f"{val}"
                    a, b = val, 0
                elif level == 3:
                    a = rng.randint(3, 12)
                    b = rng.randint(2, 19 - a)
                    val = a + b
                    expr = f"{a} + {b} = ?"
                elif level == 4:
                    val = rng.randint(15, 99)
                    expr = f"{val}"
                    a, b = val, 0
                else:
                    a = rng.randint(25, 140)
                    b = rng.randint(15, 120)
                    val = a + b
                    expr = f"{a} + {b} = ?"
                trial = {
                    "op": "soroban_lab", "mode": mode, "a": a, "b": b, "target": val,
                    "expr": expr, "method": "soroban",
                    "rods": 3 if val >= 100 or level >= 5 else 2,
                }
            else:  # story
                trial = _story_trial(rng, level, k, cur_chosen, i)

            sig = (trial["op"], trial["a"], trial["b"], trial["target"])
            if sig != last_sig:
                last_sig = sig
                break
        trial["info"] = explain_trial(trial)
        out.append(trial)
    return out
