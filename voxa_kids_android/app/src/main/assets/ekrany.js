/* Ekrany dziecka i przechodzenie między nimi. */
var App = (function () {
  var MODULES = [["math", "🧮", tl("Matematyka")], ["reading", "🔤", tl("Litery i czytanie")], ["tracing", "✏️", tl("Pisanie po śladzie")], ["comp", "👂", tl("Rozumienie mowy")],
    ["syllables", "👄", tl("Sylaby i słowa")], ["life", "🕒", tl("Zegar i sklepik")], ["logic", "🧩", tl("Szeregi i logika")], ["stories", "📖", tl("Historyjki")], ["aac", "💬", tl("Tablica AAC")], ["voice", "🎤", tl("Gry głosowe")], ["calm", "🌙", tl("Wyciszenie")]];
  var LANG_ASK = { de: ["Sprache wählen", "Weiter"], en: ["Choose a language", "Next"], es: ["Elige el idioma", "Siguiente"], pl: ["Wybierz język", "Dalej"], pt: ["Escolhe o idioma", "Seguinte"], ru: ["Выберите язык", "Далее"], zh: ["选择语言", "下一步"] };
  var CORE = ["tak", "nie", "chcę", "jeszcze", "pomóż", "koniec"];
  var NEEDS = [["🔇", tl("Za głośno")], ["⏸️", tl("Chcę przerwę")], ["🤕", tl("Boli mnie")], ["🤍", tl("Chcę do opiekuna")]];
  var SYL = ["#D62839", "#1D6FB8", "#2A9D3F", "#C05F00"], SYL_LOW = ["#4F5D56", "#6F7F76"];
  var root, back = null, leave = null, again = null, resize = null, child = null, sessionEnd = 0, ex = null, playing = false, awaySince = 0, onMic = null;

  // ---------------------------------------------------------------- podstawy
  function show(node, o) {
    o = o || {};
    if (leave) { var l = leave; leave = null; l(); }
    Say.stop(); Help.drop(); onMic = null;
    root.innerHTML = ""; root.appendChild(node);
    back = o.back || null; leave = o.leave || null; again = o.again || null; resize = o.resize || null;
  }
  function fullscreen(on) { if (window.VoxaAndroid) window.VoxaAndroid.immersive(on); }   // w panelu wyłączony, bo zasłaniałby klawiaturę
  function theme() {
    fullscreen(true);
    var p = palette(child), s = document.documentElement.style;
    s.setProperty("--bg", p.bg); s.setProperty("--tile", p.tile); s.setProperty("--edge", p.tile_border); s.setProperty("--text", p.text);
    s.setProperty("--bar", p.bar); s.setProperty("--accent", p.accent); s.setProperty("--ok", child.grey ? "#4A4A4A" : child.low_stim ? "#4F7F5F" : "#1E9E55");
    root.className = child.grey ? "grey" : "";
    Say.setRate(child.speech_rate);
  }
  function head(title, close, label, help) {
    var h = el("div", "head"), t = el("div", "t"); t.textContent = title; h.appendChild(t);
    if (help) h.appendChild(Help.button(help));
    if (close) { var b = btn("", label || "✕", close); if (!label) b.setAttribute("aria-label", tl("Wróć")); h.appendChild(b); }
    return h;
  }
  function expired() { return !!sessionEnd && Date.now() >= sessionEnd; }
  // Limit czasu nie przerywa zadania: sprawdzamy go między zadaniami i przy zmianie ekranu.
  function guard(fn) { return function (a, b) { if (expired()) return quiet("limit"); fn(a, b); }; }

  // ---------------------------------------------------------------- włączenie: logo, potem wybór dziecka
  function splash() {
    var r = el("div", "screen splash"), gone = false, go = function () { if (!gone) { gone = true; start(); } };
    r.innerHTML = '<div class="firma">Aquarius Codex</div><img alt="" src="logo.png"><h1>AC Uklara Kids</h1><div class="cap2">' + tl("Ćwiczenia dla dziecka") + "</div>";
    r.addEventListener("click", go);
    show(r); setTimeout(go, 2200);
  }
  function neutral() { root.className = ""; playing = false; sessionEnd = 0; }
  function start() {                                    // za pierwszym razem: język, licencja, informacja dla rodzica i profil
    var st = DB.get();
    if (!st.lang) return language();
    if (st.licence !== Licence.version) return licence();
    if (st.children.length) chooser(); else newProfile();
  }
  function page(title, back1, label) {
    var r = el("div", "screen panel"), sc = el("div", "scroll"), foot = el("div", "foot");
    neutral(); fullscreen(true); r.appendChild(head(title, back1, label)); r.appendChild(sc); r.appendChild(foot);
    return { root: r, sc: sc, foot: foot };
  }
  // Każdy język jest podpisany po swojemu. Zmiana wczytuje stronę od nowa, już w wybranym języku.
  function language(back1) {
    var P = page("AC Uklara Kids", back1 || null), g = el("div", "menu jezyki"), pick = LANG, h = el("h1"), next = btn("prim w", "", function () {
      var st = DB.get(); st.lang = pick; DB.save();
      if (pick === LANG) return start();
      location.hash = "dalej"; location.reload();
    }), all = [];
    function draw() { h.textContent = "🌐 " + LANG_ASK[pick][0]; next.textContent = LANG_ASK[pick][1] + " ▶"; all.forEach(function (b) { var on = b.lang === pick; b.className = on ? "on" : ""; b.setAttribute("aria-pressed", on); }); }
    LANGS.forEach(function (l) { var b = btn("", '<span class="n">' + l[1] + "</span>", function () { pick = l[0]; draw(); }); b.lang = l[0]; all.push(b); g.appendChild(b); });
    P.sc.appendChild(h); P.sc.appendChild(g); P.foot.appendChild(next); draw(); show(P.root, { back: back1 || null });
  }
  function licence() {
    var P = page("AC Uklara Kids"), s = el("div", "sec"), box = el("div", "licencja"), open = "", read = btn("", "", function () { open = open === LANG ? "" : LANG; draw(); }), orig = btn("", "License (English)", function () { open = open === "en" ? "" : "en"; draw(); });
    function draw() { box.innerHTML = open ? Licence.html(open) : ""; read.textContent = open === LANG ? tl("Zwiń licencję") : tl("📄 Przeczytaj licencję"); }
    s.appendChild(el("h1", "", tl("Licencja"))); s.appendChild(el("p", "", tl("Przeczytaj licencję i zaakceptuj ją, żeby zacząć. W domu, z własnym dzieckiem, korzystasz z aplikacji bezpłatnie.")));
    s.appendChild(el("p", "muted", tl("Tekst licencji znajdziesz też później w menu, w części „Wsparcie”.")));
    s.appendChild(read); if (LANG !== "en") { s.appendChild(document.createTextNode(" ")); s.appendChild(orig); } P.sc.appendChild(s); P.sc.appendChild(box); draw();
    P.foot.appendChild(btn("", tl("◀ Wstecz"), function () { language(); }));
    P.foot.appendChild(btn("prim w", tl("✔ Akceptuję licencję"), function () { DB.get().licence = Licence.version; DB.save(); start(); }));
    show(P.root, { back: function () { language(); } });
  }
  // ---------------------------------------------------------------- Wsparcie: strony autora i licencje
  var LINKS = [["🌐", tl("Strona internetowa"), "https://aquariuscodex.com"], ["🎵", "TikTok", "https://www.tiktok.com/@jogin87"],
    ["📘", "Facebook", "https://www.facebook.com/profile.php?id=100024754463985"], ["☕", tl("Wsparcie (Ko-fi)"), "https://ko-fi.com/jogin87"]];
  function support() {
    var r = el("div", "screen"), sc = el("div", "scroll"), g = el("div", "list");
    r.appendChild(head(tl("💛 Wsparcie"), home, tl("◀ Menu")));
    sc.appendChild(el("div", "artykul", "<p>" + tl("Ta część jest dla dorosłych. Strony otwierają się w przeglądarce, a wcześniej aplikacja prosi o PIN opiekuna.") + "</p>"));
    LINKS.forEach(function (x) {
      g.appendChild(btn("", emo(x[0]) + '<span class="n">' + esc(x[1]) + "<small>" + esc(x[2].replace(/^https:\/\/(www\.)?/, "")) + "</small></span>", function () {
        show(Care.pin(function () { support(); if (window.VoxaAndroid && window.VoxaAndroid.openLink) window.VoxaAndroid.openLink(x[2]); }, support), { back: support });
      }));
    });
    [["📄", tl("Licencja"), LANG], ["📄", "License (English)", "en"], ["🧩", tl("Licencje składników"), "x"]].forEach(function (x, i) {
      if (i === 1 && LANG === "en") return;
      g.appendChild(btn("", emo(x[0]) + '<span class="n">' + x[1] + "</span>", function () {
        var q = el("div", "screen"), s = el("div", "scroll"); q.appendChild(head(x[1], support, tl("◀ Wstecz")));
        s.appendChild(el("div", "artykul licencja", x[2] === "x" ? Licence.parts() : Licence.html(x[2]))); q.appendChild(s); show(q, { back: support });
      }));
    });
    sc.appendChild(g); r.appendChild(sc); show(r, { back: home });
  }
  function newProfile(cancel) { neutral(); fullscreen(false); show(Care.fresh(cancel), { back: cancel || null }); Care.top(); }
  function chooser() {
    var st = DB.get(), r = el("div", "screen panel wybor"), sc = el("div", "scroll"), g = el("div", "menu"), pets = Object.keys(C.voice.pets);
    neutral(); fullscreen(true);
    r.appendChild(head("AC Uklara Kids", close)).lastChild.before(btn("jez", emo("🌐") + " " + LANG.toUpperCase(), function () { language(chooser); }));
    sc.appendChild(el("h1", "", tl("Kto dziś ćwiczy?")));
    st.children.slice().sort(function (a, b) { return (b.id === st.cur) - (a.id === st.cur); }).forEach(function (c) {
      var last = c.id === st.cur, b = btn(last ? "last" : "", emo(C.voice.pets[pets[(c.id - 1) % pets.length]][0]) + '<span class="n">' + esc(c.name) + (last ? "<small>" + tl("Witaj ponownie!") + "</small>" : "") + "</span>", function () { st.cur = c.id; startChild(true); });
      g.appendChild(b);
    });
    g.appendChild(btn("nowy", emo("➕") + '<span class="n">' + tl("Nowy profil") + "</span>", function () { show(Care.pin(function () { newProfile(chooser); }, chooser), { back: chooser }); }));
    sc.appendChild(g); r.appendChild(sc); show(r);
  }
  // Czas sesji nie zaczyna się od nowa, gdy ktoś zamknie aplikację i zaraz ją otworzy.
  function park() {
    if (!playing || !child) return;
    child.left = sessionEnd ? Math.max(0, sessionEnd - Date.now()) : 0; child.leftAt = sessionEnd ? Date.now() : 0;
  }
  function close() {
    park(); DB.save();
    if (window.VoxaAndroid && window.VoxaAndroid.close) window.VoxaAndroid.close(); else splash();
  }
  function startChild(resume) {                         // bez „resume” start jest od opiekuna, z pełnym czasem sesji
    child = DB.child(DB.get().cur); theme(); playing = true;
    if (resume && child.quiet) return quiet();
    child.quiet = false;
    var goes = resume && child.session && child.leftAt && Date.now() - child.leftAt < 30 * 60000;
    if (goes) { sessionEnd = Date.now() + Math.min(child.left, child.session * 60000); DB.save(); return home(); }
    sessionEnd = child.session ? Date.now() + child.session * 60000 : 0;
    DB.log(child.id, "session_start", {}); DB.save();
    if (child.ritual) ritual(); else home();
  }
  function after() { return (child.ritual_after || "").trim() || tl("odpoczynek"); }
  function ritual() {
    var r = el("div", "screen"), c = el("div", "calm"), h = el("h1"), t = el("div"), text = tl("Cześć, {0}. Teraz ćwiczymy.", child.name);
    h.textContent = text; t.textContent = tl("Najpierw: ćwiczenie. Potem: {0}.", after());
    c.appendChild(h); c.appendChild(t); c.appendChild(btn("go", tl("▶ Zaczynamy"), function () {
      if (child.session) sessionEnd = Date.now() + child.session * 60000;
      home();
    }));
    r.appendChild(c); show(r, { again: function () { Say.say(text); } }); Say.say(text);
  }
  function askPin(cancel) { show(Care.pin(panel, cancel), { back: cancel }); }
  function panel() { fullscreen(false); root.className = ""; sessionEnd = 0; playing = false; child.quiet = false; child.leftAt = 0; show(Care.panel()); }
  function quiet(reason) {
    var r = el("div", "screen"), c = el("div", "calm"), t = el("div"), needs = el("div", "opts");
    t.textContent = child.ritual ? tl("Koniec ćwiczeń. Teraz {0}.", after()) : tl("Koniec ćwiczeń. Odpoczywamy.");
    var bye = t.textContent;
    sessionEnd = 0; child.quiet = true;
    if (reason) DB.log(child.id, "session_end", { reason: reason });
    DB.save();
    r.appendChild(head("", function () { askPin(function () { quiet(); }); }, tl("🔒 Opiekun"))).lastChild.after(closeBtn(close));
    c.appendChild(el("h1", "", tl("Cisza"))); c.appendChild(t);
    c.appendChild(btn("", tl("🌙 Oddychaj z kołem"), function () { breath(function () { quiet(); }); }));
    needs.style.cssText = "width:100%;max-width:900px;grid-template-columns:repeat(auto-fit, minmax(130px, 1fr))";
    NEEDS.forEach(function (n) { needs.appendChild(btn("", emo(n[0]).replace("emo", "emo e") + n[1], function () { t.textContent = n[1]; DB.log(child.id, "calm_need", { need: n[1] }); DB.save(); Say.say(n[1]); })); });
    c.appendChild(needs); r.appendChild(c);
    show(r, { back: function () {} });
    if (reason) Say.say(bye);
  }

  // ---------------------------------------------------------------- menu
  var home = guard(function () {
    var r = el("div", "screen"), sc = el("div", "scroll"), m = el("div", "menu"), hid = child.hidden || [];
    r.appendChild(head(child.name, function () { askPin(home); }, tl("🔒 Opiekun"))).lastChild.after(closeBtn(close));
    MODULES.forEach(function (x) { if (hid.indexOf(x[0]) < 0 && (x[0] !== "voice" || child.voice_games)) m.appendChild(btn("", emo(x[1]) + x[2], function () { open(x[0]); })); });
    m.appendChild(btn("wsparcie", emo("💛") + tl("Wsparcie"), support));
    sc.appendChild(m); r.appendChild(sc); show(r);
  });
  var open = guard(function (id) {
    if (id === "aac") return aac();
    var list;
    if (id === "voice") list = GAMES.map(function (k) { return named(k, function () { game(k, back1); }); });
    else if (id === "calm") list = [["🌙", tl("Usypianie misia"), tl("Spokojny oddech usypia misia"), function () { game("sleep", back1); }], ["🌬️", tl("Oddychaj z kołem"), tl("Spokojny wdech i długi wydech"), function () { breath(back1); }], ["🌿", tl("Jedna rzecz"), tl("Patrzymy na jeden obrazek naraz"), function () { oneThing(back1); }]];
    else if (id === "stories") list = C.stories.map(function (s) { return [s[2], s[1], "", function () { story(s, back1); }]; });
    else if (id === "syllables") list = C.syllables.lessons.map(function (l) { return [l.stage + ".", l.name, C.syllables.stages[l.stage][0], function () { lesson(l, back1); }]; });
    else list = Object.keys(C[id].modes).map(function (m) {
      var n = C[id].modes[m], i = n.indexOf(" "), t = C.tracks[id];
      return [n.slice(0, i), n.slice(i + 1), t.ladders[m] ? DB.stepText(id, DB.step(child.id, id, m)) : "", function () { play(id, m); }];
    });
    if (id === "math") list.push(["📘", tl("Metody świata: poradnik dla rodziców"), tl("Dziewięć sposobów liczenia, na małych i dużych liczbach"), methods]);
    function back1() { open(id); }
    var r = el("div", "screen"), sc = el("div", "scroll"), g = el("div", "list");
    r.appendChild(head(MODULES.filter(function (x) { return x[0] === id; })[0][2], home, tl("◀ Menu")));
    list.forEach(function (x) { g.appendChild(btn("", emo(x[0]) + '<span class="n">' + esc(x[1]) + (x[2] ? "<small>" + esc(x[2]) + "</small>" : "") + "</span>", x[3])); });
    sc.appendChild(g); r.appendChild(sc); show(r, { back: home });
  });
  var GAMES = Object.keys(C.voice.games).filter(function (k) { return k !== "sleep" && !/^calm/.test(k); });
  function named(k, fn) { var n = C.voice.games[k][0], i = n.indexOf(" "); return [n.slice(0, i), n.slice(i + 1), WHAT[k], fn]; }
  var WHAT = { balloon: tl("Długi głos i długi wydech"), frog: tl("Krótkie sylaby i rytm"), wake: tl("Pierwsze dźwięki"), plane: tl("Wysoki i niski głos"), snake: tl("Głoski „sss” i „zzz”"), dandelion: tl("Ciche dmuchanie"),
    mouse: tl("Spokojna siła głosu"), parrot: tl("Moja kolej, twoja kolej"), train: tl("Głos i cisza na sygnał"), fog: tl("Głos albo dmuchanie"), woodpecker: tl("Powtarzanie rytmu"), rainbow: tl("Melodia głosu") };

  // ---------------------------------------------------------------- poradnik: metody liczenia ze świata
  function methods() {
    var r = el("div", "screen"), sc = el("div", "scroll"), g = el("div", "list"), back1 = function () { open("math"); };
    r.appendChild(head(tl("📘 Metody świata"), back1, tl("◀ Matematyka")));
    sc.appendChild(el("div", "artykul", "<p>" + tl("Ta część jest dla rodziców. Każda strona opisuje jeden sposób liczenia: na czym polega, jak liczyć krok po kroku i kiedy pomaga. Zobaczysz go na małych i na dużych liczbach.") + "</p><p>" + tl("Wynik zawsze jest ten sam, zmienia się tylko droga. Nie trzeba uczyć dziecka wszystkich metod. Wystarczy jedna lub dwie, które polubi.") + "</p>"));
    METODY.forEach(function (m, i) { g.appendChild(btn("", emo(m.kraj.split(" ")[0]) + '<span class="n">' + esc(m.nazwa) + "<small>" + esc(Say.clean(m.kraj)) + "</small></span>", function () { methodPage(i); })); });
    sc.appendChild(g); r.appendChild(sc); show(r, { back: back1 });
  }
  function methodPage(i) {
    var r = el("div", "screen"), sc = el("div", "scroll"), foot = el("div", "foot"), n = METODY.length, a = Help.article(METODY[i], palette(child), !!(child.low_stim || child.grey));
    r.appendChild(head(tl("Metoda {0} z {1}", i + 1, n), methods, tl("◀ Spis")));
    sc.appendChild(a); r.appendChild(sc);
    foot.appendChild(btn("", tl("◀ Poprzednia"), function () { methodPage((i + n - 1) % n); })); foot.appendChild(btn("", tl("Następna ▶"), function () { methodPage((i + 1) % n); }));
    r.appendChild(foot); show(r, { back: methods, resize: a.redraw }); a.redraw();
  }

  // ---------------------------------------------------------------- gry głosowe i Usypianie misia
  var SAFETY = tl("Dziecko ćwiczy na siedząco, obok dorosłego. Oddech jest cichy i spokojny, bez głębokiego nabierania powietrza i bez wstrzymywania. Przerwijcie od razu, gdy pojawią się zawroty głowy, duszność, mrowienie, niepokój lub zmęczenie. Przy padaczce, astmie i chorobach serca najpierw zapytajcie lekarza.");
  function card(title, texts, buttons, out) {
    var r = el("div", "screen"), c = el("div", "calm info"), t = el("h1"); t.textContent = title; r.appendChild(head("", out)); c.appendChild(t);
    texts.forEach(function (x) { var p = el("p"); p.textContent = x; c.appendChild(p); });
    buttons.forEach(function (b) { c.appendChild(b); }); r.appendChild(c); show(r, { back: out });
  }
  function game(key, out) {
    if (expired()) return quiet("limit");
    var n = window.VoxaAndroid, breathing = key === "sleep" || key === "dandelion" || key === "fog", may = key !== "sleep" || child.voice_games || child.breath_game;
    if (key !== "sleep" && !child.voice_games) return open("calm");
    if (breathing && !child.safety) return card(tl("Zanim zaczniecie: spokojny oddech"), [SAFETY], [btn("go", tl("Rozumiem"), function () { child.safety = true; DB.save(); game(key, out); })], out);
    if (!may || !n || !n.micStart) return run(key, out, false);
    if (n.micAllowed()) return run(key, out, true);
    askForMic(key, out, false);
  }
  function askForMic(key, out, blocked) {
    var b = [btn("go", blocked ? tl("Otwórz ustawienia aplikacji") : tl("🎤 Włącz mikrofon"), function () {
      if (blocked) { window.VoxaAndroid.openAppSettings(); return; }
      onMic = function (s) { if (s === "ok") run(key, out, true); else if (s === "blocked") askForMic(key, out, true); else if (key === "sleep") run(key, out, false); else out(); };
      window.VoxaAndroid.askMic();
    })];
    if (key === "sleep") b.push(btn("", tl("Ćwicz bez mikrofonu"), function () { run(key, out, false); }));
    card(tl("Ta gra słucha głosu dziecka"), [tl("Dźwięk jest analizowany na bieżąco i tylko na tym urządzeniu. Nie zapisujemy go i nigdzie nie wysyłamy. Mikrofon działa wyłącznie podczas gry."),
      blocked ? tl("Zgoda na mikrofon jest teraz wyłączona. Możesz ją włączyć w ustawieniach: Uprawnienia, Mikrofon. Potem wróć tutaj.") : tl("Za chwilę Android zapyta o zgodę na mikrofon.")], b, out);
    if (blocked) again = function () { if (window.VoxaAndroid.micAllowed()) game(key, out); };
  }
  function run(key, out, mic) {
    var s = Games.Screen(key, { child: child, cfg: Games.cfg(child.id), mic: mic, out: out, expired: expired, timeUp: function () { quiet("limit"); },
      help: Help.button(function () { s.pause(true); Help.game(key, { note: key === "sleep" ? SAFETY : "", onClose: function () { s.pause(false); } }); }) });
    show(s.root, { back: out, leave: function () { cur = null; s.close(); } }); cur = s; s.begin();
  }
  var cur = null;
  function play(track, mode) {
    var out = function () { open(track); };
    ex = Exercise(child, track, mode, { exit: out, expired: expired, timeUp: function () { quiet("limit"); } });
    var e = ex;
    show(e.root, { back: out, leave: function () { e.close(); if (ex === e) ex = null; }, resize: e.redraw, again: function () { e.repeat(); } });
    e.begin();
  }

  // ---------------------------------------------------------------- historyjki
  function story(s, out) {
    var r = el("div", "screen"), dots = el("div", "dots"), body = el("div", "ex"), foot = el("div", "foot"), i = 0, slides = s[3], q = child.profile === "spokojny" ? null : s[4], ask = false, end = false, miss = 0, lock = false;
    var h = head(s[2] + " " + s[1], out, "", function () { Help.module("stories", { onClose: function () { if (lock && ask) done(); else if (!end) speak(); } }); }); h.firstChild.appendChild(dots);
    var bp = btn("", tl("◀ Wstecz"), function () { if (lock || end) return; if (ask) { ask = false; draw(); } else if (i) { i--; draw(); } });
    var bs = btn("", tl("🔊 Posłuchaj"), function () { if (!lock) speak(); });
    var bn = btn("w", tl("Dalej ▶"), function () {
      if (lock || ask) return;
      if (end) { i = 0; end = false; miss = 0; return draw(); }
      if (i < slides.length - 1) { i++; draw(); } else if (q) { ask = true; draw(); } else done();
    });
    foot.appendChild(bp); foot.appendChild(bs); foot.appendChild(bn);
    r.appendChild(h); r.appendChild(body); r.appendChild(foot);
    function speak() { if (!end) Say.say(ask ? q.prompt : slides[i].text); }
    function done() {
      end = true; ask = false; lock = false; dots.textContent = "⭐";
      DB.log(child.id, "story", { label: s[1], ok: miss === 0 }); DB.save();
      body.innerHTML = '<div class="vis"><div class="win">' + emo("😊") + tl("Koniec historyjki") + "</div></div>";
      bp.disabled = bs.disabled = true; bn.disabled = false; bn.textContent = tl("↺ Od nowa");
      if (child.praise) Say.say(tl("Brawo! Koniec historyjki.")); else Say.stop();
    }
    function draw() {
      body.innerHTML = ""; bp.disabled = !i && !ask; bs.disabled = false; bn.disabled = ask; bn.textContent = tl("Dalej ▶");
      dots.textContent = slides.map(function (_, k) { return k <= i ? "●" : "○"; }).join("");
      if (ask) {
        body.appendChild(el("div", "prompt", esc(q.prompt)));
        var g = el("div", "opts"), bad = 0, bs2 = [];
        g.style.cssText = "flex:1;align-content:center;grid-template-columns:repeat(auto-fit, minmax(150px, 1fr))";
        q.options.forEach(function (o) {
          var b = btn("", '<span class="emo e">' + o.emoji + "</span>" + esc(o.label), function () {
            if (lock) return;
            if (o.label === q.target) { lock = true; b.classList.add("ok"); Say.say(o.label); Say.then(done, 900); }
            else { miss++; if (++bad >= 2) bs2.forEach(function (x) { if (x[0] === q.target) x[1].classList.add("tip"); }); speak(); }
          });
          bs2.push([o.label, b]); g.appendChild(b);
        });
        body.appendChild(g);
      } else body.appendChild(el("div", "vis", '<div class="pic emo">' + slides[i].emoji + '</div><div class="prompt" style="max-width:900px">' + esc(slides[i].text) + "</div>"));
      speak();
    }
    show(r, { back: out, again: function () { if (!lock) speak(); } }); draw();
  }

  // ---------------------------------------------------------------- sylaby i słowa (bez mikrofonu)
  function lesson(l, out) {
    var r = el("div", "screen"), dots = el("div", "dots"), body = el("div", "ex two"), foot = el("div", "foot"), i = 0, end = false, low = !!(child.low_stim || child.grey), cols = low ? SYL_LOW : SYL, bd = null;
    var h = head("👄 " + l.name, out, "", function () { Say.stop(); Help.module("syllables", { onClose: function () { if (!end) speak(); } }); }); h.firstChild.appendChild(dots);
    var bp = btn("", tl("◀ Wstecz"), function () { if (i && !end) { i--; draw(); } }), bs = btn("", tl("🔊 Posłuchaj"), function () { if (!end) speak(); });
    var bn = btn("w", tl("Dalej ▶"), function () { if (end) { end = false; i = 0; draw(); } else if (i < l.items.length - 1) { i++; draw(); } else done(); });
    foot.appendChild(bp); foot.appendChild(bs); foot.appendChild(bn); r.appendChild(h); r.appendChild(body); r.appendChild(foot);
    function speak() { var it = l.items[i]; Say.say((it.parts.length > 1 ? it.parts.map(function (x) { return x.toLowerCase(); }) : []).concat(it.say), 450); }
    function done() {
      end = true; dots.textContent = "⭐".repeat(l.items.length); bp.disabled = bs.disabled = true; bn.textContent = tl("↺ Jeszcze raz"); bd = null;
      DB.log(child.id, "lesson", { label: l.name }); DB.save();
      body.className = "ex"; body.innerHTML = '<div class="vis"><div class="win">' + emo("👏 😊 👏") + tl("Lekcja skończona!") + "</div></div>";
      if (child.praise) Say.say(tl("Brawo! Lekcja skończona!")); else Say.stop();
    }
    function draw() {
      var it = l.items[i], view = el("div", "view"), side = el("div", "side");
      body.className = "ex two"; body.innerHTML = ""; bp.disabled = !i; bs.disabled = false; bn.textContent = tl("Dalej ▶");
      dots.textContent = l.items.map(function (_, k) { return k < i ? "⭐" : k === i ? "●" : "○"; }).join("");
      bd = Board(function (p, w, h2) { Draw.mouth(p, w, h2, it.mouth, low); }, 200, 200);
      view.appendChild(bd.el); view.appendChild(el("div", "hint", esc(it.hint)));
      var html = it.display.split(" ").map(function (w) { return w.split("-").filter(Boolean).map(function (x, k) { return '<span style="color:' + cols[k % cols.length] + '">' + esc(x) + "</span>"; }).join(""); }).join(" ");
      side.appendChild(el("div", "prompt " + (it.display.length > 12 ? "big" : "word"), html));
      side.appendChild(el("div", "cap", tl("👂 Posłuchaj, a potem powtórz"))).style.textAlign = "center";
      body.appendChild(view); body.appendChild(side); bd.redraw(); speak();
    }
    show(r, { back: out, leave: function () { Say.setRate(child.speech_rate); }, resize: function () { if (bd) bd.redraw(); }, again: function () { if (!end) speak(); } });
    Say.setRate(child.speech_rate * .85); draw();
  }

  // ---------------------------------------------------------------- wyciszenie: bez punktów i pochwał
  function calmScreen(key, title, out, need, frame) {
    var r = el("div", "screen"), cap = el("div", "cap"), dots = el("div", "dots"), t0 = Date.now(), on = true, S = { cap: cap, need: need, done: 0 };
    dots.style.textAlign = "center"; cap.style.cssText = "text-align:center;min-height:64px";
    r.appendChild(head(title, out, "", function () { Help.game(key, {}); })); r.appendChild(dots);
    S.body = el("div", "vis"); r.appendChild(S.body); r.appendChild(cap);
    show(r, { back: out, leave: function () { on = false; } });
    (function loop() {
      if (!on) return;
      frame(S, (Date.now() - t0) / 1000);
      var d = "●".repeat(S.done) + "○".repeat(Math.max(0, need - S.done)); if (dots.textContent !== d) dots.textContent = d;
      requestAnimationFrame(loop);
    })();
    return S;
  }
  function setText(e, t) { if (e.textContent !== t) e.textContent = t; }
  function breath(out) {
    var IN = 2, OUT = 4, N = 5, REST = 5, ring = el("div"), low = child.low_stim || child.grey;
    ring.style.cssText = "width:42vmin;height:42vmin;border-radius:50%;border:1.4vmin solid " + (low ? "#8E959C" : "#7F9CC0") + ";background:" + (low ? "#D5DAE0" : "#CFE0F3") + ";display:flex;align-items:center;justify-content:center;font-size:20vmin";
    ring.innerHTML = emo("🐻");
    calmScreen("calm_breath", tl("Oddychaj z kołem"), out, N, function (S, t) {
      if (!ring.parentNode) S.body.appendChild(ring);
      var round = N * (IN + OUT) + REST, x = t % round, rest = x >= N * (IN + OUT), c = x % (IN + OUT), k = c < IN ? c / IN : 1 - (c - IN) / OUT;
      S.done = rest ? N : Math.floor(x / (IN + OUT));
      ring.style.transform = "scale(" + (rest ? 1 : 1 + .4 * (.5 - .5 * Math.cos(Math.PI * k))) + ")";
      setText(S.cap, rest ? tl("Pięknie. Chwila spokoju…") : c < IN ? tl("Wdech razem z kołem…") : tl("Długi, cichy wydech razem z kołem…"));
    });
  }
  function oneThing(out) {
    var N = 4, items = ["🌿", "💧", "☁️", "🌙", "🍃", "🐚", "⭐", "🕯️"].sort(function () { return Math.random() - .5; }), pic = el("div", "emo"), at = 0, seen = 0, n = 0, rest = false;
    pic.style.fontSize = "38vmin"; pic.textContent = items[0];
    function adv(t) { seen++; at = t; if (seen >= N) rest = true; else pic.textContent = items[++n % items.length]; }
    var now = 0, S = calmScreen("calm_one_thing", tl("Jedna rzecz"), out, N, function (S, t) {
      if (!pic.parentNode) S.body.appendChild(pic);
      now = t; var x = t - at; S.done = seen;
      if (rest) { pic.style.opacity = 0; if (x > 5) { rest = false; seen = 0; at = t; pic.textContent = items[++n % items.length]; } }
      else if (x >= 7.5) adv(t);
      else pic.style.opacity = x < 2 ? x / 2 : x < 5 ? 1 : 1 - (x - 5) / 2.5;
      setText(S.cap, rest ? tl("Wszystko już jest. Chwila spokoju…") : tl("Patrz na jedną rzecz…"));
    });
    S.body.addEventListener("click", function () { if (!rest) { pic.style.opacity = 0; adv(now); } });
  }

  // ---------------------------------------------------------------- tablica AAC
  function aac() {
    var all = C.vocab.cards.filter(function (c) { return c[0] <= child.word_level; }), cats = C.vocab.categories.filter(function (k) { return all.some(function (c) { return c[1] === k[0]; }); });
    var cat = cats[0], page = 0, said = [], r = el("div", "screen aac"), sent = el("div", "sent"), core = el("div", "strip core"), tabs = el("div", "strip tabs2"), grid = el("div", "cards"), foot = el("div", "foot"), n = child.tiles;
    r.appendChild(head(tl("💬 Tablica AAC"), home, tl("◀ Menu"), function () { Help.module("aac", {}); }));
    var bar = el("div", "bar"); bar.appendChild(sent);
    bar.appendChild(btn("", "🔊<br>" + tl("Powiedz"), function () { if (said.length) { Say.say(said.map(function (c) { return c[2]; })); DB.log(child.id, "sentence", { labels: said.map(function (c) { return c[2]; }) }); } }));
    bar.appendChild(btn("", "⌫<br>" + tl("Cofnij"), function () { said.pop(); drawSent(); })); r.appendChild(bar);
    CORE.forEach(function (w) { w = tw(w); var c = all.filter(function (x) { return x[2] === w; })[0]; if (c) core.appendChild(btn("", esc(w), function () { tap(c); })); });
    r.appendChild(core); r.appendChild(grid); r.appendChild(foot); r.appendChild(tabs);
    function drawSent() { sent.innerHTML = said.map(function (c) { return "<div>" + picture(c[2], c[3]) + esc(c[2]) + "</div>"; }).join(""); sent.scrollLeft = 1e6; }
    function tap(c) { said.push(c); if (said.length > 12) said.shift(); drawSent(); Say.say(c[2]); }
    function draw() {
      var list = all.filter(function (c) { return c[1] === cat[0]; }), pages = Math.max(1, Math.ceil(list.length / n));
      page = Math.max(0, Math.min(page, pages - 1));
      var S = { 1: [1, 1], 2: [1, 2], 4: [2, 2], 6: [2, 3], 8: [2, 4], 12: [3, 4], 16: [4, 4] }[n] || [2, 2], tall = root.clientHeight > root.clientWidth;
      var rows = tall ? S[1] : S[0], cols = tall ? S[0] : S[1];
      grid.className = "cards" + (n > 8 ? " x" : n > 2 ? " d" : "");
      grid.style.gridTemplateColumns = "repeat(" + cols + ", minmax(0, 1fr))"; grid.style.gridTemplateRows = "repeat(" + rows + ", minmax(0, 1fr))"; grid.innerHTML = "";
      list.slice(page * n, page * n + n).forEach(function (c) { grid.appendChild(btn("", picture(c[2], c[3]) + "<span>" + esc(c[2]) + "</span>", function () { tap(c); })); });
      foot.innerHTML = ""; foot.style.display = pages > 1 ? "" : "none";
      var a = btn("", "◀", function () { page--; draw(); }), b = btn("", "▶", function () { page++; draw(); }); a.disabled = !page; b.disabled = page >= pages - 1;
      foot.appendChild(a); foot.appendChild(b); foot.style.padding = "8px 0 0";
      tabs.innerHTML = ""; cats.forEach(function (k) { tabs.appendChild(btn(k === cat ? "on" : "", emo(k[1]) + " " + esc(k[0]), function () { cat = k; page = 0; draw(); })); });
      var on = tabs.querySelector(".on"); if (on) tabs.scrollLeft = on.offsetLeft - 40;
    }
    show(r, { back: home, resize: draw }); draw();
  }

  // ---------------------------------------------------------------- system
  window.onVoxaBack = function () { if (Help.current) { Help.current(); return "1"; } if (back) { back(); return "1"; } return "0"; };
  Say.onReady = function () { if (again && !Help.current) again(); };
  window.onVoxaPause = function () { awaySince = Date.now(); if (cur) cur.sleep(); park(); DB.save(); };
  window.onVoxaMic = function (s) { var f = onMic; onMic = null; if (f) f(s); };
  window.onVoxaResume = function () {
    Say.recheck();
    if (playing && awaySince && Date.now() - awaySince > 10 * 60000) return splash();     // po dłuższej przerwie znów wybór dziecka
    if (cur) cur.wake();
    if (again && !Help.current) again();
  };
  var rt = 0;
  window.addEventListener("resize", function () { clearTimeout(rt); rt = setTimeout(function () { if (resize) resize(); }, 120); });
  document.addEventListener("contextmenu", function (e) { e.preventDefault(); });
  return { version: "1.3", language: language, support: support, modules: MODULES, start: start, startChild: startChild, close: close, interview: function () { show(Care.again(), { back: App.panel }); Care.top(); }, chooser: chooser, newProfile: newProfile, game: game, methods: methods, methodPage: methodPage, panel: panel, home: home, open: open, play: play, quiet: quiet,
    init: function () {
      root = document.getElementById("app"); DB.load();
      var go = function () { if (go) { go = null; if (location.hash === "#dalej") { location.hash = ""; start(); } else if (location.hash === "#panel") { location.hash = ""; Care.openTab("app"); child = DB.child(DB.get().cur); panel(); } else splash(); } };       // najpierw czcionka obrazków, bo rysunki jej potrzebują
      if (document.fonts && document.fonts.load) document.fonts.load('20px "Voxa Emoji"', "🍎").then(function () { if (go) go(); }, function () { if (go) go(); });
      setTimeout(function () { if (go) go(); }, 3000);
    }, ex: function () { return ex; }, screen: function () { return cur; }, child: function () { return child; },
    expire: function () { sessionEnd = 1; } };
})();
App.init();
