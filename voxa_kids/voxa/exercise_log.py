"""v1.1: jedna, wspólna miara postępów dla wszystkich ćwiczeń.

Dlaczego: dotąd każdy moduł liczył co innego (biofeedback → liczbę sesji w „events”,
sylaby → „lesson_progress”, karty → „card_progress”), więc raport nie umiał odpowiedzieć
na pytanie „czy dziecko robi postępy”. Ten moduł zapisuje jeden fakt: ile prób i ile dobrych
odpowiedzi w danym bieganiu ćwiczenia.

Zasady:
- „hits” nigdy nie przekracza „trials” (nie zmyślamy wyniku dziecka),
- pusta runda (0 prób) się nie zapisuje,
- błąd zapisu NIGDY nie przerywa ćwiczenia: statystyka służy, nie steruje ekranem.
"""
import sqlite3

MAX_TRIALS = 500          # sanity limit: jedna runda nie może mieć tysięcy prób


def normalize(trials, hits):
    """Całkowite, nieujemne liczby; „hits” zawsze <= „trials”."""
    try:
        trials = int(trials)
    except (TypeError, ValueError):
        trials = 0
    try:
        hits = int(hits)
    except (TypeError, ValueError):
        hits = 0
    trials = max(0, min(MAX_TRIALS, trials))
    return trials, max(0, min(trials, hits))


def accuracy(hits, trials):
    """Skuteczność 0.0..1.0 (0 przy braku prób — nie dzielimy przez zero)."""
    if not trials:
        return 0.0
    return round(hits / trials, 3)


def log_run(db, child_id, key, trials, hits, meta=None):
    """Zapisuje jedno bieganie ćwiczenia. Zwraca True, gdy faktycznie zapisano."""
    if not child_id or not key:
        return False
    trials, hits = normalize(trials, hits)
    if trials <= 0:
        return False
    try:
        db.log_exercise(child_id, key, trials, hits, meta)
    except (sqlite3.Error, TypeError, ValueError):
        return False
    return True


def log_screen(db, child, key, trials, hits, meta=None):
    """Forma wygodna dla ekranów: id dziecka bierzemy z jego słownika."""
    if not child:
        return False
    return log_run(db, child.get("id"), key, trials, hits, meta)
