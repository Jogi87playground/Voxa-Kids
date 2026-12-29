/* Mikrofon: analiza głosu na żywo, przeniesiona z voxa/modules/biofeedback/analyzer.py.
   Nie oceniamy wymowy. Wykrywamy tylko, czy jest dźwięk, jak długo trwa, jak jest głośny, jak wysoki
   i czy to głos, syk, czy wydech. Dźwięk jest wyłącznie w pamięci i nigdzie nie jest zapisywany. */
var Voice = (function () {
  var SR = 16000, FRAME = 320;

  function zcr(x) {
    var mean = 0, i, n = 0;
    for (i = 0; i < x.length; i++) mean += x[i];
    mean /= x.length;
    for (i = 1; i < x.length; i++) if ((x[i] - mean < 0) !== (x[i - 1] - mean < 0)) n++;
    return n / (x.length - 1);
  }
  function f0of(src) {                                 // [Hz albo 0, dźwięczność 0..1], NSDF McLeoda
    var n = src.length, lo = Math.max(2, Math.floor(SR / 900)), hi = Math.min(n - 2, Math.floor(SR / 75)), i, t, mean = 0;
    if (n < 64 || hi <= lo) return [0, 0];
    for (i = 0; i < n; i++) mean += src[i];
    mean /= n;
    var x = new Float64Array(n), cs = new Float64Array(n + 1);
    for (i = 0; i < n; i++) { x[i] = src[i] - mean; cs[i + 1] = cs[i] + x[i] * x[i]; }
    if (cs[n] < 1e-10) return [0, 0];
    var d = new Float64Array(hi + 2);
    for (t = 0; t < hi + 2; t++) {
      var acf = 0;
      for (i = 0; i + t < n; i++) acf += x[i] * x[i + t];
      var m = cs[n - t] + cs[n] - cs[t];
      d[t] = m > 1e-12 ? 2 * acf / m : 0;
    }
    var peaks = [];
    for (i = 1; i < hi && d[i] > 0;) i++;
    while (i < hi) {
      while (i < hi && d[i] <= 0) i++;
      if (i >= hi) break;
      var best = i;
      for (; i < hi && d[i] > 0; i++) if (d[i] > d[best]) best = i;
      if (best >= lo) peaks.push(best);
    }
    if (!peaks.length) return [0, 0];
    var top = Math.max.apply(null, peaks.map(function (p) { return d[p]; })), tau = peaks.filter(function (p) { return d[p] >= .95 * top; })[0];
    var a = d[tau - 1], b = d[tau], c = d[tau + 1], den = a - 2 * b + c, sh = Math.abs(den) > 1e-12 ? .5 * (a - c) / den : 0;
    sh = Math.max(-.5, Math.min(.5, sh));
    return [SR / (tau + sh), Math.max(0, Math.min(1, b))];
  }
  function median(a) { var s = a.slice().sort(function (x, y) { return x - y; }), m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; }
  function percentile(a, q) { var s = a.slice().sort(function (x, y) { return x - y; }), p = (s.length - 1) * q, i = Math.floor(p); return i + 1 < s.length ? s[i] + (s[i + 1] - s[i]) * (p - i) : s[i]; }

  function Analyzer(sens, lo, hi) {
    var T = FRAME / SR, A = { noise: -60, stats: { sounds: 0, onsets: 0, voiced_s: 0, longest_s: 0 } };
    var buf = [], f0h = [], kindH = [], f0 = 0, pitch = 0, voicing = 0, kind = "", cal = null, calLeft = 0, active = false, sustain = 0, silence = 0;
    var smooth = -90, localMin = 0, since = 10, events = [], ring = null, ringN = 0, uStart = 0, uLast = 0, capMax = 0, capPre = 0, ringMax = 0;
    function threshold() { return Math.max(-58, A.noise + sens); }
    function onset() { since = 0; A.stats.onsets++; events.push(["onset"]); }
    function spectral(x) {
      if (!active) { f0 = 0; voicing = 0; kind = ""; kindH = []; return; }
      var r = f0of(buf), raw;
      voicing = r[1];
      if (r[0] && r[1] >= .55) {
        f0h.push(r[0]); if (f0h.length > 5) f0h.shift();
        f0 = median(f0h); pitch = Math.min(1, Math.max(0, Math.log(f0 / lo) / Math.log(hi / lo))); raw = "voice";
      } else { f0 = 0; raw = zcr(x) >= .3 ? "hiss" : "blow"; }
      kindH.push(raw); if (kindH.length > 5) kindH.shift();
      var cnt = function (k) { return kindH.filter(function (z) { return z === k; }).length; };
      kind = ["voice", "hiss", "blow"].reduce(function (b, k) { return cnt(k) > cnt(b) || (cnt(k) === cnt(b) && kindH.lastIndexOf(k) > kindH.lastIndexOf(b)) ? k : b; });
    }
    A.calibrate = function (s) { cal = []; calLeft = Math.floor(s / T); };
    A.process = function (x) {
      var e = 0, i;
      for (i = 0; i < x.length; i++) e += x[i] * x[i];
      var db = 20 * Math.log(Math.sqrt(e / x.length) + 1e-9) / Math.LN10;
      since += T;
      buf = buf.concat(Array.prototype.slice.call(x)).slice(-2 * x.length);
      if (cal) {
        cal.push(db);
        if (--calLeft <= 0) { A.noise = percentile(cal, .7); cal = null; }
        smooth = db; return;
      }
      smooth += (db > smooth ? .6 : .25) * (db - smooth);
      var on = threshold();
      if (!active) {
        if (db > on) { active = true; sustain = 0; localMin = db; onset(); }
        else if (db < on - 2) A.noise += .002 * (db - A.noise);
      } else if (db < on - 3) {
        silence += T;
        if (silence >= .08 - 1e-9) {
          active = false; events.push(["end", sustain]); silence = 0;
          A.stats.sounds++; A.stats.longest_s = Math.max(A.stats.longest_s, sustain);
        }
      } else {
        silence = 0; sustain += T; A.stats.voiced_s += T;
        localMin = Math.min(localMin, db);
        if (db - localMin > 8 && since > .15) { onset(); localMin = db; }
        else if (db > localMin) localMin += .05 * (db - localMin);
      }
      spectral(x);
      if (ring) {
        ringN++; ring.push(Array.prototype.slice.call(x)); if (ring.length > ringMax) ring.shift();
        if (active) { if (!uStart) uStart = ringN; uLast = ringN; }
      }
    };
    A.capture = function (maxS) { capMax = Math.floor(maxS / T); capPre = 6; ringMax = capMax + capPre + 100; ring = []; ringN = 0; uStart = uLast = 0; };
    A.clearCapture = function () { if (ring) { ring = []; uStart = uLast = 0; } };
    A.stopCapture = function () { ring = null; };
    A.take = function (pause) {                         // gotowa wypowiedź, gdy po niej minęła pauza; bufor od razu znika
      if (!ring || !uStart || active || (ringN - uLast) * T < pause) return null;
      var off = ringN - ring.length + 1, first = Math.max(uStart - capPre, off), last = Math.min(uLast + 3, ringN);
      var part = ring.slice(first - off, last - off + 1).slice(0, capMax + capPre), voiced = (uLast - uStart + 1) * T;
      uStart = uLast = 0;
      return voiced < .15 || !part.length ? null : Float32Array.from([].concat.apply([], part));
    };
    A.snapshot = function () {
      var l = (smooth - threshold()) / 30, ev = events; events = [];
      return { level: active ? Math.min(1, Math.max(0, l)) : Math.min(.25, Math.max(0, l + .1)), db: smooth, active: active, noise_db: A.noise,
        calibrating: !!cal, events: ev, f0: f0, pitch: pitch, voicing: voicing, kind: kind };
    };
    return A;
  }

  // ---- mikrofon urządzenia (Java) i odtwarzanie papugi
  var nat = window.VoxaAndroid, ac = null, node = null;
  function pull() {                                    // lista ramek po 20 ms od ostatniego pytania
    var s = nat && nat.micRead ? nat.micRead() : "", out = [];
    if (!s) return out;
    var b = atob(s);
    for (var i = 0; i + 2 * FRAME <= b.length; i += 2 * FRAME) {
      var x = new Float32Array(FRAME);
      for (var k = 0; k < FRAME; k++) { var v = b.charCodeAt(i + 2 * k) | b.charCodeAt(i + 2 * k + 1) << 8; x[k] = (v > 32767 ? v - 65536 : v) / 32768; }
      out.push(x);
    }
    return out;
  }
  function parrot(x, factor) {                         // wyższy, śmieszny głos
    var mean = 0, i, n = Math.floor((x.length - 1) / factor), y = new Float32Array(n), peak = 0;
    for (i = 0; i < x.length; i++) mean += x[i] / x.length;
    for (i = 0; i < n; i++) { var p = i * factor, k = Math.floor(p); y[i] = x[k] + ((k + 1 < x.length ? x[k + 1] : x[k]) - x[k]) * (p - k) - mean; peak = Math.max(peak, Math.abs(y[i])); }
    var r = Math.min(192, n >> 2);
    for (i = 0; i < n; i++) y[i] = y[i] / (peak || 1) * .8 * Math.min(1, i / r, (n - 1 - i) / r);
    return y;
  }
  function knock(long) {                               // stuk dzięcioła albo dłuższe „trrr”
    function one(f, d, a) { var o = []; for (var i = 0; i < d * SR; i++) o.push(a * Math.sin(2 * Math.PI * f * i / SR) * Math.exp(-i / SR * 60)); return o; }
    if (!long) return Float32Array.from(one(900, .06, .6));
    var o = [], gap = []; for (var g = 0; g < .035 * SR; g++) gap.push(0);
    for (var i = 0; i < 8; i++) o = o.concat(one(820, .05, .45), gap);
    return Float32Array.from(o);
  }
  function play(x) {
    try {
      ac = ac || new (window.AudioContext || window.webkitAudioContext)();
      if (ac.resume) ac.resume();
      var b = ac.createBuffer(1, x.length, SR); b.getChannelData(0).set(x);
      stopPlay(); node = ac.createBufferSource(); node.buffer = b; node.connect(ac.destination); node.start();
    } catch (e) { /* bez dźwięku gra działa dalej */ }
    return x.length / SR;
  }
  function stopPlay() { if (node) { try { node.stop(); } catch (e) { /* już skończył */ } node = null; } }
  return { SR: SR, FRAME: FRAME, Analyzer: Analyzer, f0of: f0of, zcr: zcr, pull: pull, parrot: parrot, knock: knock, play: play, stopPlay: stopPlay,
    silent: function () { return { level: 0, db: -90, active: false, noise_db: -60, calibrating: false, events: [], f0: 0, pitch: 0, voicing: 0, kind: "" }; } };
})();
if (typeof module !== "undefined") module.exports = Voice;
