"""v0.7: wywiad „Poznajmy dziecko”.

Kilkanaście pytań do rodzica przy zakładaniu profilu. Na ich podstawie program proponuje
ustawienia, które są dla dziecka jak najmniej inwazyjne, i do każdej zmiany podaje krótkie „dlaczego”.

Zasady bezpieczeństwa:
- wywiad może gry głosowe WYŁĄCZYĆ, ale nigdy ich nie włącza (blokadę zdejmuje tylko człowiek);
- długość sesji wpisuje rodzic z terapeutą, program jej nie wymyśla;
- odpowiedzi zostają w bazie na tym komputerze (kolumna children.intake, JSON).
"""
import json

from .config import PROFILES
from .i18n import tr

# (id, pytanie, [(klucz, etykieta)], wielokrotny wybór?, podpowiedź)
QUESTIONS = [
    ("age", "Ile lat ma dziecko?",
     [("lt3", "mniej niż 3"), ("3_4", "3–4"), ("5_6", "5–6"), ("7_9", "7–9"), ("10p", "10 i więcej")], False, ""),
    ("place", "Gdzie dziecko spędza dzień?",
     [("home", "w domu"), ("regular", "przedszkole lub szkoła zwykła"),
      ("integrated", "przedszkole lub szkoła integracyjna"), ("special", "placówka specjalna")], False, ""),
    ("seizures", "Czy dziecko ma padaczkę albo miało napady?",
     [("no", "nie"), ("past", "kiedyś, teraz nie"), ("controlled", "tak, napady opanowane lekami"),
      ("active", "tak, napady się zdarzają")], False,
     "O ćwiczeniach głosowych i oddechowych przy padaczce decyduje neurolog."),
    ("light", "Czy migające światło, jasny ekran lub szybki obraz męczą dziecko?",
     [("no", "nie"), ("unknown", "nie wiem"), ("yes", "tak")], False, ""),
    ("diagnoses", "Rozpoznania lub podejrzenia (zaznacz wszystkie pasujące):",
     [("autism", "autyzm / spektrum"), ("adhd", "ADHD, nadpobudliwość"),
      ("speech", "opóźniony rozwój mowy, alalia, afazja"), ("hearing", "niedosłuch"),
      ("vision", "wada wzroku"), ("intellect", "niepełnosprawność intelektualna"),
      ("environment", "opóźnienie środowiskowe"), ("none", "brak rozpoznania")], True, ""),
    ("overstim", "Jak często dziecko jest przebodźcowane (płacz, ucieczka, pobudzenie, zatykanie uszu)?",
     [("rarely", "rzadko"), ("sometimes", "czasem"), ("often", "często")], False, ""),
    ("sound", "Jak dziecko reaguje na głośne dźwięki?",
     [("ok", "spokojnie"), ("some", "trochę je drażnią"), ("strong", "bardzo źle")], False, ""),
    ("sight", "Jak dziecko widzi?",
     [("ok", "dobrze"), ("glasses", "nosi okulary"), ("weak", "słabo, mimo okularów")], False, ""),
    ("tv", "Ile czasu dziennie dziecko spędza przy telewizorze, tablecie lub telefonie?",
     [("none", "wcale"), ("lt30", "do 30 minut"), ("30_60", "30–60 minut"),
      ("1_2h", "1–2 godziny"), ("gt2h", "ponad 2 godziny")], False, ""),
    ("cartoons", "Jakie bajki ogląda najczęściej?",
     [("none", "nie ogląda"), ("calm", "spokojne (np. Miś Uszatek, Reksio, Krecik)"),
      ("mixed", "różne"), ("fast", "szybkie, głośne, kolorowe")], False, ""),
    ("speech_now", "Jak dziecko mówi teraz?",
     [("none", "nie mówi"), ("words", "pojedyncze słowa"), ("phrases", "krótkie zwroty"),
      ("sentences", "zdania")], False, ""),
    ("understand", "Jak dziecko rozumie mowę?",
     [("good", "dobrze"), ("partial", "proste polecenia"), ("weak", "słabo")], False, ""),
    ("attention", "Jak długo dziecko skupia się na jednym zajęciu?",
     [("lt2", "do 2 minut"), ("2_5", "2–5 minut"), ("5_10", "5–10 minut"), ("gt10", "ponad 10 minut")], False, ""),
    # v1.0: temperament ustawia tempo ćwiczeń (pobudzone – wolniej, bardzo spokojne – szybciej)
    ("temper", "Jakie jest dziecko na co dzień?",
     [("excited", "łatwo się pobudza, jest bardzo ruchliwe"), ("balanced", "zrównoważone"),
      ("calm", "bardzo spokojne, wycofane, szybko się nudzi")], False,
     "Od tego zależy tempo ćwiczeń: dziecku pobudzonemu dajemy więcej czasu, spokojne trochę ożywiamy."),
    ("therapies", "Obecne terapie (zaznacz wszystkie):",
     [("speech", "logopeda"), ("si", "integracja sensoryczna"), ("psych", "psycholog / pedagog"),
      ("neuro", "neurolog"), ("eeg", "EEG biofeedback"), ("tomatis", "trening słuchowy (np. Tomatis)"),
      ("none", "brak")], True, ""),
    ("goals", "Nad czym chcecie pracować (zaznacz wszystkie)?",
     [("communication", "porozumiewanie się (obrazki, tablica)"), ("speech", "mowa i wymowa"),
      ("understanding", "rozumienie mowy"), ("breathing", "oddech"), ("reading", "litery i czytanie"),
      ("tracing", "pisanie po śladzie i motoryka ręki"),
      ("math", "liczby i matematyka (metody ze świata)"),
      ("lifeskills", "zegar, pory dnia i zabawa w sklepik"),
      ("logic", "szeregi, kategorie i logika"),
      ("stories", "historyjki społeczne i emocje"),
      ("calm", "wyciszenie i spokój")], True, ""),
    ("session", "Ile minut ma trwać jedna sesja? (ustala rodzic z terapeutą)",
     [("0", "jeszcze nie ustaliliśmy"), ("3", "3"), ("5", "5"), ("10", "10"), ("15", "15"), ("20", "20")],
     False, "Program nie wybiera długości sesji sam."),
]

QUESTION_IDS = [q[0] for q in QUESTIONS]

# teksty składane w recommend() z kawałków – do pliku tłumaczeń (scripts/i18n_keys.py)
TR_EXTRA = ["padaczka lub napady", "wrażliwość na światło", "częste przebodźcowanie",
            "krótkie skupienie uwagi", "duże obrazki przy słabym wzroku", "małe dziecko", "wiek 3–4 lata",
            "dziecko jeszcze nie mówi, zaczynamy od kilku obrazków"]


def _many(answers, key):
    v = answers.get(key) or []
    return set(v if isinstance(v, (list, tuple, set)) else [v])


def recommend(answers):
    """Zwraca (profil, ustawienia, powody). Ustawienia to pola do Database.update_child."""
    a = answers or {}
    dx = _many(a, "diagnoses")
    reasons = []

    seizures = a.get("seizures") in ("past", "controlled", "active")
    calm = (seizures or a.get("light") == "yes" or a.get("overstim") == "often")
    if calm:
        profile = "spokojny"
        why = []
        if seizures:
            why.append("padaczka lub napady")
        if a.get("light") == "yes":
            why.append("wrażliwość na światło")
        if a.get("overstim") == "often":
            why.append("częste przebodźcowanie")
        reasons.append(tr("Profil „Spokojny”: {why}.", why=", ".join(tr(w) for w in why)))
    elif "autism" in dx:
        profile = "asd"
        reasons.append(tr("Profil „Spektrum autyzmu”: przewidywalny, spokojny układ."))
    elif "speech" in dx or a.get("understand") == "weak":
        profile = "afazja"
        reasons.append(tr("Profil „Afazja”: wolniejszy, wyraźny lektor."))
    elif "environment" in dx:
        profile = "deprywacja"
        reasons.append(tr("Profil „Opóźnienie środowiskowe”: ciepłe kolory i pochwały."))
    elif (dx and dx <= {"none"} and a.get("speech_now") in (None, "phrases", "sentences")
          and a.get("understand") in (None, "good")):
        # v1.0: wywiad nie wskazuje trudności – dziecko po prostu chce ćwiczyć
        profile = "wspomagajacy"
        reasons.append(tr("Profil „Bez trudności – ćwiczenia wspomagające”: wywiad nie wskazuje trudności, "
                          "pełny zestaw ćwiczeń w zwykłym tempie."))
    else:
        profile = "asd"
        reasons.append(tr("Profil startowy „Spektrum autyzmu”: spokojny i przewidywalny; można go zmienić."))

    p = PROFILES[profile]
    s = dict(profile=profile, tiles=p["tiles"], speech_rate=p["speech_rate"], low_stim=int(p["low_stim"]),
             high_contrast=int(p["high_contrast"]), animations=int(p["animations"]), praise=int(p["praise"]),
             grey=int(p.get("grey", False)), voice_games=int(p.get("voice_games", True)),
             ritual=int(p.get("ritual", False)), dim=100, breath_game=0, pace="auto")

    def tiles_max(n, why):
        if s["tiles"] > n:
            s["tiles"] = n
            reasons.append(tr("Kart na ekranie najwyżej: {n} ({why}).", n=n, why=tr(why)))

    # bezpieczeństwo neurologiczne
    if seizures:
        s["voice_games"] = 0
        s["breath_game"] = 0
        reasons.append(tr("Gry głosowe i oddechowe wyłączone, dopóki neurolog nie zdecyduje inaczej "
                       "(szybkie, głębokie oddychanie może u niektórych dzieci wywołać napad)."))
    if a.get("light") == "yes":
        s.update(grey=1, animations=0, low_stim=1)
        s["dim"] = 70
        reasons.append(tr("Szare barwy, przyciemniony ekran (70%) i brak animacji: dziecko źle znosi światło."))
    elif a.get("light") == "unknown" and seizures:
        s["animations"] = 0
        reasons.append(tr("Bez animacji: przy padaczce lepiej ostrożnie, dopóki nie wiadomo, jak dziecko znosi obraz."))

    # media i przebodźcowanie
    heavy_media = a.get("tv") in ("1_2h", "gt2h") or a.get("cartoons") == "fast"
    if heavy_media or a.get("overstim") in ("sometimes", "often"):
        s.update(low_stim=1, animations=0, ritual=1)
        reasons.append(tr("Tryb spokojny (stonowane barwy, bez animacji, stały rytuał): ")
                       + (tr("dużo szybkich bajek i ekranów.") if heavy_media else tr("dziecko bywa przebodźcowane.")))
    if heavy_media:
        reasons.append(tr("Zalecenie (nie warunek): najwyżej ok. 30 minut spokojnej bajki dziennie."))

    if "adhd" in dx or a.get("attention") == "lt2":
        s.update(low_stim=1, animations=0, ritual=1)
        tiles_max(4, "krótkie skupienie uwagi")
    if "autism" in dx:
        s["ritual"] = 1
        if s["praise"]:
            s["praise"] = 0
            reasons.append(tr("Bez głośnych pochwał: przewidywalność jest ważniejsza."))

    # tempo ćwiczeń (v1.0)
    excited = (a.get("temper") == "excited" or "adhd" in dx or a.get("overstim") in ("sometimes", "often"))
    if excited:
        s["pace"] = "slow"
        reasons.append(tr("Wolniejsze tempo ćwiczeń: dłuższa pauza przed poleceniem i po dobrej odpowiedzi, "
                          "żeby dziecko się wsłuchało i nie nakręcało."))
    elif a.get("temper") == "calm" and profile != "spokojny":
        s["pace"] = "fast"
        reasons.append(tr("Szybsze tempo ćwiczeń: krótsze pauzy, żeby ożywić bardzo spokojne dziecko."))

    # zmysły
    if a.get("sound") in ("some", "strong") and s["praise"]:
        s["praise"] = 0
        reasons.append(tr("Bez dźwiękowych pochwał: głośne dźwięki drażnią dziecko."))
    if a.get("sound") == "strong":
        s["speech_rate"] = min(s["speech_rate"], 0.85)
    if a.get("sight") in ("glasses", "weak") or "vision" in dx:
        s["high_contrast"] = 1
        reasons.append(tr("Wysoki kontrast: łatwiej zobaczyć obrazki."))
        if a.get("sight") == "weak":
            tiles_max(2, "duże obrazki przy słabym wzroku")
    if "hearing" in dx:
        s["prefer_caregiver_voice"] = 1
        reasons.append(tr("Głos mamy lub taty zamiast lektora, gdy jest nagrany: znany głos łatwiej usłyszeć."))

    # wiek i rozumienie
    if a.get("age") == "lt3":
        tiles_max(2, "małe dziecko")
    elif a.get("age") == "3_4":
        tiles_max(4, "wiek 3–4 lata")
    if a.get("understand") == "weak":
        s["speech_rate"] = min(s["speech_rate"], 0.75)
        reasons.append(tr("Wolniejszy lektor (75%): dziecko słabo rozumie mowę."))
    elif a.get("understand") == "partial":
        s["speech_rate"] = min(s["speech_rate"], 0.85)
    if a.get("speech_now") == "none":
        tiles_max(4, "dziecko jeszcze nie mówi, zaczynamy od kilku obrazków")

    # oddech jako cel
    if "breathing" in _many(a, "goals"):
        if s["voice_games"]:
            reasons.append(tr("Gra „Usypianie zwierzaka” (oddech) jest dostępna w Biofeedbacku."))
        else:
            reasons.append(tr("Cel „oddech”: grę oddechową opiekun może włączyć po zgodzie neurologa "
                           "(Profil → gra oddechowa mimo blokady)."))

    try:
        s["session_minutes"] = int(a.get("session") or 0)
    except ValueError:
        s["session_minutes"] = 0
    if s["session_minutes"]:
        reasons.append(tr("Sesja {n} min, tak jak ustaliliście z terapeutą.", n=s["session_minutes"]))
    else:
        reasons.append(tr("Długość sesji: bez limitu, dopóki nie ustalicie jej z terapeutą."))
    return profile, s, reasons


def safe_merge(old_child, settings):
    """Przy powtórzonym wywiadzie nie włącza gier głosowych ani oddechowych, które ktoś wyłączył."""
    s = dict(settings)
    if old_child is not None:
        if not int(old_child.get("voice_games", 1)):
            s["voice_games"] = 0
        if not int(old_child.get("breath_game", 0)):
            s["breath_game"] = 0
    return s


def dumps(answers):
    return json.dumps({k: (sorted(v) if isinstance(v, (set, list, tuple)) else v)
                       for k, v in (answers or {}).items()}, ensure_ascii=False)


def loads(text):
    try:
        d = json.loads(text or "{}")
        return d if isinstance(d, dict) else {}
    except ValueError:
        return {}


def summary_lines(answers):
    """Odpowiedzi czytelnie, do raportu i podglądu."""
    out = []
    for qid, text, opts, multi, _ in QUESTIONS:
        if qid not in (answers or {}):
            continue
        labels = dict(opts)
        val = answers[qid]
        vals = val if isinstance(val, list) else [val]
        shown = ", ".join(tr(labels[v]) if v in labels else str(v) for v in vals)
        if shown:
            out.append((tr(text), shown))
    return out
