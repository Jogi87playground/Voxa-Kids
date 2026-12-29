"""Test pięter systemu dwudziestkowego Majów (maya_levels)."""
from voxa.modules.math import data as mdata


def test_maya_levels_36_dwa_pietra():
    levels = mdata.maya_levels(36)
    assert len(levels) == 2
    assert [x["digit"] for x in levels] == [1, 16]
    assert [x["place"] for x in levels] == [20, 1]
    assert sum(x["digit"] * x["place"] for x in levels) == 36


def test_maya_levels_wartosci_brzegowe():
    for n in (0, 19, 20, 400):
        levels = mdata.maya_levels(n)
        assert sum(x["digit"] * x["place"] for x in levels) == n


def test_maya_levels_0_jedno_pietro():
    levels = mdata.maya_levels(0)
    assert len(levels) == 1
    assert levels[0]["digit"] == 0
    assert levels[0]["place"] == 1
    assert levels[0]["zero"] is True


def test_maya_levels_19_jedno_pietro():
    levels = mdata.maya_levels(19)
    assert len(levels) == 1
    assert levels[0]["digit"] == 19
    assert levels[0]["place"] == 1


def test_maya_levels_20_dwa_pietra():
    levels = mdata.maya_levels(20)
    assert len(levels) == 2
    assert [x["digit"] for x in levels] == [1, 0]
    assert [x["place"] for x in levels] == [20, 1]


def test_maya_levels_400_trzy_pietra():
    levels = mdata.maya_levels(400)
    assert len(levels) == 3
    assert [x["digit"] for x in levels] == [1, 0, 0]
    assert [x["place"] for x in levels] == [400, 20, 1]
