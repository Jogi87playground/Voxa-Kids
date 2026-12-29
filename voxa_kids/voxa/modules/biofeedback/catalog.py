"""Spis gier głosowych: klasy i objaśnienia pod przyciskiem (i)."""
from .games import GAME_CLASSES as _BASE, GAMES
from .games_breath import BREATH_CLASSES
from .games_calm import CALM_CLASSES
from .games_extra import EXTRA_CLASSES
from ...i18n import tr

GAME_CLASSES = {**_BASE, **EXTRA_CLASSES, **BREATH_CLASSES, **CALM_CLASSES}
GAMES["sleep"] = ("🌙 Usypianie misia",
                  "Ćwiczenie uspokajające: spokojny oddech usypia ulubionego misia: krótki wdech nosem, "
                  "długi, cichy wydech ustami lub nosem. Głos albo krzyk lekko go budzi. "
                  "Ćwiczy panowanie nad oddechem i wyciszenie – oddech jako „uziemiacz”, na którym "
                  "dziecko może się oprzeć. Dostępne bez względu na profil dziecka.")
# v1.1: ćwiczenia wyciszające bez mikrofonu – jedyne dostępne, gdy lekarz zalecił zakaz biofeedbacku.
GAMES["calm_breath"] = ("🫧 Oddychaj z kołem",
                        "Ćwiczenie wyciszające bez mikrofonu. Koło powoli rośnie i maleje, a dziecko "
                        "oddycha razem z nim. Nie ma tu oceny ani punktów – liczy się tylko wspólny, "
                        "spokojny rytm. Dostępne zawsze, także gdy gry głosowe są zablokowane.")
GAMES["calm_one_thing"] = ("🌿 Jedna rzecz",
                           "Ćwiczenie wyciszające bez mikrofonu. Pojawia się jedna, spokojna rzecz. "
                           "Dziecko patrzy, aż zniknie, albo dotyka ekranu, gdy chce zobaczyć następną. "
                           "Dotknięcie nigdy nie jest błędem. Pomaga wrócić do spokoju po przebudzeniu "
                           "lub po silnych wrażeniach.")

# Dla każdej gry: jak grać (dla dziecka i dorosłego), co ćwiczy, wskazówka dla terapeuty/rodzica.
GAME_HELP = {
    "balloon": {
        "how": "Mów długie „aaaa”, „uuuu” albo dmuchaj. Wiatrak kręci się, a balon leci do chmurki.",
        "trains": "Długość fonacji i wydechu, panowanie nad oddechem.",
        "tip": "Zacznij od krótkiego celu (2–3 s) i wydłużaj co kilka dni. Balon opada bardzo powoli, "
               "więc przerwa na oddech niczego nie psuje.",
    },
    "frog": {
        "how": "Każdy krótki dźwięk („pa”, „bum”, klaśnięcie) to jeden skok żabki.",
        "trains": "Sylaby, rytm, inicjowanie krótkich wypowiedzi.",
        "tip": "Pokaż najpierw sam: „pa… pa… pa”. Wyraźne przerwy między sylabami pomagają liczyć skoki.",
    },
    "wake": {
        "how": "Każdy dźwięk powoli budzi misia. Nawet krótkie „a” coś zmienia.",
        "trains": "Pierwsze wokalizacje, przyczyna i skutek („mój głos coś robi”).",
        "tip": "Dla dzieci, które dopiero zaczynają. Cieszcie się każdym dźwiękiem.",
    },
    "plane": {
        "how": "Wyższe „uuuu” podnosi samolot, niższe obniża. Zbieraj gwiazdki.",
        "trains": "Kontrola wysokości głosu (intonacja).",
        "tip": "Ustaw zakres głosu dziecka w Panelu (test mikrofonu pokazuje F0). Za szeroki zakres = "
               "samolot stoi w miejscu.",
    },
    "snake": {
        "how": "Syczące „sss” prowadzi węża do jabłka, dźwięczne „zzz” albo „bzz” prowadzi pszczołę.",
        "trains": "Różnicowanie głosek bezdźwięcznych i dźwięcznych (s–z, sz–ż).",
        "tip": "Połóż dłoń dziecka na swojej szyi: przy „zzz” czuć drgania, przy „sss” nie.",
    },
    "dandelion": {
        "how": "Dmuchaj cicho, bez głosu: „fffuuu”. Nasionka odlatują tylko przy czystym wydechu.",
        "trains": "Ukierunkowany, cichy wydech; oddzielenie oddechu od głosu.",
        "tip": "Krzyk i „aaa” nic nie robią, ale nie są błędem. Pokaż dmuchanie na dłoń.",
    },
    "mouse": {
        "how": "Mów spokojnie, w zielonej strefie paska z boku. Myszka idzie po ser. Za głośno: kotek "
               "otwiera jedno oko i ziewa, myszka chwilę czeka.",
        "trains": "Siła głosu, „złoty środek” między szeptem a krzykiem; higiena głosu.",
        "tip": "Zieloną strefę ustawisz w Panelu (dolna i górna granica). Dla dzieci, które mówią za "
               "cicho, obniż dolną granicę; dla tych, które krzyczą, obniż górną.",
    },
    "parrot": {
        "how": "Gdy papuga ma świecącą ramkę, powiedz coś („aaa”, „mama”, „brum”) i zrób krótką pauzę. "
               "Papuga powtórzy to swoim śmiesznym głosem.",
        "trains": "Naprzemienność: ja mówię, robię przerwę, słucham. Radość z własnego głosu.",
        "tip": "Nagranie istnieje tylko w pamięci przez kilka sekund i nie jest zapisywane na dysk. "
               "Słuchawki ograniczą echo z głośników.",
    },
    "train": {
        "how": "Zielone światło: „czu-czu” albo „uuu” napędza pociąg. Czerwone na stacji: chwila ciszy, "
               "żeby zwierzątko wsiadło. Mówienie na czerwonym nie jest błędem, zwierzątko po prostu czeka.",
        "trains": "Start i stop mowy na sygnał wzrokowy, hamowanie, planowanie początku wypowiedzi.",
        "tip": "Przy nadpobudliwości zacznij od krótkiej ciszy (1,5 s). Długość ciszy ustawisz w Panelu.",
    },
    "fog": {
        "how": "Mów albo dmuchaj, a mgła na szybie znika. Na końcu lektor nazywa obrazek.",
        "trains": "Motywacja do fonacji i utrwalanie słów z bieżącego poziomu dziecka.",
        "tip": "Obrazki pochodzą z kart dziecka (także jego zdjęcia). Nagrany głos opiekuna jest użyty, "
               "gdy jest dostępny. Powtórzcie razem nazwę.",
    },
    "woodpecker": {
        "how": "Posłuchaj dzięcioła: ● to krótkie „pa”, ━ to długie „baaa”. Potem powtórz ten sam rytm.",
        "trains": "Pamięć słuchowa, sekwencje, różnicowanie długości sylab.",
        "tip": "Krótki dźwięk to mniej niż 0,35 s, długi to ponad 0,45 s. Rób wyraźne przerwy. "
               "Po trzech próbach gra sama zmienia rytm, bez porażki.",
    },
    "rainbow": {
        "how": "Jedź kropelką po tęczy: głos płynnie w górę „uuuUUU” albo w dół „UUUuuu”, "
               "w jednym oddechu.",
        "trains": "Melodia mowy (prozodia), przełamywanie monotonnej, „robotycznej” mowy.",
        "tip": "Pokaż ruch ręką z dołu do góry. Jeśli trudno, zmniejsz wymagany skok tonu w Panelu.",
    },
    "sleep": {
        "how": "Patrz na koło: gdy rośnie, zrób spokojny wdech nosem. Gdy maleje, długi, cichy wydech – "
               "ustami „fffff” albo nosem, tak jak ustawił dorosły. Po kilku spokojnych oddechach "
               "zwierzątko zaśnie.",
        "trains": "Spokojny oddech z wydłużonym wydechem, wyciszenie, skupienie na własnym ciele.",
        "tip": "Oddychajcie razem, ręka dziecka na brzuchu. Oddech ma być spokojny, NIE głęboki i nie szybki. "
               "Jeśli dziecku kręci się w głowie, przerwijcie. Dziecko z padaczką: tylko po zgodzie lekarza. "
               "Zacznijcie od wydechu ustami (łatwiej go usłyszeć), potem przejdźcie na wydech nosem – to "
               "nawyk na co dzień. Mikrofon: ok. 20–30 cm od buzi (przy oddechu nosem 15–20 cm od nosa). "
               "Tempo i sposób oddychania ustawisz w Panelu.",
    },
    "calm_breath": {
        "how": "Patrz na koło. Gdy rośnie – spokojny wdech. Gdy maleje – długi, cichy wydech. "
               "Oddychacie razem, tak długo, jak chce dziecko.",
        "trains": "Wyciszenie, wspólny rytm oddechu, powrót do spokoju po silnych wrażeniach.",
        "tip": "Ta gra NIE używa mikrofonu i nie ocenia oddechu – liczy się tylko wspólny, spokojny rytm. "
               "Dlatego jest dostępna zawsze, także gdy gry głosowe są zablokowane zaleceniem lekarza. "
               "Oddech ma być cichy i łagodny, bez nabierania powietrza i bez wstrzymywania. "
               "Jeśli dziecku kręci się w głowie – przerwijcie.",
    },
    "calm_one_thing": {
        "how": "Patrz na jedną rzecz, aż zniknie. Możesz dotknąć ekranu, żeby zobaczyć następną.",
        "trains": "Uziemianie, powolne oddechy, powrót do uwagi po przebudzeniu lub po przebodźcowaniu.",
        "tip": "Ta gra NIE używa mikrofonu. Dotknięcie nigdy nie jest błędem – po prostu pojawia się "
               "następna rzecz. Bez punktów, bez dźwięku błędu i bez pochwał. Dobra na poranek, po drzemce "
               "i po wieczornym wyciszeniu.",
    },
}


def help_html(key: str) -> str:
    name, desc = GAMES[key]
    hp = GAME_HELP.get(key, {})
    return (tr("<h2 style='margin:0'>{name}</h2><p style='font-size:20px'><b>Jak grać:</b> "
        "{how}</p><p><b>Co ćwiczy:</b> {trains}</p><p><b>Wskazówka dla dorosłego:</b> {tip}</p><p "
        "style='opacity:0.75'>Każda próba się liczy. Nie ma porażek ani dźwięków błędu.</p>", name=tr(name), how=tr(hp.get('how', desc)), trains=tr(hp.get('trains', '')), tip=tr(hp.get('tip', ''))))
