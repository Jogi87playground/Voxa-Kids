"""Startowy słownik AC Uklara Kids: ok. 220 słów w 5 poziomach.

Kolejność poziomów idzie od słów rdzeniowych AAC i onomatopei (najłatwiejsze do
wywołania) przez potrzeby codzienne i najbliższy świat dziecka do czynności,
uczuć i opisywania. Emoji uzupełnia wbudowaną bibliotekę symboli SVG (assets/symbols/).
Opiekun może zmienić poziom każdej karty w Panelu Opiekuna.
"""

VOCAB_VERSION = 3

LEVELS = {
    1: ("Pierwsze słowa", "Słowa rdzeniowe (ja, mama, chcę, nie, jeszcze) i onomatopeje. "
                          "Cel: dziecko odkrywa, że dotknięcie obrazka coś mówi i coś zmienia."),
    2: ("Codzienne potrzeby", "Jedzenie, picie, toaleta, ciało, ubieranie, mycie. "
                              "Cel: zgłaszanie potrzeb i proste zdania „chcę + rzecz”."),
    3: ("Mój świat", "Rodzina, zwierzęta, zabawki, dom, ubrania, miejsca. "
                     "Cel: rozszerzanie słownika rzeczowników."),
    4: ("Działania i uczucia", "Czasowniki i emocje. Cel: zdania „ja + robię + co” i nazywanie uczuć."),
    5: ("Opisywanie świata", "Kolory, cechy, pytania, czas, liczby, położenie. "
                             "Cel: rozbudowane zdania i zadawanie pytań."),
}

# (nazwa, emoji, kolejność)
CATEGORIES = [
    ("Ja i ludzie", "🙋", 0),
    ("Chcę / potrzebuję", "🤲", 1),
    ("Jedzenie i picie", "🍎", 2),
    ("Zabawa", "🧸", 3),
    ("Uczucia", "😊", 4),
    ("Dom", "🏠", 5),
    ("Dźwięki", "🐮", 6),
    ("Ciało", "✋", 7),
    ("Zwierzęta", "🐶", 8),
    ("Ubrania", "👕", 9),
    ("Czynności", "🏃", 10),
    ("Miejsca", "🏫", 11),
    ("Kolory i cechy", "🎨", 12),
    ("Pytania i czas", "❓", 13),
]

# poziom -> kategoria -> [(słowo, emoji)]
VOCAB = {
    1: {
        "Ja i ludzie": [("ja", "🙋"), ("mama", "👩"), ("tata", "👨")],
        "Chcę / potrzebuję": [("chcę", "🤲"), ("tak", "👍"), ("nie", "👎"), ("jeszcze", "➕"),
                              ("koniec", "✋"), ("pomóż", "🆘")],
        "Jedzenie i picie": [("pić", "🥤"), ("jeść", "🍽️"), ("woda", "💧"), ("mleko", "🥛")],
        "Zabawa": [("bawić się", "🧸"), ("piłka", "⚽"), ("bajka", "📺")],
        "Uczucia": [("wesoły", "😊"), ("smutny", "😢"), ("zły", "😠"), ("boję się", "😨")],
        "Dom": [("spać", "🛏️"), ("dom", "🏠")],
        "Dźwięki": [("muu", "🐮"), ("hau hau", "🐶"), ("miau", "🐱"), ("kwa kwa", "🦆"),
                    ("brum brum", "🚗"), ("bęc", "💥"), ("am am", "😋"), ("pi pi", "🐤"),
                    ("be be", "🐑"), ("kukuryku", "🐓"), ("ihaha", "🐴"), ("tu tu", "🚂"),
                    ("bum", "🥁"), ("szszsz", "🐍"), ("aaa", "😮"), ("ooo", "😯")],
    },
    2: {
        "Ja i ludzie": [("babcia", "👵"), ("dziadek", "👴"), ("pan", "👨‍💼"), ("dziecko", "🧒")],
        "Chcę / potrzebuję": [("nie chcę", "🙅"), ("przerwa", "⏸️"), ("toaleta", "🚽"),
                              ("boli", "🤕"), ("daj", "🫴"), ("jeszcze raz", "🔁"), ("stop", "🛑"),
                              ("patrz", "👀"), ("gotowe", "✅"), ("na ręce", "🤱"), ("czekaj", "⏳"),
                              ("chodź", "🫳"), ("nie wiem", "🤷")],
        "Jedzenie i picie": [("sok", "🧃"), ("jabłko", "🍎"), ("banan", "🍌"), ("chleb", "🍞"),
                             ("ciastko", "🍪"), ("zupa", "🍲"), ("kanapka", "🥪"), ("ser", "🧀"),
                             ("jajko", "🥚"), ("makaron", "🍝"), ("ziemniaki", "🥔"),
                             ("marchewka", "🥕"), ("herbata", "🍵"), ("jogurt", "🥣"),
                             ("cukierek", "🍬"), ("lody", "🍦"), ("pomidor", "🍅"), ("ogórek", "🥒"),
                             ("gruszka", "🍐"), ("truskawka", "🍓"), ("winogrona", "🍇"),
                             ("pomarańcza", "🍊"), ("kurczak", "🍗"), ("parówka", "🌭"),
                             ("ryż", "🍚"), ("naleśnik", "🥞"), ("kakao", "🍫"), ("płatki", "🥣")],
        "Dom": [("kąpiel", "🛁"), ("ubrać się", "👕"), ("buty", "👟"), ("kubek", "☕"),
                ("łyżka", "🥄"), ("umyć ręce", "🧼"), ("szczotka do zębów", "🪥"), ("nocnik", "🚽")],
        "Ciało": [("ręka", "✋"), ("noga", "🦵"), ("głowa", "🙆"), ("oko", "👁️"), ("ucho", "👂"),
                  ("nos", "👃"), ("buzia", "👄"), ("ząb", "🦷"), ("brzuch", "🫄"), ("włosy", "💇")],
        "Uczucia": [("zmęczony", "🥱"), ("głodny", "🤤"), ("chce mi się pić", "🥵"),
                    ("spokojny", "😌"), ("zaskoczony", "😮"), ("fuj", "🤢"), ("kocham", "❤️"),
                    ("płaczę", "😭"), ("śmieję się", "😂"), ("chory", "🤒"), ("śpiący", "😴")],
    },
    3: {
        "Jedzenie i picie": [("arbuz", "🍉"), ("pizza", "🍕"), ("frytki", "🍟"), ("pierogi", "🥟"),
                             ("brokuł", "🥦"), ("ciasto", "🍰"), ("czekolada", "🍫"), ("masło", "🧈"),
                             ("popcorn", "🍿"), ("śniadanie", "🍳"), ("obiad", "🍽️"), ("kolacja", "🥗")],
        "Dźwięki": [("chrum chrum", "🐷"), ("plum", "💧"), ("ding dong", "🔔"), ("tik tak", "⏰"),
                    ("kum kum", "🐸"), ("ćwir ćwir", "🐦"), ("bzzz", "🐝"), ("hu hu", "🦉"),
                    ("wrrr", "🐯"), ("klap klap", "👏"), ("ups", "🙊"), ("mniam", "😋"),
                    ("ała", "🤕"), ("hop", "🦘"), ("e-o e-o", "🚑"), ("puk puk", "🚪"),
                    ("brrr", "🥶"), ("ha ha", "😂"), ("a psik", "🤧"), ("plusk", "🌊")],
        "Ja i ludzie": [("ty", "👉"), ("pani", "🧑‍🏫"), ("przyjaciel", "🧑‍🤝‍🧑"),
                        ("policjant", "👮"), ("strażak", "🧑‍🚒"), ("sprzedawca", "🧑‍💼"),
                        ("kucharz", "🧑‍🍳"), ("listonosz", "📮"), ("kolega", "🧒"), ("brat", "👦"),
                        ("siostra", "👧"), ("dzidziuś", "👶"), ("ciocia", "👩‍🦰"), ("wujek", "👨‍🦱"),
                        ("lekarz", "🧑‍⚕️"), ("my", "👨‍👩‍👧")],
        "Zwierzęta": [("pies", "🐶"), ("kot", "🐱"), ("krowa", "🐄"), ("koń", "🐴"), ("świnka", "🐷"),
                      ("kura", "🐔"), ("kaczka", "🦆"), ("ryba", "🐟"), ("ptak", "🐦"), ("żaba", "🐸"),
                      ("motyl", "🦋"), ("owca", "🐑"), ("miś", "🐻"), ("królik", "🐰"),
                      ("słoń", "🐘"), ("lew", "🦁")],
        "Zabawa": [("klocki", "🧱"), ("auto", "🚗"), ("książka", "📖"), ("na dwór", "🌳"),
                   ("huśtawka", "🛝"), ("muzyka", "🎵"), ("lalka", "🪆"), ("pociąg", "🚂"),
                   ("rower", "🚲"), ("balon", "🎈"), ("bańki", "🫧"), ("puzzle", "🧩"),
                   ("piasek", "🏖️"), ("kredki", "🖍️"), ("samolot", "✈️"), ("dinozaur", "🦖"),
                   ("robot", "🤖"), ("bębenek", "🥁"), ("kostka do gry", "🎲"), ("latawiec", "🪁"),
                   ("rakieta", "🚀"), ("trampolina", "🤸"), ("chowanego", "🙈"), ("berek", "🏃"),
                   ("zjeżdżalnia", "🎢"), ("koło ratunkowe", "🛟"), ("gitara", "🎸"), ("tablet", "📱")],
        "Dom": [("krzesło", "🪑"), ("drzwi", "🚪"), ("okno", "🪟"),
                ("telewizor", "📺"), ("lampa", "💡"), ("talerz", "🍽️"), ("łóżko", "🛏️"), ("klucz", "🔑"),
                ("zabawki", "🧸"), ("mydło", "🧼"), ("ręcznik", "🧺"), ("grzebień", "🪮"),
                ("widelec", "🍴"), ("szklanka", "🥛"), ("komputer", "💻"), ("schody", "🪜"),
                ("kosz", "🗑️"), ("zegar", "🕰️"), ("nożyczki", "✂️"), ("kanapa", "🛋️"),
                ("lodówka", "🧊"), ("pralka", "🫧"), ("telefon", "📞"), ("kwiatek", "🌷")],
        "Ubrania": [("czapka", "🧢"), ("kurtka", "🧥"), ("spodnie", "👖"), ("koszulka", "👕"),
                    ("skarpetki", "🧦"), ("sukienka", "👗"), ("rękawiczki", "🧤"), ("szalik", "🧣"),
                    ("piżama", "🩳"), ("kalosze", "🥾")],
        "Miejsca": [("przedszkole", "🏫"), ("sklep", "🏪"), ("park", "🌳"), ("plac zabaw", "🛝"),
                    ("samochód", "🚙"), ("autobus", "🚌"), ("babcia w domu", "🏡"), ("las", "🌲"),
                    ("basen", "🏊"), ("łazienka", "🛁"), ("kuchnia", "🍳"), ("pokój", "🛋️")],
    },
    4: {
        "Czynności": [("iść", "🚶"), ("biegać", "🏃"), ("skakać", "🤸"), ("siedzieć", "🪑"),
                      ("myć", "🧼"), ("rysować", "🖍️"), ("czytać", "📖"), ("śpiewać", "🎤"),
                      ("tańczyć", "💃"), ("budować", "🧱"), ("dać", "🫴"), ("otworzyć", "🔓"),
                      ("zamknąć", "🔒"), ("patrzeć", "👀"), ("słuchać", "👂"), ("czekać", "⏳"),
                      ("przytulić", "🤗"), ("pomagać", "🤝"), ("gotować", "🍳"), ("pływać", "🏊"),
                      ("rzucać", "🤾"), ("łapać", "🧤"), ("pchać", "🛒"), ("wycierać", "🧽"),
                      ("malować", "🎨"), ("grać", "🎮"), ("sprzątać", "🧹"), ("ubierać", "👕")],
        "Uczucia": [("lubię", "💗"), ("nie lubię", "💔"), ("głośno", "🔊"), ("cicho", "🤫"),
                    ("zimno", "🥶"), ("gorąco", "🥵"), ("wstyd mi", "😳"), ("dumny", "😎"),
                    ("nudzi mi się", "😑"), ("szczęśliwy", "😄"), ("zachwycony", "😍"),
                    ("wściekły", "😡"), ("przestraszony", "😱"), ("zdziwiony", "😲"),
                    ("obrzydzenie", "🤮"), ("martwię się", "😟"), ("zdenerwowany", "😤"),
                    ("podekscytowany", "🤩"), ("rozczarowany", "😞"), ("samotny", "🥺"),
                    ("tęsknię", "🥹"), ("zazdrosny", "😒"), ("obrażony", "🙄"),
                    ("zawstydzony", "🙈"), ("ulga", "😮‍💨"), ("ciekawy", "🔍"),
                    ("odważny", "🦸"), ("bezpieczny", "🛡️"), ("zakłopotany", "😕"),
                    ("mam dość", "😫"), ("chcę się przytulić", "🤗"), ("wdzięczny", "🙏")],
        "Chcę / potrzebuję": [("mogę?", "🙏"), ("proszę", "🙏"), ("dziękuję", "💐"),
                              ("przepraszam", "😔"), ("cześć", "👋"), ("pa pa", "👋"),
                              ("moja kolej", "☝️"), ("twoja kolej", "👉"), ("zmień", "🔄"),
                              ("nie rozumiem", "❔"), ("powtórz", "🔁"), ("zrób to", "🛠️")],
        "Ja i ludzie": [("on", "👨"), ("ona", "👩"), ("oni", "👥"), ("mój", "☝️"), ("twój", "👉"),
                        ("wszyscy", "👪")],
    },
    5: {
        "Kolory i cechy": [("czerwony", "🔴"), ("niebieski", "🔵"), ("zielony", "🟢"),
                           ("żółty", "🟡"), ("pomarańczowy", "🟠"), ("fioletowy", "🟣"),
                           ("czarny", "⚫"), ("biały", "⚪"), ("duży", "🐘"), ("mały", "🐭"),
                           ("ciepły", "☀️"), ("zimny", "❄️"), ("mokry", "💦"), ("czysty", "✨"),
                           ("brudny", "🟤"), ("szybko", "🐆"), ("wolno", "🐢"), ("nowy", "🆕"),
                           ("ładny", "🌸"), ("pyszny", "😋")],
        "Pytania i czas": [("co?", "❓"), ("gdzie?", "📍"), ("kto?", "🧐"), ("dlaczego?", "🤔"),
                           ("kiedy?", "🕒"), ("ile?", "🔢"), ("teraz", "⏰"), ("potem", "➡️"),
                           ("dzisiaj", "📅"), ("jutro", "🌅"), ("rano", "🌄"), ("wieczór", "🌙"),
                           ("jeden", "1️⃣"), ("dwa", "2️⃣"), ("trzy", "3️⃣"), ("dużo", "🔢"),
                           ("mało", "🤏"), ("wszystko", "💯")],
        "Uczucia": [("trochę", "🤏"), ("bardzo", "‼️"), ("czuję się", "💭"), ("jak się czujesz?", "💬"),
                    ("już mi lepiej", "🌤️"), ("potrzebuję ciszy", "🎧")],
        "Miejsca": [("na górze", "⬆️"), ("na dole", "⬇️"), ("w środku", "📦"), ("obok", "↔️"),
                    ("tutaj", "👇"), ("tam", "👉")],
    },
}


def iter_vocab():
    """(poziom, kategoria, słowo, emoji, kolejność w kategorii) – bez duplikatów słowo+kategoria."""
    seen = set()
    order = {}
    for level in sorted(VOCAB):
        for cat, words in VOCAB[level].items():
            for label, emoji in words:
                key = (cat, label)
                if key in seen:
                    continue
                seen.add(key)
                order[cat] = order.get(cat, 0) + 1
                yield level, cat, label, emoji, order[cat]

