/* Gry głosowe w Chrome z udawanym mikrofonem Androida: zgoda, odmowa, nagrody, pauza, wyłączanie mikrofonu, zrzuty.
   Użycie: node mikrofon.js <folder na zrzuty> */
const { chromium } = require("playwright-core"), path = require("path"), out = process.argv[2], W = require("./wspolne.js");
const url = "file://" + path.resolve(__dirname, "../app/src/main/assets/index.html");
let fail = 0; const ok = (n, c) => { console.log((c ? "ok   " : "BŁĄD ") + n); if (!c) fail++; };
const fake = () => {
  const M = window.__mic = { on: false, starts: 0, allowed: false, answer: "ok", kind: "", amp: .1, t0: 0, sent: 0, log: [], cyc: null };
  window.VoxaAndroid = { load: () => sessionStorage.v || "", save: s => { sessionStorage.v = s; return true; }, ttsStatus: () => "missing", immersive() {}, recheckTts() {}, openTtsSettings() {}, stopSpeech() {}, speak: () => false,
    micAllowed: () => M.allowed, askMic() { setTimeout(() => { if (M.answer === "ok") M.allowed = true; window.onVoxaMic(M.answer); }, 20); }, openAppSettings() { M.settings = 1; }, close() { M.closed = 1; },
    micStart() { if (!M.allowed) return false; M.on = true; M.starts++; M.t0 = performance.now(); M.sent = 0; return true; }, micStop() { M.on = false; },
    micRead() {
      if (!M.on) return ""; const now = Math.floor((performance.now() - M.t0) / 20); let n = Math.min(50, now - M.sent); M.sent = now; if (n <= 0) return "";
      const b = new Uint8Array(n * 640); for (let i = 0; i < n * 320; i++) {
        const t = (M.i = (M.i || 0) + 1) / 16000, sec = performance.now() - M.t0; let k = sec < 1700 ? "" : M.cyc ? M.cyc(t) : M.kind, x = (Math.random() - .5) * .0008;
        if (k === "voice") { M.ph = (M.ph || 0) + 2 * Math.PI * (M.f || 300) / 16000; x += M.amp * (Math.sin(M.ph) + .4 * Math.sin(2 * M.ph)); } else if (k === "blow") { M.z = (M.z || 0) * .85 + (Math.random() - .5) * .5; x += M.amp * M.z; } else if (k === "hiss") x += M.amp * (Math.random() - .5);
        const v = Math.max(-32768, Math.min(32767, Math.round(x * 32767))) & 65535; b[2 * i] = v & 255; b[2 * i + 1] = v >> 8; }
      let s = ""; for (const c of b) s += String.fromCharCode(c); return btoa(s);
    } };
};
const PLAY = { balloon: "voice", frog: "puls", wake: "voice", plane: "voice", snake: "voice", dandelion: "blow", mouse: "voice", parrot: "puls", train: "tura", fog: "voice", woodpecker: "", rainbow: "voice", sleep: "" };
async function one(b, key, size, tag, low) {
  const p = await b.newPage({ viewport: { width: size[0], height: size[1] } }), err = []; p.on("pageerror", e => err.push(String(e.stack))); p.on("console", m => m.type() === "error" && err.push(m.text()));
  await p.addInitScript(fake); await p.goto(url); await W.nowyProfil(p, "Zosia", low ? "asd" : "wspomagajacy"); if (low) await p.click("text=Zaczynamy");
  await p.evaluate(([key, k]) => {
    Say.fast = true; const M = __mic; M.allowed = true; DB.child(1).safety = true; const c = DB.data(1).settings.voice = { balloon_goal_s: 1.5, snake_need_s: 1.5, blow_need_s: 1, mouse_need_s: 1.5, fog_need_s: 2, train_need_s: 1, train_wait_s: 1, frog_leaves: 3 };
    M.kind = k; M.amp = key === "mouse" ? .004 : .1; if (k === "puls") M.cyc = t => t % 1.3 < .25 ? "voice" : ""; if (k === "tura") M.cyc = t => t % 3 < 1.4 ? "voice" : "";
    if (key === "rainbow") setInterval(() => { M.f = 210 + (performance.now() % 1200) / 1200 * 260; }, 20);
    if (key === "rainbow") M.cyc = () => performance.now() % 1200 < 800 ? "voice" : "";
    if (key === "plane") M.f = 233;
    App.game(key, App.home);
  }, [key, PLAY[key]]);
  await p.waitForTimeout(3300); await p.screenshot({ path: `${out}/mic_${tag}_${key}_a.jpg`, type: "jpeg" }); await p.waitForTimeout(key === "plane" ? 6500 : 2600); await p.screenshot({ path: `${out}/mic_${tag}_${key}_b.jpg`, type: "jpeg" });
  const r = await p.evaluate(() => ({ n: App.screen().game.rewards, badge: document.querySelector(".mic").textContent, on: __mic.on })); await p.click('.head button[aria-label="Zamknij"]');
  const off = await p.evaluate(() => !__mic.on && DB.data(1).events.some(e => e.type === "game")); await p.close(); return { key, tag, ...r, off, err };
}
(async () => {
  const b = await chromium.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", args: ["--autoplay-policy=no-user-gesture-required"] });
  const p = await b.newPage({ viewport: { width: 390, height: 780 } }), err = []; p.on("pageerror", e => err.push(String(e.stack))); await p.addInitScript(fake); await p.goto(url); await W.nowyProfil(p, "Zosia", "wspomagajacy");
  await p.evaluate(() => { Say.fast = true; App.open("voice"); }); await p.click("text=Wiatrak"); ok("najpierw wyjaśnienie mikrofonu", await p.locator("text=Ta gra słucha głosu dziecka").isVisible() && await p.evaluate(() => !__mic.starts)); await p.screenshot({ path: `${out}/mic_zgoda.jpg`, type: "jpeg" });
  await p.evaluate(() => { __mic.answer = "no"; }); await p.click("text=Włącz mikrofon"); await p.waitForTimeout(80); ok("odmowa wraca do listy", await p.locator("text=Skacząca żabka").isVisible());
  await p.evaluate(() => { __mic.answer = "blocked"; }); await p.click("text=Wiatrak"); await p.click("text=Włącz mikrofon"); await p.waitForTimeout(80); await p.click("text=Otwórz ustawienia"); ok("zablokowana zgoda prowadzi do ustawień", await p.evaluate(() => __mic.settings === 1));
  await p.evaluate(() => { __mic.allowed = true; onVoxaPause(); onVoxaResume(); }); ok("po powrocie z ustawień gra rusza", await p.evaluate(() => !!App.screen() && __mic.on));
  await p.waitForTimeout(2000); const b0 = await p.evaluate(() => { __mic.kind = "voice"; return 0; }); await p.waitForTimeout(500); await p.click(".head .pyt"); const x = await p.evaluate(() => App.screen().game.t); await p.waitForTimeout(400); ok("pytajnik zatrzymuje grę", await p.evaluate(x => App.screen().game.t - x < .06, x)); await p.click("text=Wracam"); await p.waitForTimeout(200); ok("po pytajniku gra trwa", await p.evaluate(x => App.screen().game.t > x, x));
  await p.evaluate(() => onVoxaPause()); ok("mikrofon wyłączony po wyjściu z aplikacji", await p.evaluate(() => !__mic.on)); await p.evaluate(() => onVoxaResume()); ok("i włączony po powrocie", await p.evaluate(() => __mic.on));
  await p.evaluate(() => window.onVoxaBack()); ok("Wstecz kończy grę i wyłącza mikrofon", await p.evaluate(() => !__mic.on && !App.screen()));
  await p.evaluate(() => { __mic.allowed = false; __mic.answer = "no"; App.open("calm"); }); await p.click("text=Usypianie misia"); ok("zasady spokojnego oddechu", await p.locator("text=Przy padaczce").isVisible()); await p.screenshot({ path: `${out}/mic_zasady.jpg`, type: "jpeg" }); await p.click("text=Rozumiem"); await p.click("text=Ćwicz bez mikrofonu"); ok("Usypianie misia działa bez mikrofonu", await p.evaluate(() => App.screen().game.guide === true && !__mic.on));
  await p.evaluate(() => { DB.child(1).voice_games = false; __mic.allowed = true; App.game("sleep", App.home); }); ok("wyłączone gry głosowe: miś bez mikrofonu", await p.evaluate(() => App.screen().game.guide === true && !__mic.on)); await p.evaluate(() => App.home()); ok("i brak gier w menu", !(await p.locator("text=Gry głosowe").isVisible()));
  await p.evaluate(() => { DB.child(1).voice_games = true; App.home(); }); await p.click('.head button[aria-label="Zamknij"]'); ok("X w menu zamyka aplikację", await p.evaluate(() => __mic.closed === 1)); ok("bez błędów " + err, !err.length);
  const jobs = Object.keys(PLAY).flatMap(k => [[k, [390, 780], "tel", 0], [k, [780, 360], "poz", 1]]), res = [];
  await Promise.all([0, 1, 2, 3].map(async () => { while (jobs.length) { const j = jobs.shift(); res.push(await one(b, j[0], j[1], j[2], j[3])); } }));
  res.forEach(r => { const need = !["woodpecker", "sleep"].includes(r.key); if (r.err.length || !r.off || !r.on || (need && !r.n) || !/działa/.test(r.badge)) ok(`${r.key} ${r.tag}: nagrody ${r.n}, ${r.badge}, ${r.err}`, false); });
  ok("gry: " + res.length + " przebiegów, nagrody " + res.map(r => r.key + " " + r.n).join(", "), res.length === 26);
  await b.close(); process.exit(fail ? 1 : 0);
})().catch(e => { console.log("BŁĄD testu", String(e).slice(0, 600)); process.exit(1); });
