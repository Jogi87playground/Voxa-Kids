
"""Testy rysunku liczb Majów w widżecie matematyki (``WorldMethodCanvas._draw_maya``).

Sprawdzają to, co widzi dziecko na ekranie, a nie to, że funkcja się wykonała:

* podpis „× {miejsce}” pojawia się TYLKO przy liczbach wielopiętrowych (≥ 20),
  po jednym na każde piętro, w kolejności od najwyższego do jedności,
* podpis jest rysowany w prostokącie (lewy górny róg piętra + 2 px w prawo, + 1 px w dół),
* szerokość kreski (słupek 5) nie wchodzi na podpis: przy wielu piętrach jest ograniczona
  do ``lrect.width() - 80``, a przy jednym piętrze zostaje ``min(68, lrect.width() * 0.68)``.

Rysowanie przechwytuje lekki, udawany painter (bez okna i bez GPU) — zapisuje każde
wywołanie ``drawText`` i ``drawRoundedRect`` razem z geometrią, więc widać dokładnie,
jaki napis i w jakim prostokącie trafia na planszę.
"""
import pytest
from PySide6.QtCore import QRectF

from voxa.modules.math import data as mdata
from voxa.modules.math.widgets import WorldMethodCanvas


class _FakePainter:
    """Udawany QPainter: zapisuje napisy i prostokąty zamiast malować."""

    def __init__(self):
        self.texts = []      # (rect_or_point, tekst)
        self.rects = []      # QRectF z drawRoundedRect
        self.ellipses = []
        self.lines = []

    def setFont(self, _font):
        pass

    def setPen(self, *_args):
        pass

    def setBrush(self, *_args):
        pass

    def drawText(self, *args):
        # Przeciążenia: drawText(QRectF, flags, tekst) albo drawText(QPointF, tekst)
        if len(args) == 3:
            self.texts.append((args[0], args[2]))
        elif len(args) == 2:
            self.texts.append((args[0], args[1]))

    def drawRoundedRect(self, *args):
        self.rects.append(args[0])

    def drawLine(self, *args):
        self.lines.append(args)

    def drawEllipse(self, *args):
        self.ellipses.append(args)


def _draw_maya(n, *, op="count", a=None, b=0, target=None, reveal=False, w=400, h=180):
    """Rysuje liczbę Majów przez ``_draw_maya`` i zwraca udawanego paintera."""
    canvas = WorldMethodCanvas()
    trial = {
        "op": op,
        "method": "maya",
        "a": n if a is None else a,
        "b": b,
        "target": n if target is None else target,
        "expr": "",
        "options": [],
    }
    trial["info"] = mdata.explain_trial(trial)
    vis = trial["info"]["visual"]
    canvas.trial = trial
    canvas.reveal_answer = reveal
    fp = _FakePainter()
    canvas._draw_maya(fp, QRectF(0, 0, w, h), vis)
    return fp


def _labels(fp):
    """Napisy-podpisy pięter: zaczynają się od „× ”."""
    return [txt for _rect, txt in fp.texts if txt.startswith("× ")]


def _label_rects(fp):
    """Pary (tekst, prostokąt) dla podpisów pięter."""
    return [(txt, rect) for rect, txt in fp.texts if txt.startswith("× ")]


def _bar_widths(fp):
    """Szerokości słupków (kresek 5) — prostokąty o wysokości 8.0."""
    return [r.width() for r in fp.rects if isinstance(r, QRectF) and r.height() == 8.0]


# --------------------------------------------------------------------------- 1. Podpisy pięter
def test_podpisy_tylko_przy_wielu_pietrach():
    """Liczby 0..19 to jedno piętro — żadnego podpisu „× ”."""
    for n in (0, 1, 5, 16, 19):
        fp = _draw_maya(n)
        assert _labels(fp) == [], "liczba %d ma jedno piętro, a dostała podpisy: %r" % (n, _labels(fp))


def test_podpisy_dwoch_pieter_20_21_36_399():
    """20, 21, 36 i 399 mają dwa piętra: „× 20” i „× 1”."""
    for n in (20, 21, 36, 399):
        fp = _draw_maya(n)
        assert _labels(fp) == ["× 20", "× 1"], "liczba %d: podpisy = %r" % (n, _labels(fp))


def test_podpisy_trzech_pieter_400_401():
    """400 i 401 mają trzy piętra: „× 400”, „× 20”, „× 1”."""
    for n in (400, 401):
        fp = _draw_maya(n)
        assert _labels(fp) == ["× 400", "× 20", "× 1"], "liczba %d: podpisy = %r" % (n, _labels(fp))


def test_podpisy_czterech_pieter_8000():
    """8000 to cztery piętra — cztery podpisy od najwyższego do jedności."""
    fp = _draw_maya(8000)
    assert _labels(fp) == ["× 8000", "× 400", "× 20", "× 1"], "8000: podpisy = %r" % (_labels(fp),)


def test_podpis_na_pietrze_zerowym_tez_jest():
    """Piętro z cyfrą 0 (muszelka) nadal dostaje podpis „× {miejsce}”."""
    # 20 = 1×20 + 0×1 → drugie piętro jest zerowe, ale podpis „× 1” musi być
    fp = _draw_maya(20)
    assert _labels(fp) == ["× 20", "× 1"]
    assert "🐚 0" in [txt for _r, txt in fp.texts], "20: brak muszelki na piętrze zerowym"
    # 400 = 1×400 + 0×20 + 0×1 → dwa piętra zerowe, oba z podpisem
    fp400 = _draw_maya(400)
    assert _labels(fp400) == ["× 400", "× 20", "× 1"]
    assert [txt for _r, txt in fp400.texts].count("🐚 0") == 2, "400: mają być dwie muszelki"


def test_podpis_w_dokladnym_prostokacie_pietra():
    """Podpis trafia w prostokąt (lewy górny róg piętra + 2 px w prawo, + 1 px w dół), 36×16."""
    fp = _draw_maya(36)
    pairs = _label_rects(fp)
    assert [txt for txt, _r in pairs] == ["× 20", "× 1"]
    # Dla 36 (2 piętra, box 400×180): piętro 0 ma lrect.top()=29, piętro 1 ma lrect.top()=102
    r20 = pairs[0][1]
    r1 = pairs[1][1]
    assert (r20.left(), r20.top(), r20.width(), r20.height()) == (16.0, 30.0, 36.0, 16.0), (
        "prostokąt podpisu „× 20” = %r" % ((r20.left(), r20.top(), r20.width(), r20.height()),)
    )
    assert (r1.left(), r1.top(), r1.width(), r1.height()) == (16.0, 103.0, 36.0, 16.0), (
        "prostokąt podpisu „× 1” = %r" % ((r1.left(), r1.top(), r1.width(), r1.height()),)
    )


def test_podpisy_przy_porownaniu_i_dodawaniu():
    """Przy porównaniu i dodawaniu podpisy są w każdej kolumnie z liczbą."""
    fp_cmp = _draw_maya(36, op="compare", a=36, b=20, target=36, reveal=True)
    assert _labels(fp_cmp) == ["× 20", "× 1", "× 20", "× 1"], (
        "porównanie 36 i 20: podpisy = %r" % (_labels(fp_cmp),)
    )
    fp_add = _draw_maya(56, op="add", a=36, b=20, target=56, reveal=True)
    assert _labels(fp_add) == ["× 20", "× 1", "× 20", "× 1", "× 20", "× 1"], (
        "dodawanie 36 + 20: podpisy = %r" % (_labels(fp_add),)
    )


# --------------------------------------------------------------------------- 2. Szerokość kresek
def test_kreski_na_pelnej_szerokosci_maja_68():
    """Na szerokiej planszy kreska ma pełne 68 px (zarówno 1, jak i 2 piętra)."""
    for n in (16, 36):
        fp = _draw_maya(n, w=400)
        widths = _bar_widths(fp)
        assert widths, "liczba %d: brak kresek" % n
        assert all(w == 68.0 for w in widths), "liczba %d: szerokości kresek = %r" % (n, widths)


def test_kreski_przy_dwoch_pietrach_ustepuja_podpisowi():
    """Przy wielu piętrach kreska jest ograniczona do ``lrect.width() - 80``.

    Dla boxu 160×180: lrect.width() = 160 - 28 = 132 → 132 - 80 = 52.
    """
    fp = _draw_maya(36, w=160)
    widths = _bar_widths(fp)
    assert widths == [52.0, 52.0, 52.0], "36 na szerokości 160: kreski = %r" % (widths,)


def test_kreski_przy_dwoch_pietrach_granica_180():
    """Granica: przy 180 px ograniczenie (152-80=72) jeszcze nie ścina 68 px."""
    fp = _draw_maya(36, w=180)
    widths = _bar_widths(fp)
    assert widths == [68.0, 68.0, 68.0], "36 na szerokości 180: kreski = %r" % (widths,)


def test_kreski_przy_jednym_pietrze_bez_ograniczenia_podpisem():
    """Jedno piętro nie ma podpisu, więc kreska nie jest ścinana do ``width - 80``.

    Dla boxu 120×180: lrect.width() = 120 - 28 = 92 → min(68, 92*0.68=62.56) = 62.56.
    """
    fp = _draw_maya(16, w=120)
    widths = _bar_widths(fp)
    assert widths == [62.56, 62.56, 62.56], "16 na szerokości 120: kreski = %r" % (widths,)


def test_kreski_przy_dwoch_pietrach_waska_plansza_120():
    """Dla 120 px i dwóch pięter: lrect.width() = 92 → 92 - 80 = 12."""
    fp = _draw_maya(36, w=120)
    widths = _bar_widths(fp)
    assert widths == [12.0, 12.0, 12.0], "36 na szerokości 120: kreski = %r" % (widths,)
