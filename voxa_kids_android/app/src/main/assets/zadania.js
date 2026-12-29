/* Generatory zadań: wierne przeniesienie plików data.py z wersji na Windows.
   Zgodność sprawdza testy/zgodnosc.py (to samo losowanie w Pythonie i tutaj = te same zadania). */
var Rnd = function (random) {
  var r = { random: random };
  r.randint = function (a, b) { return a + Math.floor(random() * (b - a + 1)); };
  r.randrange = function (a, b, step) { return a + step * Math.floor(random() * Math.ceil((b - a) / step)); };
  r.choice = function (arr) { return arr[Math.floor(random() * arr.length)]; };
  r.shuffle = function (arr) {
    for (var i = arr.length - 1; i > 0; i--) {
      var j = Math.floor(random() * (i + 1)), t = arr[i]; arr[i] = arr[j]; arr[j] = t;
    }
  };
  r.sample = function (arr, k) {
    var a = arr.slice();
    for (var i = 0; i < k; i++) {
      var j = i + Math.floor(random() * (a.length - i)), t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a.slice(0, k);
  };
  return r;
};

var Z = (function () {
  function div(a, b) { return Math.floor(a / b); }
  function range(a, b) { var o = []; for (var i = a; i < b; i++) o.push(i); return o; }
  function clamp(x, lo, hi) { return Math.max(lo, Math.min(hi, x)); }
  function same(a, b) { return JSON.stringify(a) === JSON.stringify(b); }
  function uniq(a) { return a.filter(function (x, i) { return a.indexOf(x) === i; }); }
  function digits(n) { return String(Math.max(0, n)).split("").map(Number); }
  function sum(a) { return a.reduce(function (x, y) { return x + y; }, 0); }

  // ------------------------------------------------------------ matematyka: metody świata
  function sorobanDigits(n, minRods) {
    var s = String(Math.max(0, n));
    while (s.length < (minRods || 2)) s = "0" + s;
    return s.split("").map(function (ch, i) {
      var d = Number(ch);
      return { place: String(Math.pow(10, s.length - 1 - i)), digit: d, heaven: d >= 5, earth: d % 5 };
    });
  }
  function chisanbop(n) {
    var rem = n % 100, tens = div(rem, 10), ones = rem % 10;
    return { value: n, hundreds: div(n, 100), tens: tens, ones: ones, left_thumb: tens >= 5,
      left_fingers: tens % 5, right_thumb: ones >= 5, right_fingers: ones % 5 };
  }
  function maya(n) {
    if (n <= 0) return [{ place: 1, digit: 0, bars: 0, dots: 0, zero: true }];
    var out = [], place = 1;
    while (n > 0) {
      var d = n % 20;
      out.push({ place: place, digit: d, bars: div(d, 5), dots: d % 5, zero: d === 0 });
      n = div(n, 20); place *= 20;
    }
    return out.reverse();
  }
  function jumps(a, b) {                       // skoki od b w górę do a: [start, cel, skok]
    if (a <= b) return [];
    var out = [], cur = b;
    if (cur % 10 !== 0) {
      var next = (div(cur, 10) + 1) * 10;
      if (next <= a) { out.push([cur, next, next - cur]); cur = next; }
    }
    var ten = div(a, 10) * 10;
    if (cur < ten) { out.push([cur, ten, ten - cur]); cur = ten; }
    if (cur < a) out.push([cur, a, a - cur]);
    return out;
  }
  function singapore(op, a, b) {
    var ans, need, toTen;
    if (op === "add") {
      ans = a + b;
      if (a < 10 && b < 10 && ans > 10) {
        need = 10 - a;
        return { kind: "make10", a: a, b: b, need: need, rest: b - need, ans: ans };
      }
      if (ans <= 20) return { kind: "tenframe", a: a, b: b, ans: ans };
      return { kind: "bar", op: "add", part1: a, part2: b, whole: ans,
        tens_sum: (div(a, 10) + div(b, 10)) * 10, ones_sum: a % 10 + b % 10 };
    }
    if (op === "sub") {
      ans = Math.max(0, a - b);
      if (10 < a && a < 20 && b > a - 10) {
        toTen = a - 10;
        return { kind: "back10", a: a, b: b, to_ten: toTen, rest: b - toTen, ans: ans };
      }
      return { kind: "bar", op: "sub", part1: ans, part2: b, whole: a };
    }
    if (op === "bonds") {
      ans = Math.max(0, b - a);
      return { kind: b <= 20 ? "tenframe" : "bar", op: "bonds", part1: a, part2: ans, whole: b, a: a, b: ans, ans: ans };
    }
    return { kind: "tenframe", a: a, b: b, ans: a };
  }
  function lineClusters(a, b) {
    var da = digits(a), db = digits(b), zones = range(0, da.length + db.length - 1).map(function () { return 0; });
    var cells = [];
    da.forEach(function (x, i) {
      db.forEach(function (y, j) {
        zones[i + j] += x * y;
        cells.push({ i: i, j: j, da: x, db: y, dots: x * y, zone: i + j });
      });
    });
    var fin = zones.slice(), carries = zones.map(function () { return 0; });
    for (var z = fin.length - 1; z > 0; z--) {
      if (fin[z] >= 10) { var c = div(fin[z], 10); carries[z] = c; fin[z] %= 10; fin[z - 1] += c; }
    }
    return { da: da, db: db, raw_zones: zones, final_zones: fin, carries: carries, cells: cells, product: a * b };
  }
  function gelosia(a, b) {
    var da = digits(a), db = digits(b), diag = range(0, da.length + db.length).map(function () { return 0; });
    var grid = db.map(function (y, r) {
      return da.map(function (x, c) {
        var p = x * y;
        diag[r + c] += div(p, 10); diag[r + c + 1] += p % 10;
        return { tens: div(p, 10), ones: p % 10, prod: p };
      });
    });
    return { da: da, db: db, grid: grid, diag_raw: diag, product: a * b };
  }
  function peasant(op, a, b) {
    var rows = [];
    if (op === "mul") {
      if (a <= 0 || b <= 0) return [];
      for (var l = a, r = b; l >= 1; l = div(l, 2), r *= 2) rows.push({ left: l, right: r, keep: l % 2 === 1 });
      return rows;
    }
    if (b <= 0 || a < b) return [];
    for (var m = 1, v = b; v <= a; m *= 2, v *= 2) rows.push({ mult: m, val: v, keep: false });
    var rem = a;
    for (var i = rows.length - 1; i >= 0; i--) if (rows[i].val <= rem) { rows[i].keep = true; rem -= rows[i].val; }
    return rows;
  }
  function chunks(a, b) {
    if (b <= 0 || a < b) return [];
    var rem = a, out = [], friendly = [100, 50, 20, 10, 5, 2, 1];
    while (rem >= b) {
      var m = friendly.filter(function (f) { return f * b <= rem; })[0];
      out.push({ from: rem, mult: m, sub: m * b, left: rem - m * b });
      rem -= m * b;
    }
    return out;
  }
  function resolveMethod(op, level, chosen, i) {
    if (chosen && chosen !== "auto") {
      var ops = C.math.meta[chosen] ? C.math.meta[chosen].ops : [];
      if (ops.indexOf(op) >= 0) return chosen;
    }
    function cyc(a) { return a[i % a.length]; }
    if (op === "soroban_lab") return "soroban";
    if (op === "count") return cyc(level >= 2 ? ["singapore", "soroban", "maya", "chisanbop"] : ["singapore", "maya", "soroban"]);
    if (op === "compare") return cyc(["singapore", "maya"]);
    if (op === "bonds") return level <= 3 || i % 2 === 0 ? "singapore" : "austrian";
    if (op === "add") return cyc(level <= 2 ? ["singapore", "soroban", "maya", "chisanbop"] : ["singapore", "soroban", "chisanbop", "maya"]);
    if (op === "sub") return cyc(level >= 2 ? ["austrian", "singapore", "soroban", "maya"] : ["singapore", "maya", "austrian"]);
    if (op === "mul") return cyc(level <= 2 ? ["japanese_lines", "peasant"] : ["japanese_lines", "gelosia", "peasant"]);
    if (op === "div") return level <= 2 || i % 2 === 0 ? "dutch_chunks" : "peasant";
    return "singapore";
  }
  function explain(t) {
    var op = t.op, m = t.method, a = t.a, b = t.b, ans = typeof t.target === "number" ? t.target : 0;
    var meta = C.math.meta[m], full = C.math.methods[m][0], cut = full.indexOf("–");
    var title = meta.flag + " " + meta.country + " · " + (cut >= 0 ? full.slice(cut + 1) : full).trim();
    var steps = [], vis = { method: m, op: op, a: a, b: b, ans: ans };
    if (m === "soroban") {
      var rods = Math.max(a, b, ans) < 100 ? 2 : 3;
      vis.rods_a = sorobanDigits(a, rods);
      vis.rods_b = sorobanDigits(b, vis.rods_a.length);
      vis.rods_ans = sorobanDigits(ans, rods);
      var parts = [];
      vis.rods_ans.forEach(function (r) {
        if (r.digit === 0 && vis.rods_ans.length > 1 && r.place !== "1") return;
        parts.push(r.heaven && r.earth ? tl("rząd {0}: 1 niebo (5) + {1} ziemia ({1}) = {2}", r.place, r.earth, r.digit)
          : r.heaven ? tl("rząd {0}: 1 koralik nieba = 5", r.place) : tl("rząd {0}: {1} koraliki ziemi = {2}", r.place, r.earth, r.digit));
      });
      if (op === "add" || op === "sub")
        steps.push(tl("1. Najpierw ustawiamy na prętach liczbę {0}, a potem wykonujemy {1} {2}.", a, op === "add" ? "+" : "−", b));
      steps.push(tl("2. Układ koralików wyniku ({0}): {1}.", ans, parts.join("; ")));
    } else if (m === "chisanbop") {
      var h = chisanbop(ans);
      vis.hand_a = chisanbop(a); vis.hand_b = chisanbop(b); vis.hand_ans = h;
      steps.push(tl("1. Prawa dłoń to jedności (kciuk = 5, palce po 1), lewa dłoń to dziesiątki (kciuk = 50, palce po 10)."));
      steps.push(tl("2. Liczba {0} na dłoniach: {1}lewa [{2}×10], prawa [{3}×1].", ans, h.hundreds ? h.hundreds + "×100 + " : "",
        (h.left_thumb ? tl("kciuk") + " (50) + " : "") + h.left_fingers, (h.right_thumb ? tl("kciuk") + " (5) + " : "") + h.right_fingers));
    } else if (m === "maya") {
      vis.maya_a = maya(a); vis.maya_b = maya(b); vis.maya_ans = maya(ans);
      var low = vis.maya_ans[vis.maya_ans.length - 1];
      steps.push(tl("1. U Majów kropka ● to 1, pozioma kreska ▬ to 5, a muszelka 🐚 to 0."));
      steps.push(tl("2. Każde 5 kropek łączymy w 1 kreskę! W rzędzie jedności wyniku ({0}): ", ans) +
        (low.zero ? "🐚 (0)" : tl("{0}×▬ (po 5) i {1}×● (po 1).", low.bars, low.dots)));
      if (vis.maya_ans.length > 1)
        steps.push("3. " + vis.maya_ans.map(function (l) { return l.digit + " × " + l.place; }).join(" + ") + " = " +
          vis.maya_ans.map(function (l) { return l.digit * l.place; }).join(" + ") + " = " + ans);
    } else if (m === "austrian") {
      var lo = op === "bonds" ? a : b, hi = op === "bonds" ? b : a, js = jumps(hi, lo);
      vis.jumps = js; vis.low_n = lo; vis.high_n = hi;
      steps.push(tl("1. Pytamy jak w sklepie: ile trzeba DODAĆ do {0}, żeby dojść do {1}?", lo, hi));
      steps.push(js.length
        ? tl("2. Skaczemy po kolei: {0}. Razem dodaliśmy: {1} = {2}!", js.map(function (j) { return tl("z {0} do {1} (+{2})", j[0], j[1], j[2]); }).join(tl(", potem ")),
          js.map(function (j) { return j[2]; }).join(" + "), hi - lo)
        : tl("2. Obie liczby są równe ({0}), więc różnica wynosi 0.", lo));
    } else if (m === "japanese_lines") {
      var cl = vis.clusters = lineClusters(a, b);
      steps.push(tl("1. Rysujemy ukośne linie dla cyfr liczby {0} ({1}) oraz przecinające je linie dla {2} ({3}).", a, cl.da.join(", "), b, cl.db.join(", ")));
      steps.push(tl("2. Liczymy kropki na skrzyżowaniach w strefach od lewej do prawej: [{0}] → wynik {1}!", cl.raw_zones.join(" | "), cl.product));
    } else if (m === "gelosia") {
      vis.gelosia = gelosia(a, b);
      steps.push(tl("1. Wpisujemy cyfry {0} nad kolumnami i cyfry {1} obok wierszy siatki z przekątnymi.", a, b));
      steps.push(tl("2. W każdym polu mnożymy pojedyncze cyfry (dziesiątki w górnym trójkącie, jedności w dolnym) i dodajemy po ukośnych pasach → {0}!", a * b));
    } else if (m === "peasant") {
      var rows = vis.peasant = peasant(op === "mul" ? "mul" : "div", a, b), kept = rows.filter(function (r) { return r.keep; });
      if (op === "mul") {
        steps.push(tl("1. Lewą kolumnę ({0}) dzielimy na pół (bez reszty), a prawą ({1}) podwajamy.", a, b));
        steps.push(tl("2. Skreślamy wiersze z parzystą liczbą po lewej i dodajemy pozostałe z prawej: {0} = {1}!",
          kept.map(function (r) { return r.right; }).join(" + "), a * b));
      } else {
        steps.push(tl("1. Podwajamy dzielnik {0}: 1×={0}, 2×={1}, 4×={2}… tak jak egipscy skrybowie.", b, 2 * b, 4 * b));
        steps.push(tl("2. Składamy liczbę {0} z tych kawałków ({1} = {0}), więc wynik to {2} = {3}!", a, kept.map(function (r) { return r.val; }).join(" + "),
          kept.map(function (r) { return r.mult; }).join(" + "), ans));
      }
    } else if (m === "dutch_chunks") {
      var ch = vis.chunks = chunks(a, b);
      if (a <= 20 && b <= 5) {
        steps.push(tl("1. Rozdzielamy po równo {0} elementów na {1} talerzyki.", a, b));
        steps.push(tl("2. Na każdym talerzyku leży dokładnie {0} (bo {1} × {0} = {2}).", ans, b, a));
      } else {
        steps.push(tl("1. Odkrawamy od {0} wygodne wielokrotności liczby {1}: {2}.", a, b, ch.map(function (c) {
          return c.from + " − " + c.sub + " (" + c.mult + "×" + b + ") = " + c.left; }).join("; ")));
        steps.push(tl("2. Dodajemy odkrojone kawałki: {0} = {1}!", ch.map(function (c) { return c.mult; }).join(" + "), ans));
      }
    } else {
      var sg = vis.singapore = singapore(op, a, b);
      if (sg.kind === "make10") {
        steps.push(tl("1. Dopełniamy {0} do pełnej dziesiątki: {0} + {1} = 10.", a, sg.need));
        steps.push(tl("2. Z liczby {0} zostało jeszcze {1}, więc 10 + {1} = {2}!", b, sg.rest, sg.ans));
      } else if (sg.kind === "back10") {
        steps.push(tl("1. Cofamy się z {0} do 10: {0} − {1} = 10.", a, sg.to_ten));
        steps.push(tl("2. Odejmujemy pozostałe {0}: 10 − {0} = {1}!", sg.rest, sg.ans));
      } else if (sg.kind === "bar") {
        if (op === "add") {
          steps.push(tl("1. Model paskowy: łączymy część {0} i część {1} w jeden pasek całości.", a, b));
          steps.push(tl("2. Dziesiątki i jedności razem: {0} + {1} = {2}.", sg.tens_sum, sg.ones_sum, ans));
        } else {
          steps.push(tl("1. Cały pasek ma długość {0}, a znana część ma {1}.", sg.whole, op === "sub" ? b : a));
          steps.push(tl("2. Brakująca część paska to {0}.", ans));
        }
      } else if (op === "count") {
        steps.push(tl("1. Układamy elementy w ramce piątkami (górny rząd 5, dolny rząd 5)."));
        steps.push(tl("2. Łatwo policzyć wzrokiem: razem jest {0}.", ans));
      } else if (op === "compare") {
        steps.push(tl("1. Porównujemy paski: po lewej {0}, po prawej {1} → {2}.", a, b,
          a > b ? tl("więcej po lewej (>)") : a < b ? tl("więcej po prawej (<)") : tl("po równo (=)")));
      } else steps.push(tl("1. Na ramce dziesiątkowej widzimy obie części działania → wynik to {0}.", ans));
    }
    return { method: m, title: title, culture: meta.culture, steps: steps, visual: vis };
  }

  // ------------------------------------------------------------ matematyka: zadania
  function numChoices(rng, target, lo, hi, k) {
    lo = Math.max(0, Math.min(lo, target));
    hi = Math.max(hi, target + k + 2);
    var near = range(Math.max(0, target - 5), target + 6).filter(function (x) { return x !== target && lo <= x && x <= hi; });
    var far = range(lo, hi + 1).filter(function (x) { return x !== target && near.indexOf(x) < 0; });
    rng.shuffle(near); rng.shuffle(far);
    var pool = near.concat(far), opts = pool.slice(0, Math.max(1, Math.min(k - 1, pool.length))).concat([target]);
    rng.shuffle(opts);
    return opts;
  }
  function genAdd(rng, l) {
    var a, b;
    if (l === 1) { a = rng.randint(1, 4); b = rng.randint(1, 5 - a); }
    else if (l === 2) { a = rng.randint(1, 8); b = rng.randint(1, 10 - a); }
    else if (l === 3) { a = rng.randint(5, 12); b = rng.randint(3, 20 - a); }
    else if (l === 4) { a = rng.randint(12, 58); b = rng.randint(11, 99 - a); }
    else { a = rng.randint(45, 165); b = rng.randint(28, 150); }
    return [a, b, a + b];
  }
  function genSub(rng, l) {
    var a, b;
    if (l === 1) { a = rng.randint(2, 5); b = rng.randint(1, a - 1); }
    else if (l === 2) { a = rng.randint(3, 10); b = rng.randint(1, a - 1); }
    else if (l === 3) {
      a = rng.randint(11, 20);
      var lo = Math.max(2, a - 10);
      b = rng.randint(lo, Math.max(lo, Math.min(12, a - 2)));
    } else if (l === 4) { a = rng.randint(31, 98); b = rng.randint(12, a - 8); }
    else { a = rng.choice([100, 100, 120, 150, 200, rng.randint(101, 240)]); b = rng.randint(24, a - 13); }
    return [a, b, a - b];
  }
  function genMul(rng, l, method) {
    var a, b, lines = method === "japanese_lines";
    if (l === 1) { a = rng.randint(1, 3); b = rng.randint(1, 2); }
    else if (l === 2) { a = rng.randint(2, 5); b = 2; }
    else if (l === 3) { a = rng.choice([2, 3, 4, 5, 10]); b = rng.randint(2, 6); }
    else if (l === 4) {
      if (lines) { a = rng.choice([11, 12, 13, 14, 21, 22, 23]); b = rng.choice([11, 12, 13, 21]); }
      else { a = rng.randint(3, 10); b = rng.randint(3, 10); }
    } else if (lines) { a = rng.choice([12, 13, 14, 21, 22, 23, 31, 32]); b = rng.choice([12, 13, 14, 21, 22, 23, 31]); }
    else { a = rng.randint(12, 28); b = rng.randint(11, 24); }
    return [a, b, a * b];
  }
  function genDiv(rng, l) {
    var b, q;
    if (l === 1) { b = 2; q = rng.randint(1, 2); }
    else if (l === 2) { b = rng.choice([2, 3, 5]); q = rng.randint(1, div(10, b)); }
    else if (l === 3) { b = rng.choice([2, 3, 4, 5]); q = rng.randint(2, 6); }
    else if (l === 4) { b = rng.randint(3, 9); q = rng.randint(3, 10); }
    else { b = rng.choice([4, 6, 7, 8, 9, 12]); q = rng.randint(11, 24); }
    return [b * q, b, q];
  }
  function storyTrial(rng, level, k, chosen, i) {
    var ops = level <= 1 ? ["add", "sub"] : ["add", "sub", "mul", "div"], op = ops[i % ops.length];
    var method = resolveMethod(op, level, chosen, i), g, sym, text;
    if (op === "add") g = genAdd(rng, Math.min(level, 4));
    else if (op === "sub") g = genSub(rng, Math.min(level, 4));
    else if (op === "mul") g = genMul(rng, Math.min(level, 3), method);
    else g = genDiv(rng, Math.min(level, 3));
    var a = g[0], b = g[1], ans = g[2], emo = rng.choice(C.math.items)[1];
    if (op === "add") { sym = "+"; text = tl("Na stole leżą {0} {2}, a obok dokładamy jeszcze {1} {2}. Ile jest razem?", a, b, emo); }
    else if (op === "sub") { sym = "−"; text = tl("W koszyku było {0} {2}. Zabieramy {1} {2}. Ile zostało w koszyku?", a, b, emo); }
    else if (op === "mul") { sym = "×"; text = tl("Mamy {0} pudełka, a w każdym pudełku po {1} {2}. Ile jest wszystkich razem?", a, b, emo); }
    else { sym = "÷"; text = tl("Rozdziel po równo {0} {2} na {1} talerzyki. Ile będzie na każdym talerzyku?", a, b, emo); }
    return { op: op, mode: "story", a: a, b: b, target: ans, emoji: emo, story: text,
      expr: a + " " + sym + " " + b + " = ?", method: method, options: numChoices(rng, ans, 0, Math.max(10, ans + 8), k) };
  }
  function math(mode, cfg, rng) {
    var level = clamp(cfg.level || 2, 1, 5), k = clamp(cfg.choices || 3, 2, 4), n = clamp(cfg.trials || 8, 1, 30);
    var tour = [["count", "maya"], ["add", "singapore"], ["add", "soroban"], ["add", "chisanbop"], ["sub", "austrian"],
      ["mul", "japanese_lines"], ["mul", "gelosia"], ["mul", "peasant"], ["div", "dutch_chunks"]];
    var out = [], last = null, items = C.math.items;
    for (var i = 0; i < n; i++) {
      var cur = mode, chosen = cfg.method || "auto", t;
      if (mode === "world_tour") { cur = tour[i % tour.length][0]; chosen = tour[i % tour.length][1]; }
      for (var att = 0; att < 8; att++) {
        var a, b, g, m, hi;
        if (cur === "count") {
          hi = [5, 10, 20, 50, 99][level - 1];
          a = rng.randint(level <= 2 ? 1 : level === 3 ? 6 : 12, hi);
          t = { op: "count", mode: mode, a: a, b: 0, target: a, emoji: items[i % items.length][1], expr: "?",
            method: resolveMethod("count", level, chosen, i), options: numChoices(rng, a, 0, hi + 2, k) };
        } else if (cur === "compare") {
          hi = [5, 10, 20, 60, 150][level - 1];
          if (i % 3 === 2) a = b = rng.randint(1, hi);
          else { a = rng.randint(1, hi); b = rng.choice(range(1, hi + 1).filter(function (x) { return x !== a; })); }
          t = { op: "compare", mode: mode, a: a, b: b, target: a > b ? ">" : a < b ? "<" : "=", emoji: items[i % items.length][1],
            expr: a + "   ?   " + b, method: resolveMethod("compare", level, chosen, i), options: [">", "=", "<"] };
        } else if (cur === "bonds") {
          hi = [5, 10, 20, 100, 100][level - 1];
          a = level === 4 && i % 2 === 0 ? rng.randrange(5, hi, 5) : rng.randint(1, hi - 1);
          t = { op: "bonds", mode: mode, a: a, b: hi, target: hi - a, expr: a + " + ? = " + hi,
            method: resolveMethod("bonds", level, chosen, i), options: numChoices(rng, hi - a, 0, hi, k) };
        } else if (cur === "add" || cur === "sub" || cur === "mul" || cur === "div") {
          var lv = cur === "mul" && mode === "world_tour" && chosen === "gelosia" ? Math.max(level, 3) : level;
          m = resolveMethod(cur, lv, chosen, i);
          g = cur === "add" ? genAdd(rng, lv) : cur === "sub" ? genSub(rng, lv) : cur === "mul" ? genMul(rng, lv, m) : genDiv(rng, lv);
          var top = { add: Math.max(10, g[2] + 10), sub: Math.max(10, g[0]), mul: Math.max(12, g[2] + 12), div: Math.max(10, g[2] + 6) }[cur];
          t = { op: cur, mode: mode, a: g[0], b: g[1], target: g[2],
            expr: g[0] + " " + { add: "+", sub: "−", mul: "×", div: "÷" }[cur] + " " + g[1] + " = ?",
            method: m, options: numChoices(rng, g[2], cur === "div" ? 1 : 0, top, k) };
        } else if (cur === "soroban_lab") {
          b = 0;
          if (level === 1) a = rng.randint(1, 5);
          else if (level === 2) a = rng.randint(1, 9);
          else if (level === 3) { a = rng.randint(3, 12); b = rng.randint(2, 19 - a); }
          else if (level === 4) a = rng.randint(15, 99);
          else { a = rng.randint(25, 140); b = rng.randint(15, 120); }
          t = { op: "soroban_lab", mode: mode, a: a, b: b, target: a + b, expr: b ? a + " + " + b + " = ?" : String(a),
            method: "soroban", rods: a + b >= 100 || level >= 5 ? 3 : 2 };
        } else t = storyTrial(rng, level, k, chosen, i);
        var sig = [t.op, t.a, t.b, t.target].join("|");
        if (sig !== last) { last = sig; break; }
      }
      t.info = explain(t);
      out.push(t);
    }
    return out;
  }

  // ------------------------------------------------------------ zegar i sklepik
  function fmtTime(h, m) { return h + ":" + (m < 10 ? "0" : "") + m; }
  function timeChoices(rng, target, level, k) {
    var th = Number(target.split(":")[0]);
    var mins = level <= 2 ? [0] : level === 3 ? [0, 30] : [0, 15, 30, 45], hours = level <= 3 ? range(1, 13) : range(7, 21);
    var c = [];
    hours.forEach(function (h) { mins.forEach(function (m) { var s = fmtTime(h, m); if (s !== target) c.push(s); }); });
    function isNear(s) { return Math.abs(Number(s.split(":")[0]) - th) <= 2; }
    var near = c.filter(isNear), far = c.filter(function (s) { return !isNear(s); });
    rng.shuffle(near); rng.shuffle(far);
    var opts = near.concat(far).slice(0, Math.max(1, k - 1)).concat([target]);
    rng.shuffle(opts);
    return opts;
  }
  function moneyChoices(rng, target, k) {
    var near = range(Math.max(1, target - 5), target + 6).filter(function (x) { return x !== target; });
    var far = range(1, Math.max(12, target + 15)).filter(function (x) { return x !== target && near.indexOf(x) < 0; });
    rng.shuffle(near); rng.shuffle(far);
    var nums = near.concat(far).slice(0, Math.max(1, k - 1)).concat([target]);
    rng.shuffle(nums);
    return nums.map(function (v) { return v + " z\u0142"; });
  }
  function coinsFor(amount, denoms, rng) {
    var rem = Math.max(1, amount), out = [], avail = denoms.slice().sort(function (a, b) { return b - a; });
    while (rem > 0) {
      var valid = avail.filter(function (d) { return d <= rem; });
      if (!valid.length) { out.push(1); rem -= 1; continue; }
      var pick = out.length >= 4 || valid.length === 1 ? valid[0] : rng.choice(valid.slice(0, 2));
      out.push(pick); rem -= pick;
    }
    return out.sort(function (a, b) { return b - a; });
  }
  function real(d) { var no = C.life.missing || []; return d.filter(function (x) { return no.indexOf(x) < 0; }); }   // np. nie ma banknotu 20 rubli
  function life(mode, cfg, rng) {
    var level = clamp(cfg.level || 1, 1, 5), k = clamp(cfg.choices || 3, 2, 4), n = clamp(cfg.trials || 6, 1, 25);
    var D = C.life, out = [], i, h, m, t;
    if (mode === "day_parts") {
      var scenes = [];
      D.dayParts.forEach(function (p) { p[2].forEach(function (it) { scenes.push([p[0], p[1], it[0], it[1]]); }); });
      rng.shuffle(scenes);
      var kk = level === 1 ? 2 : k;
      for (i = 0; i < n; i++) {
        var sc = scenes[i % scenes.length];
        var others = D.dayParts.filter(function (p) { return p[0] !== sc[0]; });
        rng.shuffle(others);
        var opts = others.slice(0, kk - 1).map(function (p) { return { value: p[0], label: p[1] }; }).concat([{ value: sc[0], label: sc[1] }]);
        rng.shuffle(opts);
        out.push({ mode: mode, target: sc[0], target_label: sc[1], scene: sc[2], emoji: sc[3], options: opts });
      }
    } else if (mode === "clock_read" || mode === "clock_set") {
      var mins = level <= 2 ? [0] : level === 3 ? [0, 30] : [0, 15, 30, 45];
      var hours = level === 1 ? [3, 6, 9, 12, 1, 2, 4, 8] : level <= 3 ? range(1, 13) : range(7, 20), last = "";
      for (i = 0; i < n; i++) {
        h = rng.choice(hours); m = rng.choice(mins);
        if (h + "|" + m === last) h = h % 12 + 1;
        last = h + "|" + m;
        if (level === 5 && mode === "clock_read") {
          var d = rng.choice([[1, 0], [2, 0], [0, 30], [1, 30]]);
          var tot = (h * 60 + m + d[0] * 60 + d[1]) % 1440, ah = div(tot, 60) || 12, am = tot % 60;
          t = fmtTime(ah, am);
          out.push({ mode: mode, h: h, m: m, ans_h: ah, ans_m: am, target: t,
            delta_text: d[1] === 0 ? d[0] + " godz." : d[0] === 0 ? d[1] + " min" : d[0] + " godz. " + d[1] + " min",
            options: timeChoices(rng, t, level, k) });
        } else {
          t = fmtTime(h, m);
          out.push({ mode: mode, h: h, m: m, ans_h: h, ans_m: m, target: t, delta_text: "", options: timeChoices(rng, t, level, k) });
        }
      }
    } else if (mode === "coins_know") {
      for (i = 0; i < n; i++) {
        var val, coins;
        if (level === 1) { val = rng.choice(real([1, 2, 5])); coins = [val]; }
        else {
          var rg = { 2: [2, 5], 3: [4, 15], 4: [8, 28], 5: [18, 75] }[level];
          val = rng.randint(rg[0], rg[1]);
          coins = coinsFor(val, real(level === 2 ? [1, 2] : [1, 2, 5, 10, 20, 50].slice(0, level + 1)), rng);
        }
        out.push({ mode: mode, coins: coins, amount: val, target: val + " z\u0142", options: moneyChoices(rng, val, k) });
      }
    } else if (mode === "shop_pay") {
      var maxP = [5, 5, 15, 28, 68][level - 1], minP = [1, 2, 4, 7, 15][level - 1];
      for (i = 0; i < n; i++) {
        var p = D.products[i % D.products.length];
        var price = level === 1 ? rng.choice(real([1, 2, 5]))
          : rng.randint(Math.max(minP, Math.min(p[2], maxP)), Math.max(minP, Math.min(p[3], maxP)));
        out.push({ mode: mode, product: p[0], emoji: p[1], target: price, denoms: real(D.denoms[level]) });
      }
    } else {
      var pool = [[[1, 2], [2, 5], [3, 5], [4, 5]], [[1, 5], [2, 5], [3, 5], [4, 5], [2, 4]],
        [[4, 10], [6, 10], [7, 10], [8, 10], [12, 15]], [[11, 20], [13, 20], [14, 20], [16, 20], [7, 20]],
        [[23, 50], [34, 50], [37, 50], [62, 100], [74, 100], [48, 100]]][level - 1];
      rng.shuffle(pool);
      for (i = 0; i < n; i++) {
        var pr = pool[i % pool.length].slice();
        if (!real([pr[1]]).length) { pr[0] += 50 - pr[1]; pr[1] = 50; }
        var pd = D.products[i % D.products.length], ch = pr[1] - pr[0];
        out.push({ mode: mode, product: pd[0], emoji: pd[1], price: pr[0], paid: pr[1], change: ch, jumps: jumps(pr[1], pr[0]),
          target: ch + " z\u0142", options: moneyChoices(rng, ch, k) });
      }
    }
    return out;
  }

  // ------------------------------------------------------------ szeregi i logika
  function logic(mode, cfg, rng) {
    var level = clamp(cfg.level || 1, 1, 5), k = level === 1 ? 2 : clamp(cfg.choices || 3, 2, 4), n = clamp(cfg.trials || 6, 1, 25);
    var D = C.logic, out = [], i, opts, pool;
    function both(t) { return { value: t[0], label: t[0] + "\n" + t[1] }; }
    if (mode === "patterns") {
      for (i = 0; i < n; i++) {
        var tk = rng.sample(D.tokens, 4), A = tk[0], B = tk[1], Cc = tk[2], seq, ans;
        if (level === 1) { seq = [A, B, A, B, A]; ans = B; }
        else if (level === 2) { if (i % 2 === 0) { seq = [A, A, B, A, A]; ans = B; } else { seq = [A, B, Cc, A, B]; ans = Cc; } }
        else if (level === 3) { seq = i % 2 === 0 ? [A, B, B, A, B] : [A, B, Cc, A, B, Cc, A]; ans = B; }
        else if (level === 4) { seq = [A, B, Cc, B, A, B, Cc]; ans = B; }
        else if (i % 2 === 0) {
          opts = ["●●", "●●●●●", "●"].slice(0, k - 1).concat(["●●●●"]);
          rng.shuffle(opts);
          out.push({ mode: mode, sequence: ["●", "●●", "●●●"], target: "●●●●", target_word: "4",
            options: opts.map(function (o) { return { value: o, label: o }; }) });
          continue;
        } else { seq = [A, B, B, Cc, Cc, A, B]; ans = B; }
        opts = tk.filter(function (t) { return t[0] !== ans[0]; }).slice(0, Math.max(1, k - 1)).concat([ans]);
        rng.shuffle(opts);
        out.push({ mode: mode, sequence: seq.map(function (s) { return s[0]; }), target: ans[0], target_word: ans[1],
          options: opts.map(function (o) { return { value: o[0], label: level >= 3 ? o[0] + "  " + o[1] : o[0] }; }) });
      }
    } else if (mode === "odd_one_out") {
      var cats = Object.keys(D.groups);
      for (i = 0; i < n; i++) {
        var main = cats[i % cats.length], other = rng.choice(cats.filter(function (c) { return c !== main; }));
        var its = rng.sample(D.groups[main], level === 1 ? 2 : 3), odd = rng.choice(D.groups[other]);
        its = its.concat([odd]);
        rng.shuffle(its);
        out.push({ mode: mode, category_hint: main, target: odd[0], target_word: odd[1], options: its.map(both) });
      }
    } else if (mode === "sequence_order") {
      pool = D.sequences.slice(); rng.shuffle(pool);
      for (i = 0; i < n; i++) {
        var s = pool[i % pool.length], parts = s[1].map(function (p) { return p[0] + " " + p[1]; }), sh = parts.slice();
        for (var j = 0; j < 6; j++) { rng.shuffle(sh); if (!same(sh, parts)) break; }
        out.push({ mode: mode, story_title: s[0], parts: parts, shuffled: sh, target: parts.join(" ➜ ") });
      }
    } else if (mode === "analogies") {
      pool = D.analogies.slice(); rng.shuffle(pool);
      for (i = 0; i < n; i++) {
        var q = pool[i % pool.length];
        opts = q[4].slice(0, Math.max(1, k - 1)).concat([q[3]]);
        rng.shuffle(opts);
        out.push({ mode: mode, pair_a: q[0], pair_b: q[1], ask_c: q[2], target: q[3][0], target_word: q[3][1], options: opts.map(both) });
      }
    } else {
      var size = level <= 2 ? 2 : 3;
      for (i = 0; i < n; i++) {
        var syms = rng.sample(D.tokens, size + 1), core = syms.slice(0, size), shift = rng.randint(0, size - 1);
        var grid = range(0, size).map(function (r) { return range(0, size).map(function (c) { return core[(r + c + shift) % size][0]; }); });
        rng.shuffle(grid);
        var mr = size - 1, mc = size - 1;
        if (level !== 1) { mr = rng.randint(0, size - 1); mc = rng.randint(0, size - 1); }
        var emo = grid[mr][mc], word = core.filter(function (t) { return t[0] === emo; })[0][1];
        grid[mr][mc] = "❓";
        var oth = syms.filter(function (t) { return t[0] !== emo; });
        opts = oth.slice(0, Math.max(1, Math.min(k - 1, oth.length))).concat([[emo, word]]);
        rng.shuffle(opts);
        out.push({ mode: mode, grid: grid, size: size, target: emo, target_word: word,
          options: opts.map(function (o) { return { value: o[0], label: o[0] }; }) });
      }
    }
    return out;
  }

  // ------------------------------------------------------------ litery i czytanie
  function entry(l) { return C.reading.alphabet.filter(function (a) { return a[0] === l; })[0]; }
  function up(l) { return l === "ß" ? "ẞ" : l.toUpperCase(); }
  function showLetter(l, c) { return up(l) === l ? l : c === "upper" ? up(l) : c === "lower" ? l : up(l) + l; }
  function pick(rng, target, pool, n) {
    var others = pool.filter(function (p) { return p !== target; });
    var opts = rng.sample(others, Math.max(2, Math.min(n, others.length + 1)) - 1).concat([target]);
    rng.shuffle(opts);
    return opts;
  }
  function wordPool() {
    var seen = {}, out = [];
    C.reading.alphabet.concat(C.reading.words).forEach(function (r) {
      var w = r.length === 4 ? r[1] : r[0], e = r[2];
      if (!seen[w]) { seen[w] = 1; out.push([w, e]); }
    });
    return out;
  }
  function shuffled(rng, parts, repeatOk) {
    var s = parts.slice();
    for (var i = 0; i < 5; i++) { rng.shuffle(s); if (!same(s, parts) || repeatOk) break; }
    return s;
  }
  function reading(mode, cfg, rng) {
    var D = C.reading, n = cfg.trials || 8, k = cfg.choices || 3, out = [], i, t, w, last = null, pool, e;
    var letters = (D.sets[cfg.letters || "first10"] || D.sets.first10)[1], order = D.order;
    var letterSet = D.alphabet.map(function (a) { return a[0]; });
    function has(a, x) { return a.indexOf(x) >= 0; }
    function fresh(arr, test) { var f = arr.filter(test); return rng.choice(f.length ? f : arr); }
    function notLast(l) { return l !== last; }
    var base = letters.length >= Math.max(2, k) ? letters : order;
    if (mode === "alphabet") {
      return letters.slice(0, n).map(function (l) { return { target: l, word: entry(l)[1], emoji: entry(l)[2] }; });
    }
    if (mode === "find_letter" || mode === "first_letter" || mode === "pair_case") {
      pool = mode === "first_letter" ? letters.filter(function (l) { return entry(l)[3]; }) : letters;
      if (pool.length < 2) pool = mode === "pair_case" ? order.slice(0, 10)
        : D.alphabet.filter(function (a) { return a[3]; }).map(function (a) { return a[0]; }).slice(0, 10);
      for (i = 0; i < n; i++) {
        t = last = fresh(pool, notLast); e = entry(t);
        var tr = { target: t, word: e[1], emoji: e[2] };
        if (mode === "pair_case") { tr.ask_case = i % 2 === 0 ? "upper" : "lower"; tr.ans_case = i % 2 === 0 ? "lower" : "upper"; }
        tr.options = pick(rng, t, pool, k);
        out.push(tr);
      }
    } else if (mode === "word_for_letter") {
      var init = D.alphabet.filter(function (a) { return a[3]; }), tp = init.filter(function (a) { return has(letters, a[0]); });
      if (tp.length < 2) tp = init.slice(0, 10);
      var dp = tp.length >= Math.max(2, k) ? tp : init;
      for (i = 0; i < n; i++) {
        e = fresh(tp, function (a) { return a[0] !== last; }); last = e[0];
        var oth = dp.filter(function (a) { return a[0] !== e[0] && a[1] !== e[1] && a[1].toLowerCase().indexOf(e[0]) !== 0; });
        var ch = rng.sample(oth, Math.max(2, Math.min(k, oth.length + 1)) - 1).concat([e]);
        rng.shuffle(ch);
        out.push({ target: e[1], letter: e[0], emoji: e[2], options: ch.map(function (a) { return { label: a[1], emoji: a[2] }; }) });
      }
    } else if (mode === "last_letter") {
      var cand = wordPool().filter(function (p) { return p[0].length >= 2 && has(letterSet, p[0].slice(-1)); });
      var pref = cand.filter(function (p) { return has(letters, p[0].slice(-1)); });
      pool = pref.length >= 2 ? pref : cand;
      for (i = 0; i < n; i++) {
        w = fresh(pool, function (p) { return p[0] !== last; }); last = w[0];
        t = w[0].slice(-1);
        out.push({ target: t, word: w[0], masked: w[0].slice(0, -1) + "_", emoji: w[1],
          options: pick(rng, t, has(base, t) ? base : uniq(base.concat([t])), k) });
      }
    } else if (mode === "missing_letter") {
      var words = wordPool().filter(function (p) { return p[0].length >= 3; }), known = words.map(function (p) { return p[0]; });
      var all = [], inner = [], any = [];
      words.forEach(function (p) {
        p[0].split("").forEach(function (c, pos) {
          if (!has(letterSet, c)) return;
          var s = [p[0], p[1], pos, c];
          all.push(s);
          if (has(letters, c)) { any.push(s); if (pos > 0 && pos < p[0].length - 1) inner.push(s); }
        });
      });
      pool = inner.length >= 2 ? inner : any.length >= 2 ? any : all;
      for (i = 0; i < n; i++) {
        var s = fresh(pool, function (x) { return x[0] !== last; }), wd = s[0], pos = s[2], c = s[3]; last = wd;
        var ok = function (d) { return d === c || !has(known, wd.slice(0, pos) + d + wd.slice(pos + 1)); };
        var safe = base.filter(ok);
        if (!has(safe, c)) safe.push(c);
        if (safe.length < 2) safe = order.filter(ok);
        out.push({ target: c, word: wd, masked: (wd.slice(0, pos) + "_" + wd.slice(pos + 1)).split("").join(" "), pos: pos,
          emoji: s[1], options: pick(rng, c, safe, k) });
      }
    } else if (mode === "letter_order") {
      var win = [];
      for (i = 0; i < letterSet.length - 2; i++) { win.push([i, 2, letterSet[i + 2]]); win.push([i, 1, letterSet[i + 1]]); }
      var pw = win.filter(function (x) { return has(letters, x[2]); });
      pool = pw.length >= 2 ? pw : win;
      for (i = 0; i < n; i++) {
        w = fresh(pool, function (x) { return x[0] + "|" + x[1] !== last; }); last = w[0] + "|" + w[1];
        var tri = letterSet.slice(w[0], w[0] + 3), train = tri.slice(); train[w[1]] = "?";
        out.push({ target: w[2], train: train, seq: tri, slot: w[1],
          options: pick(rng, w[2], has(base, w[2]) ? base : uniq(base.concat([w[2]])), k) });
      }
    } else if (mode === "vowel_consonant") {
      var isV = function (l) { return D.vowels.indexOf(l) >= 0; }, isC = function (l) { return !isV(l); };
      var v = letters.filter(isV), co = letters.filter(isC);
      if (!v.length) v = order.filter(isV);
      if (!co.length) co = order.filter(isC);
      var mix = uniq(v.concat(co));
      for (i = 0; i < n; i++) {
        pool = (i % 2 === 0 ? v : co).filter(notLast);
        if (!pool.length) pool = mix.filter(notLast);
        t = last = rng.choice(pool);
        out.push({ target: isV(t) ? "vowel" : "consonant", letter: t, word: entry(t)[1], emoji: entry(t)[2], options: ["vowel", "consonant"] });
      }
    } else if (mode === "build_word" || mode === "sentence") {
      pool = (mode === "build_word" ? D.words : D.sentences).slice(); rng.shuffle(pool);
      pool.concat(pool, pool).slice(0, n).forEach(function (r) {
        out.push({ target: r[0], parts: r[1], shuffled: shuffled(rng, r[1], mode === "build_word" && uniq(r[1]).length === 1), emoji: r[2] });
      });
    } else if (mode === "read_word") {
      var emo = {}, ws = D.words.map(function (r) { emo[r[0]] = r[2]; return r[0]; });
      for (i = 0; i < n; i++) {
        t = last = fresh(ws, notLast);
        out.push({ target: t, options: pick(rng, t, ws, k).map(function (o) { return { label: o, emoji: emo[o] }; }) });
      }
    }
    return out;
  }

  // ------------------------------------------------------------ rozumienie mowy
  function comp(mode, cfg, rng, level) {
    var n = cfg.trials || 8, out = [], i;
    if (mode === "pairs") {
      var ps = C.comp.pairs;
      for (i = 0; i < n; i++) {
        var p = i < ps.length ? ps[i] : rng.choice(ps);
        var a = { label: p[1][0], emoji: p[1][1] }, b = { label: p[2][0], emoji: p[2][1] };
        var tg = rng.random() < 0.5 ? a : b, o = [a, b];
        rng.shuffle(o);
        out.push({ target: tg, options: o, contrast: p[0] });
      }
      rng.shuffle(out);
      return out;
    }
    var seen = {}, pool = compPool(level).filter(function (c) { var l = c.label.toLowerCase(); if (seen[l]) return false; seen[l] = 1; return true; });
    var k = Math.max(2, Math.min(cfg.choices || 3, pool.length)), last = null;
    for (i = 0; i < n; i++) {
      var t = last = rng.choice(pool.filter(function (c) { return c !== last; }));
      var op = rng.sample(pool.filter(function (c) { return c !== t; }), k - 1).concat([t]);
      rng.shuffle(op);
      out.push({ target: t, options: op });
    }
    return out;
  }
  function cards(cat, level) {                 // karty kategorii do poziomu słownika dziecka
    return C.vocab.cards.filter(function (c) { return c[1] === cat && c[0] <= level; })
      .map(function (c) { return { label: c[2], emoji: c[3], level: c[0] }; });
  }
  function compPool(level) {
    var out = [];
    C.vocab.categories.forEach(function (cat) {
      if (C.comp.defaults.categories.indexOf(cat[0]) >= 0) out = out.concat(cards(cat[0], level));
    });
    return out;
  }

  // ------------------------------------------------------------ pisanie po śladzie
  function tracing(mode, cfg, rng) {
    var D = C.tracing, level = clamp(cfg.level || 1, 1, 5), n = clamp(cfg.trials || 6, 1, 25), out = [], pool, i, x;
    var alpha = {};
    C.reading.alphabet.forEach(function (a) { alpha[a[0]] = [a[1], a[2]]; });
    function put(target, display, word, emoji, strokes) {
      out.push({ target: target, display: display, word: word, emoji: emoji, strokes: strokes, mode: mode });
    }
    if (mode === "lines") {
      pool = level === 1 ? D.prewriting.slice(0, 4) : D.prewriting;
      for (i = 0; i < n; i++) { x = pool[i % pool.length]; put(x[0], "", x[0], x[1], x[2]); }
    } else if (mode === "digits") {
      pool = (level <= 1 ? D.digits.slice(0, 5) : D.digits).slice();
      if (level >= 3) rng.shuffle(pool);
      for (i = 0; i < n; i++) { x = pool[i % pool.length]; put(x[0], x[0], x[1], x[2], D.chars[x[0]]); }
    } else if (mode === "upper" || mode === "lower") {
      var up = mode === "upper", all = C.reading.alphabet.map(function (a) { return a[0]; });
      if (level <= 2) pool = up ? D.easyUpper.slice(0, 6) : D.easyLower || ["o", "i", "l", "a", "e", "u", "m", "t"];
      else if (level === 3) pool = D.easyUpper.map(function (c) { return up ? c : c.toLowerCase(); });
      else pool = all.map(function (c) { return up ? (c === "ß" ? "ẞ" : c.toUpperCase()) : c; }).filter(function (c) { return D.chars[c]; });
      rng.shuffle(pool);
      for (i = 0; i < n; i++) {
        x = pool[i % pool.length];
        var w = alpha[x.toLowerCase()];
        put(x, x, w[0], w[1], D.chars[x]);
      }
    } else {
      pool = D.words.slice(0, level <= 2 ? 3 : level <= 4 ? 9 : D.words.length); rng.shuffle(pool);
      for (i = 0; i < n; i++) { x = pool[i % pool.length]; put(x[0], x[0], x[1], x[2], D.wordStrokes[x[0]]); }
    }
    return out;
  }

  var gens = { math: math, life: life, logic: logic, reading: reading, comp: comp, tracing: tracing };
  return {
    make: function (track, mode, cfg, rng, level) { return gens[track](mode, cfg, rng, level); },
    explain: explain, sorobanDigits: sorobanDigits, showLetter: showLetter, cards: cards, fmtTime: fmtTime, sum: sum
  };
})();
if (typeof module !== "undefined") module.exports = { Z: Z, Rnd: Rnd };
