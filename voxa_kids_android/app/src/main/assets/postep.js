/* Zapis danych (tylko w pamięci aplikacji) i poziomy ćwiczeń – zasady jak w voxa/progression.py. */
var DB = (function () {
  var MAX_RUNS = 4000, KEY = "voxa", st = null, broken = false;
  var native = typeof window !== "undefined" && window.VoxaAndroid;

  function blank() { return { v: 1, pin: "1234", cur: 0, nextChild: 1, nextRun: 1, children: [], data: {} }; }
  function load() {
    var raw = "";
    try { raw = native ? native.load() : typeof localStorage !== "undefined" ? localStorage.getItem(KEY) || "" : ""; } catch (e) { raw = ""; }
    st = null;
    if (raw) { try { st = JSON.parse(raw); } catch (e) { broken = true; } }
    if (!st || !st.children) st = blank();
    st.children.forEach(function (c) {          // profile z wersji 1.0
      if (c.voice_games === undefined) { c.voice_games = C.profiles[c.profile].voice_games !== false; c.breath_game = false; }
      if (st.quiet && c.id === st.cur) c.quiet = true;
    });
    delete st.quiet;
  }
  function save() {
    var s = JSON.stringify(st);
    try { if (native) return native.save(s); if (typeof localStorage !== "undefined") localStorage.setItem(KEY, s); return true; }
    catch (e) { return false; }
  }
  function dataOf(id) {
    if (!st.data[id]) st.data[id] = { settings: {}, steps: { items: {} }, runs: [], events: [] };
    return st.data[id];
  }
  function child(id) { return st.children.filter(function (c) { return c.id === id; })[0] || null; }
  function log(id, type, info) {
    var e = dataOf(id).events;
    e.push({ ts: Date.now(), type: type, info: info });
    if (e.length > 1000) e.splice(0, e.length - 1000);
  }
  function seizures(c) { return !!(c.intake && c.intake.seizures && c.intake.seizures !== "no"); }   // wtedy o grach głosowych decyduje neurolog
  function applyProfile(c, profile) {
    var p = C.profiles[profile];
    c.profile = profile; c.tiles = p.tiles; c.speech_rate = p.speech_rate; c.low_stim = p.low_stim; c.high_contrast = p.high_contrast;
    c.praise = p.praise; c.grey = p.grey; c.ritual = p.ritual; c.pace = "auto"; c.animations = p.animations;
    c.voice_games = p.voice_games !== false && !seizures(c); c.breath_game = false;
  }
  function addChild(name, profile) {
    var c = { id: st.nextChild++, name: name, session: 0, dim: 100, word_level: 1, ritual_after: "" };
    applyProfile(c, profile);
    st.children.push(c); st.cur = c.id; dataOf(c.id);
    return c;
  }
  function removeChild(id) {
    st.children = st.children.filter(function (c) { return c.id !== id; });
    delete st.data[id];
    if (st.cur === id) st.cur = st.children.length ? st.children[0].id : 0;
  }

  // ---- ustawienia modułu i poziomy
  function settings(id, track) {
    var def = (C[track] || {}).defaults || {}, own = dataOf(id).settings[track] || {}, out = {}, k;
    for (k in def) out[k] = def[k];
    for (k in own) out[k] = own[k];
    return out;
  }
  function baseStep(id, track) { return Number(settings(id, track)[C.tracks[track].field]) || C.tracks[track].default; }
  function item(id, track, mode) { return dataOf(id).steps.items[track + ":" + mode] || {}; }
  function step(id, track, mode) { return Number(item(id, track, mode).step) || baseStep(id, track); }
  function lastRun() { return st.nextRun - 1; }
  function stepMode(id) { var m = dataOf(id).steps.mode; return C.stepModes[m] ? m : "auto"; }
  function setStepMode(id, m) { dataOf(id).steps.mode = m; }
  function stepText(track, s) { return C.tracks[track].field === "level" ? tl("poziom {0}", s) : tl("{0} odpowiedzi do wyboru", s); }
  function setStep(id, track, mode, to, by) {
    var from = step(id, track, mode);
    dataOf(id).steps.items[track + ":" + mode] = { step: to, since: lastRun() };
    log(id, "step", { track: track, mode: mode, from: from, to: to, by: by || tl("opiekun") });
  }
  function saveSettings(id, track, cfg) {       // nowy poziom od opiekuna obowiązuje we wszystkich ćwiczeniach modułu
    var t = C.tracks[track];
    if (t && Number(cfg[t.field]) !== baseStep(id, track)) {
      Object.keys(t.ladders).forEach(function (m) { dataOf(id).steps.items[track + ":" + m] = { since: lastRun() }; });
    }
    dataOf(id).settings[track] = cfg;
  }
  function config(id, track, mode) {
    var cfg = settings(id, track), t = C.tracks[track];
    if (t && t.ladders[mode]) cfg[t.field] = step(id, track, mode);
    return cfg;
  }
  function acc(h, n) { return n ? Math.round(h / n * 1000) / 1000 : 0; }
  function evaluate(id, track, mode) {
    var t = C.tracks[track], lad = t.ladders[mode], s = step(id, track, mode), since = item(id, track, mode).since || 0;
    var key = t.runs + ":" + mode, runs = dataOf(id).runs, n = 0, trials = 0, hits = 0, seen = 0;
    for (var i = runs.length - 1; i >= 0 && seen < 30 && n < C.rules.runs; i--) {
      var r = runs[i];
      if (r.key !== key) continue;
      seen++;
      if (r.id <= since) break;
      if (r.step === s) { n++; trials += r.trials; hits += r.hits; }
    }
    var higher = lad.filter(function (x) { return x > s; })[0] || null, lower = lad.filter(function (x) { return x < s; }).pop() || null;
    var out = { track: track, mode: mode, step: s, runs: n, accuracy: acc(hits, trials), higher: higher, lower: lower, decision: "base", target: s };
    if (n < C.rules.runs) return out;
    if (out.accuracy >= C.rules.up) { if (higher) { out.decision = "up"; out.target = higher; } else out.decision = "top"; }
    else if (out.accuracy <= C.rules.down && lower) { out.decision = "down"; out.target = lower; }
    else out.decision = "hold";
    return out;
  }
  function finishRun(id, track, mode, trials, hits, stepNow) {   // zapis rundy; zwraca nowy poziom, gdy się zmienił
    var t = C.tracks[track], d = dataOf(id);
    d.runs.push({ id: st.nextRun++, key: (t ? t.runs : track) + ":" + mode, ts: Date.now(), trials: trials, hits: Math.min(hits, trials), step: stepNow });
    if (d.runs.length > MAX_RUNS) d.runs.splice(0, d.runs.length - MAX_RUNS);
    if (!t || !t.ladders[mode] || stepMode(id) !== "auto") return null;
    var ev = evaluate(id, track, mode);
    if (ev.decision === "up" || (ev.decision === "down" && ev.target >= baseStep(id, track))) {
      setStep(id, track, mode, ev.target, tl("automatycznie"));
      return ev.target;
    }
    return null;
  }
  function overview(id) {
    var out = [], d = dataOf(id), done = {};
    d.runs.forEach(function (r) { done[r.key] = 1; });
    Object.keys(C.tracks).forEach(function (tr) {
      Object.keys(C.tracks[tr].ladders).forEach(function (m) {
        if (done[C.tracks[tr].runs + ":" + m] || item(id, tr, m).step) out.push(evaluate(id, tr, m));
      });
    });
    return out;
  }
  return {
    load: load, save: save, get: function () { return st; }, wasBroken: function () { return broken; },
    reset: function () { st = blank(); }, child: child, data: dataOf, addChild: addChild, removeChild: removeChild,
    applyProfile: applyProfile, seizures: seizures, log: log, settings: settings, saveSettings: saveSettings, config: config, step: step,
    baseStep: baseStep, setStep: setStep, stepMode: stepMode, setStepMode: setStepMode, stepText: stepText,
    evaluate: evaluate, finishRun: finishRun, overview: overview
  };
})();
if (typeof module !== "undefined") module.exports = DB;
