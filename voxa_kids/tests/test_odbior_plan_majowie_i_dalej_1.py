"""Testy odbioru etapu 1 (Majowie w wersji Android).

Sprawdzają wynik widoczny dla użytkownika, a nie to, że funkcja się wykonała:
- 1A: rysunek liczby Majów ma podpisy „× 20” / „× 1” tylko przy wielu piętrach,
- 1B: lista kroków podpowiedzi ma trzeci krok z rozkładem na piętra,
- 1C: pierwsza pomyłka pokazuje tylko zasadę, druga całe wyjaśnienie.

Kod JS jest uruchamiany w Node z minimalnym udawanym płótnem, które zapisuje
wywołania fillText — dzięki temu widzimy dokładnie, jakie napisy trafiają na ekran.
"""
import json
import os
import shutil
import subprocess

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(_HERE)
if not os.path.isdir(os.path.join(ROOT, "voxa_kids_android")):
    ROOT = os.path.dirname(ROOT)
ASSETS = os.path.join(ROOT, "voxa_kids_android", "app", "src", "main", "assets")

NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(NODE is None, reason="brak node w PATH")


def _run_node(script, timeout=30):
    """Uruchamia skrypt Node i zwraca (kod, stdout, stderr)."""
    proc = subprocess.run(
        [NODE, "-e", script],
        cwd=ASSETS,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=timeout,
    )
    return proc.returncode, proc.stdout, proc.stderr


def _node_json(script):
    code, out, err = _run_node(script)
    assert code == 0, "node zakończył się błędem:\nSTDOUT:\n%s\nSTDERR:\n%s" % (out, err)
    return json.loads(out)


# --------------------------------------------------------------------------- 1A
# Rysunek liczby Majów: Draw.method(p, w, h, t, pal, low, rev) woła mayaPic.
# Udawane płótno zapisuje każdy napis z pozycją i rozmiarem czcionki.

_HARNESS_DRAW = r"""
const fs = require("fs");
const vm = require("vm");

function makeCtx() {
  const texts = [];
  const ctx = {
    texts: texts,
    fillStyle: "", strokeStyle: "", lineWidth: 1, font: "", textAlign: "", textBaseline: "",
    lineCap: "", lineJoin: "",
    beginPath() {}, moveTo() {}, lineTo() {}, arcTo() {}, closePath() {}, ellipse() {},
    quadraticCurveTo() {}, fill() {}, stroke() {}, setLineDash() {}, clearRect() {},
    setTransform() {}, measureText(s) { return { width: String(s).length * 8 }; },
    fillText(s, x, y) { texts.push({ s: String(s), x: x, y: y, font: ctx.font, align: ctx.textAlign }); }
  };
  return ctx;
}

const sandbox = {
  console: console,
  Math: Math, JSON: JSON, String: String, Number: Number, Array: Array, Object: Object,
  RegExp: RegExp, Date: Date, parseInt: parseInt, parseFloat: parseFloat, isNaN: isNaN,
  document: { documentElement: { lang: "" }, createElement() { return { style: {}, getContext() { return makeCtx(); }, addEventListener() {}, setAttribute() {}, appendChild() {} }; } },
  window: { devicePixelRatio: 1 },
  navigator: { languages: ["pl"], language: "pl" },
  localStorage: { getItem() { return null; }, setItem() {} },
};
sandbox.globalThis = sandbox;
vm.createContext(sandbox);

for (const f of ["content.js", "jezyk.js", "zadania.js", "rysunki.js"]) {
  vm.runInContext(fs.readFileSync(f, "utf8"), sandbox, { filename: f });
}

function drawMaya(n, rev) {
  const ctx = makeCtx();
  const p = sandbox.Paint(ctx);
  const pal = { bg: "#fff", tile: "#eee", tile_border: "#ccc", text: "#000", accent: "#f00" };
  const t = { method: "maya", op: "count", a: n, b: 0, target: n, expr: "", options: [] };
  t.info = sandbox.Z.explain(t);
  sandbox.Draw.method(p, 440, 200, t, pal, false, !!rev);
  return ctx.texts;
}

const out = {};
for (const n of [0, 1, 5, 16, 19, 20, 21, 36, 399, 400, 401, 8000]) {
  out[String(n)] = drawMaya(n, false);
}
process.stdout.write(JSON.stringify(out));
"""


def _maya_texts():
    return _node_json(_HARNESS_DRAW)


def _labels(texts):
    """Napisy-podpisy pięter: zaczynają się od „× ”."""
    return [t["s"] for t in texts if t["s"].startswith("× ")]


def test_1a_36_ma_podpisy_20_i_1():
    texts = _maya_texts()["36"]
    labels = _labels(texts)
    assert labels == ["× 20", "× 1"], "liczba 36: podpisy pięter = %r" % (labels,)


def test_1a_16_nie_ma_podpisow():
    texts = _maya_texts()["16"]
    assert _labels(texts) == [], "liczba 16 nie powinna mieć podpisów pięter"


def test_1a_granica_19_bez_podpisow_20_z_podpisem():
    data = _maya_texts()
    assert _labels(data["19"]) == [], "19 to jedno piętro — bez podpisów"
    assert _labels(data["20"]) == ["× 20", "× 1"], "20 to dwa piętra — podpisy obu"


def test_1a_granica_399_400_401():
    data = _maya_texts()
    assert _labels(data["399"]) == ["× 20", "× 1"], "399: dwa piętra"
    assert _labels(data["400"]) == ["× 400", "× 20", "× 1"], "400: trzy piętra"
    assert _labels(data["401"]) == ["× 400", "× 20", "× 1"], "401: trzy piętra"


def test_1a_zero_i_jednocyfrowe_bez_podpisow():
    data = _maya_texts()
    for n in ("0", "1", "5"):
        assert _labels(data[n]) == [], "liczba %s nie powinna mieć podpisów pięter" % n


def test_1a_podpis_nie_wchodzi_na_kreski():
    """Kreski (prostokąty słupków) muszą kończyć się przed podpisem „× 20”."""
    script = r"""
const fs = require("fs");
const vm = require("vm");
function makeCtx() {
  const texts = [];
  const ctx = {
    texts: texts,
    fillStyle: "", strokeStyle: "", lineWidth: 1, font: "", textAlign: "", textBaseline: "",
    lineCap: "", lineJoin: "",
    beginPath() {}, moveTo() {}, lineTo() {}, arcTo() {}, closePath() {}, ellipse() {},
    quadraticCurveTo() {}, fill() {}, stroke() {}, setLineDash() {}, clearRect() {},
    setTransform() {}, measureText(s) { return { width: String(s).length * 8 }; },
    fillText(s, x, y) { texts.push({ s: String(s), x: x, y: y, font: ctx.font, align: ctx.textAlign }); }
  };
  return ctx;
}
const sandbox = {
  console: console, Math: Math, JSON: JSON, String: String, Number: Number, Array: Array,
  Object: Object, RegExp: RegExp, Date: Date, parseInt: parseInt, parseFloat: parseFloat, isNaN: isNaN,
  document: { documentElement: { lang: "" }, createElement() { return { style: {}, getContext() { return makeCtx(); }, addEventListener() {}, setAttribute() {}, appendChild() {} }; } },
  window: { devicePixelRatio: 1 }, navigator: { languages: ["pl"], language: "pl" },
  localStorage: { getItem() { return null; }, setItem() {} },
};
sandbox.globalThis = sandbox;
vm.createContext(sandbox);
for (const f of ["content.js", "jezyk.js", "zadania.js", "rysunki.js"]) {
  vm.runInContext(fs.readFileSync(f, "utf8"), sandbox, { filename: f });
}
const ctx = makeCtx();
const p = sandbox.Paint(ctx);
const rects = [];
const origRect = p.rect;
p.rect = function (x, y, w, h, r, fill, stroke, lw) { rects.push({ x: x, y: y, w: w, h: h }); return origRect.apply(p, arguments); };
const pal = { bg: "#fff", tile: "#eee", tile_border: "#ccc", text: "#000", accent: "#f00" };
const t = { method: "maya", op: "count", a: 36, b: 0, target: 36, expr: "", options: [] };
t.info = sandbox.Z.explain(t);
sandbox.Draw.method(p, 440, 200, t, pal, false, false);
process.stdout.write(JSON.stringify({ rects: rects, texts: ctx.texts }));
"""
    data = _node_json(script)
    labels = [t for t in data["texts"] if t["s"].startswith("× ")]
    assert labels, "brak podpisów pięter dla 36"
    label_x = min(t["x"] for t in labels)
    bars = [r for r in data["rects"] if r["h"] <= 12 and r["w"] > 20]
    assert bars, "brak słupków w rysunku 36"
    for b in bars:
        assert b["x"] >= label_x + 34, (
            "słupek wchodzi na podpis: bar.x=%.1f, podpis kończy się na %.1f" % (b["x"], label_x + 34)
        )


# --------------------------------------------------------------------------- 1B
# Kroki podpowiedzi: Z.explain(t) → t.info.steps

_HARNESS_STEPS = r"""
const fs = require("fs");
const vm = require("vm");
const sandbox = {
  console: console, Math: Math, JSON: JSON, String: String, Number: Number, Array: Array,
  Object: Object, RegExp: RegExp, Date: Date, parseInt: parseInt, parseFloat: parseFloat, isNaN: isNaN,
  document: { documentElement: { lang: "" }, createElement() { return { style: {}, getContext() { return {}; }, addEventListener() {}, setAttribute() {}, appendChild() {} }; } },
  window: { devicePixelRatio: 1 }, navigator: { languages: ["pl"], language: "pl" },
  localStorage: { getItem() { return null; }, setItem() {} },
};
sandbox.globalThis = sandbox;
vm.createContext(sandbox);
for (const f of ["content.js", "jezyk.js", "zadania.js"]) {
  vm.runInContext(fs.readFileSync(f, "utf8"), sandbox, { filename: f });
}
function stepsFor(target) {
  const t = { op: "add", mode: "math", a: target - 1, b: 1, target: target, expr: "", method: "maya", options: [] };
  t.info = sandbox.Z.explain(t);
  return t.info.steps;
}
const out = {};
for (const n of [0, 1, 16, 19, 20, 21, 36, 399, 400, 401]) out[String(n)] = stepsFor(n);
process.stdout.write(JSON.stringify(out));
"""


def _steps():
    return _node_json(_HARNESS_STEPS)


def test_1b_36_ma_trzeci_krok_z_rozkładem():
    steps = _steps()["36"]
    assert len(steps) == 3, "dla 36 mają być 3 kroki, jest %d: %r" % (len(steps), steps)
    assert steps[2] == "3. 1 × 20 + 16 × 1 = 20 + 16 = 36", "krok 3 = %r" % (steps[2],)


def test_1b_16_ma_nadal_dwa_kroki():
    steps = _steps()["16"]
    assert len(steps) == 2, "dla 16 mają być 2 kroki, jest %d: %r" % (len(steps), steps)


def test_1b_granica_19_dwa_kroki_20_trzy_kroki():
    data = _steps()
    assert len(data["19"]) == 2, "19: jedno piętro → 2 kroki"
    assert len(data["20"]) == 3, "20: dwa piętra → 3 kroki"
    assert data["20"][2] == "3. 1 × 20 + 0 × 1 = 20 + 0 = 20", "krok 3 dla 20 = %r" % (data["20"][2],)


def test_1b_399_400_401():
    data = _steps()
    assert data["399"][2] == "3. 19 × 20 + 19 × 1 = 380 + 19 = 399", "399: %r" % (data["399"][2],)
    assert data["400"][2] == "3. 1 × 400 + 0 × 20 + 0 × 1 = 400 + 0 + 0 = 400", "400: %r" % (data["400"][2],)
    assert data["401"][2] == "3. 1 × 400 + 0 × 20 + 1 × 1 = 400 + 0 + 1 = 401", "401: %r" % (data["401"][2],)


def test_1b_zero_i_jednocyfrowe_dwa_kroki():
    data = _steps()
    for n in ("0", "1"):
        assert len(data[n]) == 2, "liczba %s: jedno piętro → 2 kroki" % n


def test_1b_krok_3_bez_znakow_do_tlumaczenia():
    """Krok 3 to same cyfry i znaki — nie może zawierać polskich słów."""
    steps = _steps()["36"]
    assert not any(ch.isalpha() for ch in steps[2]), (
        "krok 3 zawiera litery (wymagałby tłumaczenia): %r" % (steps[2],)
    )


# --------------------------------------------------------------------------- 1C
# Pierwsza pomyłka: Tasks.math.onWrong(E, t, n)

_HARNESS_WRONG = r"""
const fs = require("fs");
const vm = require("vm");
const sandbox = {
  console: console, Math: Math, JSON: JSON, String: String, Number: Number, Array: Array,
  Object: Object, RegExp: RegExp, Date: Date, parseInt: parseInt, parseFloat: parseFloat, isNaN: isNaN,
  document: { documentElement: { lang: "" }, createElement() { return { style: {}, getContext() { return {}; }, addEventListener() {}, setAttribute() {}, appendChild() {} }; } },
  window: { devicePixelRatio: 1 }, navigator: { languages: ["pl"], language: "pl" },
  localStorage: { getItem() { return null; }, setItem() {} },
};
sandbox.globalThis = sandbox;
vm.createContext(sandbox);
for (const f of ["content.js", "jezyk.js", "zadania.js", "cwiczenia.js"]) {
  vm.runInContext(fs.readFileSync(f, "utf8"), sandbox, { filename: f });
}
const t = { op: "add", mode: "math", a: 35, b: 1, target: 36, expr: "", method: "maya", options: [] };
t.info = sandbox.Z.explain(t);
function wrong(n) {
  const E = { reveal: false, showBoard() {}, mathBoard: { redraw() {} } };
  const msg = sandbox.Tasks.math.onWrong(E, t, n);
  return { msg: msg, reveal: E.reveal };
}
process.stdout.write(JSON.stringify({ first: wrong(1), second: wrong(2), third: wrong(3), steps: t.info.steps }));
"""


def _wrong():
    return _node_json(_HARNESS_WRONG)


def test_1c_pierwsza_pomylka_tylko_krok_1():
    data = _wrong()
    first = data["first"]
    assert first["reveal"] is False, "po pierwszej pomyłce nie wolno zdradzać wyniku"
    assert first["msg"] == "💡 " + data["steps"][0], (
        "pierwsza pomyłka ma pokazać tylko krok 1, jest: %r" % (first["msg"],)
    )
    assert "36" not in first["msg"], "pierwsza pomyłka zdradza wynik: %r" % (first["msg"],)


def test_1c_druga_pomylka_pelne_wyjasnienie():
    data = _wrong()
    second = data["second"]
    assert second["reveal"] is True, "po drugiej pomyłce trzeba pokazać planszę z wynikiem"
    assert second["msg"] == "💡 " + " ".join(data["steps"]), (
        "druga pomyłka ma pokazać wszystkie kroki, jest: %r" % (second["msg"],)
    )
    assert "36" in second["msg"], "druga pomyłka powinna zawierać wynik"


def test_1c_trzecia_pomylka_jak_druga():
    data = _wrong()
    assert data["third"]["msg"] == data["second"]["msg"]
    assert data["third"]["reveal"] is True


def test_1c_znaki_specjalne_sa_uciekane():
    """Krok z <b> lub cudzysłowem nie może wejść do HTML bez ucieczki."""
    script = r"""
const fs = require("fs");
const vm = require("vm");
const sandbox = {
  console: console, Math: Math, JSON: JSON, String: String, Number: Number, Array: Array,
  Object: Object, RegExp: RegExp, Date: Date, parseInt: parseInt, parseFloat: parseFloat, isNaN: isNaN,
  document: { documentElement: { lang: "" }, createElement() { return { style: {}, getContext() { return {}; }, addEventListener() {}, setAttribute() {}, appendChild() {} }; } },
  window: { devicePixelRatio: 1 }, navigator: { languages: ["pl"], language: "pl" },
  localStorage: { getItem() { return null; }, setItem() {} },
};
sandbox.globalThis = sandbox;
vm.createContext(sandbox);
for (const f of ["content.js", "jezyk.js", "zadania.js", "cwiczenia.js"]) {
  vm.runInContext(fs.readFileSync(f, "utf8"), sandbox, { filename: f });
}
const t = { op: "add", mode: "math", a: 1, b: 1, target: 2, expr: "", method: "maya", options: [],
  info: { steps: ['1. <b>zły</b> "cytat"', '2. drugi'] } };
function wrong(n) {
  const E = { reveal: false, showBoard() {}, mathBoard: { redraw() {} } };
  return sandbox.Tasks.math.onWrong(E, t, n);
}
process.stdout.write(JSON.stringify({ first: wrong(1), second: wrong(2) }));
"""
    data = _node_json(script)
    assert "<b>" not in data["first"], "pierwsza pomyłka nie ucieka <b>: %r" % (data["first"],)
    assert "&lt;b&gt;" in data["first"], "pierwsza pomyłka powinna uciekać <b>: %r" % (data["first"],)
    assert "<b>" not in data["second"], "druga pomyłka nie ucieka <b>: %r" % (data["second"],)
    assert "&lt;b&gt;" in data["second"]
    assert "&quot;cytat&quot;" in data["second"], "cudzysłów powinien być ucieczony: %r" % (data["second"],)


def test_1c_liczydlo_nie_zmienione():
    """Podpowiedź liczydła (sor.showHint) ma nadal pełne kroki po pierwszej pomyłce."""
    src = open(os.path.join(ASSETS, "cwiczenia.js"), encoding="utf-8").read()
    assert 'E.wrong({ keep: true, hint: "💡 " + esc(t.info.steps.join(" ")) })' in src, (
        "podpowiedź liczydła została zmieniona — miała zostać bez zmian"
    )
