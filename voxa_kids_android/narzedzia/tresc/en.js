(function () {
  var N = { "🍎": ["apple", "apples"], "🍓": ["strawberry", "strawberries"], "⭐": ["star", "stars"], "🧱": ["block", "blocks"], "⚽": ["ball", "balls"],
    "🦋": ["butterfly", "butterflies"], "🐟": ["fish", "fish"], "🌷": ["flower", "flowers"] };
  var U = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(" "), D = ["", "", "twenty", "thirty", "forty", "fifty"];
  function word(n) { return n < 20 ? U[n] : D[Math.floor(n / 10)] + (n % 10 ? "-" + U[n % 10] : ""); }
  function count(n, one, many) { return (n === 1 ? "one " + one : n + " " + many); }
  return {
    num: function (n) { return n === 1 ? "one" : String(n); },
    things: function (n, e) { return count(n, N[e][0], N[e][1]); },
    boxes: function (n) { return n + (n === 1 ? " box" : " boxes"); },
    plates: function (n) { return n + (n === 1 ? " plate" : " plates"); },
    money: function (n) { return "£" + n; },
    say: function (s) {
      return s.replace(/\b(\d{1,2}):(\d\d)\b/g, function (x, h, m) { return h > 24 ? x : word(+h) + (+m ? " " + (+m < 10 ? "oh " : "") + word(+m) : " o'clock"); })
        .replace(/£(\d+)/g, function (_, n) { return n + (+n === 1 ? " pound" : " pounds"); });
    },
    vowelSay: function (l) { return l; },
    mouth: function (d) { var v = d.match(/[aeiou]/g) || ["e"]; return v[v.length - 1]; },
    life: { missing: [], note: 5 },
    reading: {
      alphabet: [["a", "apple", "🍎", true], ["b", "ball", "⚽", true], ["c", "cat", "🐱", true], ["d", "dog", "🐶", true], ["e", "egg", "🥚", true], ["f", "fish", "🐟", true], ["g", "goat", "🐐", true], ["h", "hat", "🎩", true], ["i", "insect", "🐞", true], ["j", "juice", "🧃", true], ["k", "kite", "🪁", true], ["l", "lion", "🦁", true], ["m", "moon", "🌙", true], ["n", "nose", "👃", true], ["o", "orange", "🍊", true], ["p", "pig", "🐷", true], ["q", "queen", "👸", true], ["r", "rabbit", "🐰", true], ["s", "sun", "☀️", true], ["t", "tree", "🌳", true], ["u", "umbrella", "☂️", true], ["v", "van", "🚐", true], ["w", "whale", "🐳", true], ["x", "box", "📦", false], ["y", "yo-yo", "🪀", true], ["z", "zebra", "🦓", true]],
      order: "satpinmdgockeurhbfljvwxyzq".split(""), vowels: "aeiou", similar: "bdpqmnuhilftvw",
      words: [["mum-my", "👩"], ["dad-dy", "👨"], ["ba-by", "👶"], ["ap-ple", "🍎"], ["ti-ger", "🐯"], ["ze-bra", "🦓"], ["pan-da", "🐼"], ["li-on", "🦁"], ["mon-key", "🐒"], ["ro-bot", "🤖"], ["pen-cil", "✏️"], ["rab-bit", "🐰"], ["rock-et", "🚀"], ["car-rot", "🥕"], ["ted-dy", "🧸"], ["pi-zza", "🍕"], ["bas-ket", "🧺"], ["pen-guin", "🐧"], ["flow-er", "🌷"], ["rain-bow", "🌈"], ["cup-cake", "🧁"], ["win-dow", "🪟"], ["ba-na-na", "🍌"], ["to-ma-to", "🍅"], ["po-ta-to", "🥔"], ["um-brel-la", "☂️"], ["but-ter-fly", "🦋"], ["di-no-saur", "🦖"], ["el-e-phant", "🐘"], ["croc-o-dile", "🐊"]],
      sentences: [["The cat drinks milk.", "🐱🥛"], ["Mum reads a book.", "👩📖"], ["Dad drives a car.", "👨🚗"], ["The dog eats a bone.", "🐶🦴"], ["Anna has a doll.", "👧🪆"], ["The fish swims.", "🐟💧"], ["The sun is shining.", "☀️"], ["The bear is sleeping.", "🧸😴"], ["The hen lays an egg.", "🐔🥚"], ["Tom rides a bike.", "👦🚲"], ["Grandma bakes a cake.", "👵🎂"], ["The frog jumps high.", "🐸🌿"], ["The owl sits in a tree.", "🦉🌳"], ["The train goes fast.", "🚂🛤️"], ["The child plays with blocks.", "🧒🧱"], ["Grandpa drinks tea.", "👴🍵"]]
    },
    pairs: [["b – p", ["bear", "🐻"], ["pear", "🍐"]], ["c – g", ["coat", "🧥"], ["goat", "🐐"]], ["m – h", ["mouse", "🐭"], ["house", "🏠"]], ["ee – i", ["sheep", "🐑"], ["ship", "🚢"]], ["c – h", ["cat", "🐱"], ["hat", "🎩"]], ["b – k", ["bee", "🐝"], ["key", "🔑"]], ["r – k", ["ring", "💍"], ["king", "🤴"]], ["b – f", ["box", "📦"], ["fox", "🦊"]], ["d – l", ["dog", "🐶"], ["log", "🪵"]], ["c – st", ["car", "🚗"], ["star", "⭐"]], ["c – sn", ["cake", "🎂"], ["snake", "🐍"]], ["m – sp", ["moon", "🌙"], ["spoon", "🥄"]]],
    tracing: { words: [["MUM", "mum", "👩"], ["DAD", "dad", "👨"], ["CAT", "cat", "🐱"], ["DOG", "dog", "🐶"], ["SUN", "sun", "☀️"], ["BUS", "bus", "🚌"], ["PIG", "pig", "🐷"], ["HAT", "hat", "🎩"], ["EGG", "egg", "🥚"], ["BED", "bed", "🛏️"], ["BALL", "ball", "⚽"], ["FISH", "fish", "🐟"], ["MILK", "milk", "🥛"], ["TREE", "tree", "🌳"], ["MOON", "moon", "🌙"]], easy: "ILTOAEUMPKBDSZ" },
    syllables: `1|AH, OH, OO|ah:a oh:o oo:u
1|EH, EE|eh:e ee:i
1|All the vowel sounds|ah:a oh:o oo:u eh:e ee:i
1|Vowel sounds together|ah-oo:u oo-ah:a oh-ah:a ee-ah:a eh-oh:o oo-ee:i
2|Farm animals|moo:u baa:a neigh:e cluck-cluck:u oink-oink:o cock-a-doo-dle-doo:u
2|Animals at home|woof-woof:u me-ow:u squeak-squeak:i tweet-tweet:i rib-bit:i
2|Vehicles and noises|vroom-vroom:u beep-beep:i choo-choo:u boom:u knock-knock:o tick-tock:o
2|Body sounds|yum-yum:a mmm:u a-choo:u ow:u uh-oh:o phew:u
3|Syllables with M|mah:a moh:o moo:u meh:e mee:i
3|Syllables with P|pah:a poh:o poo:u peh:e pee:i
3|Syllables with B|bah:a boh:o boo:u beh:e bee:i
3|Syllables with T|tah:a toe:o too:u teh:e tee:i
3|Syllables with D|dah:a doh:o doo:u deh:e dee:i
3|Syllables with N|nah:a no:o noo:u neh:e knee:i
3|Syllables with W|wah:a woe:o woo:u weh:e wee:i
3|Syllables with H|hah:a hoe:o hoo:u heh:e hee:i
3|Syllables with F|fah:a foe:o foo:u feh:e fee:i
3|Syllables with K|kah:a koh:o coo:u keh:e key:i
3|Mixed: PAH, BAH, MAH|pah:a bah:a mah:a poh:o boh:o moh:o poo:u boo:u moo:u
4|Double syllables|ma-ma:a da-da:a pa-pa:a bye-bye:a no-no:o night-night:a
4|First words|mum:a dad:a up:a more:o go:o ball:o me:i hi:a
4|Words with two syllables|ba-by:i ted-dy:i ap-ple:a wa-ter:o hap-py:i bun-ny:i co-okie:u car-rot:a
4|Words with P, B, M|pie:a bus:a bed:e milk:i moon:u boat:o pop:o bub-ble:a
5|This is …|This is Mum-my.:i / This is Dad-dy.:i / This is a cat.:a / This is a dog.:o / This is a ball.:o
5|I want …|I want to drink.:i / I want to eat.:i / I want to sleep.:i / I want to play.:e
5|Who is doing what?|Mum-my drinks.:i / Dad-dy eats.:i / The cat sleeps.:i / The dog runs.:a
5|Give me …|Give me wa-ter.:o / Give me the ball.:o / Give me the ted-dy.:i / Give me the ap-ple.:a`
  };
})()
