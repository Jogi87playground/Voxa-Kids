"""Składa licencje w siedmiu językach w jeden plik dla aplikacji.
Użycie: python3 narzedzia/licencje.py licencje/teksty licencje/OFL.txt app/src/main/assets/licencje.js"""
import json, pathlib, sys

LANGS = "de en es pl pt ru zh".split()
folder, ofl, out = map(pathlib.Path, sys.argv[1:4])
read = lambda p: p.read_text(encoding="utf-8").replace("\r", "").strip()
js = "// Plik tworzy narzedzia/licencje.py. Teksty zmieniaj w licencje/teksty.\n"
for name, prefix in (("LICENCJE", "LICENCJA"), ("SKLADNIKI", "SKLADNIKI")):
    js += "var %s = %s;\n" % (name, json.dumps({l: read(folder / f"{prefix}_{l}.txt") for l in LANGS}, ensure_ascii=False))
js += "var OFL = %s;\n" % json.dumps(read(ofl), ensure_ascii=False)
js += r"""
var Licence = (function () {
  // Pliki mają wiersze łamane co 80 znaków. Na telefonie łączymy je w akapity i punkty.
  function html(text) {
    var out = [], cur = null, zh = /[\u4e00-\u9fff]/.test(text.slice(0, 200));
    function end() { if (cur) out.push("<" + cur[0] + ">" + esc(cur[1]) + "</" + cur[0].split(" ")[0] + ">"); cur = null; }
    text.split("\n").forEach(function (l, i) {
      var t = l.trim();
      if (!t || /^[=-]{4,}$/.test(t)) return end();
      if (/^- /.test(t)) { end(); cur = ['p class="pkt"', "• " + t.slice(2)]; return; }
      if (!cur) { cur = [i === 0 ? "h2" : /^\d+\. .{1,70}$/.test(t) ? "h3" : "p", t]; if (cur[0] !== "p") end(); return; }
      cur[1] += (zh && /[^\x00-\x7f]$/.test(cur[1]) && /^[^\x00-\x7f]/.test(t) ? "" : " ") + t;
    });
    end(); return out.join("");
  }
  return {
    version: "2026-12",                                // po zmianie treści licencji podnieś: aplikacja znów poprosi o akceptację
    html: function (lang) { return html(LICENCJE[lang]); },
    parts: function () { return html(SKLADNIKI[LANG]) + "<h2>SIL Open Font License 1.1</h2>" + html(OFL); }
  };
})();
"""
out.write_text(js, encoding="utf-8")
