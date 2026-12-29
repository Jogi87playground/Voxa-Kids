"""Nowe moduły: rozumienie mowy, plan dnia, Klucz Fitzgeralda, parametr --child."""
import random

from voxa import fitzgerald
from voxa.modules.comprehension.data import MINIMAL_PAIRS, all_pairs, make_pair_trials, make_show_trials


def test_show_trials_have_unique_options_with_target():
    pool = [{"label": w} for w in ("piłka", "lalka", "auto", "kot", "pies", "Piłka")]
    tr = make_show_trials(pool, 10, 4, random.Random(1))
    assert len(tr) == 10
    for t in tr:
        labels = [o["label"] for o in t["options"]]
        assert len(labels) == 4 and len(set(l.lower() for l in labels)) == 4
        assert t["target"] in t["options"]
    assert all(a["target"] is not b["target"] for a, b in zip(tr, tr[1:]))   # bez powtórki z rzędu


def test_show_trials_need_two_cards():
    assert make_show_trials([{"label": "a"}], 5, 3) == []
    assert len(make_show_trials([{"label": "a"}, {"label": "b"}], 3, 4)[0]["options"]) == 2


def test_minimal_pairs():
    assert len(MINIMAL_PAIRS) >= 10
    pairs = all_pairs([{"contrast": "z – s", "a": {"label": "koza", "emoji": "🐐"}, "b": {"label": "kosa", "emoji": "🌾"}}])
    assert pairs[-1]["custom"]
    tr = make_pair_trials(pairs, 12, random.Random(3))
    assert len(tr) == 12 and all(len(t["options"]) == 2 and t["target"] in t["options"] for t in tr)


def test_fitzgerald_guesses():
    assert fitzgerald.guess_pos("mama", "Ja i ludzie") == "person"
    assert fitzgerald.guess_pos("pić", "Jedzenie i picie") == "verb"
    assert fitzgerald.guess_pos("jabłko", "Jedzenie i picie") == "noun"
    assert fitzgerald.guess_pos("wesoły", "Uczucia") == "adj"
    assert fitzgerald.guess_pos("dziękuję", "Chcę / potrzebuję") == "social"
    assert fitzgerald.guess_pos("chcę", "Chcę / potrzebuję") == "verb"
    assert fitzgerald.pos_of({"label": "mama", "pos": "noun"}, "Ja i ludzie") == "noun"   # ręczne wygrywa
    assert fitzgerald.color("person") == "#FFD43B"


def test_schedule_crud(db):
    kid = db.list_children()[0]["id"]
    sid = db.save_schedule({"child_id": kid, "name": "Rano", "kind": "day",
                            "steps": [{"label": "myć zęby", "emoji": "🪥", "minutes": 2}]})
    assert db.get_schedule(sid)["steps"][0]["minutes"] == 2
    db.save_schedule({"id": sid, "child_id": kid, "name": "Rano 2", "kind": "day", "steps": []})
    assert db.list_schedules(kid)[0]["name"] == "Rano 2"
    db.delete_schedule(sid)
    assert db.list_schedules(kid) == []


def test_child_argument_parsing():
    import main
    assert main.parse_child_arg(["main.py"]) is main.NO_CHILD
    assert main.parse_child_arg(["main.py", "--child"]) is None
    assert main.parse_child_arg(["main.py", "--child=Ola"]) == "Ola"
    assert main.parse_child_arg(["main.py", '--child="Ola Nowak"']) == "Ola Nowak"
    assert main.parse_child_arg(["main.py", "--child", "2"]) == "2"
    assert main.parse_child_arg(["main.py", "--child", "--portable"]) is None
