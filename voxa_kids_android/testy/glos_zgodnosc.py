"""Mikrofon, gry i wywiad: ten sam sztuczny dźwięk i te same odpowiedzi muszą dać to samo co w wersji na Windows.

Użycie: python glos_zgodnosc.py <folder voxa_kids>   (wymaga node i numpy; kod Windows jest tylko czytany)
"""
import importlib
import json
import os
import random
import subprocess
import sys
import tempfile
import types

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "app", "src", "main", "assets")
src = os.path.abspath(sys.argv[1])
sys.dont_write_bytecode = True
os.environ["VOXA_DATA_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, src)


class Any:                                        # zamiast Qt: potrzebna jest tylko logika gier
    def __init__(self, *a, **k):
        pass

    def __getattr__(self, name):
        return Any()

    def __call__(self, *a, **k):
        return Any()


class Widget:
    def __init__(self, *a, **k):
        pass

    def width(self):
        return 800

    def height(self):
        return 500

    def setAttribute(self, *a):
        pass

    def update(self):
        pass


class Point:
    def __init__(self, x=0, y=0):
        self.a, self.b = x, y

    def x(self):
        return self.a

    def y(self):
        return self.b


class QtModule(types.ModuleType):
    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return {"QWidget": Widget, "QPointF": Point, "Qt": Any()}.get(name, Any)


for n in ("PySide6", "PySide6.QtCore", "PySide6.QtGui", "PySide6.QtWidgets"):
    sys.modules[n] = QtModule(n)
pkg = types.ModuleType("voxa.modules.biofeedback")
pkg.__path__ = [os.path.join(src, "voxa", "modules", "biofeedback")]
sys.modules["voxa.modules.biofeedback"] = pkg
sys.modules["voxa.speaker"] = types.ModuleType("voxa.speaker")
sys.modules["voxa.speaker"].abs_media = lambda p: None
B = "voxa.modules.biofeedback."
an, games, extra, breath = (importlib.import_module(B + n) for n in ("analyzer", "games", "games_extra", "games_breath"))
intake = importlib.import_module("voxa.intake")
extra.play_array = lambda x, sr=16000: len(x) / sr

SR, FRAME, rng, rr = 16000, 320, np.random.default_rng(7), random.Random(3)


def sound(kind, s, amp):
    n = int(s * SR)
    t = np.arange(n) / SR
    if kind == "voice":                          # głos: ton z harmonicznymi, czasem płynnie w górę lub w dół
        a, b = rr.choice([(220, 220), (300, 300), (220, 430), (430, 220), (260, 400)])
        ph = 2 * np.pi * np.cumsum(np.linspace(a, b, n)) / SR
        x = np.sin(ph) + .5 * np.sin(2 * ph) + .25 * np.sin(3 * ph)
    elif kind == "hiss":
        x = np.diff(rng.standard_normal(n + 1)) * .7
    elif kind == "blow":
        x = np.convolve(rng.standard_normal(n + 15), np.ones(16) / 4, "valid")[:n]
    else:
        return np.zeros(n)
    return amp * x * np.minimum(1, np.minimum(t, t[::-1]) / .01)


parts = [sound("cisza", 2, 0)]
for _ in range(170):
    kind = rr.choice(["voice", "voice", "hiss", "blow", "blow", "cisza"])
    parts += [sound(kind, rr.choice([.15, .2, .6, 1, 2, 3.2, 4, 5]), rr.choice([.02, .05, .15, .4])),
              sound("cisza", rr.choice([.15, .4, .9, 1.6, 2.8]), 0)]
for amp in (.004, .006, .009):                       # spokojne wydechy dla misia i spokojny głos dla myszki
    for _ in range(5):
        parts += [sound("blow", 3.4, amp), sound("cisza", 1.6, 0)]
    for _ in range(3):
        parts += [sound("voice", 5, amp), sound("cisza", .5, 0)]
wave = np.concatenate(parts)
wave = (wave + 4e-4 * rng.standard_normal(len(wave))).clip(-1, 1).astype(np.float32)
wave = wave[:len(wave) // FRAME * FRAME]
path = os.path.join(tempfile.mkdtemp(), "x.f32")
wave.tofile(path)

SET = {"balloon_goal_s": 3, "frog_leaves": 6, "wake_need_s": 1.5, "snake_need_s": 2.5, "blow_need_s": 2, "mouse_lo": .12,
       "mouse_hi": .6, "mouse_need_s": 3, "parrot_pause_s": .8, "train_need_s": 3, "train_wait_s": 2.5, "train_stations": 4,
       "fog_need_s": 4, "wood_level": 1, "rainbow_span": .35, "sleep_pet": "bear", "breath_pace": "young", "breath_need": 3,
       "breath_loud": .65, "breath_mode": "mouth"}
CLS = {"balloon": games.BalloonGame, "frog": games.FrogGame, "wake": games.WakeGame, "plane": games.PlaneGame,
       "snake": games.SnakeBeeGame, "dandelion": games.DandelionGame, "mouse": extra.MouseGame, "parrot": extra.ParrotGame,
       "train": extra.TrainGame, "fog": extra.FogGame, "woodpecker": extra.WoodpeckerGame, "rainbow": extra.RainbowGame,
       "sleep": breath.SleepPetGame}
A = an.VoiceAnalyzer(10.0, pitch_range=(200.0, 450.0))
A.start_calibration(1.5)


class Mic:
    analyzer = A

    def take_utterance(self, pause):
        return A.take_utterance(pause)

    def clear_capture(self):
        A.clear_capture()


play = {k: c(dict(SET), False, False) for k, c in CLS.items()}
for g in play.values():
    g.ctx = {"mic": Mic(), "child": {"id": 1, "voice_games": 1}}
play["parrot"].setup()
snaps, rewards = [], []
for i in range(0, len(wave), FRAME):
    A.process(wave[i:i + FRAME])
    s = A.snapshot()
    ev = [[e[0]] + [round(float(v), 3) for v in e[2:]] for e in s.events]
    snaps.append([round(float(s.level), 4), bool(s.active), round(float(s.noise_db), 3), round(float(s.f0), 1),
                  round(float(s.pitch), 3), s.kind, ev])
    if not s.calibrating:
        for g in play.values():
            g.tick(s, .02)
    rewards.append([g.rewards for g in play.values()])

answers = []
for _ in range(4000):
    a = {}
    for key, _q, opts, many, _n in intake.QUESTIONS:
        if rr.random() < .7:
            ids = [o[0] for o in opts]
            a[key] = rr.sample(ids, rr.randint(1, min(3, len(ids)))) if many else rr.choice(ids)
    answers.append(a)
plans = [[p, {k: float(v) if isinstance(v, (bool, float, int)) else v for k, v in s.items()}, w]
         for p, s, w in map(intake.recommend, answers)]

js = """
const fs=require('fs'),vm=require('vm'),a=process.argv[1]+'/',inp=JSON.parse(fs.readFileSync(0,'utf8'));
global.window={}; var module=undefined;
for(const f of ['content.js','pismo.js','jezyk.js','wywiad.js','glos.js','gry.js']) vm.runInThisContext(fs.readFileSync(a+f,'utf8'),{filename:f});
const b=fs.readFileSync(inp.wave), w=new Float32Array(b.buffer.slice(b.byteOffset,b.byteOffset+b.length));
Voice.play=x=>x.length/16000;
const A=Voice.Analyzer(10,200,450); A.calibrate(1.5);
const g=inp.games.map(k=>{const x=Games.kinds[k](Object.assign({},Games.DEF,inp.set),false,false);x.W=800;x.H=500;x.mic=A;return x;});
g[inp.games.indexOf('parrot')].setup();
const r=(x,n)=>Math.round(x*10**n)/10**n, snaps=[], rewards=[];
for(let i=0;i<w.length;i+=320){A.process(w.slice(i,i+320));const s=A.snapshot();
  snaps.push([r(s.level,4),s.active,r(s.noise_db,3),r(s.f0,1),r(s.pitch,3),s.kind,s.events.map(e=>e.length>1?[e[0],r(e[1],3)]:[e[0]])]);
  if(!s.calibrating)g.forEach(x=>x.tick(s,.02)); rewards.push(g.map(x=>x.rewards));}
const num=s=>{const o={};for(const k in s)o[k]=typeof s[k]==='string'?s[k]:Number(s[k]);return o;};
process.stdout.write(JSON.stringify({snaps,rewards,plans:inp.answers.map(x=>{const p=Intake.recommend(x);return [p[0],num(p[1]),p[2]];}),
  stats:A.stats,intake:C.intake}));
"""
res = subprocess.run(["node", "-e", js, ASSETS], capture_output=True, text=True, encoding="utf-8",
                     input=json.dumps({"wave": path, "games": list(CLS), "set": SET, "answers": answers}))
if res.returncode:
    sys.exit(res.stderr[-3000:])
got = json.loads(res.stdout)


def near(p, q):
    if isinstance(p, list):
        return len(p) == len(q) and all(near(x, y) for x, y in zip(p, q))
    return abs(p - q) <= .02 if isinstance(p, float) else p == q


n = len(snaps)
ok = sum(near(p, q) for p, q in zip(snaps, got["snaps"]))
bad = next((i for i, (p, q) in enumerate(zip(snaps, got["snaps"])) if not near(p, q)), None)
if bad is not None:
    print("PIERWSZA RÓŻNICA", bad, snaps[bad], got["snaps"][bad])
print(f"dźwięk: {ok}/{n} ramek zgodnych ({n / 50:.0f} s)")
end, jend = rewards[-1], got["rewards"][-1]
fail = ok < n * .999
for i, k in enumerate(CLS):
    late = sum(p[i] != q[i] for p, q in zip(rewards, got["rewards"]))
    print(f"  {k}: nagrody Windows {end[i]}, Android {jend[i]}, ramek z różnicą {late}")
    fail |= abs(end[i] - jend[i]) > 0 or not end[i]
same = sum(p == [q[0], q[1], q[2]] for p, q in zip(plans, got["plans"]))
if same < len(plans):
    i = next(i for i, (p, q) in enumerate(zip(plans, got["plans"])) if p != q)
    print("WYWIAD", answers[i], "\n", plans[i], "\n", got["plans"][i])
print(f"wywiad: {same}/{len(plans)} propozycji zgodnych")
sys.exit(bool(fail or same < len(plans)))
