"""v1.1: wspólna miara postępów ćwiczeń (exercise_runs) i adaptacja trudności.

Sprawdzamy to, co jest najważniejsze dla zaufania do raportu:
- „hits” nigdy nie przekracza „trials” (nie zmyślamy wyniku dziecka),
- puste rundy się nie zapisują,
- awaria zapisu nie przerywa ćwiczenia,
- trudność zmienia się ostrożnie i dopiero na kilku bieganiach.
"""
import pytest

from voxa import exercise_log, progression


@pytest.fixture
def child(db):
    db.add_child("Test", "asd")
    return db.list_children()[0]["id"]


# ---------- exercise_log: normalizacja ----------

def test_normalize_clamps_hits_to_trials():
    assert exercise_log.normalize(5, 9) == (5, 5)


def test_normalize_rejects_garbage():
    assert exercise_log.normalize(None, None) == (0, 0)
    assert exercise_log.normalize("abc", "x") == (0, 0)


def test_normalize_caps_trials():
    trials, hits = exercise_log.normalize(10 ** 9, 10 ** 9)
    assert trials == exercise_log.MAX_TRIALS
    assert hits == exercise_log.MAX_TRIALS


def test_accuracy_no_division_by_zero():
    assert exercise_log.accuracy(0, 0) == 0.0
    assert exercise_log.accuracy(3, 4) == 0.75


# ---------- exercise_log: zapis ----------

def test_log_run_persists(db, child):
    assert exercise_log.log_run(db, child, "reading", 8, 6) is True
    rows = db.exercise_stats(child, "reading")
    assert len(rows) == 1
    assert rows[0]["trials"] == 8
    assert rows[0]["hits"] == 6


def test_log_run_skips_empty_round(db, child):
    assert exercise_log.log_run(db, child, "reading", 0, 0) is False
    assert db.exercise_stats(child, "reading") == []


def test_log_run_requires_child_and_key(db, child):
    assert exercise_log.log_run(db, None, "reading", 5, 5) is False
    assert exercise_log.log_run(db, child, "", 5, 5) is False


def test_log_screen_reads_child_dict(db, child):
    assert exercise_log.log_screen(db, {"id": child}, "comp", 4, 4) is True
    assert exercise_log.log_screen(db, None, "comp", 4, 4) is False


def test_log_run_survives_broken_db(db, child, monkeypatch):
    """Statystyka służy, nie steruje ekranem: awaria zapisu nie może wywrócić ćwiczenia."""
    import sqlite3

    def boom(*a, **k):
        raise sqlite3.OperationalError("no such table")

    monkeypatch.setattr(db, "log_exercise", boom)
    assert exercise_log.log_run(db, child, "reading", 5, 5) is False


def test_meta_is_stored(db, child):
    exercise_log.log_run(db, child, "reading", 8, 6, meta={"mode": "find_letter"})
    assert db.exercise_stats(child, "reading")[0]["meta"]


# ---------- exercise_runs: statystyki ----------

def test_stats_are_newest_first(db, child):
    for hits in (1, 2, 3):
        exercise_log.log_run(db, child, "reading", 4, hits)
    rows = db.exercise_stats(child, "reading", limit=5)
    assert [r["hits"] for r in rows] == [3, 2, 1]


def test_stats_are_per_child(db, child):
    other = db.add_child("Drugie", "asd")
    other = other if isinstance(other, int) else db.list_children()[1]["id"]
    exercise_log.log_run(db, child, "reading", 8, 8)
    exercise_log.log_run(db, other, "reading", 2, 1)
    assert db.exercise_stats(child, "reading")[0]["trials"] == 8
    assert db.exercise_stats(other, "reading")[0]["trials"] == 2


def test_summary_counts_runs_and_accuracy(db, child):
    exercise_log.log_run(db, child, "reading", 8, 6)
    exercise_log.log_run(db, child, "reading", 4, 2)
    exercise_log.log_run(db, child, "comp", 5, 5)
    rep = {r["exercise_key"]: r for r in db.exercise_summary(child)}
    assert rep["reading"]["runs"] == 2
    assert rep["reading"]["trials"] == 12
    assert rep["reading"]["hits"] == 8
    assert rep["reading"]["accuracy"] == pytest.approx(0.667, abs=0.001)
    assert rep["comp"]["accuracy"] == 1.0


def test_runs_disappear_with_child(db, child):
    exercise_log.log_run(db, child, "reading", 8, 6)
    db.delete_child(child)
    assert db.exercise_stats(child, "reading") == []


# ---------- progression: ostrożna adaptacja ----------

def test_next_difficulty_without_data_keeps_base(db, child):
    assert progression.next_difficulty(db, child, "reading", base=3) == (3, "base")


def test_next_difficulty_needs_min_runs(db, child):
    exercise_log.log_run(db, child, "reading", 8, 8)      # jeden idealny bieg
    assert progression.next_difficulty(db, child, "reading", base=3) == (3, "base")


def test_next_difficulty_goes_up_when_child_copes(db, child):
    for _ in range(progression.MIN_RUNS):
        exercise_log.log_run(db, child, "reading", 8, 8)
    assert progression.next_difficulty(db, child, "reading", base=3) == (4, "up")


def test_next_difficulty_goes_down_when_too_hard(db, child):
    for _ in range(progression.MIN_RUNS):
        exercise_log.log_run(db, child, "reading", 8, 1)
    assert progression.next_difficulty(db, child, "reading", base=3) == (2, "down")


def test_next_difficulty_holds_in_the_middle(db, child):
    for _ in range(progression.MIN_RUNS):
        exercise_log.log_run(db, child, "reading", 8, 5)
    assert progression.next_difficulty(db, child, "reading", base=3) == (3, "hold")


def test_next_difficulty_never_leaves_ladder(db, child):
    for _ in range(progression.MIN_RUNS):
        exercise_log.log_run(db, child, "reading", 8, 8)
    top = progression.LADDER[-1]
    assert progression.next_difficulty(db, child, "reading", base=top) == (top, "hold")
    for _ in range(progression.MIN_RUNS):
        exercise_log.log_run(db, child, "reading", 8, 0)
    assert progression.next_difficulty(db, child, "reading", base=progression.LADDER[0]) == (
        progression.LADDER[0], "hold")


def test_next_difficulty_ignores_unknown_base(db, child):
    for _ in range(progression.MIN_RUNS):
        exercise_log.log_run(db, child, "reading", 8, 8)
    assert progression.next_difficulty(db, child, "reading", base="nieznane")[0] in progression.LADDER


def test_summary_for_report(db, child):
    exercise_log.log_run(db, child, "reading", 8, 6)
    assert progression.summary(db, child)[0]["exercise_key"] == "reading"
