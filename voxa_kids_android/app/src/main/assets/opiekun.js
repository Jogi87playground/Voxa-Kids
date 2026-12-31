/* Część dla opiekuna: pierwszy start, PIN i panel ustawień. */
var Care = (function () {
  var wrong = 0, blockedTo = 0, tab = "child";

  function sec(title) { var s = el("div", "sec"); if (title) s.appendChild(el("h2", "", esc(title))); return s; }
  function p(text, cls) { var e = el("p", cls || ""); e.textContent = text; return e; }
  function btns(list) { var r = el("div", "btns"); list.forEach(function (b) { r.appendChild(b); }); return r; }
  function field(label, input) { var l = el("label", "f"); l.appendChild(el("span", "", esc(label))); l.appendChild(input); return l; }
  function text(value, max, type) { var i = el("input"); i.type = type || "text"; i.value = value; i.maxLength = max; i.autocomplete = "off"; i.spellcheck = false; return i; }
  function select(opts, value, fn) {            // opts: [[wartość, nazwa], …]
    var s = el("select");
    opts.forEach(function (o) { var x = el("option"); x.value = o[0]; x.textContent = o[1]; s.appendChild(x); });
    s.value = String(value);
    if (fn) s.addEventListener("change", function () { fn(s.value); });
    return s;
  }
  function check(label, on, fn) {
    var l = el("label", "c"), i = el("input"); i.type = "checkbox"; i.checked = !!on;
    i.addEventListener("change", function () { fn(i.checked); });
    l.appendChild(i); l.appendChild(el("span", "", esc(label))); return l;
  }
  function nums(a, b, name) { var o = []; for (; a <= b; a++) o.push([a, name ? name(a) : a]); return o; }
  function desc1(k) { return C.profiles[k].description; }        // plan dnia jest tylko w programie na Windows
  function dec(x) { return LANG === "en" || LANG === "zh" ? String(x) : String(x).replace(".", ","); }
  function profileOpts() { return Object.keys(C.profiles).map(function (k) { return [k, C.profiles[k].name]; }); }

  // ---------------------------------------------------------------- głos
  function voiceBox() {
    var s = sec(tl("Głos lektora")), info = el("p"), row = el("div", "btns");
    function draw() {
      var st = Say.status();
      info.textContent = st === "ok" ? tl("Polski głos działa bez internetu. Dotknij „Sprawdź głos”, żeby go usłyszeć.")
        : st === "start" ? tl("Sprawdzam głos w tym urządzeniu…")
        : tl("Na tym urządzeniu nie ma jeszcze polskiego głosu, który działa bez internetu. Otwórz ustawienia głosu, wybierz język polski i pobierz dane głosowe. Potem wróć tutaj.");
      row.innerHTML = "";
      if (st === "ok") row.appendChild(btn("", tl("🔊 Sprawdź głos"), function () { Say.setRate(1); Say.say(tl("Cześć! Będę czytać polecenia.")); }));
      row.appendChild(btn("", tl("Ustawienia głosu"), Say.openSettings));
    }
    Say.onStatus = draw; draw();
    s.appendChild(info); s.appendChild(row);
    return s;
  }

  // ---------------------------------------------------------------- nowy profil: informacja, imię, wywiad, propozycja ustawień
  var STEPS = [[tl("O dziecku"), ["age", "place"]], [tl("Zdrowie"), ["seizures", "light", "diagnoses"]], [tl("Wrażliwość i zmysły"), ["overstim", "sound", "sight"]],
    [tl("Ekrany i bajki"), ["tv", "cartoons"]], [tl("Mowa i uwaga"), ["speech_now", "understand", "attention", "temper"]], [tl("Terapia i cele"), ["therapies", "goals", "session"]]];
  var shown = null;                                     // rysuje bieżący krok po wstawieniu ekranu
  function frame(title, cancel) {
    var r = el("div", "screen panel"), h = el("div", "head"), sc = el("div", "scroll"), foot = el("div", "foot"), t = el("div", "t");
    t.textContent = title; h.appendChild(t); if (cancel) h.appendChild(closeBtn(cancel));
    r.appendChild(h); r.appendChild(sc); r.appendChild(foot);
    return { root: r, title: t, sc: sc, foot: foot, set: function (name, nodes, buttons) {
      t.textContent = name; sc.innerHTML = ""; foot.innerHTML = ""; nodes.forEach(function (n) { sc.appendChild(n); }); buttons.forEach(function (b) { foot.appendChild(b); }); sc.scrollTop = 0;
    } };
  }
  function point(e, title, body) { var d = el("div", "punkt", emo(e)), x = el("div"); x.appendChild(el("h2", "", esc(title))); x.appendChild(p(body)); d.appendChild(x); return d; }
  function fresh(cancel) {
    var F = frame("", cancel), name = text("", 30), pin = text("1234", 8, "tel"), first = !DB.get().children.length, agreed = false;
    name.id = "f-name"; pin.id = "f-pin"; pin.inputMode = "numeric";
    function info() {
      var s = el("div", "sec"), next = btn("prim", tl("Dalej ▶"), who);
      s.appendChild(el("h1", "", tl("Zanim utworzysz profil")));
      if (first && DB.wasBroken()) s.appendChild(p(tl("Nie udało się odczytać poprzednich danych, dlatego zaczynamy od nowa."), "bad"));
      s.appendChild(point("🤝", tl("Uzupełnienie terapii"), tl("AC Uklara Kids pomaga dziecku ćwiczyć między spotkaniami z terapeutą: w domu, w podróży albo w poczekalni, także bez internetu.")));
      s.appendChild(point("🩺", tl("Nie zastępuje specjalisty"), tl("Aplikacja nie stawia diagnozy i nie ocenia rozwoju dziecka. Zakres ćwiczeń i długość sesji ustal z logopedą lub innym terapeutą. Na spotkaniu możesz pokazać wyniki z panelu opiekuna.")));
      s.appendChild(point("👨‍👩‍👧", tl("Najlepiej razem"), tl("Krótkie, codzienne ćwiczenie obok dorosłego daje więcej niż długa praca z samym ekranem. Przerwijcie, gdy dziecko jest zmęczone lub niespokojne.")));
      s.appendChild(point("❤️", tl("Zdrowie"), tl("Jeśli dziecko ma padaczkę, miało napady albo choruje na astmę lub serce, zapytaj lekarza przed grami głosowymi i oddechowymi.")));
      s.appendChild(point("🔒", tl("Prywatność"), tl("Imię, odpowiedzi z wywiadu i wyniki zostają na tym urządzeniu. Aplikacja nie łączy się z internetem. Dźwięku z mikrofonu nie zapisuje.")));
      next.disabled = !agreed;
      s.appendChild(check(tl("Rozumiem, że aplikacja uzupełnia terapię i jej nie zastępuje."), agreed, function (on) { agreed = on; next.disabled = !on; }));
      F.set(tl("Informacja dla rodzica"), [s], [next]);
    }
    function who() {
      var s = sec(tl("Kto będzie ćwiczyć?")), err = p("", "bad");
      s.appendChild(field(tl("Imię dziecka"), name));
      if (first) { s.appendChild(field(tl("PIN opiekuna (4–8 cyfr)"), pin)); s.appendChild(p(tl("PIN otwiera ustawienia, nowe profile i ekran po końcu sesji. Możesz wpisać własny."), "muted")); }
      s.appendChild(err);
      F.set(tl("Profil dziecka"), [s], [btn("", tl("◀ Wstecz"), info), btn("prim w", tl("Dalej ▶"), function () {
        if (!name.value.trim()) { err.textContent = tl("Wpisz imię dziecka."); name.focus(); return; }
        if (first && !/^\d{4,8}$/.test(pin.value)) { err.textContent = tl("PIN musi mieć od 4 do 8 cyfr."); pin.focus(); return; }
        ask(F, {}, who, function (a, prof) {
          var c = DB.addChild(name.value.trim(), "asd");
          accept(c, a, prof);
          if (first) DB.get().pin = pin.value;
          DB.save(); App.startChild();
        }, true);
      })]);
    }
    shown = info; return F.root;
  }
  function accept(c, a, prof) {                         // propozycja z wywiadu, a potem ewentualny inny profil wybrany przez opiekuna
    var rec = Intake.recommend(a);
    Intake.apply(c, a);
    if (prof !== rec[0]) DB.applyProfile(c, prof);
  }
  function again() {                                    // powtórzony wywiad z panelu
    var c = DB.child(DB.get().cur), F = frame("", App.panel), a = JSON.parse(JSON.stringify(c.intake || {}));
    shown = function () { ask(F, a, App.panel, function (b, prof) { accept(c, b, prof); DB.save(); App.panel(); }, false); };
    return F.root;
  }
  function question(q, a) {
    var s = el("div", "pyt2"), row = el("div", "btns");
    s.appendChild(el("h3", "", esc(q[1])));
    if (q[4]) s.appendChild(p(q[4], "muted"));
    q[2].forEach(function (o) {
      var b = btn("", esc(o[1]), function () {
        var k = q[0], v = a[k];
        if (!q[3]) { if (v === o[0]) delete a[k]; else a[k] = o[0]; }
        else {
          v = v || []; var had = v.indexOf(o[0]) >= 0;
          v = had ? v.filter(function (x) { return x !== o[0]; }) : o[0] === "none" ? ["none"] : v.filter(function (x) { return x !== "none"; }).concat(o[0]);
          if (v.length) a[k] = v; else delete a[k];
        }
        draw();
      });
      b.voxaKey = o[0]; row.appendChild(b);
    });
    function draw() { [].forEach.call(row.children, function (b) { var v = a[q[0]], on = q[3] ? !!v && v.indexOf(b.voxaKey) >= 0 : v === b.voxaKey; b.className = on ? "on" : ""; b.setAttribute("aria-pressed", on); }); }
    draw(); s.appendChild(row); return s;
  }
  function ask(F, a, back, done, isNew) {
    var i = 0;
    function draw() {
      var st = STEPS[i], s = sec(st[0]), n = [btn("", tl("◀ Wstecz"), function () { if (i) { i--; draw(); } else back(); })];
      if (!i) s.appendChild(p(tl("Krótki wywiad pomoże dobrać ustawienia. Każde pytanie możesz pominąć. Odpowiedzi zostają na tym urządzeniu."), "muted"));
      st[1].forEach(function (k) { s.appendChild(question(C.intake.filter(function (q) { return q[0] === k; })[0], a)); });
      if (!i) n.push(btn("", tl("Pomiń wywiad"), function () { Object.keys(a).forEach(function (k) { delete a[k]; }); result(); }));
      n.push(btn("prim w", tl("Dalej ▶"), function () { if (i < STEPS.length - 1) { i++; draw(); } else result(); }));
      F.set(tl("Poznajmy dziecko: krok {0} z {1}", i + 1, STEPS.length), [s], n);
    }
    function result() {
      var rec = Intake.recommend(a), s = sec(tl("Proponowane ustawienia")), about = p("", "muted"), ul = el("ul"), prof = select(profileOpts(), rec[0], desc);
      function desc() { about.textContent = desc1(prof.value); }
      prof.id = "f-prof"; desc();
      s.appendChild(p(tl("To propozycja ustawień, a nie diagnoza. Wszystko zmienisz później w panelu opiekuna.")));
      s.appendChild(field(tl("Profil"), prof)); s.appendChild(about);
      s.appendChild(el("h3", "", tl("Dlaczego tak")));
      Intake.reasons(rec[2]).forEach(function (w) { ul.appendChild(el("li", "", esc(w))); }); s.appendChild(ul);
      F.set(isNew ? tl("Prawie gotowe") : tl("Wynik wywiadu"), isNew ? [s, voiceBox()] : [s], [btn("", tl("◀ Wstecz"), function () { draw(); }), btn("prim w", isNew ? tl("▶ Zaczynamy") : tl("✔ Zastosuj"), function () { done(a, prof.value); })]);
    }
    draw();
  }

  // ---------------------------------------------------------------- PIN
  function pinScreen(ok, back) {
    var r = el("div", "screen panel"), head = el("div", "head"), box = el("div", "pin"), stars = el("div", "stars"), msg = p(tl("Wpisz PIN opiekuna")), pad = el("div", "pad"), typed = "";
    head.appendChild(el("div", "t", tl("Opiekun")));
    head.appendChild(closeBtn(back));
    function draw() { stars.textContent = typed.replace(/./g, "•"); }
    function left() { return Math.ceil((blockedTo - Date.now()) / 1000); }
    function key(k) {
      if (left() > 0) { typed = ""; msg.textContent = tl("Za dużo prób. Poczekaj {0} s.", left()); return draw(); }
      if (k === "⌫") typed = typed.slice(0, -1);
      else if (k !== "OK") { if (typed.length < 8) typed += k; }
      else if (typed === DB.get().pin) { wrong = 0; return ok(); }
      else {
        typed = "";
        if (++wrong >= 5) { wrong = 0; blockedTo = Date.now() + 30000; msg.textContent = tl("Za dużo prób. Poczekaj {0} s.", 30); } else msg.textContent = tl("To nie ten PIN. Spróbuj jeszcze raz.");
      }
      draw();
    }
    "1 2 3 4 5 6 7 8 9 ⌫ 0 OK".split(" ").forEach(function (k) { pad.appendChild(btn("", k, function () { key(k); })); });
    box.appendChild(msg); box.appendChild(stars); box.appendChild(pad);
    r.appendChild(head); r.appendChild(box);
    return r;
  }

  // ---------------------------------------------------------------- panel
  var TABS = [["child", tl("Dziecko")], ["ex", tl("Ćwiczenia")], ["lvl", tl("Poziomy")], ["log", tl("Wyniki")], ["app", tl("Program")]];
  function panel() {
    var st = DB.get(), c = DB.child(st.cur), r = el("div", "screen panel"), head = el("div", "head dlugi"), tabs = el("div", "tabs"), sc = el("div", "scroll");
    head.appendChild(el("div", "t", tl("Panel opiekuna") + " · " + esc(c.name)));
    head.appendChild(btn("prim", tl("▶ Zacznij ćwiczenia"), function () { DB.save(); App.startChild(); }));
    head.appendChild(closeBtn(App.close));
    TABS.forEach(function (t) { tabs.appendChild(btn(t[0] === tab ? "on" : "", t[1], function () { tab = t[0]; DB.save(); App.panel(); })); });
    Say.onStatus = null;
    ({ child: tabChild, ex: tabEx, lvl: tabLevels, log: tabLog, app: tabApp })[tab](sc, c);
    r.appendChild(head); r.appendChild(tabs); r.appendChild(sc);
    setTimeout(function () { var on = tabs.querySelector(".on"); if (on) tabs.scrollLeft = on.offsetLeft - 60; }, 0);
    return r;
  }
  function tabChild(sc, c) {
    var st = DB.get(), s = sec(tl("Dziecko"));
    function set(k, num) { return function (v) { c[k] = num ? Number(v) : v; DB.save(); }; }
    if (st.children.length > 1) s.appendChild(field(tl("Kto teraz ćwiczy"), select(st.children.map(function (x) { return [x.id, x.name]; }), c.id, function (v) { st.cur = Number(v); DB.save(); App.panel(); })));
    var name = text(c.name, 30);
    name.addEventListener("change", function () { if (name.value.trim()) { c.name = name.value.trim(); DB.save(); } else name.value = c.name; });
    s.appendChild(field(tl("Imię"), name));
    s.appendChild(field(tl("Profil (zmiana ustawia zalecane opcje poniżej)"), select(profileOpts(), c.profile, function (v) { DB.applyProfile(c, v); DB.save(); App.panel(); })));
    s.appendChild(p(desc1(c.profile), "muted"));
    s.appendChild(btns([btn("", c.intake && Object.keys(c.intake).length ? tl("📝 Powtórz wywiad") : tl("📝 Wypełnij wywiad"), App.interview), btn("", tl("➕ Dodaj dziecko"), function () { App.newProfile(App.panel); })]));
    sc.appendChild(s);
    s = sec(tl("Sesja"));
    s.appendChild(field(tl("Długość sesji"), select(C.sessionChoices.map(function (m) { return [m, m ? tl("{0} minut", m) : tl("bez limitu")]; }), c.session, set("session", 1))));
    s.appendChild(check(tl("Stałe powitanie na początku i pożegnanie na końcu"), c.ritual, set("ritual")));
    var after = text(c.ritual_after || "", 40); after.placeholder = tl("odpoczynek");
    after.addEventListener("change", function () { c.ritual_after = after.value.trim(); DB.save(); });
    s.appendChild(field(tl("Co będzie po ćwiczeniach"), after));
    s.appendChild(field(tl("Tempo zadań"), select([["auto", tl("według profilu")]].concat(Object.keys(C.paces).map(function (k) { return [k, C.paces[k].name]; })), c.pace, set("pace"))));
    s.appendChild(check(tl("Pochwały lektora („Brawo!”)"), c.praise, set("praise")));
    sc.appendChild(s);
    s = sec(tl("Obraz i głos"));
    s.appendChild(check(tl("Stonowane kolory"), c.low_stim, set("low_stim")));
    s.appendChild(check(tl("Szare barwy"), c.grey, set("grey")));
    s.appendChild(check(tl("Wysoki kontrast"), c.high_contrast, set("high_contrast")));
    s.appendChild(check(tl("Animacje"), c.animations, set("animations")));
    s.appendChild(field(tl("Jasność ekranu ćwiczeń"), select([100, 90, 80, 70, 60, 50].map(function (x) { return [x, x + "%"]; }), c.dim, set("dim", 1))));
    s.appendChild(field(tl("Szybkość mowy lektora"), select([.6, .7, .8, .85, .9, 1, 1.1].map(function (x) { return [x, String(Math.round(x * 100)) + "%"]; }), c.speech_rate, set("speech_rate", 1))));
    s.appendChild(field(tl("Obrazków naraz na tablicy AAC"), select(C.tileChoices.map(function (x) { return [x, x]; }), c.tiles, set("tiles", 1))));
    s.appendChild(field(tl("Zakres słów na tablicy i w ćwiczeniach"), select(Object.keys(C.vocab.levels).map(function (k) { return [k, k + ". " + C.vocab.levels[k][0]]; }), c.word_level, set("word_level", 1))));
    sc.appendChild(s);
  }
  function tabEx(sc, c) {
    var s = sec(tl("Co widzi dziecko")), hid = c.hidden || (c.hidden = []);
    s.appendChild(p(tl("Odznacz moduły, których teraz nie potrzebujecie."), "muted"));
    App.modules.forEach(function (m) {
      s.appendChild(check(m[2], hid.indexOf(m[0]) < 0, function (on) {
        hid = c.hidden = hid.filter(function (x) { return x !== m[0]; });
        if (!on) hid.push(m[0]);
        DB.save();
      }));
    });
    sc.appendChild(s);
    tabVoice(sc, c);
    ["math", "reading", "tracing", "comp", "life", "logic"].forEach(function (t) {
      var cfg = DB.settings(c.id, t), s = sec(C.tracks[t].title);
      function put(k, num) { return function (v) { cfg[k] = num ? Number(v) : v; DB.saveSettings(c.id, t, cfg); DB.save(); if (k === "level") App.panel(); }; }
      if (cfg.level !== undefined) {
        s.appendChild(field(tl("Poziom startowy (obowiązuje we wszystkich ćwiczeniach modułu)"), select(Object.keys(C[t].levels).map(function (k) { return [k, C[t].levels[k][0]]; }), cfg.level, put("level", 1))));
        s.appendChild(p(C[t].levels[cfg.level][1], "muted"));
      }
      if (t === "math") s.appendChild(field(tl("Metoda"), select(Object.keys(C.math.methods).map(function (k) { return [k, C.math.methods[k][0]]; }), cfg.method, put("method"))));
      if (t === "reading") {
        s.appendChild(field(tl("Litery"), select(Object.keys(C.reading.sets).map(function (k) { return [k, C.reading.sets[k][0]]; }), cfg.letters, put("letters"))));
        s.appendChild(field(tl("Wielkość liter"), select(Object.keys(C.reading.cases).map(function (k) { return [k, C.reading.cases[k]]; }), cfg.case, put("case"))));
      }
      if (cfg.choices) s.appendChild(field(tl("Odpowiedzi do wyboru"), select(nums(2, 4), cfg.choices, put("choices", 1))));
      s.appendChild(field(tl("Zadań w rundzie"), select(nums(3, 15), cfg.trials, put("trials", 1))));
      if (t === "math") s.appendChild(check(tl("Pokazuj rysunek metody od razu"), cfg.show_visual, put("show_visual")));
      if (t === "reading") s.appendChild(check(tl("Lektor mówi słowo z literą"), cfg.say_word, put("say_word")));
      if (t === "comp") s.appendChild(check(tl("Pokazuj podpisy pod obrazkami"), cfg.show_labels, put("show_labels")));
      if (t === "tracing") s.appendChild(check(tl("Zawsze szeroki ślad"), cfg.wide_track, put("wide_track")));
      sc.appendChild(s);
    });
  }
  function tabVoice(sc, c) {
    var s = sec(tl("Gry głosowe i oddech")), v = Games.cfg(c.id);
    function put(k) { return function (x) { var o = DB.data(c.id).settings.voice || (DB.data(c.id).settings.voice = {}); o[k] = isNaN(x) ? x : Number(x); DB.save(); }; }
    function opt(label, k, list) { s.appendChild(field(label, select(list, v[k], put(k)))); }
    function secs(list) { return list.map(function (x) { return [x, tl("{0} s", dec(x))]; }); }
    s.appendChild(p(tl("Przy padaczce i po napadach o grach głosowych i oddechowych decyduje neurolog."), DB.seizures(c) ? "bad" : "muted"));
    s.appendChild(check(tl("Gry głosowe z mikrofonem"), c.voice_games, function (on) { c.voice_games = on; DB.save(); App.panel(); }));
    if (!c.voice_games) s.appendChild(check(tl("Mikrofon w „Usypianiu misia” (bez niego działa samo koło)"), c.breath_game, function (on) { c.breath_game = on; DB.save(); }));
    opt(tl("Czułość mikrofonu"), "sens", [[6, tl("duża, dla cichego głosu")], [10, tl("zwykła")], [15, tl("mała, dla głośnego pokoju")]]);
    opt(tl("Kto zasypia"), "sleep_pet", Object.keys(C.voice.pets).map(function (k) { return [k, C.voice.pets[k][1]]; }));
    opt(tl("Tempo oddechu"), "breath_pace", Object.keys(C.voice.paces).map(function (k) { return [k, C.voice.paces[k][2]]; }));
    opt(tl("Sposób oddychania"), "breath_mode", Object.keys(C.voice.modes).map(function (k) { return [k, C.voice.modes[k]]; }));
    opt(tl("Spokojnych oddechów do zaśnięcia"), "breath_need", nums(3, 8));
    if (c.voice_games) {
      opt(tl("Balon: długość głosu do chmurki"), "balloon_goal_s", secs([1.5, 2, 3, 4, 5, 6]));
      opt(tl("Żabka: liczba liści"), "frog_leaves", nums(3, 10));
      opt(tl("Miś do obudzenia: ile głosu"), "wake_need_s", secs([.8, 1.5, 2.5, 4]));
      opt(tl("Wąż i pszczoła: długość głoski"), "snake_need_s", secs([1.5, 2.5, 4, 5]));
      opt(tl("Dmuchawiec: długość dmuchania"), "blow_need_s", secs([1, 2, 3, 4]));
      opt(tl("Myszka: czas spokojnego głosu"), "mouse_need_s", secs([3, 5, 8]));
      opt(tl("Pociąg: chwila ciszy na stacji"), "train_wait_s", secs([1.5, 2.5, 4]));
      opt(tl("Okno: ile głosu do starcia mgły"), "fog_need_s", secs([2, 4, 6]));
      opt(tl("Dzięcioł: trudność rytmów"), "wood_level", [[1, tl("łatwe")], [2, tl("średnie")], [3, "trudne"]]);
      s.appendChild(field(tl("Samolot i tęcza: wysokość głosu dziecka"), select([["150-350", tl("niski")], ["200-450", tl("średni")], ["250-600", tl("wysoki")]], v.pitch_low_hz + "-" + v.pitch_high_hz, function (x) { put("pitch_low_hz")(x.split("-")[0]); put("pitch_high_hz")(x.split("-")[1]); })));
    }
    sc.appendChild(s);
  }
  function pct(x) { return Math.round(x * 100) + "%"; }
  function status(ev) {
    var to = DB.stepText(ev.track, ev.target);
    if (ev.decision === "base") return tl("Zbieram wyniki: {0} z {1} rund na tym poziomie", ev.runs, C.rules.runs);
    if (ev.decision === "up") return "⬆ " + tl("Gotowe na: {0}", to);
    if (ev.decision === "down") return "⬇ " + tl("Na razie za trudne, lepiej: {0}", to);
    if (ev.decision === "top") return tl("⭐ Najwyższy poziom opanowany");
    return ev.accuracy <= C.rules.down ? tl("Jeszcze trudne, a to najłatwiejszy poziom: ćwiczcie razem") : tl("Poziom w sam raz");
  }
  function tabLevels(sc, c) {
    var s = sec(tl("Jak zmienia się poziom")), mode = DB.stepMode(c.id), rows = DB.overview(c.id), R = C.rules;
    s.appendChild(select(Object.keys(C.stepModes).map(function (k) { return [k, C.stepModes[k]]; }), mode, function (v) { DB.setStepMode(c.id, v); DB.save(); App.panel(); }));
    s.appendChild(p(tl("Każde ćwiczenie ma własny poziom. Po {0} ukończonych rundach program sprawdza odpowiedzi dobre za pierwszym razem: od {1} dziecko jest gotowe na poziom wyżej, a przy {2} i mniej lepszy będzie poziom niżej. Sam program nie schodzi poniżej poziomu startowego z zakładki „Ćwiczenia”.",
      R.runs, pct(R.up), pct(R.down)), "muted"));
    sc.appendChild(s);
    s = sec(tl("Ćwiczenia"));
    if (!rows.length) s.appendChild(p(tl("Tu pojawią się ćwiczenia, gdy dziecko ukończy pierwszą rundę.")));
    rows.forEach(function (ev) {
      var d = el("div", "lvl"), b = el("b"), list = [];
      b.textContent = C.tracks[ev.track].title + " · " + C[ev.track].modes[ev.mode]; d.appendChild(b);
      d.appendChild(p(tl("Teraz: {0}", DB.stepText(ev.track, ev.step)) + (ev.runs ? tl(". Ostatnie rundy: {0}, dobrze {1}", ev.runs, pct(ev.accuracy)) : "")));
      d.appendChild(p(mode === "fixed" ? tl("Stały poziom") : status(ev), "muted"));
      function go(name, to, cls) { var x = btn(cls || "", name, function () { DB.setStep(c.id, ev.track, ev.mode, to); DB.save(); App.panel(); }); x.disabled = !to; list.push(x); return x; }
      go("➖", ev.lower).setAttribute("aria-label", tl("Poziom niżej")); go("➕", ev.higher).setAttribute("aria-label", tl("Poziom wyżej"));
      if (mode !== "fixed" && (ev.decision === "up" || ev.decision === "down")) go(tl("✔ Zatwierdź"), ev.target, "prim");
      d.appendChild(btns(list)); s.appendChild(d);
    });
    sc.appendChild(s);
    var last = DB.data(c.id).events.filter(function (e) { return e.type === "step"; }).slice(-10).reverse();
    if (!last.length) return;
    s = sec(tl("Ostatnie zmiany poziomu"));
    last.forEach(function (e) {
      var i = e.info, d = el("div", "lvl");
      d.appendChild(p(when(e.ts) + " · " + C.tracks[i.track].title + " · " + C[i.track].modes[i.mode] + ": " + tl("{0}, potem {1}", DB.stepText(i.track, i.from), DB.stepText(i.track, i.to)) + " (" + i.by + ")"));
      if (e === last[0] && DB.step(c.id, i.track, i.mode) === i.to && i.from !== i.to) d.appendChild(btns([btn("", tl("↶ Cofnij zmianę"), function () { DB.setStep(c.id, i.track, i.mode, i.from); DB.save(); App.panel(); })]));
      s.appendChild(d);
    });
    sc.appendChild(s);
  }
  function when(ts) { var d = new Date(ts), z = function (n) { return ("0" + n).slice(-2); }; return z(d.getDate()) + "." + z(d.getMonth() + 1) + " " + z(d.getHours()) + ":" + z(d.getMinutes()); }
  function tabLog(sc, c) {
    var s = sec(tl("Ostatnie rundy")), ev = DB.data(c.id).events, runs = ev.filter(function (e) { return /^(run|lesson|story|calm_need|game)$/.test(e.type); }).slice(-100).reverse();
    if (!runs.length) s.appendChild(p(tl("Nie ma jeszcze żadnej ukończonej rundy.")));
    runs.forEach(function (e) {
      var i = e.info, d = el("div", "lvl"), b = el("b");
      if (e.type === "run") {
        b.textContent = C.tracks[i.track].title + " · " + C[i.track].modes[i.mode];
        d.appendChild(b);
        d.appendChild(p(when(e.ts) + ". " + tl("Dobrze za pierwszym razem: {0} z {1}", i.ok, i.trials) + (C.tracks[i.track].ladders[i.mode] ? ", " + DB.stepText(i.track, i.step) : "") + tl(", czas {0} min {1} s", Math.floor(i.s / 60), i.s % 60), "muted"));
      } else if (e.type === "game") {
        b.textContent = tl("Gra:") + " " + C.voice.games[i.game][0];
        d.appendChild(b);
        d.appendChild(p(when(e.ts) + ". " + tl("Czas {0} min {1} s, nagród: {2}", Math.floor(i.s / 60), i.s % 60, i.rewards) + (i.voiced ? tl(", głosu razem {0} s, najdłuższy dźwięk {1} s", i.voiced, dec(i.longest)) : ""), "muted"));
      } else {
        b.textContent = e.type === "calm_need" ? tl("Dziecko pokazało:") + " " + i.need : (e.type === "story" ? tl("Historyjka:") : tl("Sylaby i słowa:")) + " " + i.label;
        d.appendChild(b); d.appendChild(p(when(e.ts), "muted"));
      }
      s.appendChild(d);
    });
    sc.appendChild(s);
  }
  function twice(label, ask, fn) {              // kasowanie dopiero po drugim dotknięciu
    var armed = false, b = btn("bad", label, function () { if (armed) return fn(); armed = true; b.textContent = ask; setTimeout(function () { armed = false; b.textContent = label; }, 5000); });
    return b;
  }
  function tabApp(sc, c) {
    var st = DB.get(), jz = sec(tl("Język"));
    jz.appendChild(field(tl("Język aplikacji i lektora"), select(LANGS, LANG, function (v) { st.lang = v; DB.save(); location.hash = "panel"; location.reload(); })));
    sc.appendChild(jz);
    sc.appendChild(voiceBox());
    var s = sec(tl("PIN opiekuna")), pin = text("", 8, "tel"), info = p("");
    pin.inputMode = "numeric"; pin.placeholder = tl("nowy PIN");
    s.appendChild(field(tl("Nowy PIN (4–8 cyfr)"), pin)); s.appendChild(info);
    s.appendChild(btns([btn("", tl("Zmień PIN"), function () {
      if (!/^\d{4,8}$/.test(pin.value)) { info.textContent = tl("PIN musi mieć od 4 do 8 cyfr."); return; }
      st.pin = pin.value; DB.save(); pin.value = ""; info.textContent = tl("PIN zmieniony.");
    })]));
    sc.appendChild(s);
    s = sec(tl("Dane"));
    s.appendChild(p(tl("Dane są tylko w pamięci tej aplikacji. Aplikacja nie ma dostępu do internetu ani aparatu. Mikrofon działa tylko podczas gier głosowych, po Twojej zgodzie, a dźwięk nie jest zapisywany. Odinstalowanie aplikacji kasuje dane.")));
    s.appendChild(btns([
      twice(tl("Usuń profil: {0}", esc(c.name)), tl("Dotknij jeszcze raz, aby usunąć na zawsze"), function () { DB.removeChild(c.id); DB.save(); tab = "child"; if (DB.get().children.length) App.panel(); else App.start(); }),
      twice(tl("Usuń wszystkie dane"), tl("Dotknij jeszcze raz, aby usunąć na zawsze"), function () { DB.reset(); DB.save(); tab = "child"; App.start(); })
    ]));
    sc.appendChild(s);
    s = sec(tl("O programie"));
    s.appendChild(p(tl("AC Uklara Kids na Androida, wersja {0}. Aquarius Codex. Ćwiczenia pochodzą z programu AC Uklara Kids na Windows.", App.version)));
    s.appendChild(p(C.note, "muted"));
    s.appendChild(p(tl("Obrazki emoji: Noto Color Emoji, Google, licencja SIL OFL 1.1."), "muted"));
    sc.appendChild(s);
  }
  return { fresh: fresh, again: again, top: function () { if (shown) shown(); }, pin: pinScreen, panel: panel, openTab: function (t) { tab = t; } };
})();
