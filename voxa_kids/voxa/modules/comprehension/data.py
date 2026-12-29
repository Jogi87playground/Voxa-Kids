"""Pary minimalne i polecenia do ćwiczeń rozumienia mowy.

Para minimalna = dwa słowa różniące się jedną głoską (półka–bułka). Dziecko słyszy jedno
z nich i wskazuje obrazek – ćwiczy słuch fonematyczny bez potrzeby mówienia.
Obrazek bierzemy z karty o tej samej nazwie (zdjęcie / ARASAAC), a jeśli jej nie ma – z emoji.
"""
import random

# (kontrast, (słowo A, emoji A), (słowo B, emoji B))
MINIMAL_PAIRS = [
    ("p – b", ("półka", "📚"), ("bułka", "🥖")),
    ("p – b", ("pąk", "🌷"), ("bąk", "🐝")),
    ("k – g", ("kura", "🐔"), ("góra", "⛰️")),
    ("t – d", ("tom", "📕"), ("dom", "🏠")),
    ("s – sz", ("kasa", "💰"), ("kasza", "🍚")),
    ("s – ś", ("lis", "🦊"), ("liść", "🍃")),
    ("s – c", ("nos", "👃"), ("noc", "🌙")),
    ("s – ż", ("wąs", "🥸"), ("wąż", "🐍")),
    ("sz – s", ("myszka", "🐭"), ("miska", "🥣")),
    ("ś – sz", ("miś", "🧸"), ("mysz", "🐁")),
    ("r – l", ("rama", "🖼️"), ("lama", "🦙")),
    ("k – t", ("kort", "🎾"), ("tort", "🎂")),
]

PROMPTS = {
    "show": "Pokaż, gdzie jest {}",
    "where": "Gdzie jest {}?",
    "word": "{}",
}
PROMPT_NAMES = {"show": "„Pokaż, gdzie jest piłka”", "where": "„Gdzie jest piłka?”", "word": "samo słowo: „piłka”"}

# kategorie słownika, z których „Pokaż, gdzie jest…” bierze karty (konkretne, łatwe do pokazania)
DEFAULT_CATEGORIES = ["Jedzenie i picie", "Zabawa", "Dom", "Ciało", "Zwierzęta", "Ubrania", "Ja i ludzie"]

DEFAULT_COMP = {"choices": 3, "trials": 8, "prompt": "show", "categories": DEFAULT_CATEGORIES,
                "pairs": None, "show_labels": False, "only_images": False}


def all_pairs(custom=None):
    """Wbudowane + własne pary: lista dictów {contrast, a:{label,emoji}, b:{label,emoji}, custom}."""
    out = [{"contrast": c, "a": {"label": a[0], "emoji": a[1]}, "b": {"label": b[0], "emoji": b[1]},
            "custom": False} for c, a, b in MINIMAL_PAIRS]
    for p in custom or []:
        q = dict(p)
        q["custom"] = True
        out.append(q)
    return out


def make_show_trials(pool, n_trials, n_choices, rng=random):
    """Próby „Pokaż, gdzie jest…”: cel + rozpraszacze z puli kart (unikalne podpisy)."""
    uniq = {}
    for c in pool:
        uniq.setdefault(c["label"].strip().lower(), c)
    pool = list(uniq.values())
    n_choices = max(2, min(n_choices, len(pool)))
    if len(pool) < 2:
        return []
    trials = []
    last = None
    for _ in range(n_trials):
        target = rng.choice([c for c in pool if c is not last] or pool)
        last = target
        others = rng.sample([c for c in pool if c is not target], n_choices - 1)
        options = others + [target]
        rng.shuffle(options)
        trials.append({"target": target, "options": options})
    return trials


def make_pair_trials(pairs, n_trials, rng=random):
    if not pairs:
        return []
    trials = []
    for i in range(n_trials):
        pr = pairs[i % len(pairs)] if i < len(pairs) else rng.choice(pairs)
        a, b = pr["a"], pr["b"]
        target = a if rng.random() < 0.5 else b
        options = [a, b]
        rng.shuffle(options)
        trials.append({"target": target, "options": options, "contrast": pr.get("contrast", "")})
    rng.shuffle(trials)
    return trials
