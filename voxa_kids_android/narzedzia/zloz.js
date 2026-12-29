/* Składa pliki języków aplikacji: tłumaczenia (tlumaczenia/xx.json) i osobna treść ćwiczeń (tresc/xx.js).
   Użycie: node narzedzia/zloz.js   Na końcu wypisuje polskie teksty, którym brakuje tłumaczenia. */
const fs = require("fs"), path = require("path"), { execFileSync } = require("child_process");
const here = __dirname, assets = path.join(here, "..", "app", "src", "main", "assets");
const keys = execFileSync("node", [path.join(here, "klucze.js"), assets], { encoding: "utf8" }).trim().split("\n").map(k => k.replace(/\\n/g, "\n"));
let bad = 0;
for (const l of ["de", "en", "es", "pt", "ru", "zh"]) {
  const t = JSON.parse(fs.readFileSync(path.join(here, "tlumaczenia", l + ".json"), "utf8")), body = fs.readFileSync(path.join(here, "tresc", l + ".js"), "utf8").trim();
  for (const k of keys) if (!(k.startsWith("w:") ? k.slice(2) in t.words : k in t.ui)) { bad++; console.log(l + " brak: " + k); }
  fs.writeFileSync(path.join(assets, "jezyki", l + ".js"),
    "/* Plik składany przez narzedzia/zloz.js, nie poprawiaj go ręcznie. */\nvar JEZYKI = JEZYKI || {};\nJEZYKI." + l + " = " + body + ";\nJEZYKI." + l + ".ui = " + JSON.stringify(t.ui, null, 0) + ";\nJEZYKI." + l + ".words = " + JSON.stringify(t.words, null, 0) + ";\n");
}
console.log(bad ? "Braków: " + bad : "Wszystkie teksty mają tłumaczenia.");
