(function () {
  var N = { "🍎": ["Apfel", "Äpfel", "m"], "🍓": ["Erdbeere", "Erdbeeren", "f"], "⭐": ["Stern", "Sterne", "m"], "🧱": ["Baustein", "Bausteine", "m"],
    "⚽": ["Ball", "Bälle", "m"], "🦋": ["Schmetterling", "Schmetterlinge", "m"], "🐟": ["Fisch", "Fische", "m"], "🌷": ["Blume", "Blumen", "f"] };
  function num(n) { return String(n); }
  function count(n, one, many, g, acc) { return n === 1 ? (g === "f" ? "eine " : acc ? "einen " : "ein ") + one : n + " " + many; }
  return {
    num: num,
    things: function (n, e, acc) { var f = N[e]; return count(n, f[0], f[1], f[2], acc); },
    boxes: function (n) { return count(n, "Kiste", "Kisten", "f"); },
    plates: function (n) { return count(n, "Teller", "Teller", "m", 1); },
    money: function (n) { return n + " €"; },
    say: function (s) {
      return s.replace(/\b(\d{1,2}):(\d\d)\b/g, function (_, h, m) { return (+h === 1 ? "ein" : +h) + " Uhr" + (+m ? " " + +m : ""); })
        .replace(/\b(\d+) €/g, function (_, n) { return (+n === 1 ? "ein" : n) + " Euro"; });
    },
    vowelSay: function (l) { return l + l + l; },
    mouth: function (d) {
      d = d.replace(/eu|äu/g, "o").replace(/ei|ai|au/g, "a").replace(/ie/g, "i").replace(/ä/g, "e").replace(/[öü]/g, "u");
      var v = d.match(/[aeiouy]/g); if (!v) return "i";
      if (v.length > 1 && /[eo]?e[nrl]?$/.test(d) && /-/.test(d)) v.pop();                 // Mu-schel: ważniejsza jest pierwsza, akcentowana
      return v[v.length - 1];
    },
    life: { missing: [], note: 5 },
    reading: {
      alphabet: [["a", "Apfel", "🍎", true], ["b", "Ball", "⚽", true], ["c", "Clown", "🤡", true], ["d", "Dino", "🦖", true], ["e", "Elefant", "🐘", true], ["f", "Fisch", "🐟", true], ["g", "Gabel", "🍴", true], ["h", "Hund", "🐶", true], ["i", "Igel", "🦔", true], ["j", "Jacke", "🧥", true], ["k", "Katze", "🐱", true], ["l", "Löwe", "🦁", true], ["m", "Maus", "🐭", true], ["n", "Nase", "👃", true], ["o", "Oma", "👵", true], ["p", "Pinguin", "🐧", true], ["q", "Qualle", "🪼", true], ["r", "Rakete", "🚀", true], ["s", "Sonne", "☀️", true], ["t", "Tomate", "🍅", true], ["u", "Uhr", "⏰", true], ["v", "Vogel", "🐦", true], ["w", "Wolke", "☁️", true], ["x", "Box", "📦", false], ["y", "Baby", "👶", false], ["z", "Zitrone", "🍋", true], ["ä", "Käse", "🧀", false], ["ö", "Möhre", "🥕", false], ["ü", "Schlüssel", "🔑", false], ["ß", "Fuß", "🦶", false]],
      order: "maoiletsnurpdfkhbwgzjväöücßyqx".split(""), vowels: "aeiouäöü", similar: "bdpqmnuhftil",
      words: [["Ma-ma", "👩"], ["Pa-pa", "👨"], ["O-ma", "👵"], ["O-pa", "👴"], ["Ba-by", "👶"], ["Ho-se", "👖"], ["Na-se", "👃"], ["Ha-se", "🐰"], ["Ro-se", "🌹"], ["Do-se", "🥫"], ["Lö-we", "🦁"], ["Vo-gel", "🐦"], ["Ga-bel", "🍴"], ["I-gel", "🦔"], ["Son-ne", "☀️"], ["Kat-ze", "🐱"], ["Wol-ke", "☁️"], ["En-te", "🦆"], ["Blu-me", "🌷"], ["Lam-pe", "💡"], ["Pup-pe", "🪆"], ["Ap-fel", "🍎"], ["Au-to", "🚗"], ["Pil-ze", "🍄"], ["Ba-na-ne", "🍌"], ["To-ma-te", "🍅"], ["Ra-ke-te", "🚀"], ["Pin-gu-in", "🐧"], ["E-le-fant", "🐘"], ["Te-le-fon", "📞"], ["Scho-ko-la-de", "🍫"], ["Kro-ko-dil", "🐊"]],
      sentences: [["Die Katze trinkt Milch.", "🐱🥛"], ["Mama liest ein Buch.", "👩📖"], ["Papa fährt Auto.", "👨🚗"], ["Der Hund frisst einen Knochen.", "🐶🦴"], ["Lena hat eine Puppe.", "👧🪆"], ["Der Fisch schwimmt.", "🐟💧"], ["Die Sonne scheint.", "☀️"], ["Der Bär schläft.", "🧸😴"], ["Das Huhn legt ein Ei.", "🐔🥚"], ["Tom fährt Fahrrad.", "👦🚲"], ["Oma backt einen Kuchen.", "👵🎂"], ["Der Frosch springt hoch.", "🐸🌿"], ["Die Eule sitzt im Baum.", "🦉🌳"], ["Das Kind baut einen Turm.", "🧒🧱"], ["Opa trinkt Tee.", "👴🍵"], ["Der Zug fährt schnell.", "🚂🛤️"]]
    },
    pairs: [["h – m", ["Haus", "🏠"], ["Maus", "🐭"]], ["h – d", ["Hose", "👖"], ["Dose", "🥫"]], ["n – h", ["Nase", "👃"], ["Hase", "🐰"]], ["k – t", ["Kanne", "🫖"], ["Tanne", "🌲"]], ["k – t", ["Kopf", "🗣️"], ["Topf", "🍲"]], ["r – h", ["Rose", "🌹"], ["Hose", "👖"]], ["b – k", ["Bus", "🚌"], ["Kuss", "💋"]], ["o – u", ["Mond", "🌙"], ["Mund", "👄"]], ["s – t", ["Sonne", "☀️"], ["Tonne", "🛢️"]], ["l – f", ["Schal", "🧣"], ["Schaf", "🐑"]], ["b – t", ["Buch", "📖"], ["Tuch", "🧣"]], ["h – w", ["Hand", "✋"], ["Wand", "🧱"]]],
    tracing: { words: [["MA", "Mama", "👩"], ["OMA", "Oma", "👵"], ["OPA", "Opa", "👴"], ["EIS", "Eis", "🍦"], ["BUS", "Bus", "🚌"], ["HUT", "Hut", "🎩"], ["UHU", "Uhu", "🦉"], ["TEE", "Tee", "🍵"], ["ZUG", "Zug", "🚂"], ["AUTO", "Auto", "🚗"], ["HAUS", "Haus", "🏠"], ["BALL", "Ball", "⚽"], ["NASE", "Nase", "👃"], ["MOND", "Mond", "🌙"], ["LÖWE", "Löwe", "🦁"]], easy: "ILTOAEUMPKBDSZ" },
    syllables: `1|A, O, U|A O U
1|E, I|E I
1|Alle Vokale|A E I O U
1|Vokale zusammen|A-U:u U-A:a O-A:a I-A:a E-O:o U-I:i
2|Tiere auf dem Bauernhof|muh:u mäh:e gack-gack:a quak-quak:a i-a:a ki-ke-ri-ki:i
2|Tiere zu Hause|wau-wau:u mi-au:u piep-piep:i tschi-lip:i summ-summ:u
2|Fahrzeuge und Geräusche|brumm-brumm:u tut-tut:u bumm:u klopf-klopf:o platsch:a tick-tack:a
2|Geräusche des Körpers|ham-ham:a mmh:u hat-schi:i au:u o-oh:o puh:u
3|Silben mit M|ma mo mu me mi
3|Silben mit P|pa po pu pe pi
3|Silben mit B|ba bo bu be bi
3|Silben mit T|ta to tu te ti
3|Silben mit D|da do du de di
3|Silben mit N|na no nu ne ni
3|Silben mit L|la lo lu le li
3|Silben mit W|wa wo wu we wi
3|Silben mit F|fa fo fu fe fi
3|Silben mit K|ka ko ku ke ki
3|Gemischt: PA, BA, MA|pa ba ma po bo mo pu bu mu
4|Doppelte Silben|Ma-ma Pa-pa la-la:a da-da:a no-no:o Po-po:o
4|Erste Wörter|Ma-ma Pa-pa O-ma O-pa Ba-by:i Au-to:o ja:a da:a
4|Wörter mit zwei Silben|Ho-se:o Na-se:a Ha-se:a Lö-we:u En-te:e Blu-me:u Lam-pe:a Kat-ze:a Son-ne:o I-gel:i
4|Wörter mit P, B, M|Pup-pe:u Ball:a Bus:u Baum:a Bär:e Maus:a Mu-schel:u Bett:e
5|Das ist …|Das ist Ma-ma.:a / Das ist Pa-pa.:a / Das ist O-ma.:a / Das ist ein Hund.:u / Das ist ein Ball.:a
5|Ich möchte …|Ich möch-te trin-ken.:i / Ich möch-te es-sen.:e / Ich möch-te schla-fen.:a / Ich möch-te spie-len.:i
5|Wer macht was?|Ma-ma trinkt.:i / Pa-pa isst.:i / Die Kat-ze schläft.:e / Der Hund rennt.:e
5|Gib mir …|Gib mir Was-ser.:a / Gib mir ein Eis.:a / Gib mir den Ball.:a / Gib mir den Bär.:e`
  };
})()
