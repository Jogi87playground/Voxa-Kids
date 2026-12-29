# Voxa Kids na Androida

Osobny projekt. Nie zmienia niczego w wersji na Windows (`voxa_kids`).

## Instalacja na telefonie albo tablecie

1. Skopiuj plik `gotowe/Aquarius_Codex_Voxa_Kids_v.1.2.apk` na urządzenie (kabel USB albo pendrive).
2. Otwórz go w aplikacji Pliki. Android zapyta o zgodę na instalowanie z tego źródła. Zgódź się tylko dla aplikacji Pliki.
3. Jeśli masz już wersję 1.0 albo 1.1, nie odinstalowuj jej. Nowy plik ją zaktualizuje, a profile i wyniki zostaną.
4. Przy pierwszym uruchomieniu wybierz język (aplikacja zaznacza język telefonu), przeczytaj albo od razu zaakceptuj licencję, a potem przeczytaj informację dla rodzica, wpisz imię, ustaw PIN opiekuna (na początku jest 1234) i odpowiedz na krótki wywiad.
5. Na ostatnim ekranie sprawdź głos. Jeśli brakuje głosu w wybranym języku, otwórz ustawienia głosu, wybierz ten język i pobierz dane głosowe. To jedyny moment, w którym urządzenie potrzebuje internetu.

Wymagania: Android 7.0 lub nowszy i aktualny składnik „Android System WebView” (wersja 80 lub nowsza).

## Co jest w środku

Matematyka (10 ćwiczeń, 5 poziomów, metody ze świata), litery i czytanie, pisanie po śladzie, rozumienie mowy, sylaby i słowa, zegar i sklepik, szeregi i logika, historyjki, tablica AAC, wyciszenie z Usypianiem misia oraz 12 gier głosowych z mikrofonem. Przycisk „?” w każdym ćwiczeniu wyjaśnia, po co ono jest, a w matematyce także metodę z bieżącego zadania. Na końcu listy z matematyki jest poradnik dla rodziców o dziewięciu metodach liczenia.

Aplikacja działa w siedmiu językach: niemieckim, angielskim, hiszpańskim, polskim, portugalskim (z Portugalii), rosyjskim i chińskim (uproszczonym). Każdy język ma własne litery, słowa, zdania, pary minimalne, sylaby i pieniądze. Język można zmienić na ekranie wyboru dziecka albo w panelu opiekuna w zakładce „Program”.

Po włączeniu aplikacja pokazuje logo, a potem wita ostatnie dziecko i pozwala wybrać inne albo dodać nowy profil. Poziom każdego ćwiczenia zmienia się po 3 ukończonych rundach, tak samo jak w wersji na Windows. Opiekun widzi zmiany w zakładce „Poziomy” i może je cofnąć.

W menu jest „Wsparcie”: strona, TikTok, Facebook, Ko-fi i licencje. Strony otwierają się w przeglądarce dopiero po podaniu PIN-u opiekuna.

Nie ma jeszcze: planu dnia oraz własnych zdjęć i nagrań.

## Prywatność

Jedyne uprawnienie to mikrofon do gier głosowych. Android pyta o nie dopiero przed pierwszą grą, a mikrofon działa tylko podczas gry. Dźwięk jest analizowany w pamięci urządzenia i nie jest zapisywany. Aplikacja nie ma dostępu do internetu. Dane są w jednym pliku w prywatnej pamięci aplikacji i nie trafiają do kopii w chmurze. Lektor używa tylko głosu, który działa bez internetu. Odinstalowanie aplikacji kasuje dane.

## Dla programisty

- `app/src/main/assets` – ekrany i ćwiczenia (HTML i JavaScript bez bibliotek), `content.js` to treści z wersji na Windows.
- `narzedzia/tlumaczenia/*.json` – tłumaczenia (kluczem jest tekst polski), `narzedzia/tresc/*.js` – litery, słowa, sylaby, pieniądze i gramatyka lektora. Po zmianie uruchom `node narzedzia/zloz.js`. Skrypt tworzy `assets/jezyki/*.js` i wypisuje brakujące teksty.
- `licencje/teksty` – licencja aplikacji w siedmiu językach. `narzedzia/licencje.py` tworzy z niej `licencje.js`.
- `app/src/main/java` – okno aplikacji, zapis danych, lektor i mikrofon.
- `narzedzia/eksport_tresci.py` – odświeża `content.js` z folderu `voxa_kids` (tylko go czyta).
- `narzedzia/czcionka_emoji.py` – tworzy `czcionka.css` z potrzebnymi obrazkami.
- `testy/zgodnosc.py` – porównuje zadania i poziomy z wersją na Windows. `testy/glos_zgodnosc.py` – porównuje analizę głosu, zasady gier i wywiad. `testy/mikrofon.js`, `testy/ekrany.js`, `testy/opiekun.js`, `testy/lektor.js` – przechodzą aplikację w Chrome. `ekrany.js` przyjmuje kod języka, na przykład `node testy/ekrany.js /tmp/zrzuty de`.
- `zbuduj.sh` – buduje APK. Projekt nie potrzebuje Gradle.

**Zachowaj folder `klucz`.** Aktualizacja podpisana innym kluczem nie zainstaluje się na starą wersję, a odinstalowanie starej skasowałoby dane dziecka. Klucza ani pliku `klucz/haslo.txt` nie publikuj i nie dołączaj do paczek z kodem.

Przy nowej wersji zwiększ `versionCode` i `versionName` w `AndroidManifest.xml` oraz `version` w `ekrany.js`.

## Licencje

Obrazki emoji: Noto Color Emoji, Google, SIL Open Font License 1.1 (`licencje/OFL.txt`). Symbole w `assets/symbols` pochodzą z wersji na Windows.

## Zmiany po 1.2

- Majowie: podpisy „× 20” i „× 1” przy piętrach, a podpowiedź liczy wszystkie piętra.
- Matematyka: po pierwszej pomyłce widać samą zasadę, wynik dopiero po drugiej.
- Ćwiczenia: przycisk ⏩ / ⏸ u góry. Przy ⏸ program czeka na „Dalej ▶”. Wybór zapisuje się osobno dla każdego dziecka.
