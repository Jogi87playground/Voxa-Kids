(function () {
  var N = { "🍎": ["maçã", "maçãs", "f"], "🍓": ["morango", "morangos", "m"], "⭐": ["estrela", "estrelas", "f"], "🧱": ["bloco", "blocos", "m"],
    "⚽": ["bola", "bolas", "f"], "🦋": ["borboleta", "borboletas", "f"], "🐟": ["peixe", "peixes", "m"], "🌷": ["flor", "flores", "f"] };
  var U = "zero um dois três quatro cinco seis sete oito nove dez onze doze treze catorze quinze dezasseis dezassete dezoito dezanove".split(" ");
  var D = ["", "", "vinte", "trinta", "quarenta", "cinquenta", "sessenta", "setenta", "oitenta", "noventa"];
  function num(n, g) {                                 // dois blocos, duas bolas, vinte e uma flores
    if (n > 99 || n < 0) return n === 100 ? "cem" : String(n);
    var r = n % 10, s = n < 20 ? U[n] : D[Math.floor(n / 10)] + (r ? " e " + U[r] : "");
    return g === "f" && n !== 11 && n !== 12 ? s.replace(/um$/, "uma").replace(/dois$/, "duas") : s;
  }
  return {
    num: num,
    things: function (n, e) { var f = N[e]; return num(n, f[2]) + " " + f[n === 1 ? 0 : 1]; },
    boxes: function (n) { return num(n, "f") + (n === 1 ? " caixa" : " caixas"); },
    plates: function (n) { return num(n, "m") + (n === 1 ? " prato" : " pratos"); },
    money: function (n) { return n + " €"; },
    fix: function (s) { return s.replace(/\bsão (?=1:)/g, "é "); },
    say: function (s) {
      return s.replace(/\b(\d{1,2}):(\d\d)\b/g, function (x, h, m) { return h > 24 ? x : num(+h, "f") + (+m === 0 ? (+h === 1 ? " hora" : " horas") : +m === 30 ? " e meia" : +m === 15 ? " e um quarto" : " e " + num(+m)); })
        .replace(/\b(\d+) €/g, function (_, n) { return num(+n, "m") + (+n === 1 ? " euro" : " euros"); });
    },
    vowelSay: function (l) { return l + l + l; },
    mouth: function (d) { var v = d.replace(/[áãâà]/g, "a").replace(/[éê]/g, "e").replace(/í/g, "i").replace(/[óõô]/g, "o").replace(/ú/g, "u").match(/[aeiou]/g) || ["e"]; return v[v.length - 1]; },
    life: { missing: [], note: 5 },
    reading: {
      alphabet: [["a", "abelha", "🐝", true], ["b", "bola", "⚽", true], ["c", "casa", "🏠", true], ["d", "dado", "🎲", true], ["e", "elefante", "🐘", true], ["f", "foca", "🦭", true], ["g", "gato", "🐱", true], ["h", "hipopótamo", "🦛", true], ["i", "igreja", "⛪", true], ["j", "janela", "🪟", true], ["k", "kiwi", "🥝", true], ["l", "leão", "🦁", true], ["m", "mão", "✋", true], ["n", "nuvem", "☁️", true], ["o", "ovo", "🥚", true], ["p", "pato", "🦆", true], ["q", "queijo", "🧀", true], ["r", "rato", "🐭", true], ["s", "sol", "☀️", true], ["t", "tomate", "🍅", true], ["u", "uva", "🍇", true], ["v", "vaca", "🐄", true], ["w", "windsurf", "🏄", true], ["x", "xadrez", "♟️", true], ["y", "yoga", "🧘", true], ["z", "zebra", "🦓", true]],
      order: "aeiouptldmvcsrbnfgjhqxzkwy".split(""), vowels: "aeiou", similar: "bdpqmnuhilft",
      words: [["ma-mã", "👩"], ["pa-pá", "👨"], ["be-bé", "👶"], ["ca-sa", "🏠"], ["ga-to", "🐱"], ["pa-to", "🦆"], ["va-ca", "🐄"], ["bo-la", "⚽"], ["lu-a", "🌙"], ["o-vo", "🥚"], ["u-va", "🍇"], ["bo-lo", "🎂"], ["so-pa", "🍲"], ["ro-sa", "🌹"], ["pe-ra", "🍐"], ["fo-ca", "🦭"], ["mi-lho", "🌽"], ["li-vro", "📖"], ["bo-ca", "👄"], ["lu-va", "🧤"], ["ra-to", "🐭"], ["cha-ve", "🔑"], ["cha-péu", "🎩"], ["to-ma-te", "🍅"], ["ba-na-na", "🍌"], ["sa-pa-to", "👞"], ["ca-va-lo", "🐴"], ["ja-ne-la", "🪟"], ["ma-ca-co", "🐒"], ["ce-nou-ra", "🥕"], ["bor-bo-le-ta", "🦋"], ["te-le-fo-ne", "📞"], ["cho-co-la-te", "🍫"]],
      sentences: [["O gato bebe leite.", "🐱🥛"], ["A mãe lê um livro.", "👩📖"], ["O pai conduz o carro.", "👨🚗"], ["O cão come um osso.", "🐶🦴"], ["A Ana tem uma boneca.", "👧🪆"], ["O peixe nada.", "🐟💧"], ["O sol brilha.", "☀️"], ["O ursinho dorme.", "🧸😴"], ["A galinha põe um ovo.", "🐔🥚"], ["O Tomás anda de bicicleta.", "👦🚲"], ["A avó faz um bolo.", "👵🎂"], ["A rã salta alto.", "🐸🌿"], ["O mocho está na árvore.", "🦉🌳"], ["O comboio anda depressa.", "🚂🛤️"], ["A criança brinca com blocos.", "🧒🧱"], ["O avô bebe chá.", "👴🍵"]]
    },
    pairs: [["p – g", ["pato", "🦆"], ["gato", "🐱"]], ["f – v", ["faca", "🔪"], ["vaca", "🐄"]], ["p – m", ["pão", "🍞"], ["mão", "✋"]], ["l – r", ["lua", "🌙"], ["rua", "🛣️"]], ["b – g", ["bota", "👢"], ["gota", "💧"]], ["q – b", ["queijo", "🧀"], ["beijo", "💋"]], ["l – t", ["galo", "🐓"], ["gato", "🐱"]], ["c – j", ["coelho", "🐰"], ["joelho", "🦵"]], ["ch – n", ["chave", "🔑"], ["nave", "🚀"]], ["o – a", ["bolo", "🎂"], ["bola", "⚽"]], ["o – a", ["foca", "🦭"], ["faca", "🔪"]], ["r – g", ["rato", "🐭"], ["gato", "🐱"]]],
    tracing: { words: [["PA", "pá", "🪏"], ["SOL", "sol", "☀️"], ["LUA", "lua", "🌙"], ["OVO", "ovo", "🥚"], ["UVA", "uva", "🍇"], ["RUA", "rua", "🛣️"], ["MEL", "mel", "🍯"], ["BOLA", "bola", "⚽"], ["CASA", "casa", "🏠"], ["GATO", "gato", "🐱"], ["PATO", "pato", "🦆"], ["BOLO", "bolo", "🎂"], ["VACA", "vaca", "🐄"], ["PERA", "pera", "🍐"], ["SOPA", "sopa", "🍲"]], easy: "ILTOAEUMPKBDSZ" },
    syllables: `1|A, O, U|A O U
1|E, I|E I
1|Todas as vogais|A E I O U
1|Vogais juntas|A-U U-A O-A I-A E-O U-I
2|Animais da quinta|muu:u méé:e có-có:o quá-quá:a oinc-oinc:o co-co-ro-có:o
2|Animais de casa|ão-ão:o miau:u piu-piu:u croac:a bzzz:i
2|Veículos e ruídos|brum-brum:u pi-pi:i tu-tu:u bum:u truz-truz:u ti-que-ta-que:a
2|Sons do corpo|nham-nham:a mmm:u a-tchim:i ai:i ó-ó:o uf:u
3|Sílabas com P|pa po pu pe pi
3|Sílabas com M|ma mo mu me mi
3|Sílabas com B|ba bo bu be bi
3|Sílabas com T|ta to tu te ti
3|Sílabas com D|da do du de di
3|Sílabas com N|na no nu ne ni
3|Sílabas com L|la lo lu le li
3|Sílabas com V|va vo vu ve vi
3|Sílabas com F|fa fo fu fe fi
3|Sílabas com K|ca co cu que:e qui:i
3|Misturadas: PA, BA, MA|pa ba ma po bo mo pu bu mu
4|Sílabas dobradas|ma-mã pa-pá be-bé vo-vó xi-xi la-la
4|Primeiras palavras|ma-mã pa-pá á-gua:a sim:i não:o mais:a pão:o o-lá:a
4|Palavras de duas sílabas|ca-sa ga-to bo-la lu-a va-ca o-vo u-va pe-ra so-pa bo-lo
4|Palavras com P, B, M|pa-to bo-ca bo-ta mo-ta me-sa pa-po bi-co mi-mo
5|É…|É a ma-mã.:a / É o pa-pá.:a / É um ga-to.:o / É um cão.:o / É á-gua.:a
5|Quero…|Que-ro be-ber.:e / Que-ro co-mer.:e / Que-ro dor-mir.:i / Que-ro brin-car.:a
5|Quem faz o quê?|A ma-mã be-be.:e / O pa-pá co-me.:e / O ga-to dor-me.:o / O cão cor-re.:o
5|Dá-me…|Dá-me á-gua.:a / Dá-me pão.:o / Dá-me a bo-la.:a / Dá-me o ur-so.:u`
  };
})()
