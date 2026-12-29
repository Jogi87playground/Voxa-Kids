"""Zgodność z wersją na Windows: te same losowania muszą dać te same zadania i te same zmiany poziomu.

Użycie: python zgodnosc.py <folder voxa_kids>   (wymaga node; kod Windows jest tylko czytany)
"""
import json
import os
import subprocess
import sys
import tempfile
import types

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "app", "src", "main", "assets")
src = os.path.abspath(sys.argv[1])
sys.dont_write_bytecode = True
os.environ["VOXA_DATA_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, src)
for m in ("math", "logic", "lifeskills", "reading", "comprehension", "tracing", "stories", "syllables"):
    pkg = types.ModuleType("voxa.modules." + m)
    pkg.__path__ = [os.path.join(src, "voxa", "modules", m)]
    sys.modules["voxa.modules." + m] = pkg

import importlib                                                       # noqa: E402
from voxa import exercise_log, progression as pg                       # noqa: E402
from voxa.db import Database                                           # noqa: E402

D = {k: importlib.import_module(f"voxa.modules.{v}.data") for k, v in
     {"math": "math", "life": "lifeskills", "logic": "logic", "reading": "reading", "tracing": "tracing",
      "comp": "comprehension"}.items()}


class Rng:
    """Ten sam prosty generator co w JS (LCG 32-bit)."""
    def __init__(self, seed):
        self.x = seed

    def random(self):
        self.x = (self.x * 1664525 + 1013904223) & 0xFFFFFFFF
        return self.x / 4294967296

    def _i(self, n):
        return int(self.random() * n)

    def randint(self, a, b):
        return a + self._i(b - a + 1)

    def randrange(self, a, b, step):
        return a + step * self._i(-(-(b - a) // step))

    def choice(self, arr):
        return arr[self._i(len(arr))]

    def shuffle(self, arr):
        for i in range(len(arr) - 1, 0, -1):
            j = self._i(i + 1)
            arr[i], arr[j] = arr[j], arr[i]

    def sample(self, arr, k):
        a = list(arr)
        for i in range(k):
            j = i + self._i(len(a) - i)
            a[i], a[j] = a[j], a[i]
        return a[:k]


pg.mode_label = lambda track, mode: mode      # nazwa do dziennika importuje ekrany Qt, tu zbędna
db = Database(os.path.join(tempfile.mkdtemp(), "t.db"))
db.add_child("T", "asd")
cid = db.list_children()[0]["id"]


def make(track, mode, cfg, seed, level):
    rng = Rng(seed)
    if track != "comp":
        return D[track].make_trials(mode, cfg, rng)
    c = D["comp"]
    if mode == "pairs":
        return [{k: ({"label": v["label"], "emoji": v["emoji"]} if k == "target" else v) for k, v in t.items()}
                for t in c.make_pair_trials(c.all_pairs(), cfg["trials"], rng)]
    pool = [card for cat in db.list_categories() if cat["name"] in c.DEFAULT_CATEGORIES
            for card in db.list_cards(cat["id"], cid, max_level=level)]
    f = lambda x: {"label": x["label"], "emoji": x["emoji"], "level": x["level"]}     # noqa: E731
    return [{"target": f(t["target"]), "options": [f(o) for o in t["options"]]}
            for t in c.make_show_trials(pool, cfg["trials"], cfg["choices"], rng)]


cases = []
for track, d in D.items():
    modes = list(d.MODES) if track != "comp" else ["show", "pairs"]
    for mode in modes:
        for lvl in range(1, 6):
            for k in (2, 3, 4):
                for seed in range(4):
                    cfg = {"level": lvl, "choices": k, "trials": 12}
                    if track == "math":
                        cfg["method"] = "auto" if seed < 2 else list(d.METHOD_META)[(lvl * 3 + k + seed) % 9]
                    if track == "reading":
                        cfg["letters"] = list(d.LETTER_SETS)[(lvl + seed) % 6]
                    cases.append([track, mode, cfg, seed * 7919 + lvl * 31 + k, lvl])

# scenariusze poziomów: [track, mode, krok opiekuna albo None, liczba dobrych z 10]
import random                                                          # noqa: E402
rr = random.Random(5)
PLAYS = [("math", "add"), ("tracing", "words"), ("reading", "find_letter"), ("logic", "grid_sudoku"), ("comp", "show")]
script = []
for _ in range(1500):
    tr, mo = rr.choice(PLAYS)
    kind = rr.random()
    if kind < 0.02:
        script.append(["base", tr, mo, rr.choice(pg.TRACKS[tr].ladders[mo])])
    elif kind < 0.03:
        script.append(["mode", tr, mo, rr.choice(["auto", "auto", "ask", "fixed"])])
    else:
        script.append(["run", tr, mo, rr.choice([10, 10, 9, 9, 8, 8, 6, 4, 2, 0])])

expected = []
for op, tr, mo, val in script:
    t = pg.TRACKS[tr]
    if op == "base":
        saved = db.get_json(f"{t.settings}:{cid}", None)
        if saved is None:                       # Windows porównuje dopiero z zapisanymi ustawieniami
            db.set_json(f"{t.settings}:{cid}", {t.field: t.default})
        pg.base_changed(db, cid, tr, val)
        db.set_json(f"{t.settings}:{cid}", {t.field: val})
    elif op == "mode":
        pg.set_step_mode(db, cid, val)
    else:
        exercise_log.log_run(db, cid, f"{t.runs}:{mo}", 10, val, {t.field: pg.current_step(db, cid, tr, mo)})
        pg.after_run(db, {"id": cid}, tr, mo)
    ev = pg.evaluate(db, cid, tr, mo)
    expected.append([pg.current_step(db, cid, tr, mo), ev["decision"], ev["target"], ev["runs"]])

js = """
const fs=require('fs'),vm=require('vm'),a=process.argv[1]+'/';
const load=f=>vm.runInThisContext(fs.readFileSync(a+f,'utf8'),{filename:f});
var module=undefined; load('content.js');load('pismo.js');load('jezyk.js');load('zadania.js');load('postep.js');
const inp=JSON.parse(fs.readFileSync(0,'utf8'));
const out={trials:inp.cases.map(([tr,mo,cfg,seed,l])=>{let x=seed;
  const rnd=Rnd(()=>{x=(Math.imul(x,1664525)+1013904223)>>>0;return x/4294967296;});return Z.make(tr,mo,cfg,rnd,l);})};
DB.load();const c=DB.addChild('T','asd').id;
out.levels=inp.script.map(([op,tr,mo,v])=>{
  if(op==='base'){const s=DB.settings(c,tr);s[C.tracks[tr].field]=v;DB.saveSettings(c,tr,s);}
  else if(op==='mode')DB.setStepMode(c,v); else DB.finishRun(c,tr,mo,10,v,DB.step(c,tr,mo));
  const e=DB.evaluate(c,tr,mo);return [DB.step(c,tr,mo),e.decision,e.target,e.runs];});
process.stdout.write(JSON.stringify(out));
"""
res = subprocess.run(["node", "-e", js, ASSETS], input=json.dumps({"cases": cases, "script": script}),
                     capture_output=True, text=True, encoding="utf-8")
if res.returncode:
    sys.exit(res.stderr)
got = json.loads(res.stdout)


def norm(x):
    if isinstance(x, dict):
        return {k: norm(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [norm(v) for v in x]
    return round(x, 4) if isinstance(x, float) else x


bad = 0
for case, g in zip(cases, got["trials"]):
    e = norm(json.loads(json.dumps(make(*case))))
    if e != norm(g):
        bad += 1
        if bad <= 6:
            i = next((i for i, (p, q) in enumerate(zip(e, norm(g))) if p != q), -1)
            print("RÓŻNICA", case, "\n  Windows:", str(e[i])[:700], "\n  Android:", str(g[i])[:700] if g else g)
lv = sum(a != b for a, b in zip(expected, got["levels"]))
if lv:
    i = next(i for i, (a, b) in enumerate(zip(expected, got["levels"])) if a != b)
    print("POZIOM", i, script[i], expected[i], got["levels"][i])
print(f"zadania: {len(cases) - bad}/{len(cases)} zestawów zgodnych; poziomy: {len(script) - lv}/{len(script)} kroków zgodnych")
sys.exit(bool(bad or lv))
