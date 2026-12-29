/* Języki aplikacji. Kluczem jest polski tekst; gdy brakuje tłumaczenia, zostaje polski. Zmiana języka wczytuje stronę od nowa. */
var LANGS = [["de", "Deutsch"], ["en", "English"], ["es", "Español"], ["pl", "Polski"], ["pt", "Português"], ["ru", "Русский"], ["zh", "中文"]];   // alfabetycznie, według własnych nazw
var JEZYKI = typeof JEZYKI === "undefined" ? {} : JEZYKI;
var LANG = (function () {
  function known(x) { return LANGS.some(function (l) { return l[0] === x; }); }
  if (typeof window === "undefined") return "pl";
  try {
    var nat = window.VoxaAndroid, raw = nat ? nat.load() : localStorage.getItem("voxa"), st = raw ? JSON.parse(raw) : null;
    if (st && known(st.lang)) return st.lang;
  } catch (e) { }
  var sys = [].concat(navigator.languages || [], navigator.language || []).map(function (x) { return String(x).slice(0, 2).toLowerCase(); });
  return known(sys[0]) ? sys[0] : "en";                // język telefonu; gdy go nie mamy, angielski
})();
var EMO = "(?:[\\u2190-\\u21FF\\u2300-\\u23FF\\u2500-\\u2BFF\\uFE0F\\u200D\\u20E3]|[\\uD83C-\\uDBFF][\\uDC00-\\uDFFF])", EMO_AT = new RegExp("^((?:" + EMO + "|\\s)+)"), EMO_END = new RegExp("((?:" + EMO + "|\\s)+)$");
function bare(s) { return s.replace(EMO_AT, "").replace(EMO_END, ""); }     // klucz bez obrazków na początku i na końcu
function lookup(s, words) {
  var J = JEZYKI[LANG]; if (!J) return s;
  var k = bare(s), t = words ? J.words[k] : J.ui[k];
  if (t === undefined) { if (JEZYKI.braki) JEZYKI.braki[(words ? "w:" : "") + k] = 1; return s; }
  return s === k ? t : (s.match(EMO_AT) || [""])[0] + t + (s.match(EMO_END) || [""])[0];
}
function tl(s) {
  var a = arguments, t = LANG === "pl" ? s : lookup(s);
  if (a.length < 2) return t;
  t = t.replace(/\{(\d)\}/g, function (_, i) { return a[+i + 1]; });
  return JEZYKI[LANG] && JEZYKI[LANG].fix ? JEZYKI[LANG].fix(t) : t;          // odmiana po wstawieniu liczby, np. „son las 1:00” → „es la 1:00”
}
function tw(s) { return LANG === "pl" ? s : lookup(s, true); }

// Miejsca w treści ćwiczeń, które dziecko lub opiekun zobaczy albo usłyszy. fn(obiekt, klucz, czy to słowo dla dziecka)
function eachText(C, fn) {
  function map(o, f) { Object.keys(o).forEach(function (k) { f(o[k], k); }); }
  function all(o, i, w) { map(o, function (x) { fn(x, i, w); }); }
  function self(o) { map(o, function (x, k) { fn(o, k); }); }
  map(C.profiles, function (p) { fn(p, "name"); fn(p, "description"); }); map(C.paces, function (p) { fn(p, "name"); }); fn(C, "note");
  map(C.tracks, function (t) { fn(t, "title"); }); self(C.stepModes);
  ["math", "life", "logic", "tracing"].forEach(function (k) { all(C[k].levels, 0); all(C[k].levels, 1); });
  ["math", "life", "logic", "tracing", "reading", "comp"].forEach(function (k) { self(C[k].modes); self(C[k].help); });
  all(C.math.methods, 0);
  C.life.dayParts.forEach(function (p) { fn(p, 1); all(p[2], 0); }); all(C.life.products, 0, true);
  all(C.logic.tokens, 1, true);
  map(C.logic.groups, function (g, k) { all(g, 1, true); var n = [k]; fn(n, 0); if (n[0] !== k) { delete C.logic.groups[k]; C.logic.groups[n[0]] = g; } });
  C.logic.sequences.forEach(function (s) { fn(s, 0); s[1].forEach(function (x) { var n = x[1].match(/^(\d\. )?([^]*)$/), o = [n[2]]; fn(o, 0, true); x[1] = (n[1] || "") + o[0]; }); });
  C.logic.analogies.forEach(function (a) { for (var i = 0; i < 4; i++) fn(a[i], 1, true); all(a[4], 1, true); });
  all(C.reading.sets, 0); self(C.reading.cases);
  self(C.comp.defaults.categories); all(C.tracing.prewriting, 0); all(C.tracing.digits, 1); all(C.syllables.stages, 0);
  var V = C.voice; all(V.games, 0); map(V.help, function (h) { fn(h, "how"); fn(h, "trains"); fn(h, "tip"); }); all(V.paces, 2); self(V.modes); all(V.pets, 1);
  C.intake.forEach(function (q) { fn(q, 1); all(q[2], 1); if (q[4]) fn(q, 4); });
  C.stories.forEach(function (s) { fn(s, 1); s[3].forEach(function (x) { fn(x, "text"); }); if (s[4]) { fn(s[4], "prompt"); fn(s[4], "target"); s[4].options.forEach(function (o) { fn(o, "label"); }); } });
  all(C.vocab.levels, 0); all(C.vocab.categories, 0); all(C.vocab.cards, 1); all(C.vocab.cards, 2, true);
  var sym = {}; map(C.vocab.symbols, function (f, k) { var n = [k]; fn(n, 0, true); if (!sym[n[0]]) sym[n[0]] = f; }); C.vocab.symbols = sym;
}

// różnice względem programu na Windows: nie ma tu planu dnia ani osobnego „Panelu” z pozycją myszy i klawiatury
(function () {
  Object.keys(C.profiles).forEach(function (k) { var p = C.profiles[k]; p.description = p.description.replace(", plan dnia", ""); });
  C.intake.forEach(function (q) { if (q[4]) q[4] = q[4].replace("Program nie", "Aplikacja nie"); });
  Object.keys(C.voice.help).forEach(function (k) { var h = C.voice.help[k]; h.tip = h.tip.replace(/w Panelu/g, "w panelu opiekuna"); });
})();

(function () {
  var J = JEZYKI[LANG], R, T, n;
  if (typeof document !== "undefined") document.documentElement.lang = LANG;
  if (!J) return;
  eachText(C, function (o, k, w) { o[k] = w ? tw(o[k]) : tl(o[k]); });
  // litery, słowa i zdania są osobne dla każdego języka, a nie tłumaczone
  R = C.reading; T = C.tracing; n = J.reading;
  function parts(w) { return w.split("-"); }
  R.alphabet = n.alphabet; R.order = n.order || n.alphabet.map(function (a) { return a[0]; }); R.vowels = n.vowels;
  R.words = n.words.map(function (w) { return [w[0].replace(/-/g, ""), parts(w[0]), w[1]]; });
  R.sentences = n.sentences.map(function (s) { return [s[0].replace(/\|/g, n.glue === "" ? "" : " "), s[0].replace(/[.。]$/, "").split(n.glue === "" ? "|" : " "), s[1]]; });
  R.glue = n.glue;
  var S = R.sets, all = n.alphabet.map(function (a) { return a[0]; });
  delete S.diacritics;
  if (n.similar) S.similar[1] = n.similar.split(""); else delete S.similar;
  S.vowels = n.vowels ? [tl("Samogłoski") + " (" + n.vowels.split("").join(", ") + ")", n.vowels.split("")] : S.first10;
  if (!n.vowels) delete S.vowels;
  S.first10 = [tl("Pierwsze 10 liter") + " (" + R.order.slice(0, 10).join(" ") + ")", R.order.slice(0, 10)]; S.first20[1] = R.order.slice(0, 20);
  S.all = [tl("Cały alfabet ({0} liter)", all.length), all];
  (n.skip || []).forEach(function (m) { delete R.modes[m]; });
  (J.tracing.skip || []).forEach(function (m) { delete T.modes[m]; });
  C.comp.pairs = J.pairs;
  for (var ch in PISMO) if (!T.chars[ch]) T.chars[ch] = PISMO[ch];
  T.words = J.tracing.words; T.wordStrokes = {};
  T.words.forEach(function (w) { T.wordStrokes[w[0]] = PISMO_SLOWO(w[0], T.chars); });
  T.easyUpper = J.tracing.easy.split(""); T.easyLower = J.tracing.easyLower ? J.tracing.easyLower.split("") : T.easyUpper;
  for (var k in J.life || {}) C.life[k] = J.life[k];
  C.syllables.lessons = J.syllables.split("\n").filter(Boolean).map(function (l) {          // „etap|nazwa|ma-ma:a …”
    var p = l.split("|");
    return { stage: +p[0], name: p[1], items: p[2].split(p[0] === "5" ? " / " : " ").map(function (x) {
      var i = x.lastIndexOf(":"), d = i > 0 ? x.slice(0, i) : x, m = i > 0 ? x.slice(i + 1) : J.mouth(d.toLowerCase());
      return { display: d, say: +p[0] === 1 && d.length === 1 ? J.vowelSay(d.toLowerCase()) : d.replace(/-/g, ""), parts: d.split(/[- ]/), mouth: m, hint: USTA(m) };
    }) };
  });
})();
function USTA(m) {
  return tl({ a: "Szeroko otwarta buzia.", o: "Usta okrągłe jak kółko.", u: "Usta w dzióbek, jak do całusa.", e: "Buzia lekko otwarta, usta na boki.", i: "Usta szeroko, jak w uśmiechu.", y: "Usta lekko otwarte, język z tyłu." }[m]);
}
function zl(n) { var J = JEZYKI[LANG]; return J ? J.money(n) : n + " zł"; }
function kw(s) { return LANG === "pl" ? s : String(s).replace(/^(\d+) zł$/, function (_, n) { return zl(+n); }); }       // zadania liczą zawsze w „zł”, zmienia się tylko zapis
