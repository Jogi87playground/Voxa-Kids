/* Zbiera wszystkie polskie teksty aplikacji. Użycie: node narzedzia/klucze.js app/src/main/assets > klucze.txt
   „w:” na początku oznacza słowo dla dziecka (podpis obrazka), reszta to polecenia i napisy. */
const fs = require("fs"), vm = require("vm"), a = process.argv[2] + "/", keys = new Map();
for (const f of ["content.js", "pismo.js", "jezyk.js"]) vm.runInThisContext(fs.readFileSync(a + f, "utf8"));
const add = (s, w) => { const k = (w ? "w:" : "") + bare(s); if (/\p{L}/u.test(k.replace("w:", ""))) keys.set(k.replace(/\n/g, "\\n"), 1); };
for (const f of fs.readdirSync(a).filter(f => /\.js$/.test(f) && !["content.js", "licencje.js", "pismo.js"].includes(f)))
  for (const m of fs.readFileSync(a + f, "utf8").matchAll(/\b(tl|tw)\(\s*("(?:[^"\\]|\\.)*")/g)) add(JSON.parse(m[2]), m[1] === "tw");
["Szeroko otwarta buzia.", "Usta okrągłe jak kółko.", "Usta w dzióbek, jak do całusa.", "Buzia lekko otwarta, usta na boki.", "Usta szeroko, jak w uśmiechu.", "Usta lekko otwarte, język z tyłu.", "1 godz.", "2 godz.", "15 min", "30 min", "1 godz. 30 min"].forEach(s => add(s));
delete C.reading.sets.diacritics; ["vowels", "first10", "all"].forEach(k => delete C.reading.sets[k]);
eachText(C, (o, k, w) => add(o[k], w));
["tak", "nie", "chcę", "jeszcze", "pomóż", "koniec"].forEach(s => add(s, true));
console.log([...keys.keys()].join("\n"));
