
"""Testy odbioru etapu 2 (Majowie w wersji Windows).

Sprawdzają wynik widoczny dla użytkownika, a nie to, że funkcja się wykonała:

* 2A — rysunek liczby Majów (``WorldMethodCanvas._draw_maya``) ma podpisy
  „× {miejsce}” tylko przy wielu piętrach, a szerokość kreski (słupek 5) nie
  wchodzi na podpis (``lrect.width() - 80``),
* 2B — podpowiedź (``explain_trial``) dopisuje trzeci krok z rozkładem na
  piętra: „3. 1 × 20 + 16 × 1 = 20 + 16 = 36”, identycznie jak na Androidzie.

Rysowanie przechwytuje lekki, udawany painter (bez okna i bez GPU).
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
    """Rysuje liczbę Majów przez ``_draw_maya`` i zwraca udawanego paintera.

    Wymaga istniejącego QApplication (fixture ``qapp`` w testach) — bez niego
    konstrukcja QWidget kończy proces kodem 0xC0000409.
    """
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


def _steps(n, *, op="count", a=None, b=0, target=None):
    """Kroki podpowiedzi dla liczby n (przez publiczne ``explain_trial``)."""
    trial = {
        "op": op,
        "method": "maya",
        "a": n if a is None else a,
        "b": b,
        "target": n if target is None else target,
        "expr": "",
        "options": [],
    }
    info = mdata.explain_trial(trial)
    return info["steps"]


# =========================================================================== 2A
# Podpisy pięter na rysunku (Windows)

def test_2a_podpisy_tylko_przy_wielu_pietrach(qapp):
    """Liczby 0..19 to jedno piętro — żadnego podpisu „× ”."""
    for n in (0, 1, 5, 16, 19):
        fp = _draw_maya(n)
        assert _labels(fp) == [], "liczba %d ma jedno piętro, a dostała podpisy: %r" % (n, _labels(fp))


def test_2a_podpisy_dwoch_pieter(qapp):
    """20, 21, 36 i 399 mają dwa piętra: „× 20” i „× 1”."""
    for n in (20, 21, 36, 399):
        fp = _draw_maya(n)
        assert _labels(fp) == ["× 20", "× 1"], "liczba %d: podpisy = %r" % (n, _labels(fp))


def test_2a_podpisy_trzech_pieter(qapp):
    """400 i 401 mają trzy piętra: „× 400”, „× 20”, „× 1”."""
    for n in (400, 401):
        fp = _draw_maya(n)
        assert _labels(fp) == ["× 400", "× 20", "× 1"], "liczba %d: podpisy = %r" % (n, _labels(fp))


def test_2a_podpisy_czterech_pieter(qapp):
    """8000 to cztery piętra — cztery podpisy od najwyższego do jedności."""
    fp = _draw_maya(8000)
    assert _labels(fp) == ["× 8000", "× 400", "× 20", "× 1"], "8000: podpisy = %r" % (_labels(fp),)


def test_2a_podpis_na_pietrze_zerowym_tez_jest(qapp):
    """Piętro z cyfrą 0 (muszelka) nadal dostaje podpis „× {miejsce}”."""
    fp = _draw_maya(20)
    assert _labels(fp) == ["× 20", "× 1"]
    assert "🐚 0" in [txt for _r, txt in fp.texts], "20: brak muszelki na piętrze zerowym"
    fp400 = _draw_maya(400)
    assert _labels(fp400) == ["× 400", "× 20", "× 1"]
    assert [txt for _r, txt in fp400.texts].count("🐚 0") == 2, "400: mają być dwie muszelki"


def test_2a_podpis_w_dokladnym_prostokacie_pietra(qapp):
    """Podpis trafia w prostokąt (lewy górny róg piętra + 2 px w prawo, + 1 px w dół), 36×16."""
    fp = _draw_maya(36)
    pairs = _label_rects(fp)
    assert [txt for txt, _r in pairs] == ["× 20", "× 1"]
    r20 = pairs[0][1]
    r1 = pairs[1][1]
    assert (r20.left(), r20.top(), r20.width(), r20.height()) == (16.0, 30.0, 36.0, 16.0), (
        "prostokąt podpisu „× 20” = %r" % ((r20.left(), r20.top(), r20.width(), r20.height()),)
    )
    assert (r1.left(), r1.top(), r1.width(), r1.height()) == (16.0, 103.0, 36.0, 16.0), (
        "prostokąt podpisu „× 1” = %r" % ((r1.left(), r1.top(), r1.width(), r1.height()),)
    )


def test_2a_podpisy_przy_porownaniu_i_dodawaniu(qapp):
    """Przy porównaniu i dodawaniu podpisy są w każdej kolumnie z liczbą."""
    fp_cmp = _draw_maya(36, op="compare", a=36, b=20, target=36, reveal=True)
    assert _labels(fp_cmp) == ["× 20", "× 1", "× 20", "× 1"], (
        "porównanie 36 i 20: podpisy = %r" % (_labels(fp_cmp),)
    )
    fp_add = _draw_maya(56, op="add", a=36, b=20, target=56, reveal=True)
    assert _labels(fp_add) == ["× 20", "× 1", "× 20", "× 1", "× 20", "× 1"], (
        "dodawanie 36 + 20: podpisy = %r" % (_labels(fp_add),)
    )


def test_2a_kreski_na_pelnej_szerokosci_maja_68(qapp):
    """Na szerokiej planszy kreska ma pełne 68 px (zarówno 1, jak i 2 piętra)."""
    for n in (16, 36):
        fp = _draw_maya(n, w=400)
        widths = _bar_widths(fp)
        assert widths, "liczba %d: brak kresek" % n
        assert all(w == 68.0 for w in widths), "liczba %d: szerokości kresek = %r" % (n, widths)


def test_2a_kreski_przy_dwoch_pietrach_ustepuja_podpisowi(qapp):
    """Przy wielu piętrach kreska jest ograniczona do ``lrect.width() - 80``.

    Dla boxu 160×180: lrect.width() = 160 - 28 = 132 → 132 - 80 = 52.
    """
    fp = _draw_maya(36, w=160)
    widths = _bar_widths(fp)
    assert widths == [52.0, 52.0, 52.0], "36 na szerokości 160: kreski = %r" % (widths,)


def test_2a_kreski_przy_dwoch_pietrach_granica_180(qapp):
    """Granica: przy 180 px ograniczenie (152-80=72) jeszcze nie ścina 68 px."""
    fp = _draw_maya(36, w=180)
    widths = _bar_widths(fp)
    assert widths == [68.0, 68.0, 68.0], "36 na szerokości 180: kreski = %r" % (widths,)


def test_2a_kreski_przy_jednym_pietrze_bez_ograniczenia_podpisem(qapp):
    """Jedno piętro nie ma podpisu, więc kreska nie jest ścinana do ``width - 80``.

    Dla boxu 120×180: lrect.width() = 120 - 28 = 92 → min(68, 92*0.68=62.56) = 62.56.
    """
    fp = _draw_maya(16, w=120)
    widths = _bar_widths(fp)
    assert widths == [62.56, 62.56, 62.56], "16 na szerokości 120: kreski = %r" % (widths,)


def test_2a_kreski_przy_dwoch_pietrach_waska_plansza_120(qapp):
    """Dla 120 px i dwóch pięter: lrect.width() = 92 → 92 - 80 = 12."""
    fp = _draw_maya(36, w=120)
    widths = _bar_widths(fp)
    assert widths == [12.0, 12.0, 12.0], "36 na szerokości 120: kreski = %r" % (widths,)


# =========================================================================== 2B
# Podpowiedź liczy wszystkie piętra (Windows)

def test_2b_36_ma_trzeci_krok_z_rozkładem():
    """36 = 1×20 + 16×1 → krok „3. 1 × 20 + 16 × 1 = 20 + 16 = 36”."""
    steps = _steps(36)
    assert len(steps) == 3, "36: kroki = %r" % (steps,)
    assert steps[2] == "3. 1 × 20 + 16 × 1 = 20 + 16 = 36", "36: krok 3 = %r" % (steps[2],)


def test_2b_36_tekst_identyczny_jak_android():
    """Tekst kroku 3 jest identyczny z wersją Android."""
    steps = _steps(36)
    assert steps[2] == "3. 1 × 20 + 16 × 1 = 20 + 16 = 36"


def test_2b_jedno_pietro_bez_trzeciego_kroku():
    """Liczby 0..19 mają jedno piętro — brak kroku 3."""
    for n in (0, 1, 5, 16, 19):
        steps = _steps(n)
        assert len(steps) == 2, "liczba %d: kroki = %r" % (n, steps)
        assert not any(s.startswith("3.") for s in steps), "liczba %d: nieoczekiwany krok 3" % n


def test_2b_dwa_pietra_20_21_399():
    """20, 21 i 399 mają dwa piętra — krok 3 z rozkładem."""
    assert _steps(20)[2] == "3. 1 × 20 + 0 × 1 = 20 + 0 = 20"
    assert _steps(21)[2] == "3. 1 × 20 + 1 × 1 = 20 + 1 = 21"
    assert _steps(399)[2] == "3. 19 × 20 + 19 × 1 = 380 + 19 = 399"


def test_2b_trzy_pietra_400():
    """400 = 1×400 + 0×20 + 0×1 → krok 3 z trzema piętrami."""
    steps = _steps(400)
    assert len(steps) == 3, "400: kroki = %r" % (steps,)
    assert steps[2] == "3. 1 × 400 + 0 × 20 + 0 × 1 = 400 + 0 + 0 = 400", "400: krok 3 = %r" % (steps[2],)


def test_2b_cztery_pietra_8000():
    """8000 = 1×8000 + 0×400 + 0×20 + 0×1 → krok 3 z czterema piętrami."""
    steps = _steps(8000)
    assert steps[2] == "3. 1 × 8000 + 0 × 400 + 0 × 20 + 0 × 1 = 8000 + 0 + 0 + 0 = 8000", (
        "8000: krok 3 = %r" % (steps[2],)
    )


def test_2b_krok_3_przy_dodawaniu():
    """Przy dodawaniu krok 3 liczy piętra wyniku (ans_num)."""
    steps = _steps(56, op="add", a=36, b=20, target=56)
    assert steps[2] == "3. 2 × 20 + 16 × 1 = 40 + 16 = 56", "36+20: krok 3 = %r" % (steps[2],)


def test_2b_krok_3_przy_porownaniu():
    """Przy porównaniu krok 3 liczy piętra liczby docelowej."""
    steps = _steps(36, op="compare", a=36, b=20, target=36)
    assert steps[2] == "3. 1 × 20 + 16 × 1 = 20 + 16 = 36", "porównanie 36: krok 3 = %r" % (steps[2],)


# =========================================================================== 2B
# maya_levels — wartości skrajne i spójność

def test_2b_maya_levels_36_dwa_pietra():
    levels = mdata.maya_levels(36)
    assert len(levels) == 2
    assert [x["digit"] for x in levels] == [1, 16]
    assert [x["place"] for x in levels] == [20, 1]
    assert sum(x["digit"] * x["place"] for x in levels) == 36


def test_2b_maya_levels_wartosci_brzegowe():
    for n in (0, 19, 20, 400):
        levels = mdata.maya_levels(n)
        assert sum(x["digit"] * x["place"] for x in levels) == n


def test_2b_maya_levels_0_jedno_pietro():
    levels = mdata.maya_levels(0)
    assert len(levels) == 1
    assert levels[0]["digit"] == 0
    assert levels[0]["place"] == 1
    assert levels[0]["zero"] is True


def test_2b_maya_levels_19_jedno_pietro():
    levels = mdata.maya_levels(19)
    assert len(levels) == 1
    assert levels[0]["digit"] == 19
    assert levels[0]["place"] == 1


def test_2b_maya_levels_20_dwa_pietra():
    levels = mdata.maya_levels(20)
    assert len(levels) == 2
    assert [x["digit"] for x in levels] == [1, 0]
    assert [x["place"] for x in levels] == [20, 1]


def test_2b_maya_levels_400_trzy_pietra():
    levels = mdata.maya_levels(400)
    assert len(levels) == 3
    assert [x["digit"] for x in levels] == [1, 0, 0]
    assert [x["place"] for x in levels] == [400, 20, 1]


def test_2b_maya_levels_wartosci_ujemne_i_tekst():
    """Wartości skrajne: ujemna i tekst liczbowy traktowane jak 0.

    ``maya_levels(n: int)`` przyjmuje liczbę; tekst nieliczbowy („abc”) słusznie
    kończy się ``ValueError`` — to nie jest ścieżka programu (a, b, ans_num są liczbami).
    """
    for bad in (-1, -100, "0", "36"):
        levels = mdata.maya_levels(bad)
        if bad == "36":
            assert sum(x["digit"] * x["place"] for x in levels) == 36
            continue
        assert len(levels) == 1
        assert levels[0]["digit"] == 0
        assert levels[0]["place"] == 1
        assert levels[0]["zero"] is True
    with pytest.raises(ValueError):
        mdata.maya_levels("abc")


def test_2b_maya_levels_duza_liczba():
    """Duża liczba: 8000 = 1×8000 + 0×400 + 0×20 + 0×1."""
    levels = mdata.maya_levels(8000)
    assert [x["digit"] for x in levels] == [1, 0, 0, 0]
    assert [x["place"] for x in levels] == [8000, 400, 20, 1]
    assert sum(x["digit"] * x["place"] for x in levels) == 8000


def test_2b_maya_levels_spojnosc_dla_zakresu():
    """Dla każdej liczby 0..500 suma digit×place odtwarza liczbę."""
    for n in range(0, 501):
        levels = mdata.maya_levels(n)
        assert sum(x["digit"] * x["place"] for x in levels) == n, "liczba %d" % n
        assert all(0 <= x["digit"] < 20 for x in levels), "liczba %d: cyfry poza 0..19" % n
        assert all(x["bars"] == x["digit"] // 5 for x in levels), "liczba %d: bars" % n
        assert all(x["dots"] == x["digit"] % 5 for x in levels), "liczba %d: dots" % n
        assert all(x["zero"] == (x["digit"] == 0) for x in levels), "liczba %d: zero" % n
