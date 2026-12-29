(function () {
  var N = { "🍎": ["manzana", "manzanas", "f"], "🍓": ["fresa", "fresas", "f"], "⭐": ["estrella", "estrellas", "f"], "🧱": ["bloque", "bloques", "m"],
    "⚽": ["pelota", "pelotas", "f"], "🦋": ["mariposa", "mariposas", "f"], "🐟": ["pez", "peces", "m"], "🌷": ["flor", "flores", "f"] };
  var U = "cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciséis diecisiete dieciocho diecinueve veinte veintiuno veintidós veintitrés veinticuatro veinticinco veintiséis veintisiete veintiocho veintinueve".split(" ");
  var D = ["", "", "", "treinta", "cuarenta", "cincuenta", "sesenta", "setenta", "ochenta", "noventa"];
  function num(n, g) {                                 // un bloque, una fresa, veintiún bloques, treinta y una fresas
    if (n > 99 || n < 0) return n === 100 ? "cien" : String(n);
    var s = n < 30 ? U[n] : D[Math.floor(n / 10)] + (n % 10 ? " y " + U[n % 10] : "");
    return n % 10 !== 1 || n === 11 ? s : g === "f" ? s.replace(/uno$/, "una") : g === "m" ? (n === 21 ? "veintiún" : s.replace(/uno$/, "un")) : s;
  }
  return {
    num: num,
    things: function (n, e) { var f = N[e]; return num(n, f[2]) + " " + f[n === 1 ? 0 : 1]; },
    boxes: function (n) { return num(n, "f") + (n === 1 ? " caja" : " cajas"); },
    plates: function (n) { return num(n, "m") + (n === 1 ? " plato" : " platos"); },
    money: function (n) { return n + " €"; },
    fix: function (s) { return s.replace(/([Ss])on las 1:/g, function (_, c) { return (c === "S" ? "E" : "e") + "s la 1:"; }).replace(/\blas 1:/g, "la 1:"); },
    say: function (s) {
      return s.replace(/\b(\d{1,2}):(\d\d)\b/g, function (x, h, m) { return h > 24 ? x : num(+h, "f") + (+m === 0 ? " en punto" : +m === 30 ? " y media" : +m === 15 ? " y cuarto" : " y " + num(+m)); })
        .replace(/\b(\d+) €/g, function (_, n) { return num(+n, "m") + (+n === 1 ? " euro" : " euros"); });
    },
    vowelSay: function (l) { return l + l + l; },
    mouth: function (d) { var v = d.replace(/á/g, "a").replace(/é/g, "e").replace(/í/g, "i").replace(/ó/g, "o").replace(/[úü]/g, "u").match(/[aeiou]/g) || ["e"]; return v[v.length - 1]; },
    life: { missing: [], note: 5 },
    reading: {
      alphabet: [["a", "avión", "✈️", true], ["b", "ballena", "🐳", true], ["c", "casa", "🏠", true], ["d", "dado", "🎲", true], ["e", "elefante", "🐘", true], ["f", "foca", "🦭", true], ["g", "gato", "🐱", true], ["h", "helado", "🍦", true], ["i", "iglú", "🧊", true], ["j", "jirafa", "🦒", true], ["k", "koala", "🐨", true], ["l", "león", "🦁", true], ["m", "mano", "✋", true], ["n", "nube", "☁️", true], ["ñ", "piña", "🍍", false], ["o", "oso", "🐻", true], ["p", "pan", "🍞", true], ["q", "queso", "🧀", true], ["r", "rana", "🐸", true], ["s", "sol", "☀️", true], ["t", "tomate", "🍅", true], ["u", "uva", "🍇", true], ["v", "vaca", "🐄", true], ["w", "kiwi", "🥝", false], ["x", "saxofón", "🎷", false], ["y", "yoyó", "🪀", true], ["z", "zapato", "👞", true]],
      order: "aeioumplsntdcrbgfvhjqñzykxw".split(""), vowels: "aeiou", similar: "bdpqmnñuhilft",
      words: [["ma-má", "👩"], ["pa-pá", "👨"], ["be-bé", "👶"], ["ca-sa", "🏠"], ["ga-to", "🐱"], ["pa-to", "🦆"], ["va-ca", "🐄"], ["ra-na", "🐸"], ["ma-no", "✋"], ["lu-na", "🌙"], ["nu-be", "☁️"], ["o-so", "🐻"], ["o-jo", "👁️"], ["u-va", "🍇"], ["pe-ra", "🍐"], ["pi-ña", "🍍"], ["so-pa", "🍲"], ["ro-sa", "🌹"], ["lo-ro", "🦜"], ["tar-ta", "🎂"], ["glo-bo", "🎈"], ["co-che", "🚗"], ["llu-via", "🌧️"], ["pe-lo-ta", "⚽"], ["to-ma-te", "🍅"], ["za-pa-to", "👞"], ["ji-ra-fa", "🦒"], ["pa-ya-so", "🤡"], ["ma-ri-po-sa", "🦋"], ["di-no-sau-rio", "🦖"], ["cho-co-la-te", "🍫"], ["te-lé-fo-no", "📞"]],
      sentences: [["El gato bebe leche.", "🐱🥛"], ["Mamá lee un libro.", "👩📖"], ["Papá conduce el coche.", "👨🚗"], ["El perro come un hueso.", "🐶🦴"], ["Ana tiene una muñeca.", "👧🪆"], ["El pez nada.", "🐟💧"], ["El sol brilla.", "☀️"], ["El osito duerme.", "🧸😴"], ["La gallina pone un huevo.", "🐔🥚"], ["Tomás monta en bici.", "👦🚲"], ["La abuela hace una tarta.", "👵🎂"], ["La rana salta alto.", "🐸🌿"], ["El búho está en el árbol.", "🦉🌳"], ["El tren va rápido.", "🚂🛤️"], ["El niño juega con bloques.", "🧒🧱"], ["El abuelo bebe té.", "👴🍵"]]
    },
    pairs: [["p – g", ["pato", "🦆"], ["gato", "🐱"]], ["b – q", ["beso", "💋"], ["queso", "🧀"]], ["b – f", ["boca", "👄"], ["foca", "🦭"]], ["s – j", ["oso", "🐻"], ["ojo", "👁️"]], ["b – g", ["bota", "👢"], ["gota", "💧"]], ["s – c", ["sol", "☀️"], ["col", "🥬"]], ["t – l", ["toro", "🐂"], ["loro", "🦜"]], ["g – z", ["gorro", "🧢"], ["zorro", "🦊"]], ["n – t", ["mono", "🐒"], ["moto", "🏍️"]], ["c – n", ["coche", "🚗"], ["noche", "🌃"]], ["n – p", ["luna", "🌙"], ["lupa", "🔍"]], ["p – fl", ["pan", "🍞"], ["flan", "🍮"]]],
    tracing: { words: [["MA", "mamá", "👩"], ["SOL", "sol", "☀️"], ["PAN", "pan", "🍞"], ["OSO", "oso", "🐻"], ["UVA", "uva", "🍇"], ["PIE", "pie", "🦶"], ["PEZ", "pez", "🐟"], ["OJO", "ojo", "👁️"], ["TREN", "tren", "🚂"], ["CASA", "casa", "🏠"], ["GATO", "gato", "🐱"], ["LUNA", "luna", "🌙"], ["MANO", "mano", "✋"], ["NIÑO", "niño", "👦"], ["PIÑA", "piña", "🍍"]], easy: "ILTOAEUMPKBDSZ" },
    syllables: `1|A, O, U|A O U
1|E, I|E I
1|Todas las vocales|A E I O U
1|Vocales juntas|A-U U-A O-A I-A E-O U-I
2|Animales de la granja|muu:u bee:e co-co-co:o cuac-cuac:a oinc-oinc:o qui-qui-ri-quí:i
2|Animales de casa|guau-guau:u miau:u pío-pío:o croac:a bzzz:i
2|Vehículos y ruidos|brum-brum:u pi-pi:i chu-chu:u bum:u toc-toc:o plof:o
2|Sonidos del cuerpo|ñam-ñam:a mmm:u a-chís:i ay:i o-oh:o uf:u
3|Sílabas con M|ma mo mu me mi
3|Sílabas con P|pa po pu pe pi
3|Sílabas con B|ba bo bu be bi
3|Sílabas con T|ta to tu te ti
3|Sílabas con D|da do du de di
3|Sílabas con N|na no nu ne ni
3|Sílabas con L|la lo lu le li
3|Sílabas con S|sa so su se si
3|Sílabas con F|fa fo fu fe fi
3|Sílabas con K|ca co cu que:e qui:i
3|Mezcladas: PA, BA, MA|pa ba ma po bo mo pu bu mu
4|Sílabas dobles|ma-má pa-pá be-bé no-no pi-pí la-la
4|Primeras palabras|ma-má pa-pá a-gua:a más:a sí:i no:o pan:a te-ta:a
4|Palabras de dos sílabas|ca-sa ga-to lu-na ra-na va-ca o-so u-va pe-ra so-pa ma-no
4|Palabras con P, B, M|pa-to bo-ca be-so mo-to bo-ta me-sa pe-lo:o po-llo:o
5|Es…|Es ma-má.:a / Es pa-pá.:a / Es un ga-to.:o / Es un pe-rro.:o / Es a-gua.:a
5|Quiero…|Quie-ro be-ber.:e / Quie-ro co-mer.:e / Quie-ro dor-mir.:i / Quie-ro ju-gar.:a
5|¿Quién hace qué?|Ma-má be-be.:e / Pa-pá co-me.:e / El ga-to duer-me.:e / El pe-rro co-rre.:e
5|Dame…|Da-me a-gua.:a / Da-me pan.:a / Da-me la pe-lo-ta.:a / Da-me el o-so.:o`
  };
})()
