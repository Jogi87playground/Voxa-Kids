/* Polska odmiana liczebników, kwot i godzin. Głos z telefonu przeczytałby „2 truskawki” jako „dwa truskawki”. */
var Polski = (function () {
  var U = ["zero", "jeden", "dwa", "trzy", "cztery", "pięć", "sześć", "siedem", "osiem", "dziewięć", "dziesięć", "jedenaście", "dwanaście", "trzynaście", "czternaście", "piętnaście", "szesnaście", "siedemnaście", "osiemnaście", "dziewiętnaście"];
  var D = ["", "", "dwadzieścia", "trzydzieści", "czterdzieści", "pięćdziesiąt", "sześćdziesiąt", "siedemdziesiąt", "osiemdziesiąt", "dziewięćdziesiąt"];
  var S = ["", "sto", "dwieście", "trzysta", "czterysta", "pięćset", "sześćset", "siedemset", "osiemset", "dziewięćset"];
  var G = ["zerowa", "pierwsza", "druga", "trzecia", "czwarta", "piąta", "szósta", "siódma", "ósma", "dziewiąta", "dziesiąta", "jedenasta", "dwunasta", "trzynasta", "czternasta", "piętnasta", "szesnasta", "siedemnasta", "osiemnasta", "dziewiętnasta", "dwudziesta"];
  function num(n, rodzaj) {                            // rodzaj: m (dwa klocki), f (dwie piłki), n (dwa jabłka)
    if (n === 1) return rodzaj === "f" ? "jedna" : rodzaj === "n" ? "jedno" : "jeden";
    if (n > 999 || n < 0) return String(n);
    var s = Math.floor(n / 100), r = n % 100, o = [];
    if (s) o.push(S[s]);
    if (r >= 20) { o.push(D[Math.floor(r / 10)]); r %= 10; }
    if (r || !n) o.push(r === 2 && rodzaj === "f" ? "dwie" : U[r]);
    return o.join(" ");
  }
  function form(n, one, few, many) { return n === 1 ? one : n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 12 || n % 100 > 14) ? few : many; }
  function time(h, m, acc) {                           // 14:30: czternasta trzydzieści
    var g = h > 20 ? G[20] + " " + G[h - 20] : G[h];
    if (acc) g = g.replace(/a\b/g, "ą");
    return g + (m ? " " + (m < 10 ? "zero " : "") + num(m) : "");
  }
  function say(s) {
    return s.replace(/(godzinę )?\b(\d{1,2}):(\d\d)\b/g, function (x, acc, h, m) { return h > 24 ? x : (acc || "") + time(+h, +m, !!acc); })
      .replace(/\b(\d+) zł(?![a-ząćęłńóśźż])/g, function (_, n) { return num(+n, "m") + " " + form(+n, "złoty", "złote", "złotych"); });
  }
  return { num: num, form: form, time: time, say: say };
})();

var Gram = LANG === "pl" ? Polski : JEZYKI[LANG];          // odmiana liczebników, godzin i kwot w wybranym języku

/* Lektor: głos z urządzenia (Android TextToSpeech). Następne zadanie rusza dopiero, gdy skończy mówić. */
var Say = (function () {
  var nat = window.VoxaAndroid, queue = [], seq = 0, current = null, timer = 0, after = null, afterTimer = 0, rate = 1, status = nat ? nat.ttsStatus() : "brak";
  if (nat && nat.setLanguage) { nat.setLanguage(LANG); status = nat.ttsStatus(); }
  var log = [];                                       // do testów: co lektor miał powiedzieć

  // Emotikony i znaki rysunkowe są dla oka, lektor by je nazywał („czerwone jabłko”).
  function clean(s) {
    return String(s).replace(/[\u2190-\u21FF\u2300-\u23FF\u2500-\u27BF\u2900-\u2BFF\uFE0F\u200D\u20E3]|[\uD83C-\uDBFF][\uDC00-\uDFFF]/g, " ").replace(/\s+/g, " ").trim();
  }
  function finished() {
    current = null; clearTimeout(timer);
    if (queue.length) { timer = setTimeout(next, queue[0].gap); return; }
    if (after) { var a = after; after = null; afterTimer = setTimeout(a.fn, a.pause); }
  }
  function next() {
    var q = queue.shift();
    if (!q) return finished();
    current = String(++seq);
    log.push(q.text);
    var mine = current, ms = 600 + q.text.length * 60 / rate;
    var ok = nat && status === "ok" && nat.speak(mine, q.text, rate);
    // bez głosu: czas na przeczytanie; z głosem: bezpiecznik, gdyby silnik nie dał znać o końcu
    timer = setTimeout(function () { if (current === mine) finished(); }, ok ? 10000 : Math.min(ms, 3500) * (Say.fast ? .02 : 1));
  }
  function stop() {
    queue = []; after = null; current = null; clearTimeout(timer); clearTimeout(afterTimer);
    if (nat) nat.stopSpeech();
  }
  window.onVoxaTts = function (id) { if (id === current) finished(); };
  window.onVoxaTtsStatus = function (s) {
    var was = status; status = s;
    if (Say.onStatus) Say.onStatus(s);
    if (s === "ok" && was !== "ok" && Say.onReady) Say.onReady();     // głos ruszył dopiero teraz: powtórz polecenie
  };
  return {
    fast: false, log: log, clean: clean, stop: stop, onStatus: null, onReady: null,
    status: function () { if (nat) status = nat.ttsStatus(); return status; },
    busy: function () { return !!(current || queue.length); },
    setRate: function (r) { rate = r; },
    say: function (texts, gap) {
      stop();
      (Array.isArray(texts) ? texts : [texts]).forEach(function (t, i) { t = Gram.say(clean(t)); if (t) queue.push({ text: t, gap: i ? (gap || 120) : 0 }); });
      if (queue.length) next();
    },
    then: function (fn, pause) {                      // po lektorze i pauzie z tempa dziecka
      clearTimeout(afterTimer);
      if (current || queue.length) after = { fn: fn, pause: pause }; else afterTimer = setTimeout(fn, pause);
    },
    openSettings: function () { if (nat) nat.openTtsSettings(); },
    recheck: function () { if (nat) nat.recheckTts(); }
  };
})();
