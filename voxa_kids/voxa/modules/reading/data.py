"""Treści do nauki liter i czytania (język polski + pakiety wielojęzyczne).

Alfabet: 32 litery. Przy każdej słowo-przykład z obrazkiem. Litery ą, ę, ń, y, ć, ź nie zaczynają
żadnego prostego słowa, więc dla nich przykład ma literę w środku albo na końcu („ą jak w słowie wąż”).
Obrazek bierzemy z karty o tej samej nazwie (zdjęcie / symbol SVG), a jeśli jej nie ma, z emoji.
"""
import random

from ... import i18n

# (litera, słowo, emoji, litera na początku słowa?)
ALPHABET = [
    ("a", "auto", "🚗", True), ("ą", "wąż", "🐍", False), ("b", "balon", "🎈", True),
    ("c", "cytryna", "🍋", True), ("ć", "nić", "🧵", False), ("d", "dom", "🏠", True),
    ("e", "ekran", "📺", True), ("ę", "ręka", "✋", False), ("f", "foka", "🦭", True),
    ("g", "grzyb", "🍄", True), ("h", "herbata", "🍵", True), ("i", "igła", "🪡", True),
    ("j", "jabłko", "🍎", True), ("k", "kot", "🐱", True), ("l", "lody", "🍦", True),
    ("ł", "łódka", "⛵", True), ("m", "miś", "🧸", True), ("n", "nos", "👃", True),
    ("ń", "koń", "🐴", False), ("o", "oko", "👁️", True), ("ó", "ósemka", "8️⃣", True),
    ("p", "pies", "🐶", True), ("r", "rower", "🚲", True), ("s", "słońce", "☀️", True),
    ("ś", "śnieg", "❄️", True), ("t", "tort", "🎂", True), ("u", "ucho", "👂", True),
    ("w", "woda", "💧", True), ("y", "ryba", "🐟", False), ("z", "zegar", "⏰", True),
    ("ź", "źdźbło", "🌾", True), ("ż", "żaba", "🐸", True),
]
LETTERS = [a[0] for a in ALPHABET]
VOWELS = set("aąeęioóuy")
# kolejność nauki: najpierw samogłoski i łatwe spółgłoski (jak w elementarzach), potem reszta
EASY_FIRST = ["a", "o", "u", "i", "e", "m", "t", "p", "l", "d", "y", "s", "k", "b", "n", "w", "r", "z",
              "j", "g", "ł", "c", "f", "h", "ó", "ą", "ę", "ś", "ć", "ń", "ź", "ż"]
DIACRITICS_PL = ["ą", "ć", "ę", "ł", "ń", "ó", "ś", "ź", "ż"]
SIMILAR_CANDIDATES = ["b", "d", "p", "g", "m", "n", "l", "ł", "s", "ś", "z", "ż",
                      "q", "u", "w", "v", "б", "д", "п", "т", "м", "н", "ш", "щ"]

LETTER_SETS = {
    "vowels": ("Samogłoski (a, o, u, i, e, y)", ["a", "o", "u", "i", "e", "y"]),
    "first10": ("Pierwsze 10 liter (a o u i e m t p l d)", EASY_FIRST[:10]),
    "first20": ("Pierwsze 20 liter", EASY_FIRST[:20]),
    "diacritics": ("Polskie znaki (ą, ć, ę, ł, ń, ó, ś, ź, ż)", DIACRITICS_PL),
    "similar": ("Podobne litery (b, d, p, g, m, n…)", [l for l in SIMILAR_CANDIDATES if l in LETTERS]),
    "all": ("Cały alfabet (32 litery)", LETTERS),
}

# słowa do składania z sylab i do czytania globalnego: (słowo, sylaby, emoji)
SYLLABLE_WORDS = [
    ("mama", ["ma", "ma"], "👩"), ("tata", ["ta", "ta"], "👨"), ("baba", ["ba", "ba"], "👵"),
    ("auto", ["au", "to"], "🚗"), ("oko", ["o", "ko"], "👁️"), ("ucho", ["u", "cho"], "👂"),
    ("lody", ["lo", "dy"], "🍦"), ("woda", ["wo", "da"], "💧"), ("koło", ["ko", "ło"], "⭕"),
    ("ryba", ["ry", "ba"], "🐟"), ("noga", ["no", "ga"], "🦵"), ("foka", ["fo", "ka"], "🦭"),
    ("żaba", ["ża", "ba"], "🐸"), ("buty", ["bu", "ty"], "👟"), ("kura", ["ku", "ra"], "🐔"),
    ("lala", ["la", "la"], "🪆"), ("koza", ["ko", "za"], "🐐"), ("sowa", ["so", "wa"], "🦉"),
    ("mleko", ["mle", "ko"], "🥛"), ("kotek", ["ko", "tek"], "🐱"), ("piesek", ["pie", "sek"], "🐶"),
    ("misio", ["mi", "sio"], "🧸"), ("jabłko", ["jabł", "ko"], "🍎"), ("chmura", ["chmu", "ra"], "☁️"),
    ("drzewo", ["drze", "wo"], "🌳"), ("kwiatek", ["kwia", "tek"], "🌷"), ("pociąg", ["po", "ciąg"], "🚂"),
    ("rower", ["ro", "wer"], "🚲"), ("balon", ["ba", "lon"], "🎈"), ("zegar", ["ze", "gar"], "⏰"),
    ("banan", ["ba", "nan"], "🍌"), ("pomidor", ["po", "mi", "dor"], "🍅"),
    ("kapusta", ["ka", "pu", "sta"], "🥬"), ("samolot", ["sa", "mo", "lot"], "✈️"),
    ("motyle", ["mo", "ty", "le"], "🦋"), ("telefon", ["te", "le", "fon"], "📞"),
    ("rakieta", ["ra", "kie", "ta"], "🚀"), ("dinozaur", ["di", "no", "zaur"], "🦖"),
    ("biedronka", ["bie", "dron", "ka"], "🐞"), ("czekolada", ["cze", "ko", "la", "da"], "🍫"),
]

# krótkie zdania do układania: (zdanie, emoji obrazka)
SENTENCES = [
    ("Kot pije mleko.", "🐱🥛"), ("Mama czyta książkę.", "👩📖"), ("Tata jedzie autem.", "👨🚗"),
    ("Pies je kość.", "🐶🦴"), ("Ala ma lalę.", "👧🪆"), ("Ryba pływa w wodzie.", "🐟💧"),
    ("Słońce świeci.", "☀️"), ("Ola pije wodę.", "👧💧"), ("Miś śpi.", "🧸😴"),
    ("Kura znosi jajko.", "🐔🥚"), ("Tomek jedzie rowerem.", "👦🚲"), ("Babcia piecze tort.", "👵🎂"),
    ("Żaba skacze wysoko.", "🐸🌿"), ("Sowa siedzi na drzewie.", "🦉🌳"), ("Pociąg jedzie po torach.", "🚂🛤️"),
    ("Dziecko buduje z klocków.", "🧒🧱"), ("Motyl leci nad kwiatkiem.", "🦋🌷"), ("Dziadek pije herbatę.", "👴🍵"),
]

ALPHABET_MODES = (
    "alphabet", "find_letter", "pair_case", "first_letter", "word_for_letter",
    "last_letter", "missing_letter", "letter_order", "vowel_consonant",
)

MODES = {
    "alphabet": "🔤 Poznaj literę",
    "find_letter": "🔍 Znajdź literę",
    "pair_case": "🔠 Wielka i mała litera",
    "first_letter": "🖼️ Pierwsza litera",
    "word_for_letter": "🎁 Co zaczyna się na literę…?",
    "last_letter": "🔚 Ostatnia litera w słowie",
    "missing_letter": "🕳️ Brakująca litera w słowie",
    "letter_order": "🚂 Kolejność w alfabecie",
    "vowel_consonant": "🅰️ Samogłoska czy spółgłoska?",
    "build_word": "🧩 Złóż słowo z sylab",
    "read_word": "📖 Przeczytaj i pokaż",
    "sentence": "✏️ Ułóż zdanie",
}
MODE_HELP = {
    "alphabet": "Duża litera i obrazek. Lektor mówi słowo, dziecko dotyka litery albo obrazka i idzie dalej.",
    "find_letter": "Lektor mówi: „Znajdź literę …”. Dziecko wybiera spośród 2–4 liter.",
    "pair_case": "Na górze wielka litera (np. A), na dole małe (a, o, e) – albo odwrotnie. Łączenie par Aa, Bb, Łł.",
    "first_letter": "Obrazek i słowo. Dziecko wybiera literę, od której zaczyna się słowo.",
    "word_for_letter": "Na górze litera, na dole obrazki. Dziecko wskazuje obrazek zaczynający się na tę literę.",
    "last_letter": "Obrazek i słowo bez końca (np. ko_). Dziecko wybiera ostatnią literę w słowie (wygłos).",
    "missing_letter": "Obrazek i słowo z luką (np. k _ t). Dziecko wybiera brakującą literę w środku słowa.",
    "letter_order": "Pociąg z literami po kolei (np. A → B → ?). Dziecko wybiera literę, która jedzie dalej.",
    "vowel_consonant": "Podział jak w elementarzu: dziecko wskazuje, czy pokazana litera to samogłoska czy spółgłoska.",
    "build_word": "Obrazek i rozsypane sylaby. Dziecko dotyka sylab po kolei i składa słowo.",
    "read_word": "Na ekranie napis. Dziecko czyta i pokazuje pasujący obrazek (czytanie globalne).",
    "sentence": "Obrazek i rozsypane wyrazy. Dziecko układa z nich zdanie.",
}
CASES = {"upper": "WIELKIE litery", "lower": "małe litery", "both": "Wielka i mała (Aa)"}
DEFAULT_READING = {"letters": "first10", "case": "both", "choices": 3, "trials": 8, "say_word": True}


def pack():
    """Treści w bieżącym języku (v0.9). Polski: wbudowany. Inne: sekcja "content" pliku lang/xx.json.

    alphabet: [[litera, słowo, emoji, litera na początku?], ...] (może być pusty, np. chiński)
    order: kolejność nauki liter; vowels: samogłoski; words: [[słowo, [części], emoji], ...];
    sentences: [[zdanie, [wyrazy], emoji], ...]
    """
    c = i18n.content()
    if not c:
        return {"alphabet": ALPHABET, "order": EASY_FIRST, "vowels": "aąeęioóuy",
                "words": SYLLABLE_WORDS,
                "sentences": [(t, t.rstrip(".").split(), e) for t, e in SENTENCES]}
    alpha = [tuple(a) for a in c.get("alphabet") or []]
    letters = [a[0] for a in alpha]
    order = [l for l in (c.get("order") or letters) if l in letters] or letters
    return {"alphabet": alpha, "order": order, "vowels": c.get("vowels") or "",
            "words": [(w[0], list(w[1]), w[2]) for w in c.get("words") or []],
            "sentences": [(t[0], list(t[1]), t[2]) for t in c.get("sentences") or []]}


def letter_sets(pk=None):
    pk = pk or pack()
    order = pk["order"]
    vowels = [l for l in order if l in pk["vowels"]]
    sets = {}
    if vowels:
        sets["vowels"] = (i18n.tr("Samogłoski") + f" ({', '.join(vowels[:8])})", vowels)
    sets["first10"] = (i18n.tr("Pierwsze 10 liter") + f" ({' '.join(order[:10])})", order[:10])
    sets["first20"] = (i18n.tr("Pierwsze 20 liter"), order[:20])
    diac = [l for l in DIACRITICS_PL if l in order]
    if len(diac) >= 4:
        sets["diacritics"] = (i18n.tr("Polskie znaki") + f" ({', '.join(diac)})", diac)
    sim = [l for l in SIMILAR_CANDIDATES if l in order]
    if len(sim) >= 4:
        sets["similar"] = (i18n.tr("Podobne litery") + f" ({', '.join(sim[:8])}…)", sim)
    sets["all"] = (i18n.tr("Cały alfabet ({n} liter)", n=len(order)), order)
    return sets


def available_modes(pk=None):
    """Tryby możliwe w bieżącym języku (bez alfabetu: tylko słowa i zdania)."""
    pk = pk or pack()
    return [m for m in MODES if pk["alphabet"] or m not in ALPHABET_MODES]


def entry(letter, pk=None):
    for a in (pk or pack())["alphabet"]:
        if a[0] == letter:
            return a
    raise KeyError(letter)


def show_letter(letter, case="both"):
    if case == "upper":
        return letter.upper()
    if case == "lower":
        return letter
    return letter.upper() + letter


def letters_for(cfg, pk=None):
    sets = letter_sets(pk)
    key = (cfg or {}).get("letters") or "first10"
    if isinstance(key, list):
        allowed = set((pk or pack())["order"])
        return [l for l in key if l in allowed] or sets["first10"][1]
    return sets.get(key, sets["first10"])[1]


def _choices(rng, target, pool, n):
    others = [p for p in pool if p != target]
    n = max(2, min(n, len(others) + 1))
    opts = rng.sample(others, n - 1) + [target]
    rng.shuffle(opts)
    return opts


def _word_pool(pk):
    """Unikalne pary (słowo, emoji) z alfabetu i słownika sylabowego."""
    seen = set()
    out = []
    for _, w, emo, _ in pk["alphabet"]:
        lw = w.strip().lower()
        if lw and lw not in seen:
            seen.add(lw)
            out.append((w.strip(), emo))
    for w, _, emo in pk["words"]:
        lw = w.strip().lower()
        if lw and lw not in seen:
            seen.add(lw)
            out.append((w.strip(), emo))
    return out


def make_trials(mode, cfg, rng=random):
    """Lista prób dla danego trybu. Każda próba: dict z 'target' i trybowymi polami."""
    cfg = dict(DEFAULT_READING, **(cfg or {}))
    pk = pack()
    n = int(cfg.get("trials") or 8)
    k = int(cfg.get("choices") or 3)
    letters = letters_for(cfg, pk)
    out = []
    if mode in ALPHABET_MODES and not pk["alphabet"]:
        return out
    if mode == "alphabet":
        for l in letters[:n] if n < len(letters) else letters:
            out.append({"target": l, "word": entry(l, pk)[1], "emoji": entry(l, pk)[2]})
    elif mode in ("find_letter", "first_letter"):
        pool = letters if mode == "find_letter" else [l for l in letters if entry(l, pk)[3]]
        if len(pool) < 2:
            pool = [a[0] for a in pk["alphabet"] if a[3]][:10]
        last = None
        for _ in range(n):
            t = rng.choice([l for l in pool if l != last] or pool)
            last = t
            out.append({"target": t, "word": entry(t, pk)[1], "emoji": entry(t, pk)[2],
                        "options": _choices(rng, t, pool, k)})
    elif mode == "pair_case":
        pool = letters if len(letters) >= 2 else pk["order"][:10]
        last = None
        for step_i in range(n):
            t = rng.choice([l for l in pool if l != last] or pool)
            last = t
            ask_case = "upper" if step_i % 2 == 0 else "lower"
            ans_case = "lower" if ask_case == "upper" else "upper"
            out.append({
                "target": t, "word": entry(t, pk)[1], "emoji": entry(t, pk)[2],
                "ask_case": ask_case, "ans_case": ans_case,
                "options": _choices(rng, t, pool, k),
            })
    elif mode == "word_for_letter":
        init_entries = [a for a in pk["alphabet"] if a[3]]
        target_pool = [a for a in init_entries if a[0] in set(letters)]
        if len(target_pool) < 2:
            target_pool = init_entries[:10]
        distractor_pool = target_pool if len(target_pool) >= max(2, k) else init_entries
        last = None
        for _ in range(n):
            t_ent = rng.choice([a for a in target_pool if a[0] != last] or target_pool)
            last = t_ent[0]
            others = [a for a in distractor_pool
                      if a[0] != t_ent[0] and a[1] != t_ent[1]
                      and not a[1].lower().startswith(t_ent[0].lower())]
            cnt = max(2, min(k, len(others) + 1))
            chosen = rng.sample(others, cnt - 1) + [t_ent]
            rng.shuffle(chosen)
            out.append({
                "target": t_ent[1], "letter": t_ent[0], "emoji": t_ent[2],
                "options": [{"label": a[1], "emoji": a[2]} for a in chosen],
            })
    elif mode == "last_letter":
        alpha_set = {a[0] for a in pk["alphabet"]}
        candidates = [(w, emo) for w, emo in _word_pool(pk)
                      if len(w) >= 2 and w[-1].lower() in alpha_set]
        preferred = [it for it in candidates if it[0][-1].lower() in set(letters)]
        word_pool = preferred if len(preferred) >= 2 else candidates
        base_letters = letters if len(letters) >= max(2, k) else pk["order"]
        last = None
        for _ in range(n):
            w, emo = rng.choice([it for it in word_pool if it[0] != last] or word_pool)
            last = w
            target_l = w[-1].lower()
            l_pool = base_letters if target_l in base_letters else list(dict.fromkeys(list(base_letters) + [target_l]))
            out.append({
                "target": target_l, "word": w, "masked": w[:-1] + "_",
                "emoji": emo, "options": _choices(rng, target_l, l_pool, k),
            })
    elif mode == "missing_letter":
        alpha_set = {a[0] for a in pk["alphabet"]}
        words = [(w, emo) for w, emo in _word_pool(pk) if len(w) >= 3]
        known_lower = {w.lower() for w, _ in words}
        all_spots = []
        pref_inner = []
        pref_any = []
        lset = set(letters)
        for w, emo in words:
            for pos, raw_ch in enumerate(w):
                ch = raw_ch.lower()
                if ch not in alpha_set:
                    continue
                tup = (w, emo, pos, ch)
                all_spots.append(tup)
                if ch in lset:
                    pref_any.append(tup)
                    if 0 < pos < len(w) - 1:
                        pref_inner.append(tup)
        spot_pool = pref_inner if len(pref_inner) >= 2 else (pref_any if len(pref_any) >= 2 else all_spots)
        base_letters = letters if len(letters) >= max(2, k) else pk["order"]
        last = None
        for _ in range(n):
            w, emo, pos, ch = rng.choice([s for s in spot_pool if s[0] != last] or spot_pool)
            last = w
            safe_pool = [
                d for d in base_letters
                if d == ch or (w[:pos] + d + w[pos + 1:]).lower() not in known_lower
            ]
            if ch not in safe_pool:
                safe_pool.append(ch)
            if len(safe_pool) < 2:
                safe_pool = [d for d in pk["order"] if d == ch or (w[:pos] + d + w[pos + 1:]).lower() not in known_lower]
            masked = " ".join(list(w[:pos]) + ["_"] + list(w[pos + 1:]))
            out.append({
                "target": ch, "word": w, "masked": masked, "pos": pos,
                "emoji": emo, "options": _choices(rng, ch, safe_pool, k),
            })
    elif mode == "letter_order":
        seq = [a[0] for a in pk["alphabet"]]
        windows = []
        pref = []
        lset = set(letters)
        for i in range(max(0, len(seq) - 2)):
            for slot in (2, 1):
                target = seq[i + slot]
                item = (i, slot, target)
                windows.append(item)
                if target in lset:
                    pref.append(item)
        win_pool = pref if len(pref) >= 2 else windows
        base_letters = letters if len(letters) >= max(2, k) else pk["order"]
        last = None
        for _ in range(n):
            i, slot, target = rng.choice([w for w in win_pool if (w[0], w[1]) != last] or win_pool)
            last = (i, slot)
            triple = [seq[i], seq[i + 1], seq[i + 2]]
            train = ["?" if idx == slot else triple[idx] for idx in range(3)]
            l_pool = base_letters if target in base_letters else list(dict.fromkeys(list(base_letters) + [target]))
            out.append({
                "target": target, "train": train, "seq": triple, "slot": slot,
                "options": _choices(rng, target, l_pool, k),
            })
    elif mode == "vowel_consonant":
        vset = set(pk["vowels"])
        sel_v = [l for l in letters if l in vset] or [l for l in pk["order"] if l in vset]
        sel_c = [l for l in letters if l not in vset] or [l for l in pk["order"] if l not in vset]
        mix_pool = list(dict.fromkeys(sel_v + sel_c))
        last = None
        for step_i in range(n):
            preferred_group = sel_v if (step_i % 2 == 0 and sel_v) else (sel_c if sel_c else mix_pool)
            cand = [l for l in preferred_group if l != last] or [l for l in mix_pool if l != last] or mix_pool
            l = rng.choice(cand)
            last = l
            target = "vowel" if l in vset else "consonant"
            out.append({
                "target": target, "letter": l, "word": entry(l, pk)[1], "emoji": entry(l, pk)[2],
                "options": ["vowel", "consonant"],
            })
    elif mode == "build_word":
        words = list(pk["words"])
        rng.shuffle(words)
        for w, syl, emo in (words * 3)[:n]:
            shuffled = syl[:]
            for _ in range(5):
                rng.shuffle(shuffled)
                if shuffled != syl or len(set(syl)) == 1:
                    break
            out.append({"target": w, "parts": syl, "shuffled": shuffled, "emoji": emo})
    elif mode == "read_word":
        words = [w[0] for w in pk["words"]]
        emo = {w[0]: w[2] for w in pk["words"]}
        last = None
        for _ in range(n):
            t = rng.choice([w for w in words if w != last] or words)
            last = t
            out.append({"target": t, "options": [{"label": o, "emoji": emo[o]} for o in _choices(rng, t, words, k)]})
    elif mode == "sentence":
        sents = list(pk["sentences"])
        rng.shuffle(sents)
        for s, words, emo in (sents * 3)[:n]:
            words = list(words)
            shuffled = words[:]
            for _ in range(5):
                rng.shuffle(shuffled)
                if shuffled != words:
                    break
            out.append({"target": s, "parts": words, "shuffled": shuffled, "emoji": emo})
    return out
