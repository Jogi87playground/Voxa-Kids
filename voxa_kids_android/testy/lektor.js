/* Udaje Androida z polskim głosem: kolejność mówienia, późny start głosu, zapis, powrót do aplikacji. */
const { chromium } = require("playwright-core"), path = require("path"), W = require("./wspolne.js");
let fail = 0; const ok = (n, c) => { console.log((c ? "ok   " : "BŁĄD ") + n); if (!c) fail++; };
(async () => {
  const b = await chromium.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome" }), p = await b.newPage(), err = [];
  p.on("pageerror", e => err.push(String(e.stack)));
  await p.addInitScript(() => {
    let st = "start", cur = 0; const T = window.__tts = { log: [], ms: 150, full: [] };
    window.VoxaAndroid = { load: () => sessionStorage.v || "", save: s => { sessionStorage.v = s; return true; }, ttsStatus: () => st, immersive: x => T.full.push(x), recheckTts() {}, openTtsSettings() { T.opened = 1; },
      stopSpeech() { if (cur) { const c = cur; cur = 0; clearTimeout(T.t); setTimeout(() => window.onVoxaTts(c), 0); } },
      speak(id, text, rate) { this.stopSpeech(); T.log.push({ text, rate, at: performance.now() }); cur = id; T.t = setTimeout(() => { cur = 0; T.log[T.log.length - 1].end = performance.now(); window.onVoxaTts(id); }, T.ms); return true; } };
    T.ready = s => { st = s; window.onVoxaTtsStatus(s); };
  });
  await p.goto("file://" + path.resolve(__dirname, "../app/src/main/assets/index.html")); await W.nowyProfil(p, "Zosia", "asd");
  ok("zakładanie profilu bez pełnego ekranu", await p.evaluate(() => __tts.full.indexOf(false) > 0)); await p.waitForSelector("text=Cześć, Zosia");
  ok("cisza, gdy głos jeszcze nie gotowy", await p.evaluate(() => !__tts.log.length));
  await p.evaluate(() => __tts.ready("ok")); await p.waitForTimeout(50);
  ok("powitanie po starcie głosu", await p.evaluate(() => __tts.log[0].text === "Cześć, Zosia. Teraz ćwiczymy."));
  await p.click("text=Zaczynamy"); await p.evaluate(() => { __tts.log.length = 0; App.play("reading", "find_letter"); }); await p.waitForTimeout(1900);
  let l = await p.evaluate(() => __tts.log); ok("polecenie, pauza 1,4 s, litera", l.length === 2 && l[0].text === "Znajdź literę" && l[1].text.length === 1 && l[1].at - l[0].end >= 1390);
  await p.evaluate(() => { __tts.log.length = 0; App.play("math", "add"); }); await p.waitForTimeout(400);
  const r = await p.evaluate(async () => { const q = App.ex().state(), t0 = performance.now(); __tts.ms = 800; q.opts.find(x => x.voxaValue === q.t.target).click(); while (App.ex().state().idx === 0) await new Promise(z => setTimeout(z, 5)); return { took: performance.now() - t0, log: __tts.log.map(x => x.text), tgt: q.t.target }; });
  ok("następne zadanie po wyniku i pauzie (" + Math.round(r.took) + " ms)", r.took > 1980 && r.took < 2300 && r.log[1] === String(r.tgt));
  ok("mówi działanie: " + r.log[0], /^Ile to jest: \d+ dodać \d+\?$/.test(r.log[0]));
  await p.waitForTimeout(1000); const n = await p.evaluate(() => __tts.log.length); await p.evaluate(() => { onVoxaPause(); onVoxaResume(); }); await p.waitForTimeout(30); ok("po powrocie powtarza polecenie", await p.evaluate(n => __tts.log.length === n + 1, n));
  // cała matematyka z treścią: czy zdania są poprawne
  const s = await p.evaluate(() => { const o = new Set(); for (let v = 1; v <= 4; v++) Z.make("math", "story", { level: v, trials: 30, choices: 3 }, Rnd(Math.random), 1).forEach(t => o.add(Tasks.math.say({}, t))); return [...o]; });
  ok("treści bez „1 jabłek” i podobnych", !s.some(x => /\d/.test(x) || /undefined|NaN/.test(x) || /(pięć|sześć|siedem|osiem|dziewięć|dziesięć|naście) (pudełka|talerzyki|jabłka|truskawki|piłki)/.test(x) || /(dwa|trzy|cztery) (jabłek|truskawek|kwiatków|pudełek|talerzyków)/.test(x) || /dwa (truskawki|gwiazdki|piłki|rybki)/.test(x) || /dwie (jabłka|klocki|motyle|kwiatki|pudełka|talerzyki)/.test(x))); console.log("     " + s.filter((_, i) => i % 25 === 0).slice(0, 5).join("\n     "));
  const g = await p.evaluate(() => [Polski.num(2, "f") + " truskawki", Polski.num(22, "f"), Polski.num(2, "m"), Polski.num(12, "f"), Polski.num(145, "m"), Polski.say("Cena to 1 zł, płacisz 2 zł. Teraz 5 zł, 22 zł, 14 zł"), Polski.say("Teraz jest 14:30. Ustaw na zegarze godzinę 21:05"), Polski.say("Ustaw na zegarze godzinę 3:00"), Polski.say("0:15")]);
  const want = ["dwie truskawki", "dwadzieścia dwie", "dwa", "dwanaście", "sto czterdzieści pięć", "Cena to jeden złoty, płacisz dwa złote. Teraz pięć złotych, dwadzieścia dwa złote, czternaście złotych", "Teraz jest czternasta trzydzieści. Ustaw na zegarze godzinę dwudziestą pierwszą zero pięć", "Ustaw na zegarze godzinę trzecią", "zerowa piętnaście"];
  ok("odmiana liczb, złotych i godzin " + g.filter((x, i) => x !== want[i]), g.every((x, i) => x === want[i]));
  const all = await p.evaluate(() => { const o = []; ["day_parts", "clock_read", "clock_set", "coins_know", "shop_pay", "shop_change"].forEach(m => { for (let l = 1; l <= 5; l++) Z.make("life", m, { level: l, trials: 20, choices: 3 }, Rnd(Math.random), 1).forEach(t => { const x = Tasks.life.say({ mode: m }, t); o.push(...[].concat(x).map(Polski.say)); }); }); return o; });
  ok("zegar i sklepik bez skrótów i cyfr (" + all.length + " poleceń)", !all.some(x => /\d|zł(?![oa])|godz\.|undefined/.test(x)));
  ok("dane zapisane przez aplikację", await p.evaluate(() => JSON.parse(sessionStorage.v).children[0].name === "Zosia")); ok("bez błędów " + err, !err.length);
  await b.close(); process.exit(fail ? 1 : 0);
})().catch(e => { console.log("BŁĄD testu", String(e).slice(0, 500)); process.exit(1); });
