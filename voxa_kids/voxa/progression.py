"""v1.1: dobór trudności z ostatnich wyników (bez oceniania dziecka).

Zasady:
- decyzję podejmuje się dopiero na MIN_RUNS pełnych bieganiach (jedna słaba runda to nastrój),
- liczy się łączna skuteczność z ostatnich WINDOW biegów, nie pojedynczy wynik,
- progi są ostrożne: lepiej dać dziecku odrobinę więcej pracy niż za mało,
- trudność nigdy nie spada poniżej najłatwiejszego szczebla i nie rośnie szybciej niż o jeden.
"""
import json
import sqlite3
from dataclasses import dataclass, field

from .exercise_log import accuracy
from .i18n import tr

WINDOW = 5          # ile ostatnich biegów bierzemy pod uwagę
MIN_RUNS = 2        # bez tych danych nie zmieniamy nic
GOOD = 0.75         # powyżej tej skuteczności dziecko radzi sobie dobrze
EASY = 0.45         # poniżej — warto poszukać łatwiejszego szczebla

LADDER = (2, 3, 4, 6)      # dopuszczalne liczby obrazków/do wyboru
DEFAULT_STEP = 1           # start na 3 (najczęstsze ustawienie w ćwiczeniach)


def _index(value):
    """Pozycja wartości w drabince; nieznana wartość → domyślny szczebel."""
    try:
        return LADDER.index(int(value))
    except (TypeError, ValueError):
        return DEFAULT_STEP


def next_difficulty(db, child_id, key, base=None):
    """Zwraca (nowa_trudność, decyzja) gdzie decyzja to 'base'|'up'|'down'|'hold'."""
    base = LADDER[DEFAULT_STEP] if base is None else base
    idx = _index(base)
    stats = db.exercise_stats(child_id, key, WINDOW)
    if len(stats) < MIN_RUNS:
        return base, "base"
    trials = sum(int(s["trials"] or 0) for s in stats)
    hits = sum(int(s["hits"] or 0) for s in stats)
    acc = accuracy(hits, trials)
    if acc >= GOOD and idx < len(LADDER) - 1:
        return LADDER[idx + 1], "up"
    if acc <= EASY and idx > 0:
        return LADDER[idx - 1], "down"
    return base, "hold"


def summary(db, child_id, limit=20):
    """Zbiorcze skuteczności per ćwiczenie — do raportu dla terapeuty."""
    return db.exercise_summary(child_id, limit)


# ---------------------------------------------------------------- poziom ćwiczenia rośnie z dzieckiem
#
# Każde ćwiczenie (np. samo „Dodawanie”, nie cała Matematyka) ma własny poziom. Startuje od poziomu
# ustawionego przez opiekuna w zakładce modułu, a potem idzie za wynikami dziecka:
# - LEVEL_RUNS ukończonych rund na tym samym poziomie i co najmniej LEVEL_UP dobrych za pierwszym razem → wyżej,
# - przy LEVEL_DOWN lub mniej → o jeden niżej, ale automat nigdy nie schodzi poniżej poziomu opiekuna,
# - po każdej zmianie liczymy od nowa, więc poziom nie skacze o kilka naraz.
# Drabinki zawierają tylko te poziomy, na których zadania naprawdę się zmieniają.

LEVEL_RUNS = 3
LEVEL_UP = 0.8
LEVEL_DOWN = 0.4

AUTO, ASK, FIXED = "auto", "ask", "fixed"
STEP_MODES = {
    AUTO: "Poziom rośnie sam, gdy dziecko sobie radzi",
    ASK: "Program proponuje, a opiekun zatwierdza",
    FIXED: "Stały poziom (bez zmian i propozycji)",
}
DEFAULT_STEP_MODE = AUTO


@dataclass(frozen=True)
class Track:
    title: str
    settings: str          # przedrostek ustawień modułu w tabeli settings
    runs: str              # przedrostek klucza w exercise_runs
    field: str             # pole ustawień, które steruje trudnością
    default: int
    ladders: dict = field(default_factory=dict)


_L5 = (1, 2, 3, 4, 5)
_CHOICES = (2, 3, 4)

TRACKS = {
    "math": Track("Matematyka", "math", "math", "level", 2, {
        "count": _L5, "compare": _L5, "bonds": _L5, "add": _L5, "sub": _L5, "mul": _L5, "div": _L5,
        "soroban_lab": _L5, "story": (1, 2, 3, 4), "world_tour": _L5}),
    "tracing": Track("Pisanie po śladzie", "tracing", "trace", "level", 1, {
        "lines": (1, 2), "digits": (1, 2, 3), "upper": (1, 2, 3, 4), "lower": (1, 2, 3, 4),
        "words": (1, 2, 3, 5)}),
    "life": Track("Zegar i sklepik", "life", "life", "level", 1, {
        "day_parts": (1, 2), "clock_read": _L5, "clock_set": (1, 2, 3, 4), "coins_know": _L5,
        "shop_pay": _L5, "shop_change": _L5}),
    "logic": Track("Szeregi i logika", "logic", "logic", "level", 1, {
        "patterns": _L5, "odd_one_out": (1, 2), "analogies": (1, 2), "grid_sudoku": (1, 2, 3)}),
    "reading": Track("Litery i czytanie", "reading", "read", "choices", 3, {
        m: _CHOICES for m in ("find_letter", "pair_case", "first_letter", "word_for_letter", "last_letter",
                              "missing_letter", "letter_order", "read_word")}),
    "comp": Track("Rozumienie mowy", "comp", "comp", "choices", 3, {"show": _CHOICES}),
}


def mode_label(track, mode):
    """Nazwa ćwiczenia widoczna dla opiekuna (import tutaj, bo ekrany modułów importują ten plik)."""
    if track == "math":
        from .modules.math.data import MODES
    elif track == "tracing":
        from .modules.tracing.data import MODES
    elif track == "life":
        from .modules.lifeskills.data import MODES
    elif track == "logic":
        from .modules.logic.data import MODES
    elif track == "reading":
        from .modules.reading.data import MODES
    else:
        from .modules.comprehension.screen import MODES
    return tr(MODES.get(mode, mode))


def step_text(track, step):
    return tr("poziom {step}", step=step) if TRACKS[track].field == "level" else tr("{step} odpowiedzi do wyboru", step=step)


def _state(db, child_id):
    data = db.get_json(f"steps:{child_id}", {})
    data = data if isinstance(data, dict) else {}
    data.setdefault("items", {})
    return data


def step_mode(db, child_id):
    mode = _state(db, child_id).get("mode")
    return mode if mode in STEP_MODES else DEFAULT_STEP_MODE


def set_step_mode(db, child_id, mode):
    data = _state(db, child_id)
    data["mode"] = mode if mode in STEP_MODES else DEFAULT_STEP_MODE
    db.set_json(f"steps:{child_id}", data)


def base_step(db, child_id, track):
    """Poziom ustawiony przez opiekuna w zakładce modułu."""
    t = TRACKS[track]
    saved = db.get_json(f"{t.settings}:{child_id}", {}) or {}
    return int(saved.get(t.field) or t.default)


def current_step(db, child_id, track, mode):
    item = _state(db, child_id)["items"].get(f"{track}:{mode}") or {}
    return int(item.get("step") or base_step(db, child_id, track))


def apply_step(db, child_id, track, mode, cfg):
    """Ustawienia ćwiczenia z poziomem, na którym dziecko jest teraz w tym konkretnym ćwiczeniu."""
    if mode not in TRACKS[track].ladders:
        return cfg
    return dict(cfg, **{TRACKS[track].field: current_step(db, child_id, track, mode)})


def _last_run_id(db, child_id):
    return db.conn.execute("SELECT COALESCE(MAX(id), 0) FROM exercise_runs WHERE child_id=?",
                           (child_id,)).fetchone()[0]


def set_step(db, child_id, track, mode, step, by="opiekun"):
    """Zmienia poziom jednego ćwiczenia; wyniki sprzed zmiany nie liczą się do następnej."""
    old = current_step(db, child_id, track, mode)
    data = _state(db, child_id)
    data["items"][f"{track}:{mode}"] = {"step": int(step), "since": _last_run_id(db, child_id)}
    db.set_json(f"steps:{child_id}", data)
    db.log(child_id, "step_changed", {
        "track": track, "mode": mode, "from": old, "to": int(step), "by": by,
        "label": f"{mode_label(track, mode)}: {step_text(track, old)} → {step_text(track, step)} ({by})"})


def base_changed(db, child_id, track, new):
    """Wołane przed zapisem ustawień modułu. Nowy poziom od opiekuna obowiązuje we wszystkich jego ćwiczeniach."""
    t = TRACKS[track]
    saved = db.get_json(f"{t.settings}:{child_id}", None)
    if not saved or int(saved.get(t.field) or t.default) == int(new):
        return
    data = _state(db, child_id)
    since = _last_run_id(db, child_id)
    for mode in t.ladders:
        data["items"][f"{track}:{mode}"] = {"since": since}
    db.set_json(f"steps:{child_id}", data)


def _runs_on_step(db, child_id, track, mode, step):
    t = TRACKS[track]
    item = _state(db, child_id)["items"].get(f"{track}:{mode}") or {}
    out = []
    for r in db.exercise_stats(child_id, f"{t.runs}:{mode}", 30):
        if r["id"] <= int(item.get("since") or 0) or len(out) == LEVEL_RUNS:
            break
        try:
            meta = json.loads(r["meta"] or "{}")
        except ValueError:
            continue
        if meta.get(t.field) == step:
            out.append(r)
    return out


def evaluate(db, child_id, track, mode):
    """Stan ćwiczenia: decision 'base' (za mało danych) | 'up' | 'down' | 'hold' | 'top' i proponowany target."""
    ladder = TRACKS[track].ladders[mode]
    step = current_step(db, child_id, track, mode)
    runs = _runs_on_step(db, child_id, track, mode, step)
    trials = sum(int(r["trials"] or 0) for r in runs)
    hits = sum(int(r["hits"] or 0) for r in runs)
    higher = next((s for s in ladder if s > step), None)
    lower = next((s for s in reversed(ladder) if s < step), None)
    out = {"step": step, "runs": len(runs), "accuracy": accuracy(hits, trials),
           "higher": higher, "lower": lower, "decision": "base", "target": step}
    if len(runs) < LEVEL_RUNS:
        return out
    if out["accuracy"] >= LEVEL_UP:
        out.update(decision="up", target=higher) if higher else out.update(decision="top")
    elif out["accuracy"] <= LEVEL_DOWN and lower:
        out.update(decision="down", target=lower)
    else:
        out["decision"] = "hold"
    return out


def after_run(db, child, track, mode):
    """Po ukończonej rundzie: w trybie automatycznym zmienia poziom następnej. Błąd bazy nie przerywa ćwiczenia."""
    if not child or mode not in TRACKS[track].ladders:
        return None
    cid = child["id"]
    try:
        if step_mode(db, cid) != AUTO:
            return None
        ev = evaluate(db, cid, track, mode)
        if ev["decision"] == "up" or (ev["decision"] == "down" and ev["target"] >= base_step(db, cid, track)):
            set_step(db, cid, track, mode, ev["target"], by="automatycznie")
            return ev["target"]
    except (sqlite3.Error, TypeError, ValueError):
        pass
    return None


def overview(db, child_id):
    """Ćwiczenia, które dziecko już robiło (albo mają własny poziom), do zakładki „Poziomy i postępy”."""
    done = {r["exercise_key"] for r in db.exercise_summary(child_id, 200)}
    items = _state(db, child_id)["items"]
    out = []
    for track, t in TRACKS.items():
        for mode in t.ladders:
            if f"{t.runs}:{mode}" in done or (items.get(f"{track}:{mode}") or {}).get("step"):
                out.append(dict(evaluate(db, child_id, track, mode), track=track, mode=mode))
    return out


def track_note(db, child_id, track):
    """Dopisek w zakładce modułu: które ćwiczenia są już na innym poziomie niż ustawiony."""
    base = base_step(db, child_id, track)
    diff = [f"{mode_label(track, m)} – {step_text(track, s)}" for m in TRACKS[track].ladders
            if (s := current_step(db, child_id, track, m)) != base]
    return (tr("Dziecko jest już na innym poziomie: ") + "; ".join(diff) +
            tr(". Zmienisz to w zakładce „Poziomy i postępy”.")) if diff else ""
