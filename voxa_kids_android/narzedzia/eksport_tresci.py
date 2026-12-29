"""Przenosi treści ćwiczeń z wersji na Windows (voxa_kids) do pliku assets/content.js.

Użycie: python eksport_tresci.py <folder voxa_kids> <plik content.js>
Kod wersji na Windows jest tylko czytany. Uruchom ponownie, gdy zmienią się tam słowa, monety, historyjki itd.
"""
import ast
import json
import os
import sys
import tempfile
import types

src, out = os.path.abspath(sys.argv[1]), sys.argv[2]
sys.dont_write_bytecode = True
os.environ["VOXA_DATA_DIR"] = tempfile.mkdtemp()      # nie dotykamy prawdziwych danych dziecka
sys.path.insert(0, src)
# pakiety modułów ładują w __init__ panele Qt; tu potrzebne są same dane, więc omijamy __init__
for _m in ("math", "logic", "lifeskills", "reading", "comprehension", "tracing", "stories", "syllables"):
    _pkg = types.ModuleType("voxa.modules." + _m)
    _pkg.__path__ = [os.path.join(src, "voxa", "modules", _m)]
    sys.modules["voxa.modules." + _m] = _pkg

from voxa import config, intake, progression, vocabulary                       # noqa: E402
from voxa.modules.comprehension import data as comp                    # noqa: E402
from voxa.modules.lifeskills import data as life                       # noqa: E402
from voxa.modules.logic import data as logic                           # noqa: E402
from voxa.modules.math import data as mth                              # noqa: E402
from voxa.modules.reading import data as reading                       # noqa: E402
from voxa.modules.stories import data as stories                       # noqa: E402
from voxa.modules.syllables import data as syl                         # noqa: E402
from voxa.modules.tracing import data as tracing                       # noqa: E402


def rnd(strokes):
    return [[[round(x, 4), round(y, 4)] for x, y in s] for s in strokes]


chars = set("0123456789") | set(tracing.UPPER_BASE) | set(tracing.LOWER_BASE)
for l in reading.LETTERS:
    chars |= {l, l.upper()}
index = json.load(open(os.path.join(src, "assets", "symbols", "index.json"), encoding="utf-8"))

# gry głosowe importują Qt, dlatego ich słowniki czytamy prosto z kodu
bio = {}
for name in ("games", "games_breath", "catalog"):
    tree = ast.parse(open(os.path.join(src, "voxa", "modules", "biofeedback", name + ".py"), encoding="utf-8").read())
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        target = node.targets[0]
        try:
            value = ast.literal_eval(node.value)
        except ValueError:
            continue
        if isinstance(target, ast.Name):
            bio[target.id] = value
        elif isinstance(target, ast.Subscript) and target.value.id == "GAMES":
            bio["GAMES"][ast.literal_eval(target.slice)] = value

data = {
    "profiles": config.PROFILES, "paces": config.PACES,
    "palettes": {"normal": config.PALETTE_NORMAL, "lowstim": config.PALETTE_LOWSTIM,
                 "grey": config.PALETTE_GREY, "contrast": config.PALETTE_CONTRAST},
    "sessionChoices": config.SESSION_CHOICES, "tileChoices": config.TILE_CHOICES, "note": config.THERAPY_NOTE,
    "tracks": {k: {"title": t.title, "settings": t.settings, "runs": t.runs, "field": t.field,
                   "default": t.default, "ladders": t.ladders} for k, t in progression.TRACKS.items()},
    "stepModes": progression.STEP_MODES,
    "rules": {"runs": progression.LEVEL_RUNS, "up": progression.LEVEL_UP, "down": progression.LEVEL_DOWN},
    "math": {"levels": mth.MATH_LEVELS, "modes": mth.MODES, "help": mth.MODE_HELP, "methods": mth.WORLD_METHODS,
             "meta": mth.METHOD_META, "items": mth.COUNT_ITEMS, "defaults": mth.DEFAULT_MATH},
    "life": {"levels": life.LIFE_LEVELS, "modes": life.MODES, "help": life.MODE_HELP, "defaults": life.DEFAULT_LIFE,
             "dayParts": life.DAY_PARTS, "products": life.SHOP_PRODUCTS, "denoms": life.DENOMINATIONS_BY_LEVEL},
    "logic": {"levels": logic.LOGIC_LEVELS, "modes": logic.MODES, "help": logic.MODE_HELP,
              "defaults": logic.DEFAULT_LOGIC, "tokens": logic.PATTERN_TOKENS, "groups": logic.CATEGORY_GROUPS,
              "sequences": logic.SEQUENCES, "analogies": logic.ANALOGIES},
    "reading": {"modes": reading.MODES, "help": reading.MODE_HELP, "defaults": reading.DEFAULT_READING,
                "alphabet": reading.ALPHABET, "order": reading.EASY_FIRST, "vowels": "aąeęioóuy",
                "words": reading.SYLLABLE_WORDS,
                "sentences": [(t, t.rstrip(".").split(), e) for t, e in reading.SENTENCES],
                "sets": reading.letter_sets(), "cases": reading.CASES},
    "comp": {"modes": {"show": "👉 Pokaż, gdzie jest…", "pairs": "👂 Pary minimalne"},
             "help": {"show": "Lektor mówi „Pokaż, gdzie jest piłka”, a dziecko dotyka obrazka.",
                      "pairs": "Dwa słowa różnią się jedną głoską (półka–bułka). Dziecko słucha i wskazuje."},
             "defaults": comp.DEFAULT_COMP, "pairs": comp.MINIMAL_PAIRS},
    "tracing": {"levels": tracing.TRACING_LEVELS, "modes": tracing.MODES, "help": tracing.MODE_HELP,
                "defaults": tracing.DEFAULT_TRACING, "prewriting": [(n, e, rnd(s)) for n, e, s in tracing.PREWRITING],
                "digits": tracing.DIGIT_ITEMS, "easyUpper": tracing.EASY_UPPER, "words": tracing.TRACE_WORDS,
                "chars": {c: rnd(tracing.char_strokes(c)) for c in sorted(chars)},
                "wordStrokes": {w[0]: rnd(tracing.word_strokes(w[0])) for w in tracing.TRACE_WORDS}},
    "syllables": {"stages": syl.STAGES,
                  "lessons": [{"stage": s, "name": n,
                               "items": [{"display": i["display"], "say": syl.spoken(i), "parts": syl.parts(i["display"]),
                                          "hint": syl.hint_for(i["display"]),
                                          "mouth": syl.mouth_for(i.get("say") or i["display"])} for i in items]}
                              for s, n, items in syl.BUILTIN_LESSONS]},
    "voice": {"games": bio["GAMES"], "help": bio["GAME_HELP"], "pets": bio["PETS"], "paces": bio["PACES"],
              "modes": bio["MODES"]},
    "intake": intake.QUESTIONS,
    "stories": stories.BUILTIN_STORIES,
    "vocab": {"levels": vocabulary.LEVELS, "categories": vocabulary.CATEGORIES, "cards": list(vocabulary.iter_vocab()),
              "symbols": {i["label"]: i["file"] for i in index}},
}
with open(out, "w", encoding="utf-8", newline="\n") as f:
    f.write("/* Plik wygenerowany przez narzedzia/eksport_tresci.py – nie edytuj ręcznie. */\nvar C = ")
    json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    f.write(";\n")
print("OK", os.path.getsize(out))
