"""Polska odmiana dla lektora: liczebniki słownie, rzeczownik przy liczbie, godziny i kwoty.

Lektor dostaje gotowe słowa („dwa tulipany”, „pięć tulipanów”, „dwie gruszki”), a nie cyfrę
z obrazkiem, bo syntezator czyta emoji jego nazwą w mianowniku („dwa tulipan”).
Bez zależności od Qt i reszty programu: same funkcje tekstowe.
"""
import re
from typing import NamedTuple


class Noun(NamedTuple):
    """Rzeczownik niemęskoosobowy. gender: "m", "f" albo "n"."""
    gender: str
    one: str        # jeden tulipan (mianownik l. poj.)
    few: str        # dwa tulipany (mianownik l. mn.)
    many: str       # pięć tulipanów (dopełniacz l. mn.)
    acc: str        # zabieramy jeden/jednego … (biernik l. poj.)
    loc: str        # po jednym … (miejscownik l. poj.)
    animate: bool = False


APPLE = Noun("n", "jabłko", "jabłka", "jabłek", "jabłko", "jabłku")
STRAWBERRY = Noun("f", "truskawka", "truskawki", "truskawek", "truskawkę", "truskawce")
STAR = Noun("f", "gwiazdka", "gwiazdki", "gwiazdek", "gwiazdkę", "gwiazdce")
BLOCK = Noun("m", "klocek", "klocki", "klocków", "klocek", "klocku")
BALL = Noun("f", "piłka", "piłki", "piłek", "piłkę", "piłce")
BUTTERFLY = Noun("m", "motyl", "motyle", "motyli", "motyla", "motylu", True)
FISH = Noun("f", "rybka", "rybki", "rybek", "rybkę", "rybce")
TULIP = Noun("m", "tulipan", "tulipany", "tulipanów", "tulipan", "tulipanie")
CAT = Noun("m", "kotek", "kotki", "kotków", "kotka", "kotku", True)
FLOWER = Noun("m", "kwiatek", "kwiatki", "kwiatków", "kwiatek", "kwiatku")

BOX = Noun("n", "pudełko", "pudełka", "pudełek", "pudełko", "pudełku")
PLATE = Noun("m", "talerzyk", "talerzyki", "talerzyków", "talerzyk", "talerzyku")
ITEM = Noun("m", "element", "elementy", "elementów", "element", "elemencie")
ZLOTY = Noun("m", "złoty", "złote", "złotych", "złoty", "złotym")
HOUR = Noun("f", "godzina", "godziny", "godzin", "godzinę", "godzinie")
MINUTE = Noun("f", "minuta", "minuty", "minut", "minutę", "minucie")

# rzeczownik dla obrazka, który dziecko liczy na ekranie
EMOJI_NOUNS = {
    "🍎": APPLE, "🍓": STRAWBERRY, "⭐": STAR, "🧱": BLOCK,
    "⚽": BALL, "🦋": BUTTERFLY, "🐟": FISH, "🌷": TULIP,
}

_ONES = ("zero", "jeden", "dwa", "trzy", "cztery", "pięć", "sześć", "siedem", "osiem", "dziewięć",
         "dziesięć", "jedenaście", "dwanaście", "trzynaście", "czternaście", "piętnaście",
         "szesnaście", "siedemnaście", "osiemnaście", "dziewiętnaście")
_TENS = ("", "", "dwadzieścia", "trzydzieści", "czterdzieści", "pięćdziesiąt", "sześćdziesiąt",
         "siedemdziesiąt", "osiemdziesiąt", "dziewięćdziesiąt")
_HUNDREDS = ("", "sto", "dwieście", "trzysta", "czterysta", "pięćset", "sześćset",
             "siedemset", "osiemset", "dziewięćset")
_ONE = {"m": "jeden", "f": "jedna", "n": "jedno"}

# godziny jako liczebniki porządkowe rodzaju żeńskiego („ósma”, „dwudziesta druga”)
_HOURS = ("zerowa", "pierwsza", "druga", "trzecia", "czwarta", "piąta", "szósta", "siódma", "ósma",
          "dziewiąta", "dziesiąta", "jedenasta", "dwunasta", "trzynasta", "czternasta", "piętnasta",
          "szesnasta", "siedemnasta", "osiemnasta", "dziewiętnasta", "dwudziesta",
          "dwudziesta pierwsza", "dwudziesta druga", "dwudziesta trzecia", "dwudziesta czwarta")


def number(n: int, gender: str = "m") -> str:
    """Liczebnik główny słownie w mianowniku: number(2, "f") -> "dwie"."""
    n = int(n)
    if n < 0:
        return "minus " + number(-n, gender)
    if n >= 1_000_000:
        return str(n)
    if n == 1:
        return _ONE[gender]
    words = []
    thousands, rest = divmod(n, 1000)
    if thousands:
        if thousands > 1:
            words.append(number(thousands))
        words.append(plural(thousands, "tysiąc", "tysiące", "tysięcy"))
    if rest >= 100:
        words.append(_HUNDREDS[rest // 100])
    tail = rest % 100
    if tail >= 20:
        words.append(_TENS[tail // 10])
        tail %= 10
    if tail == 2 and gender == "f":
        words.append("dwie")
    elif tail or not words:
        words.append(_ONES[tail])      # w liczbach złożonych „jeden” się nie odmienia (dwadzieścia jeden)
    return " ".join(words)


def plural(n: int, one: str, few: str, many: str) -> str:
    """Forma rzeczownika przy liczbie: 1 tulipan, 2–4 (22–24…) tulipany, reszta tulipanów."""
    n = abs(int(n))
    if n == 1:
        return one
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return few
    return many


def form(n: int, noun: Noun) -> str:
    """Sam rzeczownik w formie pasującej do liczby."""
    return plural(n, noun.one, noun.few, noun.many)


def count(n: int, noun: Noun) -> str:
    """Mianownik: „jedno jabłko”, „dwie piłki”, „pięć tulipanów”."""
    return f"{number(n, noun.gender)} {form(n, noun)}"


def count_acc(n: int, noun: Noun) -> str:
    """Biernik: „jedną piłkę”, „jednego motyla”, dalej jak mianownik."""
    if int(n) != 1:
        return count(n, noun)
    one = {"f": "jedną", "n": "jedno", "m": "jednego" if noun.animate else "jeden"}[noun.gender]
    return f"{one} {noun.acc}"


def count_each(n: int, noun: Noun) -> str:
    """Po ile w każdym: „po jednym jabłku”, „po dwa jabłka”, „po pięć jabłek”."""
    if int(n) != 1:
        return "po " + count(n, noun)
    return f"po {'jednej' if noun.gender == 'f' else 'jednym'} {noun.loc}"


def agree(n: int, noun: Noun, singular: dict, few: str, many: str) -> str:
    """Czasownik zgodny z liczbą: był motyl / była piłka / były dwa jabłka / było pięć jabłek."""
    return plural(n, singular[noun.gender], few, many)


def lies(n: int, noun: Noun) -> str:
    return agree(n, noun, {"m": "leży", "f": "leży", "n": "leży"}, "leżą", "leży")


def was(n: int, noun: Noun) -> str:
    return agree(n, noun, {"m": "był", "f": "była", "n": "było"}, "były", "było")


def money(n: int) -> str:
    """„jeden złoty”, „dwa złote”, „pięć złotych”."""
    return count(n, ZLOTY)


def _to_accusative(ordinal: str) -> str:
    return " ".join(w[:-1] + "ą" for w in ordinal.split())


def clock(h: int, m: int, accusative: bool = False) -> str:
    """Godzina słownie: „ósma trzydzieści”; w bierniku („ustaw godzinę…”) „ósmą trzydzieści”."""
    hour = _HOURS[int(h) % 25]
    if accusative:
        hour = _to_accusative(hour)
    m = int(m)
    if not m:
        return hour
    minutes = number(m, "f") if m >= 10 else f"zero {number(m)}"
    return f"{hour} {minutes}"


def duration_acc(hours: int, minutes: int) -> str:
    """Upływ czasu w bierniku: „jedną godzinę i trzydzieści minut”."""
    parts = []
    if hours:
        parts.append(count_acc(hours, HOUR))
    if minutes:
        parts.append(count_acc(minutes, MINUTE))
    return " i ".join(parts)


# ------------------------------------------------------------------ słowa bez liczby
# biernik towarów ze sklepiku („Kupujemy bułkę”)
ACCUSATIVE = {
    "Jabłko": "jabłko", "Bułka": "bułkę", "Lody": "lody", "Soczek": "soczek", "Piłka": "piłkę",
    "Kredki": "kredki", "Książka": "książkę", "Miś": "misia", "Klocki": "klocki", "Pociąg": "pociąg",
}

# dopełniacz słów z analogii („deszcz pasuje do parasola”)
GENITIVE = {
    "parasol": "parasola", "śnieg": "śniegu", "kość": "kości", "kot": "kota", "buty": "butów",
    "dłoń": "dłoni", "kartka": "kartki", "szczoteczka": "szczoteczki", "zabawa": "zabawy",
    "noc": "nocy", "niebo": "nieba", "ryba": "ryby", "butelka": "butelki", "dziecko": "dziecka",
    "drzwi": "drzwi", "łyżka": "łyżki",
}

# słowa ze słownika w liczbie mnogiej: „gdzie SĄ buty”
PLURAL_LABELS = frozenset((
    "ziemniaki", "lody", "winogrona", "płatki", "buty", "włosy", "frytki", "pierogi", "klocki",
    "bańki", "puzzle", "kredki", "drzwi", "zabawki", "schody", "nożyczki", "spodnie", "skarpetki",
    "rękawiczki", "kalosze", "okulary",
))


def accusative(word: str) -> str:
    return ACCUSATIVE.get(word, word)


def genitive(word: str) -> str:
    return GENITIVE.get(word, word)


def is_plural_label(label: str) -> bool:
    return (label or "").strip().lower() in PLURAL_LABELS


_EMOJI = re.compile(
    "[\U0001F000-\U0001FAFF\u2190-\u21FF\u2300-\u23FF\u25A0-\u27BF\u2900-\u297F\u2B00-\u2BFF"
    "\u200D\u20E3\uFE0E\uFE0F\U000E0020-\U000E007F]+")


def strip_emoji(text: str) -> str:
    """Usuwa obrazki z tekstu dla lektora. Gdy tekst to sam obrazek, zostawia go bez zmian."""
    out = re.sub(r"\s+", " ", _EMOJI.sub(" ", text or "")).strip()
    out = re.sub(r"\s+([.,!?;:])", r"\1", out)
    return out if any(c.isalnum() for c in out) else text
