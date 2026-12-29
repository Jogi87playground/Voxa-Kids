/* Sprawdza zasady: awans po 3 rundach, PIN, zapis, limit sesji, panel, historyjki, sylaby, tablicę, wyciszenie. */
const { chromium } = require("playwright-core"), path = require("path"), out = process.argv[2], W = require("./wspolne.js");
const url = "file://" + path.resolve(__dirname, "../app/src/main/assets/index.html");
let fail = 0; const ok = (n, c) => { console.log((c ? "ok   " : "BŁĄD ") + n); if (!c) fail++; };
(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome" });
  const ctx = await browser.newContext({ locale: "pl-PL", viewport: { width: 390, height: 780 }, hasTouch: true }), p = await ctx.newPage(), err = [];
  p.on("pageerror", e => err.push(String(e.stack))); p.on("console", m => { if (m.type() === "error") err.push(m.text()); });
  const has = t => p.locator(`text=${t}`).first().isVisible(), shot = n => p.screenshot({ path: `${out}/op_${n}.jpg`, type: "jpeg" }), pin = async c => { for (const x of c) await p.click(`.pad button:text-is("${x}")`); await p.click('.pad button:text-is("OK")'); };
  const quick = () => p.evaluate(() => { Say.fast = true; Object.values(C.paces).forEach(x => { x.pre_ms = 0; x.post_ms = 0; }); });
  const play = (good) => p.evaluate(async good => { const e = App.ex(); for (let g = 0; g < 40; g++) { const q = e.state(); if (q.idx >= q.n) return q.results; const i = q.idx; const w = q.opts.find(b => b.voxaValue !== q.t.target), r = q.opts.find(b => b.voxaValue === q.t.target); if (!good) w.click(); r.click(); while (e.state().idx === i) await new Promise(z => setTimeout(z, 5)); } }, good);
  await p.goto(url); ok("na początku logo i Aquarius Codex", await has("Aquarius Codex")); await quick();
  await p.click(".splash"); ok("najpierw wybór języka, polski zaznaczony według systemu", await p.locator(".jezyki button").count() === 7 && (await p.textContent(".jezyki .on")) === "Polski"); await shot("jezyk"); await p.click(".foot .prim");
  ok("potem licencja", await has("Przeczytaj licencję") && await p.locator(".licencja h2, .licencja p").count() === 0); await shot("licencja"); await p.click("text=Przeczytaj licencję >> nth=-1"); ok("licencja do przeczytania na miejscu", (await p.textContent(".licencja")).length > 2000); await p.click("text=Zwiń licencję");
  await p.reload(); await p.click(".splash"); ok("bez akceptacji licencja wraca", await has("Akceptuję licencję")); await quick(); await p.click("text=Akceptuję licencję");
  ok("bez zgody nie można przejść dalej", await p.isDisabled("text=Dalej")); await p.click("text=Rozumiem, że aplikacja"); await p.click("text=Dalej");
  await p.click("text=Dalej"); ok("bez imienia nie startuje", await has("Wpisz imię dziecka."));
  await p.fill("#f-name", '<b>Zo"sia'); await p.click("text=Dalej"); await p.click("text=Pomiń wywiad"); await p.selectOption("#f-prof", "wspomagajacy"); await p.click("text=Zaczynamy"); await p.waitForSelector(".menu");
  ok("imię pokazane dosłownie", (await p.textContent(".head .t")) === '<b>Zo"sia');
  await p.evaluate(() => App.play("math", "add"));
  for (let i = 0; i < 3; i++) { await play(true); if (i < 2) { ok("po rundzie " + (i + 1) + " poziom bez zmian", await p.evaluate(() => DB.step(1, "math", "add") === 2)); await p.waitForTimeout(700); await p.click("text=Jeszcze raz"); } }
  await shot("wygrana");
  ok("po 3 rundach poziom 3", await p.evaluate(() => DB.step(1, "math", "add") === 3 && DB.step(1, "math", "sub") === 2));
  await p.waitForTimeout(700); await p.click("text=Jeszcze raz"); ok("nowa runda na poziomie 3", await p.evaluate(() => App.ex().cfg.level === 3));
  for (let i = 0; i < 3; i++) { await play(false); await p.waitForTimeout(700); await p.click("text=Jeszcze raz"); }
  ok("po 3 słabych rundach poziom 2", await p.evaluate(() => DB.step(1, "math", "add") === 2));
  for (let i = 0; i < 3; i++) { await play(false); await p.waitForTimeout(700); await p.click("text=Jeszcze raz"); }
  ok("nie schodzi poniżej poziomu startowego", await p.evaluate(() => DB.step(1, "math", "add") === 2));
  await p.evaluate(() => { const q = App.ex().state(); q.opts.find(b => b.voxaValue !== q.t.target).click(); }); await p.waitForTimeout(650);
  const runs = await p.evaluate(() => DB.data(1).runs.length); await p.click("text=Od nowa"); ok("przerwana runda się nie liczy", await p.evaluate(n => DB.data(1).runs.length === n && App.ex().state().idx === 0, runs));
  await p.evaluate(() => window.onVoxaBack()); ok("Wstecz: lista ćwiczeń", await has("Dodawanie")); await p.evaluate(() => window.onVoxaBack()); ok("Wstecz: menu", await has("Wyciszenie")); ok("Wstecz w menu oddaje sterowanie", await p.evaluate(() => window.onVoxaBack() === "0"));
  await p.reload(); await p.click(".splash"); ok("po włączeniu wybór dziecka", await has("Kto dziś ćwiczy?") && await has("Witaj ponownie!") && await has("Nowy profil") && !(await has("Akceptuję licencję"))); await p.click(".wybor .last"); ok("dane zostają po ponownym uruchomieniu", await p.evaluate(() => DB.data(1).runs.length === 9)); await quick();
  await p.click("text=Opiekun"); await pin("9999"); ok("zły PIN nie wpuszcza", await has("To nie ten PIN")); await shot("pin");
  for (let i = 0; i < 4; i++) await pin("9999"); await pin("1234"); ok("po 5 pomyłkach blokada", await has("Za dużo prób")); 
  await p.reload(); await quick(); await W.wybor(p); await p.click("text=Opiekun"); await pin("1234"); ok("dobry PIN wpuszcza", await has("Panel opiekuna"));
  await shot("dziecko"); for (const [t, n] of [["Ćwiczenia", "cw"], ["Poziomy", "poziomy"], ["Wyniki", "wyniki"], ["Program", "program"]]) { await p.click(`.tabs button:text-is("${t}")`); await shot(n); }
  await p.click('.tabs button:text-is("Poziomy")'); await p.click("text=Cofnij zmianę"); ok("cofnięcie zmiany poziomu", await p.evaluate(() => DB.step(1, "math", "add") === 3));
  await p.click('.tabs button:text-is("Ćwiczenia")'); await p.click("text=Historyjki"); await p.click('.tabs button:text-is("Dziecko")');
  await p.selectOption("select >> nth=0", "spokojny"); await shot("dziecko2");
  await p.evaluate(() => { DB.child(1).session = 3; DB.child(1).ritual_after = "spacer"; }); await p.click("text=Zacznij ćwiczenia"); ok("powitanie", await has("Potem: spacer")); await shot("rytual");
  await p.click("text=Zaczynamy"); ok("ukryty moduł nie jest widoczny", !(await has("Historyjki"))); await shot("menu_szare");
  await p.evaluate(() => App.play("math", "add")); await shot("szare"); await p.evaluate(() => App.expire());
  await p.evaluate(() => { const q = App.ex().state(); q.opts.find(b => b.voxaValue === q.t.target).click(); }); await p.waitForSelector("text=Cisza"); await shot("cisza"); ok("koniec sesji po dokończonym zadaniu", await has("Teraz spacer"));
  await p.click("text=Boli mnie"); ok("potrzeba zapisana", await p.evaluate(() => DB.data(1).events.some(e => e.type === "calm_need")));
  await p.reload(); await W.wybor(p); await p.waitForSelector("text=Cisza"); ok("Cisza zostaje po ponownym uruchomieniu", !(await has("Matematyka")));
  await p.click("text=Oddychaj z kołem"); await p.waitForTimeout(1500); await shot("oddech"); await p.click(".head button:not(.pyt)"); ok("powrót do Ciszy", await has("Cisza"));
  await p.click("text=Opiekun"); await pin("1234"); await p.evaluate(() => { DB.child(1).session = 0; DB.applyProfile(DB.child(1), "wspomagajacy"); App.startChild(); }); await quick();
  const n = await p.evaluate(() => [C.stories.length, C.syllables.lessons.length]);
  await p.evaluate(() => App.open("stories")); await p.click(".list button >> nth=0"); await shot("historyjka"); for (let i = 0; i < 3; i++) await p.click("text=Dalej"); await shot("pytanie"); await p.click("text=Poprosić o przerwę"); await p.waitForSelector("text=Koniec historyjki"); ok("historyjka z pytaniem", true);
  await p.evaluate(() => App.open("syllables")); const cnt = await p.locator(".list button").count(); ok("wszystkie lekcje: " + cnt, cnt === n[1]);
  for (let i = 0; i < cnt; i++) { await p.evaluate(() => App.open("syllables")); await p.locator(".list button").nth(i).click(); if (i === 0 || i === 9 || i === cnt - 1) await shot("lekcja" + i);
    const cut = await p.evaluate(async () => { let b = 0; for (let k = 0; k < 40; k++) { if (document.querySelector(".win")) break; const h = document.querySelector(".side .prompt"); if (h.scrollWidth > h.clientWidth + 2) b++; document.querySelector(".foot .w").click(); } return b; }); if (cut || !(await has("Lekcja skończona"))) ok("lekcja " + i + " ucięte " + cut, false); }
  await p.evaluate(() => { DB.child(1).word_level = 5; DB.child(1).tiles = 16; App.open("aac"); }); await shot("aac16"); await p.locator(".cards button").first().click(); await p.click(".core >> text=chcę"); await p.click("text=Powiedz"); await shot("aac_zdanie"); ok("zdanie na tablicy", await p.evaluate(() => DB.data(1).events.some(e => e.type === "sentence" && e.info.labels.length === 2)));
  await p.evaluate(() => { DB.child(1).tiles = 4; App.open("aac"); }); await shot("aac4");
  await p.evaluate(() => App.open("calm")); await p.click("text=Jedna rzecz"); await p.waitForTimeout(2500); await shot("jedna");
  ok("lektor nie czyta emoji ani strzałek", await p.evaluate(() => Say.log.length > 0 && !Say.log.some(x => /[\u2190-\u2BFF]|[\uD83C-\uDBFF]/.test(x))));
  // pytajnik: jest w każdym ćwiczeniu i module, ma treść, a ćwiczenie rusza dalej po zamknięciu
  const helps = await p.evaluate(async () => {
    const bad = [], sleep = ms => new Promise(r => setTimeout(r, ms)); let n = 0;
    const check = name => { const b = document.querySelector(".head .pyt"); if (!b || b.nextSibling.textContent.trim().length > 14) return bad.push(name + " brak"); b.click(); const t = document.querySelector(".pomoc"); if (!t || t.textContent.length < 200 || /undefined|null/.test(t.textContent)) bad.push(name + " treść"); n++; if (window.onVoxaBack() !== "1" || document.querySelector(".pomoc")) bad.push(name + " zamknięcie"); };
    DB.child(1).session = 0;
    for (const t of Object.keys(C.tracks)) for (const m of Object.keys(C[t].modes)) { App.play(t, m); await sleep(1); check(t + "/" + m); }
    for (const m of ["mul", "add", "count"]) { App.play("math", m); await sleep(1); document.querySelector(".head .pyt").click(); if (!document.querySelector(".pomoc .artykul canvas")) bad.push(m + " bez metody"); window.onVoxaBack(); }
    App.play("math", "add"); await sleep(5); { const q = App.ex().state(), i = q.idx; q.opts.find(b => b.voxaValue === q.t.target).click(); document.querySelector(".head .pyt").click(); await sleep(400); if (App.ex().state().idx !== i) bad.push("zadanie uciekło pod pomocą"); window.onVoxaBack(); if (App.ex().state().idx !== i + 1) bad.push("ćwiczenie stoi po pomocy"); }
    for (const id of ["aac"]) { App.open(id); check(id); }
    for (const [id, k] of [["stories", 0], ["syllables", 0], ["calm", 1], ["calm", 2]]) { App.open(id); document.querySelectorAll(".list button")[k].click(); check(id + k); }
    DB.child(1).safety = true; for (const g of Object.keys(C.voice.games)) if (!/^calm/.test(g)) { App.game(g, App.home); await sleep(60); check(g); }
    return { n, bad };
  }); ok("pytajniki: " + helps.n + " " + helps.bad.join("; "), !helps.bad.length && helps.n >= 55);
  // poradnik: przykłady zawsze się zgadzają, także po losowaniu
  ok("poradnik: 9 metod, przykłady poprawne", await p.evaluate(() => { let bad = 0; METODY.forEach((m, i) => { App.methodPage(i); for (let k = 0; k < 40; k++) { document.querySelectorAll(".przyklad").forEach(x => { const t = x.querySelector("h3").textContent.match(/(\d+) ([+−×÷]) (\d+) = (\d+)/); if (t) { const a = +t[1], b = +t[3], r = { "+": a + b, "−": a - b, "×": a * b, "÷": a / b }[t[2]]; if (r !== +t[4] || r <= 0) bad++; } if (/undefined|NaN/.test(x.textContent) || x.querySelectorAll("li").length < 2) bad++; x.querySelector("button").click(); }); } }); return METODY.length === 9 && !bad; }));
  // wywiad, drugi profil i limit czasu
  await p.evaluate(() => App.chooser()); await p.click("text=Nowy profil"); await pin("1234"); await p.click("text=Rozumiem, że aplikacja"); await p.click("text=Dalej"); await p.fill("#f-name", "Antek"); await p.click("text=Dalej"); await p.click("text=5–6"); await p.click("text=Dalej"); await p.click("text=napady opanowane"); await p.click("text=Dalej"); for (let i = 0; i < 3; i++) await p.click("text=Dalej"); await p.click('.pyt2 button:text-is("5")'); await p.click("text=Dalej"); await shot("propozycja"); ok("wywiad: powody propozycji", await has("padaczka lub napady")); await p.click("text=Zaczynamy"); await p.click("text=Zaczynamy");
  ok("po napadach gry głosowe wyłączone", !(await has("Gry głosowe")) && await p.evaluate(() => DB.child(2).session === 5 && DB.child(2).profile === "spokojny" && !DB.child(2).voice_games));
  await p.evaluate(() => { onVoxaPause(); DB.child(2).left = 120000; DB.save(); }); await p.evaluate(() => { const c = DB.child(2); App.chooser(); c.leftAt = Date.now() - 60000; }); await p.click(".wybor .last"); await p.waitForSelector(".menu"); await p.evaluate(() => onVoxaPause());
  ok("czas sesji nie liczy się od nowa po ponownym otwarciu", await p.evaluate(() => DB.child(2).left <= 120000 && DB.child(2).left > 100000));
  await p.click('.head button[aria-label="Zamknij"]'); ok("X w menu zamyka", await p.locator(".splash").isVisible()); await p.click(".splash"); ok("dwoje dzieci do wyboru, ostatnie pierwsze", (await p.textContent(".wybor .menu button")).includes("Antek") && await has("Zosia") === false && await p.locator(".wybor .menu button").count() === 3); await shot("wybor");
  await p.click(".wybor .last"); await p.click("text=Opiekun"); await pin("1234"); await p.click("text=Powtórz wywiad"); await p.click("text=Pomiń wywiad"); await p.selectOption("#f-prof", "wspomagajacy"); await p.click("text=Zastosuj"); ok("powtórzony wywiad nie włącza wyłączonych gier", await p.evaluate(() => DB.child(2).profile === "wspomagajacy"));
  // Wsparcie: linki tylko po podaniu PIN-u, licencje do przeczytania bez PIN-u
  await p.evaluate(() => { window.__url = []; window.VoxaAndroid = { openLink: u => __url.push(u) }; App.home(); });
  await p.click(".menu .wsparcie"); await shot("wsparcie"); ok("Wsparcie: cztery adresy", (await p.textContent(".list")).match(/aquariuscodex\.com|tiktok\.com\/@jogin87|facebook\.com|ko-fi\.com\/jogin87/g).length === 4);
  for (let i = 0; i < 4; i++) { await p.locator(".list button").nth(i).click(); if (!i) ok("link czeka na PIN", await p.evaluate(() => !__url.length)); await pin("1234"); }
  ok("po PIN-ie otwierają się właściwe strony", await p.evaluate(() => __url.join(" ")) === "https://aquariuscodex.com https://www.tiktok.com/@jogin87 https://www.facebook.com/profile.php?id=100024754463985 https://ko-fi.com/jogin87");
  for (const [i, min] of [[4, 2000], [5, 2000], [6, 5000]]) { await p.locator(".list button").nth(i).click(); const n = (await p.textContent(".licencja")).length; ok("tekst licencji " + (i - 3) + ": " + n + " znaków", n > min); await p.evaluate(() => onVoxaBack()); }
  await p.evaluate(() => { delete window.VoxaAndroid; App.home(); });
  // zmiana języka w panelu: dane dziecka zostają
  await p.click("text=Opiekun"); await pin("1234"); await p.click('.tabs button:text-is("Program")'); await Promise.all([p.waitForNavigation(), p.selectOption(".screen select >> nth=0", "de")]); await p.waitForFunction(() => window.App && LANG === "de"); await p.waitForTimeout(300); await shot("panel_de");
  ok("zmiana języka zostawia dane", await p.evaluate(() => DB.get().children.length === 2 && DB.child(2).name === "Antek" && DB.data(1).runs.length > 5));
  await p.evaluate(() => { DB.get().lang = "pl"; DB.save(); }); await p.goto("about:blank"); await p.goto(url); await p.click(".splash"); await quick();
  await p.evaluate(() => { DB.removeChild(2); DB.save(); });
  await p.evaluate(() => { DB.get().cur = 1; App.chooser(); App.startChild(); App.panel(); }); await p.click('.tabs button:text-is("Program")'); await p.click("text=Usuń wszystkie dane"); ok("jedno dotknięcie nie kasuje", await p.evaluate(() => DB.get().children.length === 1)); await p.click("text=Dotknij jeszcze raz"); await p.waitForTimeout(400); if (await p.locator(".splash").count()) await p.click(".splash"); await shot("po_kasowaniu"); ok("kasowanie danych", await p.evaluate(() => DB.get().children.length === 0));
  // dane z wersji 1.1 (bez języka i licencji): dziecko i wyniki zostają, a język i licencja pojawiają się raz
  const old = await ctx.newPage(); old.on("pageerror", e => err.push(String(e.stack))); await old.goto(url); await old.evaluate(d => { onpagehide = null; localStorage.setItem("voxa", d); DB.save = () => {}; }, require("fs").readFileSync(path.join(__dirname, "dane_1.1.json"), "utf8")); await old.reload();
  await old.click(".splash"); ok("po aktualizacji z 1.1: język", await old.locator(".jezyki").isVisible()); await old.click(".foot .prim"); await old.click("text=Akceptuję licencję"); ok("po aktualizacji z 1.1: dziecko zostaje", (await old.textContent(".wybor .last")).includes("Zosia")); await old.click(".wybor .last"); await old.waitForSelector(".menu"); ok("po aktualizacji z 1.1: wyniki zostają", await old.evaluate(() => DB.data(1).runs.length === 4 && DB.step(1, "math", "add") === 3));
  ok("bez błędów skryptu " + err.slice(0, 3), !err.length);
  await browser.close(); process.exit(fail ? 1 : 0);
})().catch(e => { console.log("BŁĄD testu", String(e).slice(0, 600)); process.exit(1); });
