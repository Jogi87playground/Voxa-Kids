/* Objaśnienia dla rodziców: po co jest każde ćwiczenie oraz poradnik o metodach liczenia ze świata. */
// ćwiczenie: [po co, jak pomóc dziecku]
var POMOC = {
  math: {
    count: [tl("Dziecko łączy liczbę z ilością. To podstawa całej matematyki: „pięć” to nie tylko słowo, ale też pięć rzeczy."), tl("Przy małych liczbach niech dziecko dotyka i liczy na głos. Przy większych zachęć, żeby widziało grupy po pięć i po dziesięć.")],
    compare: [tl("Dziecko uczy się, co znaczy więcej, mniej i tyle samo. Przydaje się to przy zakupach, dzieleniu się i mierzeniu."), tl("Zapytaj: „Gdzie jest więcej?”. Potem pokaż, że znak otwiera się w stronę większej liczby.")],
    bonds: [tl("Dziecko zapamiętuje pary liczb, które razem dają 5, 10, 20 albo 100. Dzięki temu później liczy w pamięci, a nie na palcach."), tl("Pokaż puste miejsca w ramce i zapytaj: „Ile jeszcze brakuje?”.")],
    add: [tl("Dziecko ćwiczy łączenie dwóch grup. Rysunek pokazuje, skąd bierze się wynik, więc nie trzeba zgadywać."), tl("Najpierw popatrzcie na rysunek, potem na cyfry. Niech dziecko opowie własnymi słowami, co się połączyło.")],
    sub: [tl("Dziecko poznaje dwa znaczenia odejmowania: zabieranie oraz szukanie różnicy między liczbami."), tl("Jeśli odejmowanie jest trudne, zapytaj: „Ile trzeba dodać, żeby dojść do większej liczby?”.")],
    mul: [tl("Dziecko widzi, że mnożenie to kilka takich samych grup. Rysunek zastępuje uczenie się na pamięć bez zrozumienia."), tl("Mów „trzy razy po cztery”, a nie tylko „trzy razy cztery”. Można to też ułożyć z klocków.")],
    div: [tl("Dziecko uczy się dzielić po równo. To umiejętność z codziennego życia: ciastka, karty, zabawki."), tl("Rozdawajcie prawdziwe rzeczy na talerzyki, po jednej na zmianę. Potem wróćcie do ekranu.")],
    soroban_lab: [tl("Dziecko samo przesuwa koraliki, więc liczba staje się czymś, co można zobaczyć i dotknąć. Ćwiczy też uwagę i sprawność palców."), tl("Zacznijcie od liczb do 5. Górny koralik wprowadź dopiero wtedy, gdy dolne są już łatwe.")],
    story: [tl("Dziecko uczy się wybrać działanie do sytuacji z życia. Ćwiczy jednocześnie słuchanie, rozumienie zdań i liczenie."), tl("Poproś, żeby dziecko opowiedziało, co się dzieje, zanim policzy.")],
    world_tour: [tl("Każde zadanie pokazuje inny sposób liczenia. Dziecko odkrywa, że do wyniku prowadzi wiele dróg, i może znaleźć taką, która mu odpowiada."), tl("Nie trzeba znać wszystkich metod. Wybierzcie jedną lub dwie ulubione. Każdą metodę opisuje poradnik na końcu listy ćwiczeń z matematyki.")]
  },
  logic: {
    patterns: [tl("Dziecko szuka reguły i przewiduje, co będzie dalej. To pomaga w matematyce, czytaniu i w rozumieniu rytmu dnia."), tl("Mówcie szereg na głos, z rytmem: „jabłko, banan, jabłko, banan…”.")],
    odd_one_out: [tl("Dziecko grupuje rzeczy według wspólnej cechy. Porządkuje w ten sposób słownictwo i myślenie."), tl("Po odpowiedzi zapytaj, dlaczego ta rzecz nie pasuje. Każde rozsądne wyjaśnienie jest dobre.")],
    sequence_order: [tl("Dziecko układa zdarzenia w czasie: najpierw, potem, na końcu. To podstawa opowiadania i rozumienia przyczyny i skutku."), tl("Używaj słów „najpierw”, „potem”, „na końcu” także przy ubieraniu się i myciu rąk.")],
    analogies: [tl("Dziecko zauważa związki między rzeczami, na przykład do czego coś służy. To ważny krok w rozumieniu pojęć."), tl("Powiedz związek pełnym zdaniem: „Deszcz, więc biorę parasol. Śnieg, więc biorę…”.")],
    grid_sudoku: [tl("Dziecko sprawdza jednocześnie rząd i kolumnę. Ćwiczy uwagę, pamięć roboczą i cierpliwość."), tl("Pokaż palcem jeden rząd i zapytaj, czego w nim jeszcze nie ma.")]
  },
  life: {
    day_parts: [tl("Dziecko łączy codzienne czynności z porą dnia. Łatwiej wtedy przewidzieć, co się wydarzy, i czuć się bezpiecznie."), tl("W ciągu dnia mów: „Jest rano, więc jemy śniadanie”.")],
    clock_read: [tl("Dziecko uczy się odczytywać godzinę. Dzięki temu rozumie zapowiedzi, na przykład „o piątej idziemy na spacer”."), tl("Zacznijcie od pełnych godzin i krótkiej wskazówki. Minuty mogą poczekać.")],
    clock_set: [tl("Dziecko samo ustawia wskazówki, więc widzi, jak ich ruch zmienia godzinę."), tl("Ustawiajcie godziny ważne dla dziecka: pobudkę, obiad, dobranockę.")],
    coins_know: [tl("Dziecko poznaje monety i banknoty i dodaje ich wartości. To praktyczna matematyka i krok do samodzielności."), tl("Porównajcie obrazek z prawdziwą monetą. Zwróć uwagę, że większa moneta nie zawsze jest więcej warta.")],
    shop_pay: [tl("Dziecko składa kwotę z monet i banknotów. Ćwiczy dodawanie i planowanie."), tl("Pobawcie się też w sklep w domu. Do jednej ceny pasuje często kilka zestawów monet.")],
    shop_change: [tl("Dziecko oblicza resztę, licząc w górę od ceny do zapłaconej kwoty. Tak wydaje się resztę przy kasie."), tl("Licz na głos: „Kosztuje 7. Do 10 brakuje 3”.")]
  },
  reading: {
    alphabet: [tl("Dziecko poznaje kształt litery razem ze słowem i obrazkiem. Takie skojarzenie pomaga ją zapamiętać."), tl("Mów głoskę krótko: „m”, a nie „my”. Łatwiej będzie potem składać słowa.")],
    find_letter: [tl("Dziecko słyszy literę i szuka jej kształtu. Łączy to, co słyszy, z tym, co widzi."), tl("Na początek wybierz w ustawieniach dwie odpowiedzi i mały zestaw liter.")],
    pair_case: [tl("Dziecko uczy się, że wielka i mała litera to ta sama litera."), tl("Szukajcie takich par w książce albo na szyldach.")],
    first_letter: [tl("Dziecko wsłuchuje się w początek słowa. To ćwiczenie słuchu fonemowego, bez którego trudno nauczyć się czytać."), tl("Powiedz słowo powoli i lekko przedłuż początek: „mmmama”.")],
    word_for_letter: [tl("Dziecko szuka słowa na daną literę. Ćwiczy słuch, słownictwo i pamięć."), tl("Nazwijcie razem wszystkie obrazki, zanim dziecko wybierze.")],
    last_letter: [tl("Dziecko wsłuchuje się w koniec słowa. To trudniejsze niż początek i bardzo pomaga w pisaniu."), tl("Powiedz słowo wyraźnie i zatrzymaj się na końcu. Najłatwiejsze są słowa zakończone samogłoską.")],
    missing_letter: [tl("Dziecko sprawdza słowo głoska po głosce. Ćwiczy uważne czytanie i pisownię."), tl("Przesuwaj palec pod literami i powoli mówcie słowo razem.")],
    letter_order: [tl("Dziecko poznaje kolejność alfabetu. Przyda się w słowniku, w spisach i na listach."), tl("Możecie śpiewać alfabet, zaczynając od różnych liter.")],
    vowel_consonant: [tl("Dziecko odróżnia samogłoski od spółgłosek. Ułatwia to dzielenie słów na sylaby."), tl("Samogłoskę można długo śpiewać: „aaaa”. To dobry sposób na sprawdzenie.")],
    build_word: [tl("Dziecko składa słowo z sylab. Czytanie sylabami jest dla wielu dzieci łatwiejsze niż literowanie."), tl("Klaskajcie sylaby, zanim zaczniecie układać.")],
    read_word: [tl("Dziecko samo czyta słowo i sprawdza je na obrazku, więc ćwiczy czytanie ze zrozumieniem."), tl("Nie poprawiaj od razu. Daj chwilę, a dopiero potem przeczytajcie razem.")],
    sentence: [tl("Dziecko buduje zdanie. Ćwiczy kolejność wyrazów i czytanie ze zrozumieniem."), tl("Najpierw powiedzcie zdanie na głos, a potem układajcie. Wielka litera podpowiada początek.")]
  },
  comp: {
    show: [tl("Dziecko słucha polecenia i wskazuje obrazek. Rozumienie słów zwykle wyprzedza mówienie, dlatego warto je ćwiczyć także wtedy, gdy dziecko jeszcze mało mówi."), tl("Nie powtarzaj polecenia od razu. Policz w myślach do pięciu, a dopiero potem dotknij „Posłuchaj”.")],
    pairs: [tl("Dwa słowa różnią się jedną głoską, na przykład półka i bułka. Dziecko ćwiczy słuch fonemowy, ważny dla wymowy, czytania i pisania."), tl("Ćwiczcie w cichym pokoju. Jeśli dziecko często się myli, powiedz o tym logopedzie, a słuch warto sprawdzić u lekarza.")]
  },
  tracing: {
    lines: [tl("Dziecko ćwiczy pewny, płynny ruch ręki, zanim zacznie pisać litery."), tl("Rysujcie palcem także po kaszy, piasku albo zaparowanej szybie.")],
    digits: [tl("Dziecko zapamiętuje kształt cyfry razem z ruchem ręki. Kropka pokazuje, gdzie zacząć."), tl("Kierunek jest ważniejszy niż idealna kreska.")],
    upper: [tl("Wielkie litery mają proste kształty, dlatego są dobrym początkiem pisania."), tl("Powiedz głośno, co robi ręka: „w dół, a teraz w bok”.")],
    lower: [tl("Dziecko ćwiczy kształty liter, które najczęściej spotka w książkach i w szkole."), tl("Wystarczy kilka liter dziennie. Zmęczona ręka gorzej się uczy.")],
    words: [tl("Dziecko łączy ruch, literę i znaczenie słowa. To ostatni krok przed samodzielnym pisaniem."), tl("Po ćwiczeniu niech dziecko spróbuje napisać to samo słowo ołówkiem.")]
  },
  other: {
    syllables: [tl("Lekcja sylab"), tl("Lektor podaje wzór, a rysunek pokazuje ułożenie ust. Dziecko słucha, powtarza i dotyka „Dalej”."), tl("Dziecko uczy się mowy krok po kroku: od samogłosek, przez sylaby, do słów i zdań. Kolorowe sylaby pomagają usłyszeć budowę słowa."), tl("Usiądź naprzeciwko, żeby dziecko widziało Twoje usta. Chwal próbę, a nie tylko poprawną wymowę. Kolejność głosek ustal z logopedą.")],
    stories: [tl("Historyjki społeczne"), tl("Czytajcie obrazek po obrazku. Na końcu jest jedno pytanie."), tl("Krótka historia spokojnie pokazuje, co dzieje się w trudnej sytuacji i co można wtedy zrobić."), tl("Czytajcie ją przed taką sytuacją, a nie w trakcie. Do tej samej historyjki warto wracać wiele razy.")],
    aac: [tl("Tablica AAC"), tl("Dziecko dotyka obrazków, a urządzenie mówi za nie. Obrazki układają się w zdanie u góry. „Powiedz” czyta całość."), tl("Tablica daje dziecku sposób na powiedzenie, czego chce, także wtedy, gdy jeszcze nie mówi. Obrazki nie blokują mowy, tylko wspierają porozumiewanie się."), tl("Pokazuj obrazki razem z dzieckiem, gdy sam mówisz. Reaguj na każdy wybór, żeby dziecko widziało, że tablica działa. Zakres słów ustal z terapeutą.")],
    calm: [tl("Wyciszenie"), tl("Wybierzcie jedno spokojne ćwiczenie. Można je przerwać w każdej chwili."), tl("Spokojny rytm pomaga wrócić do równowagi po silnych wrażeniach. Nie ma tu punktów ani ocen."), tl("Ćwiczcie też wtedy, gdy dziecko jest spokojne. Łatwiej skorzysta z tego w trudnej chwili.")]
  }
};

/* Metody: skad = kraj i historia, idea, jak = kroki, przyklady [działanie, a, b, kroki], kiedy, uwaga. */
var METODY = [
  { id: "singapore", nazwa: tl("Ramka dziesiątkowa i paski"), kraj: tl("🇸🇬 Singapur"),
    skad: tl("W latach osiemdziesiątych XX wieku szkoły w Singapurze zaczęły uczyć według zasady: najpierw przedmiot, potem rysunek, na końcu cyfry. Dziś ten sposób stosuje się w wielu krajach."),
    idea: tl("Liczbę najpierw widać. Małe liczby układamy w ramce z dziesięcioma polami. Duże rysujemy jako paski: części i całość."),
    jak: [tl("Ułóż pierwszą liczbę w ramce, zaczynając od górnego rzędu."), tl("Dołóż drugą liczbę. Najpierw zapełnij wolne pola do dziesięciu."), tl("Odczytaj wynik: pełna dziesiątka i to, co zostało."), tl("Przy dużych liczbach narysuj dwa paski obok siebie. Razem tworzą całość.")],
    male: ["add", 8, 5, [tl("W ramce jest 8 kropek. Do pełnej dziesiątki brakuje 2."), tl("Z liczby 5 bierzemy 2 i zapełniamy ramkę. Zostają 3."), tl("Pełna dziesiątka i 3 to 13.")]],
    duze: ["add", 47, 36, [tl("Rysujemy pasek 47 i obok pasek 36."), tl("Dodajemy dziesiątki: 40 + 30 = 70."), tl("Dodajemy jedności: 7 + 6 = 13."), tl("Razem: 70 + 13 = 83.")]],
    kiedy: tl("Na sam początek liczenia oraz dla dzieci, które lepiej rozumieją obraz niż słowa."), uwaga: tl("Nie spiesz się z cyframi. Rysunek jest częścią rozwiązania, a nie ozdobą.") },
  { id: "soroban", nazwa: tl("Liczydło Soroban"), kraj: tl("🇯🇵 Japonia"),
    skad: tl("Soroban rozwinął się z chińskiego liczydła suanpan. W Japonii dzieci nadal uczą się go na zajęciach dodatkowych, a wprawne osoby liczą, tylko wyobrażając sobie koraliki."),
    idea: tl("Każdy pręt to jedno miejsce w liczbie: jedności, dziesiątki, setki. Górny koralik ma wartość 5, a każdy z czterech dolnych 1. Liczy się tylko to, co jest dosunięte do poprzeczki."),
    jak: [tl("Zacznij z pustym liczydłem: żaden koralik nie dotyka poprzeczki."), tl("Liczby od 1 do 4 układaj dolnymi koralikami."), tl("Przy 5 dosuń górny koralik, a dolne odsuń. 6 to górny i jeden dolny."), tl("Gdy na pręcie zabraknie miejsca, dodaj 1 na pręcie po lewej stronie.")],
    male: ["add", 3, 4, [tl("Dosuwamy 3 dolne koraliki."), tl("Chcemy dodać 4, ale został tylko 1 dolny koralik. Korzystamy z tego, że 4 to 5 bez 1."), tl("Dosuwamy górny koralik (5) i odsuwamy 1 dolny."), tl("Zostaje 5 i 2, czyli 7.")]],
    duze: ["add", 48, 35, [tl("Ustawiamy 48: na pręcie dziesiątek 4, na pręcie jedności 8."), tl("Dodajemy 3 dziesiątki. Na pręcie dziesiątek jest teraz 7."), tl("Dodajemy 5 jedności: 8 + 5 = 13. Na pręcie jedności zostaje 3, a 1 przechodzi do dziesiątek."), tl("Mamy 8 dziesiątek i 3 jedności, czyli 83.")]],
    kiedy: tl("Dla dzieci, które lubią dotykać i przesuwać. Metoda dobrze pokazuje, czym są jedności i dziesiątki."), uwaga: tl("Najpierw samo ustawianie liczb, dopiero potem dodawanie. Pomogą prawdziwe koraliki albo liczydło.") },
  { id: "chisanbop", nazwa: tl("Liczenie na palcach do 99"), kraj: tl("🇰🇷 Korea"),
    skad: tl("Metodę opracował w Korei Sung Jin Pai w latach czterdziestych XX wieku. Przenosi ona zasadę liczydła na dłonie."),
    idea: tl("Prawa dłoń pokazuje jedności: kciuk to 5, a każdy inny palec to 1. Lewa dłoń pokazuje dziesiątki: kciuk to 50, a każdy inny palec to 10."),
    jak: [tl("Połóż dłonie nad stołem. Palec, który dotyka stołu, jest liczony."), tl("Liczby od 1 do 4 pokazuj palcami prawej dłoni, od wskazującego."), tl("Przy 5 postaw sam kciuk. 6 to kciuk i palec wskazujący."), tl("Przy 10 postaw palec wskazujący lewej dłoni, a prawą dłoń unieś.")],
    male: ["add", 6, 2, [tl("Stawiamy 6: kciuk prawej dłoni (5) i palec wskazujący (1)."), tl("Dostawiamy jeszcze 2 palce."), tl("Stoją kciuk i trzy palce: 5 + 3 = 8.")]],
    duze: ["add", 43, 25, [tl("Lewa dłoń: 4 palce to 40. Prawa dłoń: 3 palce to 3."), tl("Dodajemy 20. Na lewej dłoni kciuk (50) i jeden palec (10) dają 60."), tl("Dodajemy 5. Na prawej dłoni stawiamy kciuk. Kciuk i 3 palce to 8."), tl("Razem 60 i 8, czyli 68.")]],
    kiedy: tl("Dla dzieci, które i tak liczą na palcach. Liczydło mają zawsze przy sobie."), uwaga: tl("Jeśli palce się mylą, zacznijcie od samej prawej dłoni. Metoda działa do 99.") },
  { id: "maya", nazwa: tl("Kropki i kreski Majów"), kraj: tl("🇲🇽 Ameryka Środkowa"),
    skad: tl("Majowie zapisywali liczby trzema znakami ponad tysiąc lat temu. Znali też zero, które oznaczali muszlą."),
    idea: tl("Kropka to 1, kreska to 5, muszla to 0. Duże liczby zapisuje się piętrami, od dołu do góry. Dolne piętro to jedności, a każde wyższe jest warte 20 razy więcej."),
    jak: [tl("Postaw tyle kropek, ile trzeba, ale najwyżej cztery."), tl("Zamień każde pięć kropek na jedną kreskę."), tl("Gdy na piętrze zbierze się 20, zamień je na jedną kropkę piętro wyżej."), tl("Puste piętro oznacz muszlą.")],
    male: ["count", 13, 0, [tl("Rysujemy dwie kreski: 5 + 5 = 10."), tl("Nad nimi stawiamy trzy kropki."), tl("10 i 3 to 13.")]],
    duze: ["add", 28, 35, [tl("28 to jedna dwudziestka i 8. 35 to jedna dwudziestka i 15."), tl("Dodajemy dolne piętra: 8 + 15 = 23, czyli jeszcze jedna dwudziestka i 3."), tl("Na górnym piętrze są teraz 3 dwudziestki, a na dolnym 3 jedności."), tl("3 × 20 = 60, a z dolnym piętrem 63.")]],
    kiedy: tl("Do zabawy i do zrozumienia, że cyfry to umowa. Można układać patyczki i kamyki."), uwaga: tl("Pomaga w grupowaniu po pięć. Nie zastępuje dziesiątek, których dziecko potrzebuje w szkole.") },
  { id: "austrian", nazwa: tl("Dopełnianie, czyli liczenie w górę"), kraj: tl("🇦🇹 Austria i Europa"),
    skad: tl("Tak od dawna wydaje się resztę w sklepach. W szkołach nazwano to metodą austriacką lub dopełnianiem."),
    idea: tl("Zamiast zabierać pytamy: ile trzeba dodać do mniejszej liczby, żeby dojść do większej?"),
    jak: [tl("Zacznij od mniejszej liczby."), tl("Zrób mały skok do najbliższej pełnej dziesiątki."), tl("Zrób duży skok do dziesiątki, w której jest większa liczba."), tl("Dojdź do celu i dodaj wszystkie skoki.")],
    male: ["sub", 12, 8, [tl("Zaczynamy od 8. Do 10 brakuje 2."), tl("Z 10 do 12 brakuje jeszcze 2."), tl("Dodajemy skoki: 2 + 2 = 4. Zatem 12 − 8 = 4.")]],
    duze: ["sub", 200, 147, [tl("Zaczynamy od 147. Do 150 brakuje 3."), tl("Ze 150 do 200 brakuje 50."), tl("Dodajemy skoki: 3 + 50 = 53. Zatem 200 − 147 = 53.")]],
    kiedy: tl("Gdy odejmowanie z pożyczaniem sprawia kłopot, szczególnie przy liczbach z zerami: 100, 200, 1000."), uwaga: tl("Dziecko, które umie dopełniać do 10, ma już za sobą połowę drogi.") },
  { id: "japanese_lines", nazwa: tl("Mnożenie liniami"), kraj: tl("🇯🇵 Japonia i Chiny"),
    skad: tl("Metodę zwykle nazywa się japońską lub chińską, ale jej dokładne pochodzenie nie jest pewne. Stała się znana na świecie dzięki internetowi."),
    idea: tl("Każdą cyfrę rysujemy jako pęczek linii. Tam, gdzie linie się krzyżują, powstają kropki. Policzone kropki dają wynik."),
    jak: [tl("Narysuj ukośnie linie dla cyfr pierwszej liczby, z odstępem między cyframi."), tl("W poprzek narysuj linie dla drugiej liczby."), tl("Policz kropki po prawej (jedności), w środku (dziesiątki) i po lewej (setki)."), tl("Jeśli w jednym miejscu jest 10 kropek lub więcej, przenieś dziesiątkę w lewo.")],
    male: ["mul", 2, 3, [tl("Rysujemy 2 linie w jedną stronę i 3 w drugą."), tl("Liczymy miejsca, w których się krzyżują."), tl("Jest ich 6, więc 2 × 3 = 6.")]],
    duze: ["mul", 14, 23, [tl("14 to 1 linia i 4 linie. 23 to 2 linie i 3 linie."), tl("Po prawej jest 4 × 3 = 12 kropek (jedności)."), tl("W środku jest 1 × 3 + 4 × 2 = 11 kropek (dziesiątki). Po lewej są 1 × 2 = 2 kropki (setki)."), tl("Przenosimy w lewo: z 12 jedności zostają 2, dziesiątek jest 12, więc zostają 2, a setek jest 3. Wynik to 322.")]],
    kiedy: tl("Dla dzieci, które nie znają jeszcze tabliczki mnożenia, ale umieją liczyć do 10."), uwaga: tl("Najwygodniej przy małych cyfrach, od 1 do 4. Przy liczbie takiej jak 89 kropek jest zbyt dużo. Wtedy lepsza jest kratka.") },
  { id: "gelosia", nazwa: tl("Mnożenie w kratce"), kraj: tl("🇮🇳 Indie, świat arabski, Włochy"),
    skad: tl("Kratki używano w średniowieczu w Indiach i w krajach arabskich, a później we Włoszech. Nazwa „gelosia” pochodzi od włoskiej okiennicy z kratką."),
    idea: tl("Duże mnożenie rozpada się na małe, z tabliczki. Każdy mały wynik ma swoje okienko, więc nic się nie gubi."),
    jak: [tl("Narysuj kratkę. U góry wpisz cyfry pierwszej liczby, z boku cyfry drugiej."), tl("Przekreśl każde okienko po skosie."), tl("W każdym okienku pomnóż dwie cyfry. Dziesiątki wpisz nad skosem, jedności pod nim."), tl("Dodaj liczby wzdłuż ukośnych pasów, zaczynając od prawego dolnego rogu.")],
    male: ["mul", 7, 8, [tl("Jest jedno okienko: u góry 7, z boku 8."), tl("7 × 8 = 56, więc nad skosem piszemy 5, a pod nim 6."), tl("Czytamy po kolei: 56.")]],
    duze: ["mul", 24, 36, [tl("Są cztery okienka: 2 × 3 = 06, 4 × 3 = 12, 2 × 6 = 12, 4 × 6 = 24."), tl("Prawy dolny róg to jedności: 4."), tl("Następny pas to dziesiątki: 2 + 2 + 2 = 6."), tl("Kolejny pas to setki: 1 + 6 + 1 = 8. Wynik to 864.")]],
    kiedy: tl("Gdy dziecko zna tabliczkę mnożenia, ale gubi się w mnożeniu pisemnym."), uwaga: tl("Dobrze sprawdza się papier w kratkę i dwa kolory: jeden na dziesiątki, drugi na jedności.") },
  { id: "peasant", nazwa: tl("Podwajanie i połowienie"), kraj: tl("🇪🇬 Egipt, 🌍 Europa Wschodnia"),
    skad: tl("Podwajaniem liczyli egipscy skrybowie. Opisuje je Papirus Rhinda sprzed ponad 3500 lat. Podobny sposób, z połowieniem, znali chłopi w Europie Wschodniej."),
    idea: tl("Nie trzeba znać tabliczki mnożenia. Wystarczy umieć podwajać, dzielić na pół i dodawać."),
    jak: [tl("Zapisz obie liczby obok siebie."), tl("Lewą dziel na pół i pomijaj resztę, aż zostanie 1. Prawą za każdym razem podwajaj."), tl("Skreśl wiersze, w których po lewej stronie jest liczba parzysta."), tl("Dodaj to, co zostało po prawej.")],
    male: ["mul", 6, 7, [tl("Wiersze: 6 i 7, potem 3 i 14, potem 1 i 28."), tl("Skreślamy wiersz z 6, bo 6 jest parzyste."), tl("Dodajemy prawą stronę: 14 + 28 = 42.")]],
    duze: ["mul", 23, 17, [tl("Wiersze: 23 i 17, 11 i 34, 5 i 68, 2 i 136, 1 i 272."), tl("Skreślamy wiersz z 2, bo jest parzyste."), tl("Dodajemy: 17 + 34 + 68 + 272 = 391.")]],
    dzielenie: ["div", 91, 7, [tl("Podwajamy 7: jeden raz to 7, dwa razy 14, cztery razy 28, osiem razy 56."), tl("Składamy 91 z tych liczb: 56 + 28 + 7."), tl("Użyliśmy 8, 4 i 1 raz, czyli razem 13. Zatem 91 ÷ 7 = 13.")]],
    kiedy: tl("Dla dzieci, które dobrze dodają, a nie pamiętają tabliczki mnożenia."), uwaga: tl("Żeby było mniej wierszy, po lewej stronie wpisz mniejszą liczbę.") },
  { id: "dutch_chunks", nazwa: tl("Dzielenie kawałkami"), kraj: tl("🇳🇱 Holandia"),
    skad: tl("Holenderskie szkoły od lat siedemdziesiątych XX wieku uczą matematyki blisko codziennego życia. Dzielenie kawałkami jest jednym z ich pomysłów."),
    idea: tl("Nie trzeba od razu trafić w wynik. Odejmujemy wygodne porcje, na przykład 10 razy i 2 razy, i liczymy, ile ich było."),
    jak: [tl("Przy małych liczbach rozkładaj po jednej rzeczy na każdy talerzyk."), tl("Przy dużych zacznij od łatwej porcji, na przykład 10 razy dzielnik."), tl("Odejmij ją i zobacz, ile zostało. Powtarzaj z mniejszymi porcjami."), tl("Na końcu dodaj, ile razy odejmowaliśmy.")],
    male: ["div", 12, 3, [tl("Mamy 12 rzeczy i 3 talerzyki."), tl("Rozkładamy po jednej, aż nic nie zostanie."), tl("Na każdym talerzyku są 4 rzeczy, więc 12 ÷ 3 = 4.")]],
    duze: ["div", 156, 12, [tl("10 razy 12 to 120. Zostaje 156 − 120 = 36."), tl("2 razy 12 to 24. Zostaje 12."), tl("1 raz 12 to 12. Nic nie zostaje."), tl("Dodajemy: 10 + 2 + 1 = 13. Zatem 156 ÷ 12 = 13.")]],
    kiedy: tl("Gdy dzielenie pisemne stresuje dziecko. Każda droga małymi krokami też prowadzi do dobrego wyniku."), uwaga: tl("Nie poprawiaj, jeśli dziecko bierze małe porcje. Potrzebuje więcej kroków, ale liczy dobrze.") }
];

var Help = (function () {
  function h3(t) { return "<h3>" + t + "</h3>"; }
  function p(t) { return "<p>" + esc(t) + "</p>"; }
  function ol(a) { return "<ol>" + a.map(function (x) { return "<li>" + esc(x) + "</li>"; }).join("") + "</ol>"; }
  var SIGN = { add: "+", sub: "−", mul: "×", div: "÷" };
  function method(id) { return METODY.filter(function (m) { return m.id === id; })[0]; }
  function trial(id, op, a, b) {
    var t = { op: op, a: a, b: b, method: id, target: op === "add" ? a + b : op === "sub" ? a - b : op === "mul" ? a * b : op === "div" ? a / b : a, emoji: "🍎" };
    t.info = Z.explain(t); return t;
  }
  function rnd(a, b) { return a + Math.floor(Math.random() * (b - a + 1)); }
  // inne liczby do tego samego przykładu, tak dobrane, żeby metoda była na nich dobrze widoczna
  function other(id, op, big) {
    var a, b;
    if (op === "count") return [rnd(6, 19), 0];
    if (op === "add") { if (big) { a = rnd(21, 60); b = rnd(15, 95 - a); } else { a = rnd(2, 8); b = rnd(2, 9 - (id === "singapore" ? 0 : a - 1)); if (id === "singapore") { a = rnd(6, 9); b = rnd(11 - a, 9); } } return [a, Math.max(1, b)]; }
    if (op === "sub") { if (big) return [rnd(1, 3) * 100, rnd(24, 92)]; a = rnd(11, 18); return [a, rnd(a - 9, 9)]; }
    if (op === "mul") { if (id === "japanese_lines") return big ? [rnd(1, 3) * 10 + rnd(1, 4), rnd(1, 3) * 10 + rnd(1, 3)] : [rnd(1, 4), rnd(2, 4)]; return big ? [rnd(13, 39), rnd(12, 29)] : [rnd(3, 9), rnd(3, 9)]; }
    b = big ? rnd(6, 14) : rnd(2, 4); return [b * (big ? rnd(11, 24) : rnd(2, 5)), b];
  }
  function example(m, title, ex, big, pal, low) {
    var box = el("div", "przyklad"), h = el("h3"), steps = el("div"), t, bd;
    function show(op, a, b, text) {
      t = trial(m.id, op, a, b); h.textContent = title + ": " + (op === "count" ? tl("liczba {0}", a) : a + " " + SIGN[op] + " " + b + " = " + t.target);
      steps.innerHTML = ol(text || t.info.steps.map(function (s) { return s.replace(/^\d\. /, ""); }));
      if (bd) bd.redraw();
    }
    bd = Board(function (q, w, hh) { Draw.method(q, w, hh, t, pal, low, true); }, 440, 200);
    box.appendChild(h); box.appendChild(bd.el); box.appendChild(steps);
    box.appendChild(btn("", tl("🎲 Pokaż na innych liczbach"), function () { var o = other(m.id, ex[0], big); show(ex[0], o[0], o[1]); }));
    show(ex[0], ex[1], ex[2], ex[3]);
    box.redraw = bd.redraw;
    return box;
  }
  function article(m, pal, low, short) {              // opis jednej metody; zwraca element z funkcją redraw()
    var d = el("div", "artykul"), list = [];
    d.appendChild(el("h2", "", esc(m.nazwa) + "<small>" + esc(m.kraj) + "</small>"));
    d.appendChild(el("div", "", h3(tl("Na czym polega")) + p(m.idea) + h3(tl("Jak liczyć krok po kroku")) + ol(m.jak)));
    list.push(example(m, tl("Małe liczby"), m.male, false, pal, low));
    if (!short) { list.push(example(m, tl("Duże liczby"), m.duze, true, pal, low)); if (m.dzielenie) list.push(example(m, tl("Dzielenie"), m.dzielenie, false, pal, low)); }
    list.forEach(function (x) { d.appendChild(x); });
    d.appendChild(el("div", "", h3(tl("Kiedy pomaga")) + p(m.kiedy) + h3(tl("Wskazówka")) + p(m.uwaga) + (short ? "" : h3(tl("Skąd się wzięła")) + p(m.skad))));
    d.redraw = function () { list.forEach(function (x) { x.redraw(); }); };
    return d;
  }
  // okno „?” nad ćwiczeniem. o: { title, how, why, tip, method, pal, low, note, onClose }
  function open(o) {
    var host = document.getElementById("app"), bg = el("div", "pomoc"), card = el("div", "karta"), sc = el("div", "scroll"), h = el("div", "head"), t = el("div", "t"), art = null, done = false;
    function close() { if (done) return; done = true; Help.current = null; window.removeEventListener("resize", re); if (bg.parentNode) bg.parentNode.removeChild(bg); if (o.onClose) o.onClose(); }
    function re() { if (art) art.redraw(); }
    function readText() {
      var parts = [o.title, tl("Po co jest to ćwiczenie"), o.why, tl("Jak ćwiczyć"), o.how, tl("Wskazówka dla dorosłego"), o.tip];
      if (o.note) parts.push(o.note);
      var m = o.method && method(o.method);
      if (m) parts.push(tl("Metoda w tym zadaniu"), m.nazwa, m.idea, m.jak.join(" "));
      return parts.filter(Boolean);
    }
    var speaking = false, spk = btn("pyt", "🔊", function () {
      if (speaking) { Say.stop(); speaking = false; spk.textContent = "🔊"; return; }
      speaking = true; spk.textContent = "⏹";
      Say.say(readText());
      Say.then(function () { speaking = false; spk.textContent = "🔊"; }, 0);
    });
    spk.setAttribute("aria-label", tl("Przeczytaj na głos"));
    t.textContent = o.title; h.appendChild(t); h.appendChild(spk); h.appendChild(closeBtn(close));
    sc.innerHTML = h3(tl("Po co jest to ćwiczenie")) + p(o.why) + h3(tl("Jak ćwiczyć")) + p(o.how) + h3(tl("Wskazówka dla dorosłego")) + p(o.tip) + (o.note ? p(o.note) : "");
    if (o.method && method(o.method)) { sc.appendChild(el("h3", "", tl("Metoda w tym zadaniu"))); art = article(method(o.method), o.pal, o.low, true); sc.appendChild(art); }
    card.appendChild(h); card.appendChild(sc); card.appendChild(btn("prim", tl("▶ Wracam do ćwiczenia"), close)); bg.appendChild(card); host.appendChild(bg);
    window.addEventListener("resize", re); Help.current = close; re();
  }
  function button(fn) { var b = btn("pyt", "?", fn); b.setAttribute("aria-label", tl("Objaśnienie ćwiczenia")); return b; }
  function strip(name) { return name.replace(/^\S+ /, ""); }
  return {
    current: null, drop: function () { if (Help.current) { var b = document.querySelector(".pomoc"); if (b) b.parentNode.removeChild(b); Help.current = null; } }, open: open, button: button, article: article, method: method, trial: trial, other: other,
    exercise: function (track, mode, x) { var q = POMOC[track][mode]; x.title = strip(C[track].modes[mode]); x.why = q[0]; x.tip = q[1]; x.how = C[track].help[mode]; open(x); },
    game: function (key, x) { var q = C.voice.help[key]; x.title = strip(C.voice.games[key][0]); x.how = q.how; x.why = q.trains; x.tip = q.tip; open(x); },
    module: function (key, x) { var q = POMOC.other[key]; x.title = q[0]; x.how = q[1]; x.why = q[2]; x.tip = q[3]; open(x); }
  };
})();
