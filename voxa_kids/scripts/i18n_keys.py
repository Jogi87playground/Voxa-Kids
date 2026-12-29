"""Zbiera wszystkie teksty do tłumaczenia (klucze = teksty polskie) i sprawdza pliki lang/*.json.

Uruchom:  python scripts/i18n_keys.py          -> lista brakujących tłumaczeń w każdym pliku
"""
import ast
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def literal_keys():
    keys = set()
    for base, _, files in os.walk(os.path.join(ROOT, "voxa")):
        for fn in files:
            if not fn.endswith(".py"):
                continue
            tree = ast.parse(open(os.path.join(base, fn), encoding="utf-8").read())
            for node in ast.walk(tree):
                if (isinstance(node, ast.Call) and getattr(node.func, "id", getattr(node.func, "attr", None)) == "tr"
                        and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
                    keys.add(node.args[0].value)
    main = ast.parse(open(os.path.join(ROOT, "main.py"), encoding="utf-8").read())
    for node in ast.walk(main):
        if (isinstance(node, ast.Call) and getattr(node.func, "attr", None) == "tr"
                and node.args and isinstance(node.args[0], ast.Constant)):
            keys.add(node.args[0].value)
    return keys


def data_keys():
    from voxa import intake
    from voxa.bridge.worksheets import WORKSHEET_TYPES
    from voxa.config import PROFILES, THERAPY_NOTE
    from voxa.modules.biofeedback.screen import PRAISE
    from voxa.modules.comprehension.data import PROMPTS
    from voxa.modules.comprehension.screen import MODES as CMODES
    from voxa.modules.lifeskills.data import (
        DAY_PARTS, LIFE_LEVELS, MODE_HELP as LMODE_HELP, MODES as LMODES, SHOP_PRODUCTS,
    )
    from voxa.modules.logic.data import (
        ANALOGIES, CATEGORY_GROUPS, LOGIC_LEVELS, MODE_HELP as LGMODE_HELP, MODES as LGMODES,
        PATTERN_TOKENS, SEQUENCES,
    )
    from voxa.modules.math.data import MATH_LEVELS, METHOD_META, MODE_HELP as MMODE_HELP, MODES as MMODES, WORLD_METHODS
    from voxa.modules.reading.data import CASES, MODE_HELP, MODES
    from voxa.modules.stories.data import BUILTIN_STORIES
    from voxa.modules.tracing.data import (
        DIGIT_ITEMS, MODE_HELP as TMODE_HELP, MODES as TMODES, PREWRITING, TRACING_LEVELS,
    )
    from voxa.ui.caregiver_mode import DISCLAIMER
    from voxa.ui.intake_dialog import INTRO
    from voxa.ui.switch_scan import SWITCH_CHOICES
    from voxa.vocabulary import CATEGORIES, LEVELS, VOCAB
    keys = {THERAPY_NOTE, DISCLAIMER, INTRO} | set(PRAISE)
    keys |= set(MODES.values()) | set(MODE_HELP.values()) | set(CASES.values())
    keys |= set(MMODES.values()) | set(MMODE_HELP.values())
    keys |= set(TMODES.values()) | set(TMODE_HELP.values())
    keys |= set(LMODES.values()) | set(LMODE_HELP.values())
    keys |= set(LGMODES.values()) | set(LGMODE_HELP.values())
    keys |= set(WORKSHEET_TYPES.values())
    keys |= {label for _, label in SWITCH_CHOICES}
    for lvl_dict in (MATH_LEVELS, TRACING_LEVELS, LIFE_LEVELS, LOGIC_LEVELS, LEVELS):
        for name, desc in lvl_dict.values():
            keys.add(name)
            keys.add(desc)
    for name, _, _ in PREWRITING:
        keys.add(name)
    for _, desc, _ in DIGIT_ITEMS:
        keys.add(desc)
    for _, title, items in DAY_PARTS:
        keys.add(title)
        for desc, _ in items:
            keys.add(desc)
    for prod_name, _, _, _ in SHOP_PRODUCTS:
        keys.add(prod_name)
    for _, lbl in PATTERN_TOKENS:
        keys.add(lbl)
    for cat_name, items in CATEGORY_GROUPS.items():
        keys.add(cat_name)
        for _, lbl in items:
            keys.add(lbl)
    for title, steps in SEQUENCES:
        keys.add(title)
        for _, lbl in steps:
            keys.add(lbl)
    for a, b, c, ans, dists in ANALOGIES:
        for _, lbl in [a, b, c, ans] + list(dists):
            keys.add(lbl)
    for _, st_title, _, slides, q in BUILTIN_STORIES:
        keys.add(st_title)
        for sl in slides:
            keys.add(sl["text"])
        if q:
            keys.add(q["prompt"])
            keys.add(q["target"])
            for opt in q.get("options", []):
                keys.add(opt["label"])
    for cat_name, _, _ in CATEGORIES:
        keys.add(cat_name)
    for by_cat in VOCAB.values():
        for words in by_cat.values():
            for w, _ in words:
                keys.add(w)
    for name, desc in WORLD_METHODS.values():
        keys.add(name)
        keys.add(desc)
        keys.add(name.split("–", 1)[-1].strip())
    for m in METHOD_META.values():
        keys.add(m["country"])
        keys.add(m["culture"])
    keys |= set(CMODES.values()) | set(PROMPTS.values())
    keys |= {p["name"] for p in PROFILES.values()}
    for _, text, opts, _, hint in intake.QUESTIONS:
        keys.add(text)
        keys |= {lab for _, lab in opts}
        if hint:
            keys.add(hint)
    keys |= set(intake.TR_EXTRA)
    # v1.0.2: Panel Opiekuna – listy i opisy zapisane w danych
    from voxa import fitzgerald, progression, rewards
    from voxa.bridge.report import DISCLAIMER as REPORT_DISCLAIMER
    from voxa.config import PACES
    from voxa.modules.biofeedback import games_breath
    from voxa.modules.biofeedback.analyzer import KINDS as SOUND_KINDS
    from voxa.modules.biofeedback.catalog import GAME_HELP, GAMES
    from voxa.modules.comprehension.data import PROMPT_NAMES
    from voxa.modules.schedule.panel import KINDS as PLAN_KINDS
    from voxa.modules.syllables.data import BUILTIN_LESSONS, STAGES
    from voxa.ui.log_tab import EVENT_NAMES
    from voxa.ui.support_tab import LINKS
    keys |= {p["description"] for p in PROFILES.values()} | {p["name"] for p in PACES.values()}
    keys |= {REPORT_DISCLAIMER} | set(EVENT_NAMES.values()) | set(PLAN_KINDS.values()) | set(PROMPT_NAMES.values())
    keys |= {v[0] for v in fitzgerald.POS.values()} | set(fitzgerald.MODES.values())
    keys |= {v[0] for v in rewards.REWARDS.values()}
    keys |= set(progression.STEP_MODES.values()) | {t.title for t in progression.TRACKS.values()}
    for name, desc in GAMES.values():
        keys |= {name, desc}
    for h in GAME_HELP.values():
        keys |= set(h.values())
    keys |= {v[1] for v in games_breath.PETS.values()} | {v[2] for v in games_breath.PACES.values()}
    keys |= set(games_breath.MODES.values()) | {v for v in SOUND_KINDS.values() if v}
    for name, desc in STAGES.values():
        keys |= {name, desc}
    keys |= {les[1] for les in BUILTIN_LESSONS}
    keys |= {link[1] for link in LINKS}
    return keys


def all_keys():
    return sorted(k for k in (literal_keys() | data_keys()) if any(c.isalpha() for c in k))


if __name__ == "__main__":
    keys = all_keys()
    print(f"Tekstów do tłumaczenia: {len(keys)}")
    for fn in sorted(os.listdir(os.path.join(ROOT, "lang"))):
        if fn.endswith(".json"):
            d = json.load(open(os.path.join(ROOT, "lang", fn), encoding="utf-8"))
            missing = [k for k in keys if k not in d.get("ui", {})]
            print(f"{fn}: brakuje {len(missing)}")
            for k in missing:
                print("   ", repr(k))
