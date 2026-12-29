"""Klucz Fitzgeralda (zmodyfikowany, jak w polskich systemach AAC, np. Mówik).

Kolor ramki lub tła karty mówi, jaką rolę słowo pełni w zdaniu:
  żółty – osoby, zielony – czynności, pomarańczowy – rzeczowniki (rzeczy, miejsca, zwierzęta),
  niebieski – cechy i uczucia, różowy – zwroty społeczne, biały/szary – inne (dźwięki, pytania).

Karty słownika startowego dostają część mowy automatycznie (kategoria + końcówka „-ć”).
Opiekun może ją zmienić w edytorze karty (kolumna ``cards.pos``).
"""

POS = {
    #  klucz      nazwa                  kolor pełny  kolor stonowany (Low-Stim)
    "person": ("Osoby", "#FFD43B", "#E9DDA6"),
    "verb": ("Czynności", "#51CF66", "#B5D6B7"),
    "noun": ("Rzeczowniki", "#FF922B", "#E8C3A0"),
    "adj": ("Cechy i uczucia", "#4DABF7", "#ABC7DD"),
    "social": ("Zwroty społeczne", "#F783AC", "#E3BCCB"),
    "misc": ("Inne", "#CED4DA", "#D5D8DA"),
}

MODES = {"off": "wyłączony", "border": "kolorowa ramka", "background": "kolorowe tło"}

_CATEGORY_POS = {
    "Ja i ludzie": "person",
    "Jedzenie i picie": "noun",
    "Zabawa": "noun",
    "Uczucia": "adj",
    "Dom": "noun",
    "Dźwięki": "misc",
    "Ciało": "noun",
    "Zwierzęta": "noun",
    "Ubrania": "noun",
    "Czynności": "verb",
    "Miejsca": "noun",
    "Kolory i cechy": "adj",
    "Pytania i czas": "misc",
    "Chcę / potrzebuję": "noun",   # chcę, daj, pomóż… łapie lista form czasownikowych
}

_SOCIAL = {"tak", "nie", "cześć", "pa pa", "pa", "dziękuję", "proszę", "przepraszam", "dzień dobry",
           "dobranoc", "kocham cię", "brawo", "super", "hej", "na razie", "smacznego", "przerwa", "koniec",
           "stop", "gotowe", "jeszcze", "jeszcze raz", "ok"}
_VERB_FORMS = {"chcę", "nie chcę", "daj", "pomóż", "patrz", "czekaj", "boli", "boję się", "płaczę", "lubię",
               "nie lubię", "mam", "jestem", "idę", "chodź", "zobacz", "słucham", "martwię się", "na ręce",
               "kocham", "zmień", "powtórz", "zrób to", "nie rozumiem", "nie wiem", "mogę?"}
_OVERRIDE = {"trochę": "adj", "bardzo": "adj", "dużo": "adj", "mało": "adj", "moja kolej": "social",
             "twoja kolej": "social", "umyć ręce": "verb"}


def guess_pos(label: str, category: str = None) -> str:
    """Najbardziej prawdopodobna część mowy dla karty bez ręcznego ustawienia."""
    w = (label or "").strip().lower().rstrip("?!.")
    if w in _OVERRIDE:
        return _OVERRIDE[w]
    if w in _SOCIAL:
        return "social"
    if w in _VERB_FORMS or w.endswith("ć") or w.endswith("ć się"):
        return "verb"
    if category in ("Uczucia",) and (w.endswith("ę") or w.endswith("ę się")):
        return "verb"
    return _CATEGORY_POS.get(category or "", "misc" if category else "noun")


def pos_of(card: dict, category: str = None) -> str:
    p = card.get("pos")
    if p in POS:
        return p
    return guess_pos(card.get("label", ""), category or card.get("category"))


def color(pos: str, low_stim: bool = False) -> str:
    name, full, soft = POS.get(pos, POS["misc"])
    return soft if low_stim else full
