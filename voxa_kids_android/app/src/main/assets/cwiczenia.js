/* Ćwiczenia: jeden wspólny silnik rundy, a dla każdego modułu opis tego, co widać i słychać.
   Uczenie bezbłędne: bez dźwięku błędu; po pomyłce polecenie wraca, po drugiej właściwy wybór jest podświetlony. */
function el(tag, cls, html) { var e = document.createElement(tag); if (cls) e.className = cls; if (html !== undefined) e.innerHTML = html; return e; }
function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
function btn(cls, html, fn) { var b = el("button", cls, html); b.type = "button"; b.addEventListener("click", fn); return b; }
function closeBtn(fn) { var b = btn("", "✕", fn); b.setAttribute("aria-label", tl("Zamknij")); return b; }
function emo(e) { return '<span class="emo">' + esc(e) + "</span>"; }
function picture(label, e) {
  var f = C.vocab.symbols[label];
  return f ? '<img alt="" src="symbols/' + f + '">' : '<span class="emo e">' + esc(e) + "</span>";
}
function plural(n, one, few, many) {
  if (n === 1) return one;
  return n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 12 || n % 100 > 14) ? few : many;
}

var Tasks = (function () {
  // [mianownik 1, biernik 1, 2–4, 5+, rodzaj]
  var NOUN = { "🍎": ["jedno jabłko", "jedno jabłko", "jabłka", "jabłek", "n"], "🍓": ["jedna truskawka", "jedną truskawkę", "truskawki", "truskawek", "f"],
    "⭐": ["jedna gwiazdka", "jedną gwiazdkę", "gwiazdki", "gwiazdek", "f"], "🧱": ["jeden klocek", "jeden klocek", "klocki", "klocków", "m"],
    "⚽": ["jedna piłka", "jedną piłkę", "piłki", "piłek", "f"], "🦋": ["jeden motyl", "jednego motyla", "motyle", "motyli", "m"],
    "🐟": ["jedna rybka", "jedną rybkę", "rybki", "rybek", "f"], "🌷": ["jeden kwiatek", "jeden kwiatek", "kwiatki", "kwiatków", "m"] };
  function things(n, e, acc) {
    if (Gram.things) return Gram.things(n, e, acc);
    var f = NOUN[e]; return n === 1 ? f[acc ? 1 : 0] : Polski.num(n, f[4]) + " " + plural(n, "", f[2], f[3]); }
  function boxes(n) {
    if (Gram.boxes) return Gram.boxes(n);
    return n + " " + plural(n, "pudełko", "pudełka", "pudełek"); }
  function plates(n) {
    if (Gram.plates) return Gram.plates(n);
    return n + " " + plural(n, "talerzyk", "talerzyki", "talerzyków"); }
  function storySay(t) {
    var a = t.a, b = t.b, e = t.emoji;
    if (t.op === "add") return tl("Na stole: {0}. Dokładamy: {1}. Ile jest razem?", things(a, e), things(b, e, 1));
    if (t.op === "sub") return tl("W koszyku: {0}. Zabieramy: {1}. Ile zostało w koszyku?", things(a, e), things(b, e, 1));
    if (t.op === "mul") return tl("Mamy {0}, a w każdym pudełku po {1}. Ile jest wszystkich razem?", boxes(a).replace(/^\d+/, function (x) { return Gram.num(+x, "n"); }), things(b, e, 1));
    return tl("Rozdziel po równo {0} na {1}. Ile będzie na każdym talerzyku?", things(a, e, 1), plates(b).replace(/^\d+/, function (x) { return Gram.num(+x, "m"); }));
  }
  function storyShow(t) {
    if (LANG !== "pl") return t.story;
    return t.story.replace(/(\d+) pudełka/, function (_, n) { return boxes(+n); }).replace(/(\d+) talerzyki/, function (_, n) { return plates(+n); });
  }
  function plain(list, cls) { return list.map(function (v) { return { value: v, html: '<span class="' + (cls || "xl") + '">' + esc(kw(v)) + "</span>" }; }); }
  function stacked(o) {                                // „obrazek\npodpis” albo „obrazek  podpis”
    var m = o.label.split(/\n| {2}/);
    return { value: o.value, html: '<span class="emo e">' + esc(m[0]) + "</span>" + (m[1] ? esc(m[1]) : "") };
  }
  function early(step) { return /→|wynik/i.test(step) || step.indexOf(tl("wynik")) >= 0 ? "" : esc(step); }     // wskazówka na start, ale bez gotowego wyniku
  function titled(s) { return /[.?!…]$/.test(s) ? s : s + "."; }

  var T = {};
  // ---------------------------------------------------------------- matematyka
  T.math = {
    show: function (E, t) {
      if (t.op === "soroban_lab") {
        var sor = Draw.Soroban(t.rods, E.pal, E.low, function () { if (!E.locked) E.hint(cap()); });
        var cap = function () { return tl("Na liczydle: <b>{0}</b> · górny koralik = 5, każdy dolny = 1", sor.value()); };
        E.sor = sor;
        return { prompt: tl("Ułóż na liczydle:") + " " + esc(t.expr).replace("= ?", "=&nbsp;?"), board: sor, hint: cap(), cols: 2, options: [
          { html: tl("↺ Wyzeruj"), act: function () { if (!E.locked) sor.reset(); } },
          { html: tl("✓ Gotowe!"), value: t.target, act: function (b) {
            if (sor.value() === t.target) { b.classList.add("ok"); E.right(String(t.target)); }
            else { sor.showHint(t.target); E.wrong({ keep: true, hint: "💡 " + esc(t.info.steps.join(" ")) }); }
          } }] };
      }
      E.reveal = false;
      var vis = E.cfg.show_visual !== false || t.op === "count" || t.op === "compare";
      E.mathBoard = Board(function (p, w, h) { Draw.method(p, w, h, t, E.pal, E.low, E.reveal); }, 440, 200);
      var v = { board: E.mathBoard, hideBoard: !vis, hint: vis && t.op !== "count" ? early(t.info.steps[0]) : "", options: plain(t.options) };
      if (t.story) v.prompt = esc(storyShow(t)) + '<div class="sub">' + t.expr + "</div>";
      else if (t.op === "count") v.prompt = tl("Ile tu widzisz?");
      else if (t.op === "compare") {
        v.prompt = tl("Porównaj liczby:") + " " + t.a + " &nbsp;?&nbsp; " + t.b;
        v.options = [[">", tl("więcej po lewej")], ["=", tl("tyle samo")], ["<", tl("więcej po prawej")]].map(function (o) {
          return { value: o[0], html: '<span class="xl">' + esc(o[0]) + "</span><small>" + o[1] + "</small>" }; });
      } else { v.prompt = t.expr; v.cls = "big"; }
      return v;
    },
    say: function (E, t) {
      if (t.story) return storySay(t);
      var a = t.a, b = t.b;
      return { count: tl("Ile tu widzisz?"), compare: tl("Porównaj liczby: {0} oraz {1}", a, b), bonds: tl("{0} dodać ile równa się {1}?", a, b),
        soroban_lab: b ? tl("Ułóż na liczydle wynik: {0} dodać {1}", a, b) : tl("Ułóż na liczydle liczbę {0}", a),
        add: tl("Ile to jest: {0} dodać {1}?", a, b), sub: tl("Ile to jest: {0} odjąć {1}?", a, b),
        mul: tl("Ile to jest: {0} razy {1}?", a, b), div: tl("Ile to jest: {0} podzielić przez {1}?", a, b) }[t.op];
    },
    onRight: function (E, t) {
      E.reveal = true; E.showBoard(); E.mathBoard.redraw(); E.hint(esc(t.info.steps.join(" · ")));
      return { ">": tl("więcej po lewej"), "<": tl("więcej po prawej"), "=": tl("tyle samo") }[t.target] || String(t.target);
    },
    onWrong: function (E, t, n) { E.reveal = n >= 2; E.showBoard(); E.mathBoard.redraw(); var s = t.info.steps; return n >= 2 ? "💡 " + esc(s.join(" ")) : "💡 " + (s.length > 1 ? esc(s[0]) : emo("👀")); }   // jedyny krok zawsze zawiera wynik
  };
  // ---------------------------------------------------------------- szeregi i logika
  T.logic = {
    show: function (E, t) {
      var q = '<span class="box q emo">❓</span>';
      function cell(s) { return '<span class="box emo">' + esc(s) + "</span>"; }
      if (E.mode === "patterns") return { prompt: tl("Co będzie dalej w szeregu?"), html: '<div class="row">' + t.sequence.map(cell).join("") + q + "</div>",
        options: t.options.map(stacked) };
      if (E.mode === "odd_one_out") return { prompt: tl("Co tutaj nie pasuje do pozostałych?"), options: t.options.map(stacked) };
      if (E.mode === "analogies") return { prompt: tl("Co pasuje tak samo jak w pierwszej parze?"), options: t.options.map(stacked),
        html: '<div class="row">' + cell(t.pair_a[0]) + "➜" + cell(t.pair_b[0]) + '</div><div class="row" style="margin-top:12px">' + cell(t.ask_c[0]) + "➜" + q + "</div>" };
      if (E.mode === "grid_sudoku") return { prompt: tl("Jaki obrazek ukrył się pod znakiem zapytania?"), options: t.options.map(stacked),
        html: '<table class="sud">' + t.grid.map(function (r) { return "<tr>" + r.map(function (c) { return "<td>" + emo(c) + "</td>"; }).join("") + "</tr>"; }).join("") + "</table>" };
      return { prompt: esc(titled(t.story_title)) + " " + tl("Dotknij po kolei."), pieces: t.shuffled, parts: t.parts, pieceHtml: function (p) {
        var i = p.indexOf(" "); return '<span class="emo e">' + esc(p.slice(0, i)) + "</span>" + esc(p.slice(i + 1).replace(/^\d\. /, "")); },
        slots: function (built) { return '<div class="row">' + t.parts.map(function (p, i) {
          var j = p.indexOf(" ");
          return '<span class="box t' + (i === built.length ? " q" : "") + '">' + (i < built.length ? '<span class="emo e">' + esc(p.slice(0, j)) + "</span>" + esc(p.slice(j + 1)) : i + 1 + ". ❓") + "</span>";
        }).join("➜") + "</div>"; } };
    },
    say: function (E, t) {
      if (E.mode === "analogies") return tl("{0} pasuje do: {1}. A co pasuje do: {2}?", t.pair_a[1], t.pair_b[1], t.ask_c[1]);
      return { patterns: tl("Co będzie dalej w szeregu?"), odd_one_out: tl("Co tutaj nie pasuje do pozostałych?"),
        sequence_order: titled(t.story_title) + " " + tl("Ułóż po kolei."), grid_sudoku: tl("Jaki obrazek ukrył się pod znakiem zapytania?") }[E.mode];
    },
    onRight: function (E, t) { return t.parts ? tl("Świetna kolejność!") : t.target_word; },
    onWrong: function (E, t) {
      if (E.mode === "odd_one_out") return "💡 " + tl("Większość obrazków to: {0}", esc(t.category_hint));
      if (E.mode === "grid_sudoku") return "💡 " + tl("W każdym rzędzie i kolumnie każdy obrazek jest tylko raz");
      return "";
    }
  };
  // ---------------------------------------------------------------- zegar i sklepik
  T.life = {
    show: function (E, t) {
      var S;
      function moneyBoard(s) { S = E.money = s; return E.moneyBoard = Board(function (p, w, h) { Draw.money(p, w, h, S, E.pal, E.low); }, 330, 150); }
      if (E.mode === "day_parts") return { prompt: tl("Jaka to pora dnia?"), html: '<div class="pic s emo">' + t.emoji + '</div><div class="cap">' + esc(t.scene) + "</div>",
        options: t.options.map(function (o) { var i = o.label.indexOf(" "); return { value: o.value, html: '<span class="emo e">' + o.label.slice(0, i) + "</span>" + o.label.slice(i + 1) }; }) };
      if (E.mode === "clock_read") return { prompt: t.delta_text ? tl("Teraz jest {0}. Która godzina będzie za {1}?", Z.fmtTime(t.h, t.m), tl(t.delta_text)) : tl("Która jest godzina na zegarze?"),
        board: Draw.Clock(t.h, t.m, E.pal, E.low), options: plain(t.options, "l") };
      if (E.mode === "clock_set") {
        var info = function (h, m) { if (!E.locked) E.hint(tl("Na tarczy: <b>{0}</b> · dotknij tarczy albo przycisków", Z.fmtTime(h, m))); };
        var ck = Draw.Clock(t.ans_h % 12 + 1, 0, E.pal, E.low, info), sm = E.cfg.level <= 3 ? 30 : 15;
        var mv = function (d) { return function () { if (!E.locked) ck.stepBy(d); }; };
        return { prompt: tl("Ustaw na zegarze godzinę: {0}", t.target), board: ck, hint: tl("Dotknij tarczy albo przycisków"), cols: 2, options: [
          { html: "−" + tl("1 godz."), act: mv(-60) }, { html: "+" + tl("1 godz."), act: mv(60) }, { html: "+" + tl(sm + " min"), act: mv(sm) },
          { html: tl("✓ Gotowe!"), value: t.target, act: function (b) {
            var now = ck.time(), h = t.ans_h % 12 || 12;
            if (now[0] === h && now[1] === t.ans_m) { b.classList.add("ok"); E.right(t.target); }
            else { ck.showHint(h, t.ans_m); E.wrong({ keep: true, hint: "💡 " + tl("Popatrz na przerywane wskazówki i ustaw {0}", t.target) }); }
          } }] };
      }
      if (E.mode === "coins_know") return { prompt: tl("Ile pieniędzy leży razem na stole?"), board: moneyBoard({ coins: t.coins }), options: plain(t.options, "l") };
      if (E.mode === "shop_change") return { prompt: tl("Ile reszty wyda sprzedawca?"),
        board: moneyBoard({ coins: [t.paid], price: t.emoji + "  " + tl("{0} – cena: {1}, płacisz: {2}", t.product, zl(t.price), zl(t.paid)) }), options: plain(t.options, "l") };
      var tray = [], sum = function () { return Z.sum(tray); };
      var upd = function () { S.coins = tray; E.moneyBoard.redraw(); E.hint(tl("Na ladzie leży teraz: <b>{0}</b>", zl(sum()))); };
      var opts = t.denoms.map(function (d) { return { html: "+ " + zl(d), act: function () { if (!E.locked && tray.length < 12) { tray.push(d); E.touched = true; upd(); } } }; });
      opts.push({ html: tl("⌫ Cofnij"), act: function () { if (!E.locked && tray.length) { tray.pop(); upd(); } } });
      opts.push({ html: tl("✓ Zapłać!"), value: t.target, act: function (b) {
        var s = sum(), d = t.target - s;
        if (!d) { b.classList.add("ok"); return E.right(zl(t.target)); }
        E.wrong({ keep: true, hint: "💡 " + (d > 0 ? tl("Masz {0} – dołóż jeszcze {1}", zl(s), zl(d)) : tl("Masz {0} (za dużo o {1}) – cofnij monetę", zl(s), zl(-d))) });
      } });
      return { prompt: tl("Połóż na ladzie dokładnie {0}", zl(t.target)), hint: tl("Na ladzie leży teraz: <b>{0}</b>", zl(0)), cols: opts.length > 6 ? 4 : 3, options: opts,
        board: moneyBoard({ coins: [], price: t.emoji + "  " + tl("{0} – cena: {1}", t.product, zl(t.target)), emptyText: tl("Dotknij monet, aby położyć je na ladzie") }) };
    },
    say: function (E, t) {
      return { day_parts: titled(t.scene) + " " + tl("Jaka to pora dnia?"),
        clock_read: t.delta_text ? tl("Teraz jest {0}. Która godzina będzie za {1}?", Z.fmtTime(t.h, t.m), saySpan(t.delta_text)) : tl("Która jest godzina na zegarze?"),
        clock_set: tl("Ustaw na zegarze godzinę {0}", t.target), coins_know: tl("Ile pieniędzy leży razem na stole?"),
        shop_pay: tl("Kupujemy: {0}. Cena to {1}.", t.product, zl(t.target)),
        shop_change: tl("Cena to {0}, płacisz {1}. Ile reszty dostaniesz?", zl(t.price), zl(t.paid)) }[E.mode];
    },
    onRight: function (E, t) { if (E.mode === "shop_change") jumpsOn(E, t); return t.target_label || kw(String(t.target)); },
    onWrong: function (E, t) {
      if (E.mode !== "shop_change") return "";
      jumpsOn(E, t);
      return "💡 " + tl("Liczymy resztę w górę: {0}", t.jumps.map(function (j) { return zl(j[2]); }).join(" + "));
    }
  };
  function jumpsOn(E, t) { E.money.jumps = t.jumps; E.moneyBoard.redraw(); }
  function saySpan(s) { return { "1 godz.": tl("godzinę"), "2 godz.": LANG === "pl" ? "dwie godziny" : tl("2 godz."), "30 min": tl("pół godziny"), "1 godz. 30 min": tl("półtorej godziny") }[s] || tl(s); }
  // ---------------------------------------------------------------- litery i czytanie
  T.reading = {
    show: function (E, t) {
      var cs = E.cfg.case || "both", Lt = function (l) { return Z.showLetter(l, cs); }, W = function (w) { return cs === "upper" ? w.toUpperCase() : w; };
      var letters = function (f) { return (t.options || []).map(function (l) { return { value: l, html: '<span class="xl">' + esc((f || Lt)(l)) + "</span>" }; }); };
      var pics = function () { return t.options.map(function (o) { return { value: o.label, html: picture(o.label, o.emoji), cls: "card" }; }); };
      var pic = '<div class="pic">' + picture(t.word, t.emoji) + "</div>";
      switch (E.mode) {
        case "alphabet": return { prompt: esc(Lt(t.target)), cls: "huge", html: pic + '<div class="cap">' + esc(W(t.word)) + "</div>",
          options: [{ html: tl("Dalej ▶"), act: function () { E.right(null); } }] };
        case "find_letter": return { prompt: tl("Znajdź literę"), html: '<div class="pic s emo">👂</div>', options: letters() };
        case "first_letter": return { prompt: tl("Od jakiej litery zaczyna się to słowo?"), html: pic, options: letters() };
        case "pair_case": return { prompt: tl("Znajdź parę do litery"), html: '<div class="pic"><b>' + esc(Z.showLetter(t.target, t.ask_case)) + "</b></div>",
          options: letters(function (l) { return Z.showLetter(l, t.ans_case); }) };
        case "word_for_letter": return { prompt: tl("Co zaczyna się na literę {0}?", '<span style="font-size:1.8em">' + esc(Lt(t.letter)) + "</span>"), options: pics() };
        case "last_letter": case "missing_letter":
          return { prompt: E.mode === "last_letter" ? tl("Jaką literą kończy się to słowo?") : tl("Jakiej litery brakuje w słowie?"), html: pic, built: t.masked.length > 7 ? '<span class="dlugie">' + esc(W(t.masked)) + "</span>" : esc(W(t.masked)), options: letters() };
        case "letter_order": return { prompt: tl("Jaka litera jedzie w pociągu?"), options: letters(),
          html: '<div class="row"><span class="emo">🚂</span>' + t.train.map(function (c) { return '<span class="box' + (c === "?" ? " q emo" : "") + '"><b>' + (c === "?" ? "❓" : esc(Lt(c))) + "</b></span>"; }).join("") + "</div>" };
        case "vowel_consonant": return { prompt: tl("Samogłoska czy spółgłoska?"), html: '<div class="pic"><b>' + esc(Lt(t.letter)) + "</b></div>",
          options: [{ value: "vowel", html: '<span class="emo e">' + (E.low ? "◯" : "🔴") + "</span>" + tl("Samogłoska") }, { value: "consonant", html: '<span class="emo e">' + (E.low ? "◻" : "🔵") + "</span>" + tl("Spółgłoska") }] };
        case "read_word": return { prompt: esc(W(t.target)), cls: t.target.length > 8 ? "word long" : "word", options: pics() };
        default:
          var word = E.mode === "build_word";
          return { prompt: word ? tl("Złóż słowo") : tl("Ułóż zdanie"), html: '<div class="pic s">' + (word ? picture(t.target, t.emoji) : emo(t.emoji)) + "</div>",
            pieces: t.shuffled, parts: t.parts, pieceHtml: function (p) { return '<span class="' + (word ? "l" : "m") + '">' + esc(W(p)) + "</span>"; },
            built: function (b) { var s = esc(t.parts.map(function (p, i) { return i < b.length ? W(p) : "_".repeat(Math.max(2, p.length)); }).join(word ? "" : " ")); return word ? s : '<span class="zdanie">' + s + "</span>"; } };
      }
    },
    say: function (E, t) {
      switch (E.mode) {
        case "alphabet": return E.cfg.say_word === false ? t.target : t.target + ". " + t.word;
        case "find_letter": return [tl("Znajdź literę"), t.target];
        case "pair_case": return [tl("Znajdź parę do litery"), t.target];
        case "word_for_letter": return [tl("Co zaczyna się na literę"), t.letter];
        case "letter_order": return [tl("Jaka litera jedzie w pociągu?")].concat(t.train.filter(function (c) { return c !== "?"; }));
        case "vowel_consonant": return [tl("Samogłoska czy spółgłoska?"), t.letter];
        case "read_word": return tl("Przeczytaj i pokaż obrazek");
        case "build_word": return t.target;
        case "sentence": return tl("Ułóż zdanie");
      }
      return t.word;
    },
    onRight: function (E, t) {
      if (t.masked) E.built(esc(t.word));
      switch (E.mode) {
        case "find_letter": return null;
        case "pair_case": return t.target + ", " + t.word;
        case "letter_order": return t.seq.join(", ");
        case "vowel_consonant": return t.letter + ", " + (t.target === "vowel" ? tl("samogłoska") : tl("spółgłoska"));
        case "read_word": case "word_for_letter": case "build_word": case "sentence": return t.target;
      }
      return t.word;
    },
    onWrong: function () { return ""; }
  };
  // ---------------------------------------------------------------- rozumienie mowy
  T.comp = {
    show: function (E, t) {
      return { prompt: tl("👂 Posłuchaj i pokaż"), options: t.options.map(function (o) {
        return { value: o.label, cls: "card", html: picture(o.label, o.emoji) + (E.cfg.show_labels ? esc(o.label) : "") }; }) };
    },
    say: function (E, t) { return [tl("Pokaż, gdzie jest"), t.target.label]; },
    target: function (t) { return t.target.label; },
    onRight: function (E, t) { return t.target.label; },
    onWrong: function () { return ""; }
  };
  // ---------------------------------------------------------------- pisanie po śladzie
  T.tracing = {
    show: function (E, t) {
      var help = false, wide = E.cfg.wide_track || E.low || E.cfg.level === 1;
      var tr = E.tracer = Draw.Tracer(t.strokes, E.pal, E.low, wide, function () { if (help) E.miss = 1; E.right(t.word); });
      return { prompt: '<span class="emo">' + t.emoji + "</span> " + (t.display ? "<b>" + esc(t.display) + "</b> · " : "") + esc(t.word), board: tr, hint: tl("Jedź palcem po śladzie od ● do ★"),
        cols: 2, options: [{ html: tl("👣 Pomóż z kreską"), act: function () { if (!E.locked) { help = true; tr.assist(); } } }, { html: tl("🧽 Wyczyść ślad"), act: function () { if (!E.locked) tr.clear(); } }], one: true };
    },
    say: function (E, t) { return tl("Narysuj po śladzie:") + " " + (t.display && t.display.toLowerCase() !== t.word.toLowerCase() ? t.display + ". " + t.word : t.word); },
    onWrong: function () { return ""; }
  };
  return T;
})();

/* Jedna runda ćwiczenia. host: { done, exit, expired } */
function Exercise(child, track, mode, host) {
  var E = { mode: mode, low: !!(child.low_stim || child.grey), pal: palette(child), touched: false }, D = Tasks[track];
  var pc = child.pace && C.paces[child.pace] ? child.pace : C.profiles[child.profile].pace;
  E.pace = C.paces[pc];
  var trials, idx, results, root, dots, body, boardNow, hintEl, builtEl, optEls, built, missPiece, started, startTs, closed = false;

  root = el("div", "screen");
  var head = el("div", "head"), title = el("div", "t"), name = C[track].modes[mode];
  dots = el("div", "dots");
  title.appendChild(el("div", "", esc(name))); title.appendChild(dots);
  head.appendChild(title);
  var autoBtn = btn("", child.auto_next === false ? "⏸" : "⏩", function () {
    child.auto_next = child.auto_next === false;
    autoBtn.innerHTML = child.auto_next ? "⏩" : "⏸";
    DB.save();
  });
  autoBtn.setAttribute("aria-label", tl("Dalej ▶"));
  head.appendChild(autoBtn);
  head.appendChild(Help.button(help));
  head.appendChild(closeBtn(function () { host.exit(); }));
  body = el("div", "ex");
  var foot = el("div", "foot");
  foot.appendChild(btn("w", tl("🔊 Posłuchaj"), function () { if (idx < trials.length && !E.locked) sayPrompt(); }));
  foot.appendChild(btn("", tl("↺ Od nowa"), restart));
  root.appendChild(head); root.appendChild(body); root.appendChild(foot);

  function level() { return E.cfg[C.tracks[track].field]; }
  function begin() {
    E.cfg = DB.config(child.id, track, mode);
    trials = E.trials = Z.make(track, mode, E.cfg, Rnd(Math.random), child.word_level || 1);
    idx = 0; results = []; startTs = Date.now();
    showTrial();
  }
  function restart() {
    if (Date.now() - (E.last || 0) < 600) return;
    var done = idx >= trials.length;
    if (!done && !results.length && !E.miss && !E.touched && !built.length && !(E.tracer && E.tracer.moved())) return sayPrompt();
    E.last = Date.now();
    Say.stop();
    if (done) return begin();
    DB.log(child.id, "restart", { track: track, mode: mode, done: results.length, of: trials.length });
    idx = 0; results = []; startTs = Date.now(); showTrial();
  }
  function drawDots() {
    dots.textContent = results.map(function (r) { return r ? "⭐" : "●"; }).join("") + (idx < trials.length ? "○".repeat(trials.length - results.length) : "");
  }
  E.hint = function (h) {                           // pole wskazówki nie maleje w trakcie zadania, żeby rysunek nie uciekał spod palca
    hintEl.style.minHeight = hintEl.offsetHeight + "px"; hintEl.innerHTML = h;
    if (boardNow) boardNow.redraw();
  };
  E.built = function (h) { builtEl.innerHTML = h; };
  E.showBoard = function () { if (boardNow && boardNow.el.style.display === "none") { boardNow.el.style.display = ""; boardNow.redraw(); } };
  function sayPrompt() { Say.say(D.say(E, trials[idx]), E.pace.pre_ms); }
  function target(t) { return D.target ? D.target(t) : t.target; }

  function showTrial() {
    foot.style.display = "";
    if (nextBtn) { foot.removeChild(nextBtn); nextBtn = null; [].forEach.call(foot.children, function (x) { x.style.display = ""; }); }
    var t = trials[idx];
    E.locked = false; E.miss = 0; E.touched = false; E.tracer = null; built = []; missPiece = 0; optEls = [];
    var v = D.show(E, t);
    body.innerHTML = ""; body.className = "ex two" + (v.one ? " wide" : "");
    var view = el("div", "view"), side = el("div", "side"), vis = el("div", "vis");
    view.appendChild(el("div", "prompt " + (v.cls || ""), v.prompt));
    hintEl = el("div", "hint", v.hint || ""); builtEl = el("div", "built");
    boardNow = v.board || null;
    var slots = el("div");
    if (v.board) { vis.appendChild(v.board.el); if (v.hideBoard) v.board.el.style.display = "none"; }
    if (v.html) vis.appendChild(el("div", "", v.html));
    if (v.slots) { vis.appendChild(slots); slots.innerHTML = v.slots(built); }
    var empty = !v.board && !v.html && !v.slots;
    if (!empty) view.appendChild(vis);
    if (v.built) { builtEl.innerHTML = typeof v.built === "function" ? v.built(built) : v.built; view.appendChild(builtEl); }
    side.appendChild(hintEl);
    var grid = el("div", "opts"), list = v.pieces ? v.pieces.map(function (p) { return { value: p, html: v.pieceHtml(p), piece: true }; }) : v.options;
    var cols = v.cols || (list.length === 4 ? 2 : list.length === 5 || list.length === 6 ? 3 : Math.min(4, list.length));
    grid.style.gridTemplateColumns = "repeat(" + cols + ", minmax(0, 1fr))";
    list.forEach(function (o) {
      var b = btn(o.cls || "", o.html, function () {
        if (E.locked) return;
        if (o.act) return o.act(b);
        if (o.piece) return tapPiece(o.value, b, v, slots);
        if (o.value === target(t)) { b.classList.add("ok"); E.right(D.onRight(E, t)); }
        else E.wrong({ hint: D.onWrong(E, t, E.miss + 1) });
      });
      b.voxaValue = o.value;
      optEls.push(b); grid.appendChild(b);
    });
    side.appendChild(grid);
    if (empty) { body.className = "ex"; side.style.cssText = "flex:1;display:flex;flex-direction:column;justify-content:center"; body.appendChild(view); view.style.flex = "none"; body.appendChild(side); }
    else { body.appendChild(view); body.appendChild(side); }
    if (boardNow) requestAnimationFrame(function () { if (boardNow) boardNow.redraw(); });
    fit(); drawDots(); sayPrompt();
  }
  function fit() {                              // długie słowo: mniejsze litery we wszystkich odpowiedziach, bez łamania wyrazu
    var size = parseFloat(getComputedStyle(optEls[0]).fontSize);
    while (size > 11 && optEls.some(function (b) { return b.scrollWidth > b.clientWidth + 1; })) { size -= 1; optEls.forEach(function (b) { b.style.fontSize = size + "px"; }); }
  }
  function tip(value) {
    optEls.some(function (b) { if (!b.disabled && b.voxaValue === value) { b.classList.add("tip"); return true; } return false; });
  }
  function tapPiece(value, b, v, slots) {
    var t = trials[idx];
    if (value === t.parts[built.length]) {
      b.disabled = true; b.classList.remove("tip"); b.classList.add("ok");
      built.push(value); missPiece = 0;
      if (v.slots) slots.innerHTML = v.slots(built);
      if (v.built) builtEl.innerHTML = v.built(built);
      if (built.length === t.parts.length) E.right(D.onRight(E, t));
      else Say.say(value.replace(/\d\. /, ""));
    } else {
      E.miss++; missPiece++;
      if (missPiece >= 2) tip(t.parts[built.length]);
    }
  }
  E.wrong = function (o) {
    E.miss++;
    if (o.hint) E.hint(o.hint);
    if (E.miss >= 2 && !o.keep) tip(target(trials[idx]));
    sayPrompt();
  };
  var nextBtn = null;
  function dalej(ms) {                          // ⏩ sam przechodzi dalej, ⏸ czeka na przycisk
    if (child.auto_next !== false) return Say.then(next, ms);
    var b = btn("go", tl("Dalej ▶"), function () { b.disabled = true; Say.stop(); next(); });
    b.style.flex = "1";
    [].forEach.call(foot.children, function (x) { x.style.display = "none"; });   // w miejscu „Posłuchaj”, żeby rysunek się nie kurczył
    foot.appendChild(nextBtn = b);
  }
  E.right = function (text) {
    E.locked = true;
    results.push(E.miss === 0);
    drawDots();
    if (text) { Say.say((child.praise ? tl("Brawo!") + " " : "") + text); dalej(E.pace.post_ms); }
    else { Say.stop(); Say.then(next, 250); }     // dziecko samo dotknęło „Dalej ▶”, więc bez drugiego pytania
  };
  function next() {
    if (closed) return;
    idx++;
    if (idx < trials.length) { if (host.expired()) return host.timeUp(); return showTrial(); }
    var ok = results.filter(Boolean).length;
    var up = DB.finishRun(child.id, track, mode, trials.length, ok, level());
    DB.log(child.id, "run", { track: track, mode: mode, step: level(), trials: trials.length, ok: ok, s: Math.round((Date.now() - startTs) / 1000), next: up });
    DB.save();
    boardNow = null; body.className = "ex"; body.innerHTML = ""; foot.style.display = "none";
    var w = el("div", "vis"), nb = btn("go", tl("▶ Jeszcze raz"), restart);
    w.appendChild(el("div", "win", emo("👏 😊 👏") + tl("Wygrana!") + "<small>" + tl("Koniec ćwiczenia ({0}/{1})", ok, results.length) + "</small>"));
    body.appendChild(w);
    var o = el("div", "opts"); o.style.gridTemplateColumns = "1fr 1fr"; o.appendChild(btn("", tl("☰ Inne ćwiczenie"), function () { host.exit(); })); o.appendChild(nb); body.appendChild(o);
    drawDots();
    if (child.praise) Say.say(tl("Brawo! Wygrana! Udało się!"));
    if (host.expired()) Say.then(function () { if (!closed) host.timeUp(); }, 1500);
  }
  function help() {                             // „?”: po co jest ćwiczenie, a w matematyce także metoda z tego zadania
    var t = trials[idx], waits = E.locked && idx < trials.length;
    Say.stop();
    Help.exercise(track, mode, { method: track === "math" && t ? (mode === "soroban_lab" ? "soroban" : t.method) : "", pal: E.pal, low: E.low, onClose: function () {
      if (closed) return;
      if (idx >= trials.length) { if (host.expired()) host.timeUp(); }
      else if (waits) { if (!nextBtn) next(); } else sayPrompt();
    } });
  }
  E.help = help;
  E.repeat = function () { if (!E.locked && idx < trials.length) sayPrompt(); };
  E.redraw = function () { if (boardNow) boardNow.redraw(); };
  E.close = function () { closed = true; Say.stop(); if (results.length && idx < trials.length) DB.log(child.id, "left", { track: track, mode: mode, done: results.length, of: trials.length }); DB.save(); };
  E.root = root; E.begin = begin; E.state = function () { return { t: trials[idx], idx: idx, n: trials.length, results: results, opts: optEls, built: built }; };
  return E;
}

function palette(c) {
  var P = C.palettes, base = c.high_contrast ? P.contrast : c.grey ? P.grey : c.low_stim ? P.lowstim : P.normal, f = Math.max(50, c.dim || 100) / 100;
  if (f >= 1 || c.high_contrast) return base;
  var out = {}, k;
  function dim(h) { return "#" + [1, 3, 5].map(function (i) { return ("0" + Math.round(parseInt(h.substr(i, 2), 16) * f).toString(16)).slice(-2); }).join(""); }
  for (k in base) out[k] = k === "cats" ? base.cats.map(dim) : k === "bg" || k === "tile" || k === "bar" || k === "tile_border" ? dim(base[k]) : base[k];
  return out;
}
