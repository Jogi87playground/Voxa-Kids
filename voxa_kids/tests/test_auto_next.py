"""Przycisk ⏩ / ⏸ w ćwiczeniach: przy ⏸ następne zadanie dopiero po „Dalej ▶”."""
import importlib
import random

import pytest
from test_restart_pace_v1 import FakeSp, _wait

SCREENS = [("math", "MathScreen", "add"), ("math", "MathScreen", "soroban_lab"), ("logic", "LogicScreen", "patterns"), ("lifeskills", "LifeSkillsScreen", "day_parts"),
           ("reading", "ReadingScreen", "words"), ("comprehension", "ComprehensionScreen", "show"), ("tracing", "TracingScreen", "lines")]


def _open(db, qapp, mod, cls, mode, **child):
    m = importlib.import_module("voxa.modules.%s.screen" % mod)
    kl = getattr(m, cls, None) or next(v for k, v in vars(m).items() if k.endswith("Screen"))
    cid = db.add_child("Ola", "wspomagajacy")
    db.update_child(cid, pace="fast", **child)
    s = kl(db, FakeSp())
    s.resize(1100, 760)
    s.show()
    s.start(cid, mode, rng=random.Random(3))
    qapp.processEvents()
    assert s.trials
    return s, cid


def _dobrze(s, mod):
    if mod == "tracing":
        s._on_traced()
    elif mod == "comprehension":
        t = s.trials[s.idx]["target"]["label"]
        tl = next(x for x in s.tiles if x.card["label"] == t)
        s._tap(tl.card, tl)
    else:
        s._correct("tak")


@pytest.mark.parametrize("mod,cls,mode", SCREENS)
def test_pauza_czeka_na_dalej(db, qapp, mod, cls, mode):
    s, cid = _open(db, qapp, mod, cls, mode)
    a = s._wait.auto
    assert a.toggle.text() == "⏩" and a.button.isHidden()
    _dobrze(s, mod)
    assert _wait(qapp, lambda: s.idx == 1)                       # ⏩ jak dawniej
    a.toggle.click()
    assert a.toggle.text() == "⏸" and db.get_child(cid)["auto_next"] == 0
    _dobrze(s, mod)
    assert not _wait(qapp, lambda: s.idx == 2, timeout=1.2)
    assert a.button.isVisible() and s.b_again.isHidden() and s.b_restart.isHidden()
    a.button.click()
    assert s.idx == 2 and a.button.isHidden() and s.b_again.isVisible() and s.b_restart.isVisible()
    _dobrze(s, mod)
    s.stop()                                                     # wyjście w trakcie czekania
    assert a.button.isHidden() and not a.waiting
    s.start(cid, mode, rng=random.Random(3))
    assert a.toggle.text() == "⏸" and s.idx == 0 and s.b_again.isVisible()
    s.stop()
    s.close()


def test_wybor_jest_osobny_dla_dziecka_i_stara_baza_ma_automat(db):
    a, b = db.add_child("A", "asd"), db.add_child("B", "asd")
    db.update_child(a, auto_next=0)
    assert db.get_child(a)["auto_next"] == 0 and db.get_child(b)["auto_next"] == 1
    db.apply_profile(a, "spokojny")
    assert db.get_child(a)["auto_next"] == 0


def test_cala_runda_przy_pauzie_konczy_sie_wygrana(db, qapp):
    s, _cid = _open(db, qapp, "logic", "LogicScreen", "patterns", auto_next=0)
    for _ in range(len(s.trials)):
        _dobrze(s, "logic")
        s._wait.auto.button.click()
    assert s.idx == len(s.trials) and "Wygrana" in s.prompt.text() and s.b_restart.isVisible()
    s.stop()
    s.close()


@pytest.mark.parametrize("metoda,krokow", [("singapore", 1), ("maya", 2)])
def test_pierwsza_pomylka_nie_zdradza_wyniku(db, qapp, metoda, krokow):
    s, cid = _open(db, qapp, "math", "MathScreen", "add")
    db.set_json("math:%d" % cid, {"level": 1, "method": metoda})
    s.start(cid, "add", rng=random.Random(3))
    t = s.trials[0]
    kroki = t["info"]["steps"]
    assert len(kroki) == krokow
    assert s.steps_lbl.text() == (kroki[0] if krokow > 1 else "")
    zly = next(b for b in s.buttons if b.property("value") != t["target"])
    s._choose(zly.property("value"), zly)
    assert s.steps_lbl.text() == "💡 " + (kroki[0] if krokow > 1 else "👀")
    s._choose(zly.property("value"), zly)
    assert s.steps_lbl.text() == "💡 " + " ".join(kroki)
    s.stop()
    s.close()
