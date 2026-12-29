"""Etapy, wbudowane lekcje i generator sylab.

Inspiracja: kolejność pracy w Metodzie Krakowskiej (samogłoski, wyrażenia
dźwiękonaśladowcze, sylaby otwarte, potem wyrazy i zdania). To nie jest
oficjalny materiał tej metody, tylko zestaw ćwiczeń zgodny z jej logiką.

Element lekcji (item) to słownik:
  display – co widzi dziecko, sylaby rozdzielone myślnikiem: "ma-ma", "To mama."
  say     – co czyta lektor (domyślnie display bez myślników)
  audio   – opcjonalne nagranie opiekuna (ścieżka względna do data/)
"""

SYLLABLE_VERSION = 1

STAGES = {
    1: ("Samogłoski", "A, O, U, E, I, Y z obrazem ułożenia ust. Długie, spokojne dźwięki."),
    2: ("Onomatopeje", "Dźwięki zwierząt i otoczenia: muu, hau-hau, brum-brum. Łatwe do naśladowania."),
    3: ("Sylaby otwarte", "Spółgłoska + samogłoska: PA-PO-PU-PE-PI-PY. Najpierw P, B, M, potem kolejne głoski."),
    4: ("Słowa", "Sylaby podwojone (ma-ma, ta-ta), potem proste słowa dwusylabowe (wo-da, no-ga)."),
    5: ("Proste zdania", "Krótkie zdania z poznanych słów: „To mama.”, „Ja chcę pić.”"),
}

VOWELS = ["a", "o", "u", "e", "i", "y"]
VOWEL_SAY = {"a": "aaa", "o": "ooo", "u": "uuu", "e": "eee", "i": "iii", "y": "yyy"}

# kolejność spółgłosek: od najłatwiejszych (wargowe) do trudniejszych
CONSONANTS = ["p", "b", "m", "t", "d", "n", "w", "f", "l", "k", "g", "h", "j",
              "s", "z", "c", "ś", "ź", "ć", "sz", "ż", "cz", "r"]

# wskazówka artykulacyjna dla opiekuna/dziecka
CONSONANT_HINT = {
    ("p", "b", "m"): "Zamknij usta i otwórz.",
    ("t", "d", "n", "l"): "Czubek języka za górnymi ząbkami.",
    ("w", "f"): "Górne ząbki na dolnej wardze.",
    ("k", "g", "h"): "Język z tyłu buzi.",
    ("j",): "Uśmiech, język na dole.",
    ("s", "z", "c"): "Ząbki razem, uśmiech.",
    ("ś", "ź", "ć"): "Ząbki razem, język do góry.",
    ("sz", "ż", "cz"): "Dzióbek, język do góry.",
    ("r",): "Język drży za ząbkami.",
}

VOWEL_HINT = {
    "a": "Szeroko otwarta buzia.",
    "o": "Usta okrągłe jak kółko.",
    "u": "Dzióbek!",
    "e": "Buzia lekko otwarta, uśmiech.",
    "i": "Szeroki uśmiech, ząbki prawie razem.",
    "y": "Lekki uśmiech, buzia mało otwarta.",
}


def hint_for(text: str) -> str:
    t = text.lower().replace("-", "").strip(" .!?")
    if not t:
        return ""
    flat = sorted(((k, h) for keys, h in CONSONANT_HINT.items() for k in keys),
                  key=lambda kh: len(kh[0]), reverse=True)
    for k, hint in flat:
        if t.startswith(k) and len(t) > len(k):
            return hint
    return VOWEL_HINT.get(t[0], "")


def mouth_for(text: str) -> str:
    """Samogłoska, której kształt ust pokazać (ostatnia w pierwszej sylabie)."""
    first = text.lower().split("-")[0].split(" ")[0]
    for ch in reversed(first):
        if ch in VOWELS:
            return ch
        if ch == "ó":
            return "u"
    return "a"


def syllables(consonants, vowels=VOWELS):
    return [{"display": f"{c}{v}"} for c in consonants for v in vowels]


def _items(words):
    return [{"display": w} for w in words]


BUILTIN_LESSONS = [
    (1, "A, O, U", [{"display": v.upper(), "say": VOWEL_SAY[v]} for v in "aou"]),
    (1, "E, I, Y", [{"display": v.upper(), "say": VOWEL_SAY[v]} for v in "eiy"]),
    (1, "Wszystkie samogłoski", [{"display": v.upper(), "say": VOWEL_SAY[v]} for v in VOWELS]),
    (1, "Samogłoski w parach", _items(["a-u", "u-a", "o-a", "i-a", "e-o", "u-i"])),
    (2, "Zwierzęta na wsi", _items(["muu", "be-e", "ko-ko", "kwa-kwa", "i-ha-ha", "kukuryku"])),
    (2, "Zwierzęta w domu", _items(["hau-hau", "miau", "pi-pi", "ćwir-ćwir", "kum-kum"])),
    (2, "Pojazdy i odgłosy", _items(["brum-brum", "tu-tu", "pi-pi", "bum", "puk-puk", "bęc", "szu-szu"])),
    (2, "Odgłosy ciała", _items(["am-am", "mniam", "ha-psik", "aj", "o-o", "uf"])),
    (3, "Sylaby z P", syllables(["p"])),
    (3, "Sylaby z B", syllables(["b"])),
    (3, "Sylaby z M", syllables(["m"])),
    (3, "Sylaby z T", syllables(["t"])),
    (3, "Sylaby z D", syllables(["d"])),
    (3, "Sylaby z N", syllables(["n"])),
    (3, "Sylaby z W", syllables(["w"])),
    (3, "Sylaby z L", syllables(["l"])),
    (3, "Sylaby z K", syllables(["k"])),
    (3, "Mieszane: PA, BA, MA", _items(["pa", "ba", "ma", "po", "bo", "mo", "pu", "bu", "mu"])),
    (4, "Sylaby podwojone", _items(["ma-ma", "ta-ta", "ba-ba", "pa-pa", "la-la", "no-no", "da-da", "bu-bu"])),
    (4, "Pierwsze słowa", _items(["ma-ma", "ta-ta", "ba-bcia", "lo-dy", "bu-ty", "wo-da", "ko-tek", "pie-sek"])),
    (4, "Słowa dwusylabowe", _items(["no-ga", "ko-za", "ku-ra", "ry-ba", "so-wa", "ka-wa", "ko-ło",
                                      "lo-dy", "mo-tyl", "ra-ma"])),
    (4, "Słowa z P, B, M", _items(["pa-pa", "bu-ła", "mu-cha", "pi-ła", "ba-lon", "mi-ska", "pu-pa", "bo-li"])),
    (5, "To…", _items(["To ma-ma.", "To ta-ta.", "To ko-tek.", "To pie-sek.", "To wo-da."])),
    (5, "Ja chcę…", _items(["Ja chcę pić.", "Ja chcę jeść.", "Ja chcę spać.", "Ja chcę ba-lon."])),
    (5, "Kto co robi?", _items(["Ma-ma pi-je.", "Ta-ta je.", "Ko-tek śpi.", "Pie-sek bie-gnie."])),
    (5, "Daj mi…", _items(["Daj mi wo-dę.", "Daj mi lo-dy.", "Daj mi pił-kę.", "Daj mi mi-sia."])),
]


def parts(display: str):
    """Części do odczytu krok po kroku: sylaby słowa albo słowa zdania."""
    d = display.strip()
    if " " in d:
        return [w.replace("-", "").strip(".!?,") for w in d.split()]
    return [p for p in d.split("-") if p]


def spoken(item) -> str:
    return item.get("say") or item["display"].replace("-", "")
