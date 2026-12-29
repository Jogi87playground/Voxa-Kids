/* Automat przechodzi wszystkie ćwiczenia na wszystkich poziomach i szuka błędów oraz uciętych elementów.
   Użycie: node ekrany.js <folder na zrzuty> [język, domyślnie pl] [ekrany, np. telefon,tablet]   (wymaga playwright-core i Chrome) */
const { chromium } = require("playwright-core"), path = require("path"), fs = require("fs"), W = require("./wspolne.js");
const out = process.argv[2], LANG = process.argv[3] || "pl", only = process.argv[4], page0 = "file://" + path.resolve(__dirname, "../app/src/main/assets/index.html");
const VIEWS = { telefon: [360, 740], telefon_poziomo: [740, 340], tablet: [1280, 760], tablet_pion: [800, 1200] };
fs.mkdirSync(out, { recursive: true });

async function run(browser, name, size, part, parts) {
  const ctx = await browser.newContext({ viewport: { width: size[0], height: size[1] }, deviceScaleFactor: 1, hasTouch: true });
  const page = await ctx.newPage(), errors = [], net = [];
  page.on("pageerror", e => errors.push(String(e.stack)));
  page.on("console", m => { if (m.type() === "error") errors.push(m.text()); });
  page.on("request", r => { if (!/^(file|data):/.test(r.url())) net.push(r.url()); });
  await page.addInitScript(() => { window.JEZYKI = { braki: {} }; });          // aplikacja zapisuje tu teksty bez tłumaczenia
  await page.goto(page0);
  await W.nowyProfil(page, "Zosia", "wspomagajacy", LANG);
  await page.waitForSelector(".menu");
  await page.screenshot({ path: `${out}/${name}_01_menu.jpg`, type: "jpeg" });
  const plan = await page.evaluate(() => {
    Say.fast = true; Object.values(C.paces).forEach(p => { p.pre_ms = 0; p.post_ms = 0; });
    const l = [];
    Object.keys(C.tracks).forEach(t => Object.keys(C[t].modes).forEach(m => (C.tracks[t].ladders[m] || [t === "logic" ? 3 : 3]).forEach(s => l.push([t, m, s]))));
    return l;
  });
  let trials = 0; const bad = {}, mine = plan.filter((_, i) => i % parts === part);
  for (const [t, m, s] of mine) {
    await page.evaluate(([t, m, s]) => { DB.setStepMode(1, "fixed"); const c = DB.settings(1, t); c[C.tracks[t].field] = s; DB.saveSettings(1, t, c); App.play(t, m); }, [t, m, s]);
    let shot = 0;
    for (let g = 0; g < 40; g++) {
      const r = await page.evaluate(async ([g, name]) => {
        const e = App.ex(), wait = f => new Promise((ok, no) => { const t0 = Date.now(); (function w() { if (f()) ok(); else if (Date.now() - t0 > 8000) no(new Error("utknęło: " + e.mode)); else setTimeout(w, 4); })(); });
        let q = e.state(); if (q.idx >= q.n) return { end: 1, res: q.results };
        const issues = [], W = innerWidth, H = innerHeight, side = document.querySelector(".side"), vis = document.querySelector(".vis");
        const look = when => {
          if (side && side.scrollHeight > side.clientHeight + 2) issues.push(when + ": odpowiedzi się nie mieszczą " + side.scrollHeight + ">" + side.clientHeight);
          if (vis && vis.scrollHeight > vis.clientHeight + 2) issues.push(when + ": obrazek ucięty " + vis.scrollHeight + ">" + vis.clientHeight);
          if (vis && !vis.querySelector("canvas")) [...vis.children].forEach(c => { const a = c.getBoundingClientRect(), b = vis.getBoundingClientRect(); if (a.top < b.top - 2 || a.bottom > b.bottom + 2 || a.left < b.left - 2) issues.push(when + ": obrazek poza polem"); });
          const ft = document.querySelector(".foot").getBoundingClientRect().top; document.querySelectorAll(".opts button").forEach(b => { if (b.getBoundingClientRect().bottom > ft + 1) issues.push(when + ": odpowiedź zasłonięta"); });
          if (vis && vis.querySelector("canvas") && vis.querySelector(".board").style.display !== "none" && vis.clientHeight < 110) issues.push(when + ": mały rysunek " + vis.clientHeight);
          document.querySelectorAll(".opts button,.prompt,.foot button,.head .t,.vis>div").forEach(b => { const r = b.getBoundingClientRect(); if (r.right > W + 1 || r.bottom > H + 1 || r.left < -1 || b.scrollWidth > b.clientWidth + 2) issues.push(when + ": tekst wystaje " + b.className); });
        };
        look("start");
        return { i: q.idx, issues, txt: document.querySelector(".prompt").textContent };
      }, [g, name]);
      if (r.end) { if (!r.res.every((x, i) => (i === 0 ? true : x))) bad[`${t}/${m}/${s} wynik ` + r.res] = 1; break; }
      r.issues.forEach(x => (bad[`${t}/${m}/${s} ${x}`] = 1));
      if (!shot++) await page.screenshot({ path: `${out}/${name}_${t}_${m}_${s}.jpg`, type: "jpeg", quality: 70 });
      trials++;
      // pierwsze zadanie: dwa razy źle, potem dobrze; w pozostałych od razu dobrze
      const iss = await page.evaluate(async ([first]) => {
        const e = App.ex(), q = e.state(), t = q.t, issues = [], sleep = ms => new Promise(r => setTimeout(r, ms));
        const by = v => q.opts.find(b => b.voxaValue === v && !b.disabled), txt = s => q.opts.find(b => b.textContent.includes(s));
        const goal = t.target && t.target.label ? t.target.label : t.target, W = innerWidth, H = innerHeight;
        if (first && !e.tracer && e.mode !== "alphabet" && !(t.parts && t.parts.every(x => x === t.parts[0]))) {   // w „妈妈” i „mama” nie da się pomylić
          const wrong = () => t.parts ? q.opts.find(b => b.voxaValue !== t.parts[0]) : txt("✓") ? txt("✓") : q.opts.find(b => b.voxaValue !== goal);
          wrong().click(); wrong().click(); await sleep(30);
          if (!t.parts && !txt("✓") && !document.querySelector(".tip")) issues.push("brak podpowiedzi");
          if (e.state().idx !== q.idx || e.locked) issues.push("zła odpowiedź przeszła");
          const side = document.querySelector(".side");
          if (side.scrollHeight > side.clientHeight + 2) issues.push("po błędzie: odpowiedzi się nie mieszczą " + side.scrollHeight + ">" + side.clientHeight);
          const v = document.querySelector(".vis"); if (v && v.querySelector("canvas") && v.clientHeight < 110) issues.push("po błędzie: mały rysunek " + v.clientHeight);
          document.querySelectorAll(".opts button").forEach(b => { if (b.getBoundingClientRect().bottom > H + 1) issues.push("po błędzie wystaje " + b.textContent); });
        }
        window.__fin = async () => {
          if (e.mode === "alphabet") q.opts[0].click();
          else if (t.parts) for (const p of t.parts) by(p).click();
          else if (e.mode === "shop_pay") { txt("⌫").click(); let left = t.target; for (const d of [...t.denoms].sort((a, b) => b - a)) while (left >= d) { q.opts[t.denoms.indexOf(d)].click(); left -= d; } txt("✓").click(); }
          else by(goal).click();
        };
        return issues;
      }, [shot === 1]);
      iss.forEach(x => (bad[`${t}/${m}/${s} ${x}`] = 1));
      if (shot === 1) await page.screenshot({ path: `${out}/${name}_${t}_${m}_${s}_b.jpg`, type: "jpeg", quality: 70 });
      const kind = await page.evaluate(() => { const e = App.ex(), t = e.state().t; return e.tracer ? ["trace"] : e.mode === "soroban_lab" ? ["sor", t.target] : e.mode === "clock_set" ? ["clock", t.ans_h % 12 || 12, t.ans_m] : [""]; });
      if (kind[0] === "trace") {
        const path = await page.evaluate(async () => {
          await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); const c = document.querySelector(".board canvas").getBoundingClientRect(); const d = App.ex().tracer.debug(); return d.strokes.map(s => s.map(q => { const p = d.px(q); return [p[0] + c.left, p[1] + c.top]; })); });
        for (const st of path) { await page.mouse.move(...st[0]); await page.mouse.down(); for (const p of st) await page.mouse.move(...p); await page.mouse.up(); }
      } else if (kind[0] === "sor") {
        const taps = await page.evaluate(async v => {
          await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
          const e = App.ex(), c = document.querySelector(".board canvas").getBoundingClientRect(), b = e.sor.debug(), n = b.filter(x => x[5] === 0).length;
          const at = (r, k) => { const x = b.find(q => q[4] === r && q[5] === k); return [x[0] + x[2] / 2 + c.left, x[1] + x[3] / 2 + c.top]; }, out = [];
          Z.sorobanDigits(v, n).slice(-n).forEach((d, r) => { if (d.heaven) out.push(at(r, 0)); if (d.earth) out.push(at(r, d.earth)); });
          return out;
        }, kind[1]);
        for (const p of taps) await page.mouse.click(...p);
        await page.evaluate(() => App.ex().state().opts[1].click());
      } else if (kind[0] === "clock") {
        await page.evaluate(async ([h, m]) => { const e = App.ex(), q = e.state(), b = s => q.opts.find(x => x.textContent.includes(s)); for (let i = 0; i < 60; i++) { const n = document.querySelector(".hint b"); if (n && n.textContent === h + ":" + ("0" + m).slice(-2)) break; const nm = n ? +n.textContent.split(":")[1] : -1; q.opts[nm === m ? 1 : 2].click(); } b("✓").click(); }, [kind[1], kind[2]]);
      } else await page.evaluate(() => window.__fin());
      const ok = await page.evaluate(i => new Promise(res => { const t0 = Date.now(); (function w() { if (App.ex().state().idx > i) res(true); else if (Date.now() - t0 > 6000) res(false); else setTimeout(w, 4); })(); }), r.i);
      if (!ok) { bad[`${t}/${m}/${s} UTKNĘŁO na zadaniu ${r.i}: ${r.txt}`] = 1; await page.screenshot({ path: `${out}/${name}_STUCK_${t}_${m}_${s}.jpg`, type: "jpeg" }); break; }
    }
  }
  if (!part) for (const id of ["math", "reading", "syllables", "stories", "aac"]) { await page.evaluate(i => App.open(i), id); await page.screenshot({ path: `${out}/${name}_m_${id}.jpg`, type: "jpeg" }); }
  const lost = await page.evaluate(() => Object.keys(JEZYKI.braki)); if (LANG !== "pl") lost.filter(x => /[a-ząćęłńóśźż]{2}/i.test(x) && !/^(Samogłoski \(|Pierwsze 10 liter \(|Polskie znaki|Cały alfabet \(32)/.test(x)).forEach(x => (bad["bez tłumaczenia: " + x] = 1));
  await ctx.close();
  return { name, trials, plan: mine.length, bad: Object.keys(bad), errors: [...new Set(errors)], net };
}
(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome" });
  const res = await Promise.all(Object.entries(VIEWS).filter(v => !only || only.split(",").includes(v[0])).flatMap(([n, s]) => [0, 1, 2, 3, 4].map(i => run(browser, n, s, i, 5))));
  await browser.close();
  let fail = 0;
  for (const r of res) { console.log(`## ${r.name}: ${r.plan} ćwiczeń, ${r.trials} zadań, błędy: ${r.errors.length}, uwagi: ${r.bad.length}, połączenia z siecią: ${r.net.length}`); r.errors.slice(0, 5).forEach(x => console.log("  ERR", x)); r.bad.slice(0, 60).forEach(x => console.log("  -", x)); fail += r.errors.length + r.bad.length + r.net.length; }
  process.exit(fail ? 1 : 0);
})();
