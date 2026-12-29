# Aquarius Codex · Voxa Kids · v1.0.1

Offline'owa tablica komunikacyjna AAC (wymiana obrazkowa) dla dzieci z ASD, afazją rozwojową,
opóźnieniem środowiskowym i dla dzieci, którym szkodzi nadmiar bodźców.
Jeden silnik, pięć profili terapeutycznych.

> Program uzupełnia terapię i komunikację między gabinetem a domem.
> Nie zastępuje diagnozy ani terapii logopedycznej.

## Szybki start (Windows)

Kliknij dwukrotnie **`start_voxa.bat`**. Przy pierwszym uruchomieniu skrypt:
1. tworzy środowisko `.venv` (Python 3.12, a jeśli go brak, domyślny `python`),
2. instaluje `PySide6`, `numpy`, `sounddevice`, `piper-tts`,
3. pobiera polski głos Piper `pl_PL-gosia-medium` (~63 MB) do `data\voices\`.

Okno konsoli jest widoczne tylko podczas tej instalacji. Potem program działa bez niego
(`pythonw.exe`), a `VoxaKids.exe` nie otwiera konsoli wcale.

Ręcznie:
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python scripts\download_voice.py
python main.py                  # Panel Opiekuna (po wpisaniu PIN-u)
python main.py --child          # od razu Tryb Dziecka (pierwszy profil)
python main.py --child="Ola"    # Tryb Dziecka profilu „Ola” (albo --child=2 – ID profilu)
python main.py --portable       # dane w folderze data obok programu (pendrive)
python main.py --demo           # tryb pokazowy dla konsultantów (3 profile z historią, osobna baza)
```

Te same parametry działają z `VoxaKids.exe`. **Domyślny PIN opiekuna: `1234`**, zmień go w zakładce *Ustawienia*.

### Układ folderu „Aquarius Codex Voxa Kids” (od v1.0.0-rc2)

```
Aquarius Codex Voxa Kids\
  VoxaKids.exe           ← uruchamianie programu
  VoxaKids_Demo.bat      ← tryb pokazowy dla konsultantów
  _internal\             ← biblioteki runtime, zasoby i głos lektora (voices\)
  lang\                  ← wersje językowe (en, ru, zh) – można podmieniać bez przebudowy
  docks\                 ← ilustrowane poradniki HTML offline (PL, EN, RU, ZH + 8 scenariuszy)
  installer\             ← kreator instalatora Windows (Aquarius_Codex_Voxa_Kids_v.<wersja>_Setup.exe)
  portable\              ← spakowane wersje na pendrive (VoxaKids_<wersja>_portable.zip)
  bak\                   ← wszystkie kopie zapasowe (stare wersje programu, pliki .bak)
  voxa_kids\             ← kod źródłowy; build_exe.bat buduje program, paczkę portable i instalator
```
Dane dzieci (baza, zdjęcia, nagrania) są w `%LOCALAPPDATA%\VoxaKids`, nie w folderze programu,
więc przebudowa programu ich nie rusza. `build_exe.bat` przed nadpisaniem robi kopię poprzedniej
wersji w `bak\dist\`.

### Gdzie są dane? (Instalacja vs Portable)

| Tryb | Kiedy | Folder danych |
|---|---|---|
| Instalacja (domyślnie) | zwykłe uruchomienie | `%LOCALAPPDATA%\VoxaKids` – działa także z `C:\Program Files` |
| Portable (pendrive) | flaga `--portable` **albo** plik `portable.txt` obok `VoxaKids.exe` | `data\` obok programu |
| Tryb DEMO (konsultacje) | flaga `--demo` **albo** skrypt `VoxaKids_Demo.bat` | osobny folder `demo\` / `data_demo\` (nie rusza danych rodzica) |

Przy pierwszym starcie w trybie Instalacja dane ze starego folderu `data\` obok programu (wersje ≤ 0.3)
są **kopiowane** do `%LOCALAPPDATA%\VoxaKids` (oryginał zostaje nietknięty; plik `PRZENIESIONO_Z.txt`
mówi skąd). Głos lektora i dołączone piktogramy program znajdzie w obu miejscach.
Ścieżkę danych pokazuje zakładka *Ustawienia*.

### Skrót na pulpicie dla każdego dziecka

*Dziecko i profil* → **🖥 Skrót na pulpicie dla tego dziecka** tworzy `Voxa Kids - Ola.lnk`
uruchamiający `VoxaKids.exe --child=<ID>`. Rodzic z dwójką dzieci ma dwa skróty; każdy otwiera
od razu Tryb Dziecka właściwego profilu (bez PIN-u na wejściu, wyjście jak zawsze PIN-em).

## Co działa w v0.1

| Funkcja | Opis |
|---|---|
| Tryb Dziecka | Pełny ekran, duże kafelki, pasek zdań (dotknij kartę → dodaje się i jest wypowiadana; 🔊 mówi całe zdanie), ⌫ cofnij, 🗑 wyczyść. Zero dźwięków błędu. |
| Wyjście | Przycisk **✕ Zamknij** w prawym górnym rogu (albo Ctrl+Shift+Q), potem PIN i wybór: *Panel opiekuna* lub *Zamknij program*. Esc i Alt+F4 nie wychodzą. |
| Profile | ASD (Low-Stimulation), Afazja (wolniejszy lektor, kontrast), Opóźnienie środowiskowe (ciepłe kolory, pochwała, głos opiekuna). Profil = wartości startowe, każdą da się zmienić. |
| Ustawienia bodźców | 2/4/6/8/12/16 kart na ekranie, tempo mowy 50–130%, Low-Stim, wysoki kontrast, animacje, pochwała. |
| Karty | 378 słów w 14 kategoriach i 5 poziomach (własne wektorowe symbole AAC z biblioteki offline albo emoji). Własne karty: zdjęcie realnego przedmiotu + nagranie głosu mamy/taty. Karty wspólne lub tylko dla jednego dziecka. |
| Lektor | Piper TTS lokalnie na CPU, z cache WAV. Gdy brak Pipera: Windows SAPI (głos pl-PL, jeśli zainstalowany). |
| Nagrywanie | sounddevice, wskaźnik poziomu, automatyczne obcięcie ciszy i normalizacja. |
| Dziennik | Dotknięcia kart, wypowiedziane zdania, sesje, statystyki dzienne i najczęstsze karty. |
| Dane | `voxa.db` (SQLite) + `media\` (zdjęcia, nagrania) w folderze danych (patrz wyżej). Kopia zapasowa: Ustawienia → 💾. |

## Nowe: lektor mówi poprawną polszczyzną

- Liczba i rzeczownik są odmieniane: „jeden tulipan”, „dwa tulipany”, „pięć tulipanów”, „dwie piłki” (`voxa/polish.py`).
- Dotyczy historyjek matematycznych, cyfr po śladzie, kwot („dwa złote”) i godzin („ósma trzydzieści”).
- „Kupujemy bułkę”, „gdzie są buty”, „deszcz pasuje do parasola”. Lektor nie czyta już nazw obrazków emoji.
- Test: `tests/test_polish_speech.py`. Nowy liczony obrazek wymaga dopisania rzeczownika w `EMOJI_NOUNS`.

## Nowe: poziom ćwiczeń rośnie razem z dzieckiem

- Dotyczy zakładek: Matematyka, Pisanie po śladzie, Zegar i sklepik, Szeregi i logika, Litery i czytanie, Rozumienie mowy.
- **Każde ćwiczenie ma własny poziom.** Po 3 ukończonych rundach: od 80% odpowiedzi dobrych za pierwszym razem następna
  runda startuje o poziom wyżej, przy 40% i mniej o poziom niżej (nigdy poniżej poziomu ustawionego przez opiekuna).
- W czytaniu i „Pokaż, gdzie jest…” rośnie liczba odpowiedzi do wyboru (2 → 3 → 4).
- *Poziomy i postępy → Ćwiczenia*: aktualny poziom, wyniki, przyciski ➖ ➕ oraz wybór dla każdego dziecka:
  poziom rośnie sam / program proponuje, a opiekun zatwierdza / stały poziom.
- Poziom słownika (karty AAC) nadal zatwierdza opiekun; program podpowiada, gdy zaliczono 80% słów.
- Gry głosowe, oddechowe i ścieżka sylabowa nie zmieniają trudności same.

## Nowe: 6 rozszerzeń terapeutycznych „od małych kroczków do dużych” + modułowy system językowy

- **✍️ Pisanie liter i cyfr po śladzie / Grafomotoryka (`voxa/modules/tracing/`)** – 5 poziomów (szlaczki wstępne, cyfry `0–9`, łatwe WIELKIE litery, pełny alfabet z polskimi znakami `ą–ż`, sylaby i pierwsze słowa), bardzo szeroki ślad dla słabszej motoryki, brak kar za wyjechanie poza linię, przycisk pomocy 1-dotknięciem.
- **🕒 Zegar, pory dnia i „Zabawa w sklepik” z pieniędzmi (`voxa/modules/lifeskills/`)** – 5 poziomów i 6 ćwiczeń: pory dnia, odczytywanie i interaktywne ustawianie wskazówek zegara, rozpoznawanie monet i banknotów, odliczanie kwoty na ladzie sklepowej oraz wydawanie reszty ze skokami metody austriackiej.
- **🧠 Szeregi, kategoryzacja i logika lewopółkulowa (`voxa/modules/logic/`)** – 5 poziomów: rytmy `ABAB / AABB / ABC`, *Co tu nie pasuje?*, układanie historyjek 3-krokowych po kolei (czas i wielkość), analogie funkcjonalne oraz obrazkowe Sudoku `2×2` i `3×3`.
- **📖 Historyjki społeczne offline (`voxa/modules/stories/`)** – 7 wbudowanych *Social Stories* (P1–P3) z opcjonalnym pytaniem utrwalającym oraz wbudowany kreator własnych historyjek (zdjęcia z domu, symbole SVG, nagranie głosu rodzica, eksport/import w paczkach `.voxa` i fizyczne kasowanie RODO).
- **🖨️ Generator kart pracy PDF A4 do druku 300 DPI (`voxa/bridge/worksheets.py`)** – arkusze przy stoliku bez ekranu w zakładce *Gabinet ↔ Dom*: szlaczki i litery po śladzie, cyfry i ramki dziesiątkowe, metody matematyczne świata (Soroban, Majowie, kratki), zegary ze sklepikiem oraz szeregi logiczne.
- **🔘 Skanowanie jednym przyciskiem – Switch Access (`voxa/ui/switch_scan.py`)** – obsługa przycisków terapeutycznych USB/Bluetooth (Spacja / Enter) w Trybie Dziecka w 3 bezpiecznych tempach (`2,8 s`, `1,8 s`, `1,1 s`, WCAG 2.3.1), z celowym pominięciem przycisków PIN i `STOP`.
- **🌍 Wybór języka przy pierwszym starcie (`PL`, `EN`, `RU`, `ZH`) i lekka architektura modułowa (`voxa/lang_packs.py`)** – aplikacja bazowa ma wbudowany język polski z głosem `pl_PL-gosia-medium` oraz kompletne słowniki tekstowe `EN/RU/ZH` (w tym pełny słownik kart AAC), natomiast duże głosy neuronowe Piper (`~63 MB` każdy) są pobierane na żądanie z serwera lub instalowane offline z paczki `.zip` (z automatycznym fallbackiem na systemowy głos Windows SAPI w danym języku).

## Nowe: Matematyka i metody liczenia ze świata + rozbudowany alfabet

- **Nowy moduł „Matematyka” (`voxa/modules/math/`)** – 5 poziomów trudności, 10 wariantów ćwiczeń (liczenie, porównywanie `> = <`, dopełnianie, dodawanie, odejmowanie, mnożenie, dzielenie, interaktywna **Pracownia Sorobanu**, historyjki obrazkowe i **Wyprawa po metodach świata**) oraz **9 metod liczenia z różnych krajów i kultur**:
  - 🇸🇬 **Singapur** – ramka dziesiątkowa (*Make 10*) i model paskowy CPA (*część–część–całość*),
  - 🇯🇵 **Japonia (Soroban)** – interaktywne i poglądowe liczydło (`1×5` niebo + `4×1` ziemia),
  - 🇰🇷 **Korea (Chisanbop)** – liczenie od 0 do 99 na palcach dwóch dłoni (prawa: jedności `5 + 4×1`, lewa: dziesiątki `50 + 4×10`),
  - 🇲🇽 **Majowie** – kropki (`● = 1`), kreski (`▬ = 5`) i muszelka (`🐚 = 0`) w zapisie piątkowo-dwudziestkowym,
  - 🇦🇹 **Austria i Europa Środkowa** – odejmowanie przez dopełnianie w górę („jak wydawanie reszty w sklepie”, bez pożyczania przez zera),
  - 🇯🇵 **Japonia / Chiny** – mnożenie wizualne przecinającymi się liniami i kropkami,
  - 🇮🇳 **Indie / Persja / Europa** – mnożenie w kratce **Gelosia** (siatka z przekątnymi),
  - 🇪🇬 **Starożytny Egipt i Ruś** – mnożenie i dzielenie wyłącznie przez podwajanie i połowienie (Papirus Rhinda),
  - 🇳🇱 **Holandia i Singapur** – dzielenie cząstkowe „kawałkami” (*Partial Quotients*) oraz równy podział na talerzyki.
- **Rozbudowane „Litery i czytanie” (12 ćwiczeń zamiast 6):** dodano *🔠 Wielka i mała litera*, *🎁 Co zaczyna się na literę…?*, *🔚 Ostatnia litera w słowie (wygłos)*, *🕳️ Brakująca litera w słowie*, *🚂 Kolejność w alfabecie (pociąg liter)* oraz *🅰️ Samogłoska czy spółgłoska?*, nowe zestawy *Polskie znaki* i *Podobne litery*, a także rozszerzoną bazę 40 słów sylabowych i 18 zdań.
- **Pełna integracja i poprawki po audycie:** obsługa matematyki w Planie Dnia, paczkach `.voxa`, raportach PDF/CSV, trybie `--demo`, wywiadzie i tłumaczeniach PL/EN/RU/ZH + poprawka mikrofonu i trybu bezmikrofonowego w ćwiczeniach wyciszających.

## Nowe w v1.0.0-rc2: „Od nowa”, tempo ćwiczeń i profil wspomagający

- **Przycisk 🔁 „Od nowa” w Trybie Dziecka** (gry głosowe, lekcje sylabowe, rozumienie mowy, litery i czytanie):
  dziecko, które się pomyli, samo zaczyna ćwiczenie od początku, bez PIN-u i bez komunikatu o błędzie.
  Te same zadania wracają w tej samej kolejności, więc można zrobić „idealną” rundę.
  - Przerwana próba **nie liczy się jako porażka** i nie obniża skuteczności w raporcie.
    Zapisuje się osobno (`exercise_restart`: dokąd dziecko doszło, ile było pomyłek przed restartem),
    a raport ma wiersz „Ćwiczenia zaczęte od nowa przez dziecko (w tym po pomyłce)”: terapeuta widzi np.
    silną potrzebę perfekcji po pomyłce.
  - Profil spokojny / Low-Stimulation: stonowany przycisk „↺ Od nowa”, restart w ciszy (bez lektora i animacji).
  - Zabezpieczenia: dwa szybkie stuknięcia = jeden restart; stuknięcie, zanim cokolwiek zrobiono, tylko powtarza polecenie.
- **Tempo ćwiczeń** (*Dziecko i profil → Tempo ćwiczeń*: automatycznie z profilu / wolne / zwykłe / szybsze):
  - lektor **zawsze kończy** czytać dobrą odpowiedź lub pochwałę, a dopiero potem (po pauzie z tempa:
    1,2 s / 0,5 s / 0,25 s) przychodzi następne zadanie;
  - „Znajdź literę”: najpierw „Znajdź literę…”, chwila ciszy (1,4 s / 0,9 s / 0,45 s), potem sama litera;
  - „Złóż słowo”: po ostatniej sylabie lektor czyta cały wyraz, czeka i przechodzi dalej;
  - dziecko łatwo pobudzone (ADHD, przebodźcowanie, nowe pytanie wywiadu „Jakie jest dziecko na co dzień?”)
    dostaje tempo wolne, dziecko bardzo spokojne i wycofane – szybsze.
- **Nowy profil „Bez trudności – ćwiczenia wspomagające”**: wywiad proponuje go, gdy zaznaczono „brak rozpoznania”,
  dziecko mówi co najmniej krótkimi zwrotami i dobrze rozumie mowę. Pełny zestaw ćwiczeń, zwykłe tempo, pochwały.

## Nowe w v1.0.0-rc1 (gotowość pod konsultacje i wydanie v1.0)

- **Własna biblioteka symboli AAC (100% offline, bez ARASAAC):** 38 autorskich wektorowych piktogramów SVG dla Poziomu 1 + import własnych paczek `.zip` i folderów (`voxa/symbols.py`, `assets/symbols/`). Brak zasobów `CC BY-NC-SA`.
- **Tablica AAC zamiast zastrzeżonej nazwy PECS:** ujednolicone nazewnictwo w interfejsie, wydrukach PDF i dokumentacji.
- **Stały pasek *Core Vocabulary* (Motor Planning):** 6 przypiętych słów rdzeniowych (*tak, nie, chcę, jeszcze, pomóż, koniec*) zawsze w tym samym miejscu oraz deterministyczna kolejność kart (`level, sort_order, id`).
- **Ekran „Cisza” z 4 spokojnymi przyciskami pierwszej potrzeby:** *Za głośno*, *Chcę przerwę*, *Boli mnie*, *Chcę do opiekuna* (nieruchome, bez animacji, zapisywane w dzienniku i raporcie).
- **Jednorazowy Kod Odzyskiwania PIN (`VOXA-XXXX-XXXX`, PBKDF2)** + **Dziennik audytowy zmian opiekuna** w Ustawieniach.
- **Karta bezpieczeństwa i przeciwwskazań dla gry oddechowej** (przed pierwszym uruchomieniem u dziecka) + wyraźny wskaźnik **`🎤 Mikrofon aktywny`**.
- **Pseudonimizacja raportów PDF/CSV (`ID-001`)** oraz 1-kliknięciowy eksport **paczki `.voxa` z trudnych słów** w zakładce *Gabinet ↔ Dom*.
- **Tryb `--demo` (`VoxaKids_Demo.bat`):** 3 przykładowe profile (Afazja, Spokojny/Neuro, Opóźnienie) z wypełnionymi wywiadami i 14 dniami historii ćwiczeń na odizolowanej bazie.
- **Przypomnienia środowiskowe:** nieinwazyjny pasek informujący o niskim poziomie baterii laptopa oraz o trybie *Skupienie / Nie przeszkadzać* w Windows.

## Nowe w v0.9: wersje językowe (PL, EN, RU, ZH)

- Każdy język to osobny, mały plik w folderze `lang\` obok programu: `en.json`, `ru.json`, `zh.json`
  (polski jest wbudowany). Plik można podmienić albo dodać nowy bez przebudowy programu; pliki
  w folderze danych użytkownika (`lang\` w folderze danych) mają pierwszeństwo.
- Język wybiera się w **Ustawienia → Język programu**; zmiana działa po ponownym uruchomieniu.
- Przetłumaczone: wszystko, co widzi dziecko (Tryb Dziecka, „Cisza”, rytuał, „Rozumienie mowy”,
  „Litery i czytanie”) oraz cały Panel Opiekuna: zakładki, opisy, podpowiedzi, komunikaty, wywiad
  i raport PDF. Po polsku zostają treści związane z polską wymową (lekcje sylabowe, pary minimalne)
  oraz własne karty i lekcje, które zostają w języku, w którym je zapisano. Tłumaczenia to wersja
  robocza – teksty terapeutyczne powinien sprawdzić logopeda, dla którego to język ojczysty.
- „Litery i czytanie” ma treści dla każdego języka: alfabet angielski (26 liter) i rosyjski (33),
  słowa z sylabami i zdania. Chiński nie ma alfabetu, więc działa tam czytanie słów i układanie zdań.
- Głos lektora dla języka (`en_US-ljspeech-medium`, `ru_RU-denis-medium`)
  pobiera się osobno do folderu `voices`; program nie rośnie. Po chińsku czyta głos systemu Windows,
  bo żaden gotowy głos Piper dla chińskiego nie ma licencji, na którą można sobie pozwolić.
- Tłumaczenia EN/RU/ZH są robocze: przed użyciem z dziećmi powinien je sprawdzić terapeuta,
  dla którego to język ojczysty. `python scripts\i18n_keys.py` pokazuje brakujące teksty.

## Nowe w v0.8: zakładka „Litery i czytanie”

Sześć krótkich gier w stylu „Rozumienia mowy” (uczenie bezbłędne, bez dźwięku błędu, profil spokojny działa):
🔤 Poznaj literę, 🔍 Znajdź literę, 🖼️ Pierwsza litera, 🧩 Złóż słowo z sylab, 📖 Przeczytaj i pokaż
(czytanie globalne), ✏️ Ułóż zdanie. Litery idą w kolejności z elementarza (najpierw samogłoski);
w ustawieniach: zestaw liter, wielkie/małe, liczba odpowiedzi, długość ćwiczenia. Wyniki trafiają do
historii, raportu i można je dodać jako krok w „Planie dnia”.

## Nowe w v0.7: wywiad „Poznajmy dziecko”

- Przy **+ Dodaj dziecko** otwiera się wywiad: 16 krótkich pytań (wiek, przedszkole, padaczka,
  wrażliwość na światło i dźwięk, rozpoznania, przebodźcowanie, wzrok, czas przed ekranem i rodzaj
  bajek, mowa i rozumienie, skupienie, terapie, cele, długość sesji).
- Program proponuje profil i ustawienia, a przy każdej zmianie pisze „dlaczego”. Przykład: padaczka
  → profil spokojny i wyłączone gry głosowe i oddechowe do decyzji neurologa.
- Bezpieczniki: wywiad nigdy nie włącza gier głosowych ani oddechowych, które ktoś wyłączył;
  długość sesji wpisuje rodzic z terapeutą.
- Wywiad można powtórzyć przyciskiem **🧩 Wywiad** w profilu. Odpowiedzi zostają na komputerze
  i są w raporcie dla terapeuty.

## Nowe w v0.6.5: licencja Source Available

- Licencja przepisana: bezpłatnie tylko w domu, dla rodziców i dzieci; terapeuci, placówki i użycie komercyjne za zgodą autora.

## Nowe w v0.6.4: licencja

- Pliki `LICENSE` (EN) i `LICENCJA.txt` (PL).
- Skrót licencji w zakładce „Wsparcie”; oba pliki trafiają do `data\` programu i do paczki przenośnej.

## Nowe w v0.6.3: zakładka „Wsparcie” i nazwa Aquarius Codex

* Nagłówek Panelu Opiekuna i tytuł okna: „Aquarius Codex” małą czcionką, obok „Voxa Kids” dużą.
  Plik programu nadal nazywa się `VoxaKids.exe`.
* Nowa zakładka **Wsparcie** (🌐 Community & Support):
  - 🌐 Website: https://aquariuscodex.com
  - 🎵 TikTok: https://www.tiktok.com/@jogin87
  - 📘 Facebook: https://www.facebook.com/profile.php?id=100024754463985
  - ☕ Support (Ko-fi): https://ko-fi.com/jogin87

  Linki otwierają się w przeglądarce dopiero po kliknięciu; program sam niczego nie wysyła.

## Nowe w v0.6.2: poprawki po pierwszych testach

* **Rolka myszy** nie zmienia już list, pól liczbowych ani suwaków, nad którymi przejeżdża kursor.
  Żeby zmienić wartość, kliknij pole (potem rolka i strzałki działają). Rolka przewija stronę.
* **Usypianie zwierzaka – sposób oddychania** (zakładka *Gry głosowe*): *wdech nosem, wydech ustami*
  (na początek, wydech dobrze słychać) albo *wdech i wydech nosem* (cel na co dzień – nawyk oddychania
  nosem). W trybie nosowym gra słyszy cichszy wydech (≥ 4 dB ponad szumem tła); mikrofon 15–20 cm od nosa.
* **Okno dopasowane do ekranu:** program startuje zmaksymalizowany na wolną część pulpitu
  (z uwzględnieniem rozdzielczości i skalowania Windows), po wyjściu z Trybu Dziecka wraca do tego samego.
  Długie zakładki *Dziecko i profil* oraz *Ustawienia* przewijają się na małych ekranach.

## Nowe w v0.6.1: 🌙 Usypianie zwierzaka (gra oddechowa)

Dziecko usypia ulubione zwierzątko spokojnym oddechem: **krótki wdech nosem, dłuższy, cichy wydech
ustami** („fffff”). Koło na ekranie powoli rośnie (wdech) i maleje (wydech). Mikrofon słyszy wydech
jako szum. Po kilku spokojnych oddechach zwierzątko zasypia, a ekran powoli ciemnieje. Głos albo
krzyk tylko lekko je porusza. Bez dźwięków błędu i bez „Brawo!” – zwierzątko śpi.

* **Zwierzątka:** miś, piesek, kotek, zajączek, jeżyk, sówka, lisek, owieczka, panda, kaczuszka.
  Własne, ogólne – bez postaci z bajek chronionych prawem autorskim.
* **Tempo do wieku** (zakładka *Gry głosowe*): 2+3 s, 2+4 s (domyślnie), 3+5 s, 4+6 s; wydech zawsze dłuższy.
  Liczba spokojnych oddechów do zaśnięcia: 2–12 (domyślnie 5).
* **Bezpieczeństwo:** oddech ma być spokojny, nie głęboki i nie szybki. Szybkie, głębokie oddychanie
  (hiperwentylacja) może u części dzieci z padaczką wywołać napad. W profilu z blokadą gier głosowych
  gra jest wyłączona, dopóki opiekun nie zaznaczy *„Mimo blokady pozwól na grę oddechową”* (po rozmowie z lekarzem).
* Test `tests/test_breath_v061.py` sprawdza logikę oddechu i to, że gra nie miga.

## Nowe w v0.6: profil „Spokojny / neuro”

Dla dziecka, któremu nadmiar bodźców szkodzi: padaczka (także lekooporna), silne pobudzenie,
przebodźcowanie szybkimi bajkami i grami. Także dla dziecka wysoko funkcjonującego, ale pobudzonego.

| Funkcja | Gdzie | Jak działa |
|---|---|---|
| Profil **Spokojny / neuro** | Dziecko i profil → Profil terapeutyczny | Paleta szara, 1 karta na ekranie, bez animacji i pochwał, wolniejszy lektor, stały rytuał, gry głosowe wyłączone. |
| **Paleta szara** i **jasność ekranu** | Dziecko i profil | Czarno-biało-szare barwy w każdym profilu, także piktogramy, emoji i zdjęcia; suwak jasności 50–100 %. |
| **Blokada gier głosowych** | Dziecko i profil → Bezpieczeństwo | Gdy lekarz nie zaleca biofeedbacku. Gry znikają z Trybu Dziecka i z planu dnia, lekcje sylabowe idą bez mikrofonu. **Zmiana profilu nigdy nie odblokuje gier** – robi to tylko człowiek, ręcznie. |
| **Długość sesji** | Dziecko i profil → Długość sesji | Bez limitu, 3, 5, 10, 15 lub 20 minut. Wybiera rodzic z terapeutą; program niczego nie narzuca. Po czasie pojawia się nieruchomy ekran **„Cisza”**. |
| **Przycisk ■ STOP** | Tryb Dziecka, lewy dolny róg | Kończy sesję od razu i pokazuje „Ciszę”. Bez PIN-u, bo dziecko nie wychodzi do panelu. Wyjście z Trybu Dziecka nadal tylko PIN-em. |
| **Stały rytuał** | Dziecko i profil → Rytuał sesji | To samo powitanie („Cześć, Alan. Teraz ćwiczymy.”, „Najpierw: ćwiczenie. Potem: …”) i to samo pożegnanie za każdym razem. |
| **Bezpiecznik migania** | test `tests/test_safety_v06.py` | Każda z 13 gier jest renderowana klatka po klatce; żadna nie może migać szybciej niż 3 razy na sekundę (WCAG 2.3.1). |
| **„Program uzupełnia terapię”** | pierwsze uruchomienie, stopka panelu, raport PDF | Krótka informacja dla rodzica: cisza, jeden pokój, jedna osoba, ograniczenie szybkich bajek i gier. |

Raport PDF/CSV pokazuje teraz ustawioną długość sesji, stan blokady gier głosowych i ile sesji
skończyło się limitem czasu, a ile przyciskiem STOP.

Kamera (Lustro artykulacyjne) i asystent AI czekają do v0.8 lub później: nie każdy ma mocny komputer,
a prywatność obrazu i głosu dziecka jest dla rodziców ważna.

## Nowe w v0.5: sześć nowych gier głosowych, przycisk (i) i ulubiona nagroda

Wszystkie nowe gry działają na tym samym analizatorze (głośność, czas trwania, F0, ZCR).
Bez dźwięków błędu i bez porażek: każda próba się liczy.

| Gra | Jak działa | Co ćwiczy |
|---|---|---|
| 🐭 Cicha myszka i śpiący kotek | Myszka idzie po ser przy głosie w zielonej strefie (pasek z boku). Za głośno: kotek otwiera jedno oko i ziewa, myszka czeka sekundę. | Siła głosu, „złoty środek”, higiena głosu |
| 🦜 Papuga Echo | Dziecko mówi, robi pauzę (domyślnie 0,8 s), papuga powtarza wyższym, zabawnym głosem. | Naprzemienność „moja kolej / twoja kolej” |
| 🚂 Pociąg na światłach | Zielone: głos napędza pociąg. Czerwone na stacji: 2–3 s ciszy, zwierzątko wsiada. Mówienie na czerwonym nie jest błędem, zwierzątko czeka. | Start i stop mowy na sygnał, hamowanie |
| 🪟 Zaparowane okno | Dźwięk lub dmuchanie ściera mgłę z losowej karty dziecka (piktogram albo jego zdjęcie) z bieżącego poziomu. Lektor albo nagrany głos opiekuna nazywa obrazek. | Fonacja + słownictwo |
| 🥁 Dzięcioł i bębenek | Dzięcioł wystukuje rytm (● krótki < 0,35 s, ━ długi > 0,45 s), dziecko powtarza głosem. 3 poziomy rytmów. | Pamięć słuchowa, sekwencje, długość sylab |
| 🌈 Zjeżdżalnia na tęczy | Kropelka jedzie po tęczy, gdy ton płynnie rośnie („uuuUUU”) albo opada („UUUuuu”); kierunki na zmianę. | Prozodia, melodia mowy |

**Papuga i RODO:** wypowiedź trzymana jest wyłącznie w pamięci RAM (bufor do 4 s), jest odtwarzana
i od razu czyszczona. Nic nie trafia na dysk. Podczas odpowiedzi papugi mikrofon jest ignorowany,
żeby papuga nie powtarzała samej siebie (słuchawki pomagają jeszcze bardziej).

**Przycisk (i)** w każdej grze (Tryb Dziecka, obok tytułu) otwiera objaśnienie: jak grać, co ćwiczy
i wskazówkę dla dorosłego. Gra stoi, dopóki objaśnienie jest otwarte. Ten sam opis jest pod
przyciskiem (i) przy każdej grze w zakładce *Gry głosowe*.

**Ulubiona nagroda** (Profil dziecka → *Ulubiona nagroda*): gwiazdki, pociągi, dinozaury, kotki,
pieski, koparki/traktory, auta, jednorożce, motyle, piłki albo **własne zdjęcie** dodane przez rodzica.
Nagroda pojawia się we wszystkich 12 grach głosowych. Zdjęcie-nagroda jest pomniejszane do 256 px
i kasowane z dysku przy zmianie zdjęcia lub usunięciu profilu.

**Tryb ciemny:** opisy i podpowiedzi w Panelu Opiekuna są jaśniejsze w ciemnym motywie
Windows (#B0B6BE / #C4C9D0), w jasnym bez zmian.

Ustawienia nowych gier (strefa głośności myszki, pauza papugi, cisza na stacji, poziom rytmów,
skok tonu na tęczy) są w zakładce *Gry głosowe*. Tryb pokazowy: SPACJA = głos, **G = głośno**,
S = syk, D = dmuchanie, ↑↓ = wyżej/niżej.

## Nowe w v0.4: prywatność i RODO

- **PIN przy starcie Panelu Opiekuna** (nie tylko przy wyjściu z Trybu Dziecka). Można wyłączyć w Ustawieniach.
- PIN zapisany jako **PBKDF2-HMAC-SHA256 z losową solą** (240 000 iteracji). Stary skrót SHA-256 z v0.1–0.3
  jest rozpoznawany i automatycznie podnoszony do PBKDF2 przy pierwszym poprawnym wpisaniu PIN-u.
- **Blokada czasowa po 5 błędnych próbach**: 30 s, potem 60 s, 120 s… maks. 5 minut (licznik w bazie,
  działa też po restarcie programu).
- **Fizyczne kasowanie plików**: usunięcie karty, profilu dziecka, lekcji lub planu, a także podmiana
  zdjęcia/nagrania w karcie, kasuje z `media\photos` i `media\recordings` pliki, których nic już nie używa
  (wspólne pliki zostają, piktogramy ARASAAC to wspólny cache i nie są ruszane).
  Ustawienia → **🧹 Usuń nieużywane zdjęcia i nagrania** sprząta porzucone nagrania (starsze niż 10 min).
- **💾 Kopia zapasowa 1-klik** (Ustawienia): `voxa.db` + zdjęcia, nagrania i piktogramy w jednym
  `VoxaKids_kopia_RRRR-MM-DD_GGMM.zip`, opcjonalnie z hasłem (AES-256, pakiet `pyzipper`; otworzysz ją
  w Voxa Kids, 7-Zip albo WinRAR). **♻ Przywróć z kopii**: podmiana przy następnym starcie, poprzednie
  dane trafiają do `_przed_przywroceniem_<data>`.

## Nowe w v0.4: moduły terapeutyczne

| Moduł | Dla kogo | Jak działa |
|---|---|---|
| **Rozumienie mowy** (zakładka *Rozumienie mowy*) | afazja, opóźnienie, ASD | „👉 Pokaż, gdzie jest…”: lektor mówi słowo, dziecko wybiera 1 z 2–4 kart z własnego słownika (kategorie i poziom dziecka). „👂 Pary minimalne”: 12 par (półka–bułka, kura–góra, kasa–kasza, tom–dom, lis–liść, nos–noc, wąs–wąż, myszka–miska, miś–mysz, pąk–bąk, rama–lama, kort–tort) + własne pary. Bez dźwięku błędu: po pomyłce powtórka polecenia, po drugiej łagodna podpowiedź. Wynik „za pierwszym razem” i trudne słowa w historii. |
| **Plan dnia / Najpierw – Potem** (zakładka *Plan dnia*) | ASD | Pasek 2 kafelków („NAJPIERW lekcja ➜ POTEM żabka”) albo plan 2–6 kroków z odhaczaniem. Krok może uruchomić lekcję, grę, ćwiczenie rozumienia lub tablicę AAC; po powrocie przyciskiem **📋 Wróć do planu** odhacza się sam. **Cichy timer**: znikający kolorowy pasek, bez dźwięku i alarmu. |
| **Klucz Fitzgeralda** (profil dziecka + edytor karty) | ASD, afazja | Kolorowa ramka albo tło karty wg części mowy: żółty osoby, zielony czynności, pomarańczowy rzeczowniki, niebieski cechy/uczucia, różowy zwroty społeczne. Słownik startowy ma części mowy przypisane automatycznie; każdą kartę można zmienić ręcznie. Działa w Trybie Dziecka, pasku zdań i na wydrukach PECS. |
| **Biofeedback DSP v2** (zakładka *Gry głosowe*) | afazja, opóźnienie, dzieci niemówiące | Analizator liczy teraz **F0** (wysokość głosu, NSDF/McLeod w NumPy) i **ZCR**, rozpoznaje *głos* / *syk* / *wydech*. Nowe gry: **✈️ Samolot** (wyżej/niżej na „uuuu”), **🐍 Wąż i pszczoła** („sss” vs „zzz”), **🌼 Dmuchawiec** (tylko czysty wydech, krzyk nie działa). Test mikrofonu pokazuje F0, rodzaj dźwięku, ZCR. W historii: średnia długość dźwięku i średnie F0. Tryb pokazowy: SPACJA = głos, S = syk, D = dmuchanie, ↑↓ = wysokość. |

## Nowe w v0.4: most „Gabinet ↔ Dom” (zakładka *Gabinet ↔ Dom*)

- **📤 Paczka terapeutyczna `.voxa`** (ZIP + `manifest.json`): wybrane lekcje sylabowe, własne karty ze
  zdjęciami i nagraniami, plany dnia i własne pary minimalne. **Bez danych dziecka** (imienia, dziennika,
  postępów). Logopeda wysyła plik mailem, rodzic klika **📥 Importuj zadanie domowe** – karty i plany trafiają
  do wybranego dziecka, duplikaty są pomijane. Import przyjmuje tylko bezpieczne nazwy plików
  i sprawdza ich typ oraz rozmiar.
- **📄 Raport postępów PDF / 📊 CSV** z ostatnich 30 dni (do 365): czas ćwiczeń, dni aktywne, najczęstsze karty AAC,
  zaliczone słowa, poziomy i lekcje, gry głosowe ze średnią długością fonacji i F0, wynik rozumienia mowy,
  plan dnia, tabela dzień po dniu i miejsce na uwagi – gotowe do wydruku na wizytę w Poradni.
  CSV otwiera się w Excelu (średnik, polskie znaki).
- **🖨 Drukuj wybrane karty (PDF)**: karty dziecka (zdjęcia, własne symbole, emoji) w siatce A4 4–8 cm z liniami cięcia,
  z Kluczem Fitzgeralda lub bez, do zalaminowania.

## Testy automatyczne

```
pip install -r requirements-dev.txt
python -m pytest -q tests
```

Testy (120+) obejmują: migrację bazy z v0.1, PIN (PBKDF2, migracja hasha, blokada), tryb Portable/Instalacja
i kopiowanie danych, kasowanie osieroconych plików, `--child`, moduły rozumienia, czytania i planu dnia, paczki `.voxa`
(także złośliwe), raport, PECS, kopię zapasową z hasłem i bez oraz **VoiceAnalyzer na próbkach WAV**
(`tests\fixtures\audio`: cisza, szum wentylatora, „pa-pa-pa” i „aaaa” głosem dziecka, rosnące „uuuu”,
„sss”, dmuchanie). Próbki są syntetyczne (generator `tests\fixtures\make_samples.py`); prawdziwe nagrania
można dołożyć do `tests\fixtures\audio\real` (instrukcja w README tamże, folder jest w `.gitignore`).
`build_exe.bat` uruchamia testy przed budowaniem.

## Nowe w v0.3: Ścieżka sylabowa

Panel Opiekuna → zakładka **Ścieżka sylabowa**. 26 gotowych lekcji w 5 etapach
(kolejność inspirowana Metodą Krakowską, to nie jest oficjalny materiał tej metody):

| Etap | Co ćwiczy | Przykład |
|---|---|---|
| 1 Samogłoski | A O U E I Y z rysunkiem ułożenia ust | A, O, U |
| 2 Onomatopeje | dźwięki zwierząt i otoczenia | muu, kwa-kwa, brum-brum |
| 3 Sylaby otwarte | spółgłoska + samogłoska, od P/B/M | pa po pu pe pi py |
| 4 Słowa | sylaby podwojone, potem dwusylabowe | ma-ma, wo-da, no-ga |
| 5 Proste zdania | krótkie zdania z poznanych słów | To ma-ma. Ja chcę pić. |

- W Trybie Dziecka: duży napis z sylabami w kolorach, rysunek ust i wskazówka
  („Zamknij usta i otwórz”), lektor czyta **wolno, sylaba po sylabie, potem całość**.
- Potem „🎤 Twoja kolej!”: mikrofon czeka na **dowolny dźwięk** i nagradza gwiazdką każdą próbę.
  Nie ma oceniania poprawności. Bez mikrofonu klika się „Dalej”.
- **Kreator lekcji**: własne elementy (myślnik dzieli sylaby: `ko-tek`), generator sylab
  (zaznacz spółgłoski i samogłoski), kolejność, odsłuch, **nagranie głosu opiekuna** dla każdego elementu.
- Zaliczanie lekcji, licznik ćwiczeń, wpisy w dzienniku.

## Własna biblioteka symboli AAC (100% offline)

- Karty AAC → **⚡ Szybko dodaj słowo (biblioteka symboli)**: wyszukaj symbol offline i dodaj kartę.
- W edytorze karty: **🖼 Biblioteka symboli…** podmienia obrazek na autorski symbol SVG lub własną grafikę.
- Ustawienia → **✨ Przypisz symbole do kart bez obrazka** oraz **📥 Importuj paczkę symboli (.zip)…** (własne zestawy SVG/PNG trafiają do `media\symbols\`).
- Zestaw startowy (38 autorskich wektorowych symboli SVG dla Poziomu 1) jest wbudowany w program (`assets\symbols\`) i nie zależy od zewnętrznych baz o licencjach niekomercyjnych.

## Nowe w v0.2: Poziomy słownika

| Poziom | Nazwa | Przykłady | Słów |
|---|---|---|---|
| 1 | Pierwsze słowa | ja, mama, chcę, nie, pić, wesoły, smutny, zły, boję się, muu | 38 |
| 2 | Codzienne potrzeby | toaleta, boli, kanapka, spokojny, zaskoczony, płaczę | 74 |
| 3 | Mój świat | brat, strażak, krowa, pizza, dinozaur, lodówka, ding dong | 138 |
| 4 | Działania i uczucia | biegać, czytać, martwię się, zazdrosny, dumny, ulga | 78 |
| 5 | Opisywanie świata | czerwony, gdzie?, trochę, bardzo, jak się czujesz? | 50 |

- Dziecko widzi słowa **do swojego poziomu** (albo tylko bieżący poziom, opcja w profilu).
- Zakładka **Poziomy i postępy**: zaznaczasz słowa jako *zaliczone*, widzisz ile razy dziecko
  ćwiczyło każde słowo, zasób zaliczonych słów i przycisk **⬆ Przejdź na poziom wyżej**
  (sugerowany próg 80%, ale decyzja należy do terapeuty).
- Każda karta ma poziom, który można zmienić w edytorze kart.
- Baza z v0.1 jest aktualizowana automatycznie: dane, zdjęcia i nagrania zostają.

## Nowe w v0.2: Gry głosowe (biofeedback)

Panel Opiekuna → zakładka **Gry głosowe**. Mikrofon jest kontrolerem; program nie ocenia wymowy,
liczy się każdy dźwięk.

| Gra | Co robi dziecko | Co ćwiczy |
|---|---|---|
| 🎈 Wiatrak i balon | długie „aaaa”, „uuuu”, dmuchnięcie: wiatrak kręci się z głośnością, balon leci do chmurki | długość fonacji i wydechu |
| 🐸 Skacząca żabka | każdy krótki dźwięk („pa”, „bum”, klaśnięcie) = jeden skok po liściu | sylaby, rytm |
| 🐻 Obudź zwierzątko | dowolny dźwięk powoli budzi misia, wschodzi słońce | inicjowanie dźwięku |

- Na starcie gry 1,5 s **kalibracji szumu tła**, potem próg = szum + ustawiona liczba dB (4–20).
- Ustawienia per dziecko: czułość, czas do chmurki, liczba liści, ile dźwięku budzi misia.
- **Test mikrofonu** w panelu pokazuje szum, próg, liczbę dźwięków i sylab na żywo.
- **Tryb pokazowy**: spacja zamiast mikrofonu (włącza się też sam, gdy mikrofonu brak).
- Profil Low-Stim: stonowane kolory, wolniejszy ruch, bez gwiazdek. Pochwała głosem tylko, gdy profil ją ma.
- Każda gra zapisuje do dziennika: czas, liczbę dźwięków i sylab, najdłuższy dźwięk, nagrody.
- Wyjście z gry jak z Trybu Dziecka: **✕ Zamknij** albo Ctrl+Shift+Q, potem PIN.

## Struktura

```
voxa_kids/
├─ main.py                  # start aplikacji
├─ start_voxa.bat           # instalacja + uruchomienie jednym kliknięciem
├─ requirements.txt
├─ scripts/download_voice.py
├─ voxa/
│  ├─ config.py             # ścieżki (Instalacja/Portable, migracja danych), 4 profile, palety
│  ├─ session.py            # limit sesji (v0.6)
│  ├─ safety.py             # bezpiecznik migania wg WCAG 2.3.1 (v0.6)
│  ├─ db.py                 # SQLite: dzieci, karty, poziomy, plany, dziennik, migracje, kasowanie media
│  ├─ security.py           # PIN: PBKDF2 + losowa sól, blokada czasowa
│  ├─ fitzgerald.py         # Klucz Fitzgeralda: części mowy i kolory
│  ├─ rewards.py            # ulubiona nagroda dziecka (v0.5)
│  ├─ shortcuts.py          # skrót na pulpicie „Voxa Kids - Imię” (--child=ID)
│  ├─ vocabulary.py         # słownik startowy: 5 poziomów, 14 kategorii
│  ├─ tts.py                # Piper TTS + fallback SAPI + cache
│  ├─ audio.py              # nagrywanie / odtwarzanie WAV
│  ├─ speaker.py            # kolejka mowy: głos opiekuna > lektor
│  ├─ arasaac.py            # klient ARASAAC + cache offline
│  ├─ modules/syllables/
│  │  ├─ data.py            # etapy, 26 lekcji, generator sylab, wskazówki artykulacyjne
│  │  ├─ mouth.py           # rysunek ułożenia ust
│  │  ├─ screen.py          # lekcja w Trybie Dziecka
│  │  └─ panel.py           # kreator lekcji w Panelu Opiekuna
│  ├─ modules/comprehension/ # „Pokaż, gdzie jest…”, pary minimalne (data, screen, panel)
│  ├─ modules/schedule/     # plan dnia, Najpierw – Potem, cichy timer (screen, panel)
│  ├─ bridge/
│  │  ├─ package.py         # paczki .voxa: eksport/import zadań domowych
│  │  ├─ report.py          # raport postępów PDF/CSV
│  │  ├─ pecs.py            # karty PECS do druku (PDF A4, linie cięcia)
│  │  └─ backup.py          # kopia zapasowa .zip (opcjonalnie AES) i przywracanie
│  ├─ modules/biofeedback/
│  │  ├─ analyzer.py        # analiza mikrofonu: szum, próg, sylaby, długość, F0, ZCR, głos/syk/wydech
│  │  ├─ games.py           # 6 mikrogier v0.2–0.4 + rysowanie ulubionej nagrody
│  │  ├─ games_extra.py     # 6 gier v0.5: myszka, papuga, pociąg, okno, dzięcioł, tęcza
│  │  ├─ games_breath.py    # Usypianie zwierzaka – gra oddechowa (v0.6.1)
│  │  ├─ catalog.py         # spis gier i objaśnienia pod przyciskiem (i)
│  │  ├─ screen.py          # ekran gry w Trybie Dziecka
│  │  └─ panel.py           # zakładka „Gry głosowe” w Panelu Opiekuna
│  └─ ui/
│     ├─ main_window.py     # przełączanie trybów, blokada zamknięcia
│     ├─ child_mode.py      # Tryb Dziecka
│     ├─ calm.py            # rytuał sesji i ekran „Cisza” (v0.6)
│     ├─ wheel_guard.py     # rolka myszy nie zmienia pól bez kliknięcia (v0.6.2)
│     ├─ support_tab.py     # zakładka „Wsparcie” (v0.6.3)
│     ├─ caregiver_mode.py  # Panel Opiekuna
│     ├─ levels_tab.py      # zakładka „Poziomy i postępy”
│     ├─ bridge_tab.py      # zakładka „Gabinet ↔ Dom”
│     ├─ arasaac_dialog.py  # wyszukiwarka piktogramów
│     ├─ theme.py           # kolory opisów zależne od jasnego/ciemnego motywu
│     └─ widgets.py         # kafelek, pasek zdań, okno PIN, przycisk Zamknij
├─ tests/                   # pytest + próbki audio
└─ data/                    # tylko tryb Portable / zasoby .exe (nie commitować)
```

## Następne kroki
- **Dalej** – dziennik dnia (ekrany, sen, napady, nastrój), sprawdzenie przed sesją, tłumaczenie
  pozostałych opisów panelu, karty AAC w innych językach.
- **Później (v1.0+)** – tryb „tylko słuchem”, sterowanie jednym przyciskiem, Lustro artykulacyjne
  (kamera) i asystent AI, zawsze wyłączone w profilu spokojnym.

## Licencje i atrybucja

**Licencja programu:** Aquarius Codex | Voxa Kids — Source Available License (Free Home Use),
pełny tekst w [LICENSE](LICENSE) (EN, wiążący) i [LICENCJA.txt](LICENCJA.txt) (PL).

- **Bezpłatnie:** rodzice i opiekunowie, w domu, z własnym dzieckiem.
- **Kod do wglądu:** można go czytać i samemu zbudować program na własny użytek domowy; nie wolno go publikować ani rozpowszechniać.
- **Za pisemną zgodą autora:** terapeuci, gabinety, przedszkola, szkoły, poradnie, każde użycie komercyjne i każde rozpowszechnianie (także przekazywanie kopii rodzinom). Terapeuta może polecić program rodzinie, a rodzina pobiera go sama.
- **Zabronione:** sprzedaż, usuwanie oznaczeń autorstwa, wykorzystywanie danych dzieci komercyjnie lub do trenowania AI.
- **Kontakt w sprawie zgody i licencji komercyjnych:** contact@aquariuscodex.com.

Wbudowane symbole AAC (`assets/symbols/`) są autorskim zasobem Aquarius Codex objętym tą samą licencją.
Zestawienie licencji bibliotek open source znajduje się w [THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt),
pełne teksty w folderze `licenses`. Tłumaczenia: `LICENSE_<język>.txt` i `THIRD_PARTY_LICENSES_<język>.txt`.

Lektor Piper jest na GPL-3.0, dlatego jest osobnym programem (`lektor_piper/`, w wydaniu `lektor\VoxaLektor.exe`).
Pakiet `voxa` nie może importować `piper_tts`. Nowe głosy dodawaj tylko z jasną, wolną licencją w karcie modelu.

## 🌐 Community & Support

- 🌐 Website: https://aquariuscodex.com
- 🎵 TikTok: https://www.tiktok.com/@jogin87
- 📘 Facebook: https://www.facebook.com/profile.php?id=100024754463985
- ☕ Support (Ko-fi): https://ko-fi.com/jogin87
