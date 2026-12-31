"""Generuje komplet wielojęzycznych poradników HTML offline w katalogu docks/ (PL, EN, RU, ZH + index.html)."""
import html
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from voxa import APP_BRAND, APP_NAME, APP_VERSION  # noqa: E402

SHARED_CSS = """
:root {
  --bg: #FFF9F0;
  --card: #FFFFFF;
  --text: #2C241B;
  --muted: #6B5E4F;
  --accent: #E87D24;
  --accent-soft: #FDE8CF;
  --border: #E8D8C3;
  --ok-bg: #EAF7EE;
  --ok-border: #63B37A;
  --warn-bg: #FFF4DC;
  --warn-border: #E3A93B;
  --calm-bg: #EEF2F0;
  --calm-border: #7E9487;
  --code-bg: #F4ECE1;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #181A1B;
    --card: #222527;
    --text: #ECE7E0;
    --muted: #B5ADA2;
    --accent: #F29544;
    --accent-soft: #3A2A1B;
    --border: #383D40;
    --ok-bg: #1D2E22;
    --ok-border: #4C9460;
    --warn-bg: #312817;
    --warn-border: #C4902F;
    --calm-bg: #202724;
    --calm-border: #6A8073;
    --code-bg: #2C3033;
  }
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: "Segoe UI", system-ui, -apple-system, Arial, "Microsoft YaHei", sans-serif;
  background: var(--bg);
  color: var(--text);
  line-height: 1.65;
  font-size: 16px;
}
.topbar {
  background: var(--card);
  border-bottom: 2px solid var(--border);
  padding: 12px 24px;
  position: sticky;
  top: 0;
  z-index: 20;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}
.brand { font-weight: 700; font-size: 18px; }
.brand small { color: var(--muted); font-weight: 500; font-size: 13px; margin-right: 6px; }
.lang-nav { display: flex; flex-wrap: wrap; gap: 8px; }
.lang-nav a {
  text-decoration: none;
  color: var(--text);
  background: var(--bg);
  border: 1px solid var(--border);
  padding: 5px 12px;
  border-radius: 999px;
  font-size: 14px;
  font-weight: 600;
}
.lang-nav a.active, .lang-nav a:hover {
  background: var(--accent);
  color: #FFFFFF;
  border-color: var(--accent);
}
.wrap {
  max-width: 1120px;
  margin: 0 auto;
  padding: 28px 22px 56px;
}
.hero {
  background: var(--card);
  border: 2px solid var(--border);
  border-radius: 18px;
  padding: 28px 30px;
  margin-bottom: 24px;
}
.hero h1 { margin: 0 0 10px; font-size: 30px; line-height: 1.25; }
.hero p.lead { margin: 0; font-size: 18px; color: var(--muted); }
.badges { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 16px; }
.badge {
  background: var(--accent-soft);
  color: var(--text);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 4px 10px;
  font-size: 13px;
  font-weight: 600;
}
.toc {
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 18px 24px;
  margin-bottom: 26px;
}
.toc h2 { margin-top: 0; font-size: 19px; }
.toc ol {
  margin: 0;
  padding-left: 20px;
  columns: 2;
  column-gap: 32px;
}
@media (max-width: 720px) { .toc ol { columns: 1; } }
.toc a { color: var(--accent); text-decoration: none; font-weight: 600; }
.toc a:hover { text-decoration: underline; }
section.card {
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 24px 28px;
  margin-bottom: 22px;
}
section.card h2 {
  margin-top: 0;
  color: var(--accent);
  border-bottom: 2px solid var(--accent-soft);
  padding-bottom: 8px;
  font-size: 23px;
}
section.card h3 { margin-top: 20px; margin-bottom: 8px; font-size: 18px; }
table {
  width: 100%;
  border-collapse: collapse;
  margin: 14px 0;
  font-size: 15px;
}
th, td {
  border: 1px solid var(--border);
  padding: 9px 12px;
  text-align: left;
  vertical-align: top;
}
th { background: var(--accent-soft); font-weight: 700; }
.scenario-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 18px;
}
.scenario {
  border: 2px solid var(--border);
  border-left: 7px solid var(--accent);
  border-radius: 14px;
  padding: 18px 22px;
  background: var(--bg);
}
.scenario.calm { border-left-color: var(--calm-border); background: var(--calm-bg); }
.scenario h3 { margin-top: 0; font-size: 19px; }
.callout {
  border-radius: 12px;
  padding: 14px 18px;
  margin: 14px 0;
  border-left: 5px solid var(--accent);
  background: var(--accent-soft);
}
.callout.ok { background: var(--ok-bg); border-left-color: var(--ok-border); }
.callout.warn { background: var(--warn-bg); border-left-color: var(--warn-border); }
code, pre {
  font-family: Consolas, "Courier New", monospace;
  background: var(--code-bg);
  border-radius: 6px;
}
code { padding: 2px 6px; font-size: 14px; }
pre { padding: 12px 16px; overflow-x: auto; font-size: 14px; }
.lang-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
  gap: 16px;
  margin: 22px 0;
}
.lang-card {
  display: block;
  text-decoration: none;
  color: var(--text);
  background: var(--card);
  border: 2px solid var(--border);
  border-radius: 16px;
  padding: 22px;
  transition: border-color 0.15s ease;
}
.lang-card:hover { border-color: var(--accent); }
.lang-card .flag { font-size: 38px; display: block; margin-bottom: 8px; }
.lang-card .title { font-size: 21px; font-weight: 700; display: block; }
.lang-card .sub { color: var(--muted); font-size: 14px; margin-top: 6px; display: block; }
footer {
  margin-top: 30px;
  padding-top: 18px;
  border-top: 1px solid var(--border);
  color: var(--muted);
  font-size: 14px;
}
footer a { color: var(--accent); }
@media print {
  .topbar { position: static; }
  body { background: #FFFFFF; color: #000000; font-size: 11pt; }
  section.card, .hero, .scenario { break-inside: avoid; box-shadow: none; }
}
"""

NAV_ITEMS = [
    ("index", "index.html", "🌐 Start"),
    ("pl", "poradnik_pl.html", "🇵🇱 Polski"),
    ("en", "guide_en.html", "🇬🇧 English"),
    ("ru", "rukovodstvo_ru.html", "🇷🇺 Русский"),
    ("zh", "zhinan_zh.html", "🇨🇳 中文"),
]


def _page_shell(lang_attr: str, active_key: str, page_title: str, body_html: str) -> str:
    nav = "".join(
        f"<a href='{fn}' class='{'active' if key == active_key else ''}'>{label}</a>"
        for key, fn, label in NAV_ITEMS
    )
    return f"""<!DOCTYPE html>
<html lang="{html.escape(lang_attr)}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(page_title)} · {APP_BRAND} {APP_NAME} v{APP_VERSION}</title>
  <style>{SHARED_CSS}</style>
</head>
<body>
  <header class="topbar">
    <div class="brand"><small>{APP_BRAND}</small>{APP_NAME} <small>v{APP_VERSION}</small></div>
    <nav class="lang-nav" aria-label="Language selection">{nav}</nav>
  </header>
  <main class="wrap">
{body_html}
  </main>
</body>
</html>
"""


FOOTER_COMMUNITY = """
    <section class="card" id="community">
      <h2>🌐 Community &amp; Support</h2>
      <ul>
        <li>🌐 <strong>Website:</strong> <a href="https://aquariuscodex.com">https://aquariuscodex.com</a></li>
        <li>🎵 <strong>TikTok:</strong> <a href="https://www.tiktok.com/@jogin87">https://www.tiktok.com/@jogin87</a></li>
        <li>📘 <strong>Facebook:</strong> <a href="https://www.facebook.com/profile.php?id=100024754463985">https://www.facebook.com/profile.php?id=100024754463985</a></li>
        <li>☕ <strong>Support (Ko-fi):</strong> <a href="https://ko-fi.com/jogin87">https://ko-fi.com/jogin87</a></li>
        <li>✉️ <strong>Contact / Licensing:</strong> <code>contact@aquariuscodex.com</code></li>
      </ul>
    </section>
"""


# ==============================================================================
# 1. POLSKI (poradnik_pl.html)
# ==============================================================================
BODY_PL = f"""
    <div class="hero">
      <h1>Poradnik użytkownika, rodzica i terapeuty · AC Uklara Kids</h1>
      <p class="lead">Praktyczny przewodnik krok po kroku oraz 8 gotowych scenariuszy pracy z dzieckiem w domu, przedszkolu, szkole i gabinecie terapeutycznym.</p>
      <div class="badges">
        <span class="badge">100% Offline i prywatność RODO</span>
        <span class="badge">Uczenie bezbłędne (zero dźwięków błędu)</span>
        <span class="badge">5 profili terapeutycznych</span>
        <span class="badge">Od małych kroczków do dużych (Poziomy 1–5)</span>
        <span class="badge">Bezpieczeństwo WCAG 2.3.1</span>
      </div>
    </div>

    <div class="callout warn">
      <strong>Ważna informacja kliniczna:</strong> AC Uklara Kids uzupełnia terapię i codzienną komunikację między gabinetem a domem. Nie zastępuje diagnozy lekarskiej ani terapii logopedycznej, pedagogicznej czy neurologicznej.
    </div>

    <nav class="toc">
      <h2>Spis treści</h2>
      <ol>
        <li><a href="#start">Pierwsze uruchomienie, języki i PIN opiekuna</a></li>
        <li><a href="#tryby">Tryb Instalacji, Portable (pendrive) i Tryb Demo</a></li>
        <li><a href="#profile">5 profili terapeutycznych i wywiad „Poznajmy dziecko”</a></li>
        <li><a href="#moduly">Przegląd wszystkich 13 modułów programu</a></li>
        <li><a href="#scenariusze">8 praktycznych scenariuszy użycia (krok po kroku)</a></li>
        <li><a href="#skroty">Skróty klawiszowe, parametry startowe i FAQ</a></li>
        <li><a href="#community">Społeczność, wsparcie i licencja</a></li>
      </ol>
    </nav>

    <section class="card" id="start">
      <h2>1. Pierwsze uruchomienie, wybór języka i PIN opiekuna</h2>
      <ol>
        <li><strong>Wybór języka przy pierwszym starcie:</strong> Przy pierwszym uruchomieniu <code>VoxaKids.exe</code> zobaczysz okno powitalne z wyborem języka: <strong>Polski (PL)</strong>, <strong>English (EN)</strong>, <strong>Русский (RU)</strong> lub <strong>中文 (ZH)</strong>.
          <ul>
            <li>Język <strong>polski</strong> wraz z naturalnym głosem offline Piper (<code>pl_PL-gosia-medium</code>) jest od razu wbudowany w program.</li>
            <li>Języki <strong>EN, RU, ZH</strong> przełączają interfejs, ćwiczenia i wszystkie wbudowane karty AAC natychmiast. Aby instalator był lekki, neuronowy głos lektora (ok. 63 MB) możesz pobrać jednym kliknięciem przy wyborze języka, pominąć (wtedy zadziała głos systemowy Windows SAPI) albo zainstalować później offline z pliku <code>.zip</code> w zakładce <em>Ustawienia</em>.</li>
          </ul>
        </li>
        <li><strong>Domyślny PIN opiekuna to <code>1234</code>:</strong> Chroni on Panel Opiekuna oraz wyjście z pełnoekranowego Trybu Dziecka. Zaraz po pierwszym wejściu przejdź do zakładki <strong>Ustawienia → Bezpieczeństwo</strong>, zmień PIN na własny i wygeneruj <strong>Jednorazowy Kod Odzyskiwania PIN</strong> (<code>VOXA-XXXX-XXXX</code>) – zapisz go w bezpiecznym miejscu.</li>
        <li><strong>Dodanie profilu dziecka:</strong> Kliknij <strong>+ Dodaj dziecko</strong> w górnym pasku i wypełnij krótki wywiad <em>„Poznajmy dziecko”</em> (17 pytań). Program sam zaproponuje najbezpieczniejszy profil, tempo, liczbę kart na ekranie i wyjaśni dlaczego.</li>
      </ol>
    </section>

    <section class="card" id="tryby">
      <h2>2. Tryb Instalacji, Portable (pendrive) i Tryb Demo</h2>
      <table>
        <thead>
          <tr><th>Tryb pracy</th><th>Jak uruchomić?</th><th>Gdzie zapisywane są dane dziecka?</th><th>Dla kogo?</th></tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>Instalacja (domyślny)</strong></td>
            <td>Instalator <code>AC_Uklara_Kids_v.…_Setup.exe</code> lub zwykłe uruchomienie <code>VoxaKids.exe</code></td>
            <td><code>%LOCALAPPDATA%\\VoxaKids</code> (aktualizacja programu nigdy nie kasuje zdjęć, nagrań ani postępów)</td>
            <td>Rodzice w domu, stały komputer lub tablet z Windows</td>
          </tr>
          <tr>
            <td><strong>Portable (pendrive)</strong></td>
            <td>Rozpakuj paczkę <code>portable.zip</code> (zawiera plik <code>portable.txt</code> obok <code>VoxaKids.exe</code>) lub uruchom z flagą <code>--portable</code></td>
            <td>Folder <code>data\\</code> bezpośrednio na pendrive obok programu</td>
            <td>Przenoszenie tablicy dziecka między domem, dziadkami a przedszkolem</td>
          </tr>
          <tr>
            <td><strong>Tryb DEMO</strong></td>
            <td>Kliknij <code>VoxaKids_Demo.bat</code> lub uruchom <code>VoxaKids.exe --demo</code></td>
            <td>Odizolowana baza <code>demo\\</code> z 3 gotowymi profilami (Maja, Leoś, Zosia) i 14-dniową historią</td>
            <td>Konsultanci, szkolenia, prezentacje w poradni (nigdy nie narusza danych prawdziwych dzieci)</td>
          </tr>
        </tbody>
      </table>
    </section>

    <section class="card" id="profile">
      <h2>3. Pięć profili terapeutycznych – jeden silnik, różne potrzeby</h2>
      <table>
        <thead>
          <tr><th>Profil</th><th>Domyślne otoczenie sensoryczne</th><th>Tempo i bodźce</th></tr>
        </thead>
        <tbody>
          <tr><td><strong>Spektrum autyzmu (ASD)</strong></td><td>Stonowane barwy Low-Stim, 6 kart, stały pasek słów rdzeniowych, stały rytuał sesji</td><td>Brak animacji i głośnych pochwał – pełna przewidywalność</td></tr>
          <tr><td><strong>Afazja rozwojowa</strong></td><td>Wyraźny kontrast, 6 kart, Klucz Fitzgeralda (kolory części mowy)</td><td>Wolniejszy lektor (85%), wyraźne pauzy między słowami</td></tr>
          <tr><td><strong>Opóźnienie środowiskowe</strong></td><td>Ciepłe, przyjazne kolory, 8 kart, preferowany nagrany głos mamy/taty</td><td>Radosne pochwały głosowe i delikatne nagrody</td></tr>
          <tr><td><strong>Spokojny / neuro</strong></td><td>Paleta szara (czarno-biała), przyciemnienie, tylko <strong>1 duża karta</strong> na ekranie</td><td>Gry głosowe wyłączone do decyzji neurologa, zero migania i zero animacji</td></tr>
          <tr><td><strong>Wspomagający (bez trudności)</strong></td><td>Pełna paleta kolorów, 12 kart, wszystkie moduły edukacyjne aktywne</td><td>Zwykłe tempo, pełny zestaw ćwiczeń szkolnych i językowych</td></tr>
        </tbody>
      </table>
    </section>

    <section class="card" id="moduly">
      <h2>4. Przegląd wszystkich 13 modułów programu</h2>
      <table>
        <thead>
          <tr><th>Zakładka / Moduł</th><th>Co rozwija i jak działa „od małych kroczków do dużych”?</th></tr>
        </thead>
        <tbody>
          <tr><td><strong>💬 Tablica AAC (Tryb Dziecka)</strong></td><td>ok. 420 słów w 14 kategoriach i 5 poziomach + 38 autorskich symboli SVG offline, własne zdjęcia z domu i nagrania głosu rodzica. Stały pasek 6 słów rdzeniowych (<em>tak, nie, chcę, jeszcze, pomóż, koniec</em>) zawsze w tym samym miejscu (Motor Planning) oraz pasek budowania zdań.</td></tr>
          <tr><td><strong>🔤 Ścieżka sylabowa</strong></td><td>26 lekcji w 5 etapach (samogłoski z rysunkiem ułożenia ust → onomatopeje → sylaby otwarte → słowa → proste zdania) + kreator własnych lekcji z generatorem sylab i nagrywaniem głosu opiekuna.</td></tr>
          <tr><td><strong>📖 Litery i czytanie (12 gier)</strong></td><td>Poznaj literę, Znajdź literę, Wielka i mała litera, Pierwsza litera, Co zaczyna się na literę…?, Ostatnia litera, Brakująca litera, Kolejność w alfabecie (pociąg liter), Samogłoska czy spółgłoska?, Złóż słowo z sylab, Czytanie globalne oraz Układanie zdań. Zestawy: samogłoski, elementarz, polskie znaki, podobne litery (b/d/p/g).</td></tr>
          <tr><td><strong>🧮 Matematyka i 9 metod świata</strong></td><td>5 poziomów i 10 trybów (liczenie, porównywanie <code>&gt; = &lt;</code>, dopełnianie, <code>+</code>, <code>−</code>, <code>×</code>, <code>÷</code>, interaktywna <strong>Pracownia Sorobanu</strong>, historyjki i Wyprawa po metodach świata). Wizualne metody z 9 kultur: <strong>Singapur</strong> (ramka 10 i model paskowy CPA), <strong>Japonia</strong> (Soroban 1×5 + 4×1), <strong>Korea</strong> (Chisanbop 0–99 na dłoniach), <strong>Majowie</strong> (kropki i kreski), <strong>Austria</strong> (odejmowanie w górę „jak reszta w sklepie”), <strong>linie japońskie</strong>, <strong>kratka Gelosia</strong>, <strong>Egipt/Ruś</strong> (podwajanie) oraz <strong>Holandia</strong> (dzielenie kawałkami).</td></tr>
          <tr><td><strong>✍️ Pisanie po śladzie</strong></td><td>5 poziomów grafomotoryki na ekranie dotykowym lub myszą: P1 szerokie szlaczki i linie → P2 cyfry 0–9 → P3 łatwe wielkie litery → P4 cały alfabet z polskimi znakami → P5 sylaby i słowa. Wyjechanie poza ślad nigdy nie jest błędem; dostępny przycisk <em>👣 Pomóż narysować kreskę</em>.</td></tr>
          <tr><td><strong>🕒 Zegar i sklepik</strong></td><td>5 poziomów umiejętności życiowych: pory dnia (rano/południe/wieczór/noc), odczytywanie zegara, interaktywne ustawianie wskazówek, liczenie monet i banknotów, dokładanie kwoty na ladę sklepową oraz wydawanie reszty metodą austriacką.</td></tr>
          <tr><td><strong>🧠 Szeregi i logika</strong></td><td>Trening lewopółkulowy od lewej do prawej (5 poziomów): rytmy ABAB/AABB/ABC, kategoryzacja <em>„Co tu nie pasuje?”</em>, układanie historyjek 3-krokowych po kolei (czas i wielkość), analogie funkcjonalne oraz <strong>Obrazkowe Sudoku</strong> 2×2 i 3×3.</td></tr>
          <tr><td><strong>🎤 Gry głosowe i oddech</strong></td><td>12 mikrogier sterowanych głosem przez mikrofon (Balon, Żabka, Obudź misia, Samolot F0, Wąż i pszczoła, Dmuchawiec, Cicha myszka, Papuga Echo w RAM, Pociąg na światłach, Zaparowane okno, Dzięcioł rytmiczny, Tęcza prozodii) + gra oddechowa <strong>🌙 Usypianie zwierzaka</strong> oraz 4 ciche ćwiczenia wyciszające bez mikrofonu.</td></tr>
          <tr><td><strong>👂 Rozumienie mowy</strong></td><td><em>„Pokaż, gdzie jest…”</em> na kartach dziecka (z łagodną podpowiedzią po 2 nietrafieniach) oraz <em>Pary minimalne</em> (12 wbudowanych kontrastów fonemowych np. <em>kura–góra, półka–bułka</em> + własne pary).</td></tr>
          <tr><td><strong>📚 Historyjki społeczne</strong></td><td>7 wbudowanych <em>Social Stories</em> (P1–P3: hałas, mycie zębów, zmiana planu dnia, czekanie na kolej, fryzjer, lekarz, zakupy) z opcjonalnym pytaniem utrwalającym + kreator własnych historyjek ze zdjęciami z domu i głosem rodzica.</td></tr>
          <tr><td><strong>📋 Plan dnia / Najpierw–Potem</strong></td><td>Tablica dwukrokowa (<em>Najpierw lekcja ➜ Potem zabawa</em>) lub plan 2–6 kroków z cichym paskiem czasu i automatycznym uruchamianiem wybranych ćwiczeń.</td></tr>
          <tr><td><strong>🏥 Gabinet ↔ Dom i Druk A4</strong></td><td>Paczki zadań domowych <code>.voxa</code> (bez danych osobowych), 1-kliknięciowa paczka z trudnych słów, raporty PDF/CSV z pseudonimizacją (<code>ID-001</code>), druk kart AAC do laminowania oraz <strong>Generator kart pracy PDF A4 (300 DPI)</strong> do ćwiczeń ołówkiem bez ekranu.</td></tr>
          <tr><td><strong>🔘 Switch Access (1 przycisk)</strong></td><td>Automatyczne skanowanie kafelków w tempie 2,8 s / 1,8 s / 1,1 s i wybór <code>Spacją</code> lub <code>Enterem</code> (zewnętrzny przycisk terapeutyczny USB/BT), z ochroną przed przypadkowym naciśnięciem PIN i STOP.</td></tr>
        </tbody>
      </table>
    </section>

    <section class="card" id="scenariusze">
      <h2>5. Osiem praktycznych scenariuszy użycia (krok po kroku)</h2>
      <div class="scenario-grid">

        <div class="scenario">
          <h3>Scenariusz 1: Pierwsze słowa w domu – dziecko niemówiące lub zaczynające AAC</h3>
          <p><strong>Sytuacja:</strong> 3-letnie dziecko jeszcze nie mówi, frustruje się, gdy chce pić lub bawić się, i ciągnie rodzica za rękę.</p>
          <ol>
            <li>W zakładce <em>Dziecko i profil</em> ustaw <strong>Poziom 1 (Pierwsze słowa)</strong> oraz zmniejsz liczbę kafelków na ekranie do <strong>2 lub 4</strong> (duże, czytelne pola).</li>
            <li>W zakładce <em>Karty AAC</em> zrób telefonem zdjęcie prawdziwego kubka dziecka, ulubionego misia oraz mamy/taty, wgraj je do odpowiednich kart i nagraj własny, ciepły głos (przycisk 🎙).</li>
            <li>Kliknij w profilu <strong>🖥 Skrót na pulpicie dla tego dziecka</strong> – powstanie ikona otwierająca od razu pełnoekranową tablicę dziecka.</li>
            <li><strong>Jak ćwiczyć (modelowanie AAC):</strong> Podczas posiłku położ tablet/laptop obok. Zanim podasz wodę, sam dotknij na ekranie kafelka <code>chcę</code> + <code>woda</code> i podaj kubek. Nie zmuszaj rączki dziecka – dzieci uczą się komunikacji przez obserwację, że obrazek natychmiast spełnia prośbę!</li>
          </ol>
        </div>

        <div class="scenario">
          <h3>Scenariusz 2: Dziecko w spektrum autyzmu (ASD) – przewidywalność, rytuał i trudne zmiany</h3>
          <p><strong>Sytuacja:</strong> Dziecko źle znosi niespodzianki, boi się wizyty u fryzjera lub lekarza i denerwuje się, gdy podczas ćwiczenia popełni pomyłkę.</p>
          <ol>
            <li>Wybierz profil <strong>Spektrum autyzmu</strong>, włącz <strong>Stały rytuał sesji</strong> i wpisz, co będzie po zajęciach (np. <em>„układanie pociągów”</em>). Każda sesja zacznie się i zakończy dokładnie tymi samymi słowami.</li>
            <li>Dzień przed wizytą otwórz zakładkę <strong>Historyjki</strong>, wybierz <em>„Idziemy do fryzjera”</em> (lub skopiuj ją przyciskiem <em>📋 Kopiuj do edycji</em> i dodaj zdjęcie prawdziwego salonu) i przeczytajcie ją spokojnie 2–3 razy.</li>
            <li>W zakładce <strong>Plan dnia</strong> ułóż tablicę <strong>Najpierw – Potem</strong>: Krok 1 = <em>Szeregi i logika (Poziom 1)</em>, Krok 2 = <em>Ulubiona zabawa</em>, z cichym paskiem czasu (np. 5 min – zero tykania i dzwonków).</li>
            <li>Pokaż dziecku przycisk <strong>🔁 Od nowa</strong> w dolnym rogu ćwiczeń: jeśli kliknie nie ten kafelek, może samo zacząć rundę od początku bez porażki i bez obniżania wyniku w raporcie.</li>
          </ol>
        </div>

        <div class="scenario calm">
          <h3>Scenariusz 3: Dziecko z padaczką, nadwrażliwością na światło lub przebodźcowaniem (Profil „Spokojny / neuro”)</h3>
          <p><strong>Sytuacja:</strong> Dziecko ma padaczkę (lub podejrzenie napadów), męczy je jasny ekran i szybkie bodźce, łatwo wpada w przeciążenie sensoryczne.</p>
          <ol>
            <li>W wywiadzie zaznacz występowanie napadów oraz wrażliwość na światło – program automatycznie ustawi profil <strong>Spokojny / neuro</strong>: <strong>szarą paletę barw</strong>, przyciemnienie ekranu (np. 70%), brak animacji, brak głośnych pochwał, <strong>1 kartę na ekranie</strong> oraz <strong>twardą blokadę gier głosowych i oddechowych</strong>.</li>
            <li>Przed sesją włącz w systemie Windows tryb <em>Skupienie / Nie przeszkadzać</em> (przypomni o tym żółty pasek na dole Panelu Opiekuna) i ustaw ustalony z terapeutą <strong>Limit czasu sesji</strong> (np. 5 minut).</li>
            <li>Gdy limit minie albo rodzic dotknie przycisku <strong>■ STOP</strong>, program łagodnie przejdzie na nieruchomy ekran <strong>„Cisza”</strong> z 4 przyciskami pierwszej potrzeby (<em>Za głośno, Chcę przerwę, Boli mnie, Chcę do opiekuna</em>).</li>
            <li><strong>Ćwiczenia wyciszające:</strong> Nawet przy blokadzie mikrofonu dziecko może bezpiecznie korzystać z bezmikrofonowego przewodnika oddechu (koło powoli rośnie i maleje). Mikrofon w grze <em>🌙 Usypianie misia</em> odblokuj w profilu wyłącznie po wyraźnej zgodzie lekarza neurologa.</li>
          </ol>
        </div>

        <div class="scenario">
          <h3>Scenariusz 4: Afazja rozwojowa i opóźniony rozwój mowy – słuch fonemowy, sylaby i głos</h3>
          <p><strong>Sytuacja:</strong> 5-letnie dziecko rozumie pojedyncze słowa, myli podobnie brzmiące wyrazy (np. <em>kura – góra</em>) i mówi tylko pojedynczymi sylabami.</p>
          <ol>
            <li>Ustaw profil <strong>Afazja</strong> (wolniejszy lektor 75–85%, wysoki kontrast, Klucz Fitzgeralda pokazujący kolory części mowy: żółte osoby, zielone czasowniki, pomarańczowe rzeczowniki).</li>
            <li>Zacznij od <strong>Rozumienia mowy → Pary minimalne</strong> (5 minut słuchania różnic głosek bez presji czasu).</li>
            <li>Przejdź do <strong>Ścieżki sylabowej</strong> (Etap 1–3): dziecko widzi kolorowe sylaby i rysunek ułożenia ust, słucha wzoru, a przy <em>„🎤 Twoja kolej!”</em> każda próba wydania głosu daje gwiazdkę.</li>
            <li>Na koniec 2–3 minuty <strong>Gier głosowych</strong>: <em>🎈 Balon</em> (wydłużanie fonacji samogłosek), <em>🐍 Wąż i pszczoła</em> (różnicowanie bezdźwięcznego <code>sss</code> i dźwięcznego <code>zzz</code>) lub <em>✈️ Samolot</em> (modulacja wysokości głosu F0).</li>
            <li>Raz w tygodniu w zakładce <em>Gabinet ↔ Dom</em> kliknij <strong>🎯 Paczka z trudnych słów…</strong>, aby wygenerować zestaw powtórkowy ze słów, przy których dziecko najczęściej potrzebowało podpowiedzi.</li>
          </ol>
        </div>

        <div class="scenario">
          <h3>Scenariusz 5: Przygotowanie przedszkolne i szkolne – „od małych kroczków do dużych” (Alfabet, Matematyka 9 kultur, Zegar, Sklepik i Logika)</h3>
          <p><strong>Sytuacja:</strong> Dziecko (5–9 lat) uczy się pisać, czytać, liczyć i odczytywać zegar, ale tradycyjne szkolne słupki lub drobny druk sprawiają mu trudność.</p>
          <ol>
            <li><strong>Pisanie po śladzie:</strong> Zacznij od <em>Poziomu 1 (Szlaczki i pierwsze ślady)</em> z opcją <em>Bardzo szeroki ślad</em>, następnie przejdź do <em>Cyfr 0–9 (P2)</em>, łatwych wielkich liter <em>I, L, T, O, A (P3)</em>, polskich znaków <em>ą–ż (P4)</em> i krótkich słów <em>DOM, MAMA (P5)</em>.</li>
            <li><strong>Litery i czytanie (12 gier):</strong> Połącz wielkie i małe litery, poćwicz nagłos i wygłos (pierwsza/ostatnia/brakująca litera), ułóż <em>Pociąg literowy</em> i składaj słowa z sylab.</li>
            <li><strong>Matematyka metodami ze świata:</strong> Gdy dziecko gubi się przy liczeniu na palcach powyżej 10, przełącz w zakładce <em>Matematyka</em> wizualizację na:
              <ul>
                <li>🇸🇬 <strong>Singapur (Ramka 10)</strong> – dziecko widzi obrazkowo dopełnianie do pełnej dziesiątki;</li>
                <li>🇲🇽 <strong>Majowie</strong> lub 🇯🇵 <strong>Pracownia Sorobanu</strong> – 5 kropek zamienia się w jedną kreskę / górny koralik nieba (mózg widzi piątkę jednym spojrzeniem!);</li>
                <li>🇰🇷 <strong>Koreański Chisanbop</strong> – pokazuje, jak na dwóch własnych dłoniach policzyć aż do 99;</li>
                <li>🇦🇹 <strong>Metoda austriacka</strong> przy odejmowaniu i w <strong>Zabawie w sklepik</strong> – zamiast trudnego pożyczania przez zera w słupku dziecko liczy w górę jak sprzedawca wydający resztę;</li>
                <li>🇯🇵 <strong>Linie japońskie</strong> i 🇮🇳 <strong>Kratka Gelosia</strong> – pozwalają wzrokowcowi mnożyć liczby dwucyfrowe przez liczenie przecięć lub małych okienek.</li>
              </ul>
            </li>
            <li><strong>Szeregi i logika + Zegar:</strong> Dopełnij trening rytmami lewopółkulowymi, Obrazkowym Sudoku 3×3 oraz ustawianiem wskazówek zegara i płaceniem monetami na ladzie sklepowej.</li>
          </ol>
        </div>

        <div class="scenario">
          <h3>Scenariusz 6: Dziecko z MPD lub trudnościami ruchowymi – obsługa 1 przyciskiem (Switch Access)</h3>
          <p><strong>Sytuacja:</strong> Dziecko ma trudność z precyzyjnym trafieniem palcem w kafelek na ekranie, korzysta z dużego przycisku terapeutycznego (switch USB/Bluetooth) albo klawisza Spacja.</p>
          <ol>
            <li>Podłącz przycisk switch do komputera (większość switchy działa jako klawisz <code>Spacja</code> lub <code>Enter</code>).</li>
            <li>W zakładce <em>Dziecko i profil</em> ustaw <strong>Skanowanie 1 przyciskiem</strong> na <em>„bardzo wolne – co 2,8 s (na początek nauki ze switchem)”</em> oraz zmniejsz liczbę kafelków na ekranie do 2 lub 4.</li>
            <li>W Trybie Dziecka wyraźna ramka będzie spokojnie przesuwać się po kolejnych kafelkach (góra → dół, lewo → prawo). Naciśnięcie switcha wybiera podświetlony kafelek.</li>
            <li><strong>Bezpieczeństwo:</strong> Pętla skanowania celowo omija przycisk zamknięcia z PIN-em oraz przycisk <code>■ STOP</code>, więc dziecko nigdy przypadkowo nie wyłączy sobie tablicy ani ćwiczenia. W module <em>Pisanie po śladzie</em> switch może wybierać przycisk <em>👣 Pomóż narysować kreskę</em>.</li>
          </ol>
        </div>

        <div class="scenario">
          <h3>Scenariusz 7: Współpraca Gabinet ↔ Dom, Poradnia PPP i ćwiczenia przy stoliku bez ekranu</h3>
          <p><strong>Sytuacja:</strong> Logopeda w gabinecie chce przekazać rodzicowi spersonalizowane zadanie domowe na tydzień, zebrać obiektywny raport postępów oraz dać dziecku karty papierowe do domu.</p>
          <ol>
            <li><strong>Zadanie domowe <code>.voxa</code>:</strong> W zakładce <em>Gabinet ↔ Dom</em> terapeuta klika <strong>📤 Eksportuj paczkę…</strong>, zaznacza nowe karty, lekcje sylabowe, własną historyjkę społeczną oraz plan dnia i wysyła jeden plik <code>.voxa</code> mailem. Paczka <strong>nie zawiera</strong> imienia ani dziennika dziecka (zgodność z RODO). Rodzic w domu klika <strong>📥 Importuj zadanie domowe…</strong>.</li>
            <li><strong>Karty pracy PDF A4 (bez ekranu):</strong> Kliknij <strong>🖨 Generuj kartę pracy A4 (PDF)…</strong>, wybierz poziom 1–5 i wydrukuj w 300 DPI arkusz szlaczków i liter po śladzie, cyfr z ramkami 10, zadań Sorobanu/Majów, tarcz zegarów ze sklepikiem lub szeregów logicznych do pracy ołówkiem i kredkami.</li>
            <li><strong>Karty AAC na lodówkę / do segregatora:</strong> Kliknij <strong>🖨 Drukuj wybrane karty (PDF)…</strong> (rozmiar 4–8 cm, z kolorową ramką Klucza Fitzgeralda i liniami cięcia do zalaminowania).</li>
            <li><strong>Raport do Poradni:</strong> Przed wizytą rodzic zaznacza <em>Pseudonimizuj imię dziecka (np. ID-001)</em> i generuje <strong>📄 Raport PDF</strong> z ostatnich 30–90 dni.</li>
          </ol>
        </div>

        <div class="scenario">
          <h3>Scenariusz 8: Rodzina wielojęzyczna (PL / EN / RU / ZH), instalacja głosu offline i kopie zapasowe</h3>
          <p><strong>Sytuacja:</strong> Z programu korzysta dziecko anglo-, rosyjsko- lub chińskojęzyczne (albo dwujęzyczne), również w placówce bez dostępu do internetu.</p>
          <ol>
            <li>W zakładce <em>Ustawienia → Język programu</em> (lub przyciskiem <em>Okno wyboru języka…</em>) przełącz język na <code>English</code>, <code>Русский</code> lub <code>中文</code> i uruchom program ponownie.</li>
            <li>Jeśli komputer ma internet, kliknij <strong>📥 Pobierz moduł głosu (~63 MB)</strong> – neuronowy głos Piper zapisze się w folderze użytkownika i odtąd działa w 100% offline.</li>
            <li>Jeśli komputer w gabinecie nie ma internetu, pobierz na innym komputerze paczkę <code>voxa_lang_en.zip</code> / <code>ru.zip</code> / <code>zh.zip</code> (skryptem <code>scripts\\build_lang_pack.py</code> lub z serwera), przenieś na pendrive i kliknij <strong>📦 Zainstaluj moduł z pliku .zip…</strong>.</li>
            <li>Raz w miesiącu w zakładce <em>Ustawienia</em> kliknij <strong>💾 Utwórz kopię zapasową (.zip)…</strong> (opcjonalnie zabezpieczoną hasłem AES-256), aby chronić własne zdjęcia i nagrania głosu rodziny.</li>
          </ol>
        </div>

      </div>
    </section>

    <section class="card" id="skroty">
      <h2>6. Skróty klawiszowe, parametry wiersza poleceń i szybkie FAQ</h2>
      <table>
        <thead>
          <tr><th>Skrót / Polecenie</th><th>Działanie</th></tr>
        </thead>
        <tbody>
          <tr><td><code>Ctrl + Shift + Q</code></td><td>Wywołanie okna PIN opiekuna w Trybie Dziecka (odpowiednik przycisku <em>✕ Zamknij</em>)</td></tr>
          <tr><td><code>Esc</code> / <code>Alt + F4</code></td><td>Zablokowane w Trybie Dziecka (chronią przed przypadkowym wyjściem bez PIN-u)</td></tr>
          <tr><td><code>Spacja</code> / <code>Enter</code></td><td>Wybór podświetlonego kafelka przy włączonym <em>Skanowaniu 1 przyciskiem (Switch Access)</em></td></tr>
          <tr><td><code>VoxaKids.exe --child="Ola"</code></td><td>Uruchamia bezpośrednio Tryb Dziecka dla wskazanego imienia lub ID profilu</td></tr>
          <tr><td><code>VoxaKids.exe --portable</code></td><td>Wymusza zapis wszystkich danych w folderze <code>data\\</code> obok programu</td></tr>
          <tr><td><code>VoxaKids.exe --demo</code></td><td>Uruchamia odizolowany tryb pokazowy z 3 przykładowymi profilami</td></tr>
        </tbody>
      </table>
      <h3>Najczęstsze pytania (FAQ)</h3>
      <ul>
        <li><strong>Zapomniałem PIN-u opiekuna – co zrobić?</strong> W oknie wpisywania PIN-u kliknij opcję użycia <em>Kodu Odzyskiwania</em> i wpisz wygenerowany wcześniej kod <code>VOXA-XXXX-XXXX</code>. Ustawisz nowy PIN bez utraty danych dziecka.</li>
        <li><strong>Gra głosowa nie reaguje na cichy głos dziecka:</strong> Wejdź w <em>Gry głosowe</em>, uruchom <em>Test mikrofonu</em> w cichym pokoju i zmniejsz próg czułości (np. z 10 dB na 5–6 dB ponad szum tła). Upewnij się, że przez pierwsze 1,5 sekundy kalibracji w pokoju panuje cisza.</li>
        <li><strong>Czy odinstalowanie lub aktualizacja programu usunie karty i zdjęcia mojego dziecka?</strong> Nie. Dane dzieci mieszkają osobno w <code>%LOCALAPPDATA%\\VoxaKids</code>; instalator i aktualizacje podmieniają wyłącznie pliki programu.</li>
      </ul>
    </section>

{FOOTER_COMMUNITY}
    <footer>
      <strong>Licencja:</strong> {APP_BRAND} | {APP_NAME} — Source Available License (Free Home Use). Program bezpłatny do użytku domowego przez rodziców i opiekunów; wykorzystanie w gabinetach, placówkach i komercyjne wymaga pisemnej zgody autora (<code>contact@aquariuscodex.com</code>). Pełna treść w plikach <code>LICENCJA.txt</code> oraz <code>LICENSE</code>.
    </footer>
"""


# ==============================================================================
# 2. ENGLISH (guide_en.html)
# ==============================================================================
BODY_EN = f"""
    <div class="hero">
      <h1>User, Parent &amp; Therapist Guide · AC Uklara Kids</h1>
      <p class="lead">Step-by-step handbook and 8 real-world therapy &amp; home learning scenarios — from first AAC symbols to world mathematics, social stories and Switch Access.</p>
      <div class="badges">
        <span class="badge">100% Offline &amp; GDPR Privacy</span>
        <span class="badge">Errorless Learning (zero error sounds)</span>
        <span class="badge">5 Therapeutic Profiles</span>
        <span class="badge">Tiny Steps to Big Steps (Levels 1–5)</span>
        <span class="badge">WCAG 2.3.1 Flash-Safe</span>
      </div>
    </div>

    <div class="callout warn">
      <strong>Clinical Disclaimer:</strong> AC Uklara Kids supports everyday communication and home practice between therapy sessions. It does not replace medical diagnosis or professional speech and language therapy.
    </div>

    <nav class="toc">
      <h2>Table of Contents</h2>
      <ol>
        <li><a href="#start">First Launch, Modular Languages &amp; Caregiver PIN</a></li>
        <li><a href="#modes">Installed Mode, Portable USB Mode &amp; Demo Mode</a></li>
        <li><a href="#profiles">5 Therapeutic Profiles &amp; Child Intake Interview</a></li>
        <li><a href="#modules">Complete Reference of All 13 Modules</a></li>
        <li><a href="#scenarios">8 Practical Real-World Scenarios</a></li>
        <li><a href="#shortcuts">Keyboard Shortcuts, CLI Flags &amp; Troubleshooting</a></li>
        <li><a href="#community">Community, Support &amp; Licensing</a></li>
      </ol>
    </nav>

    <section class="card" id="start">
      <h2>1. First Launch, Modular Languages &amp; Caregiver PIN</h2>
      <ol>
        <li><strong>Language Welcome Screen:</strong> On first start, choose between <strong>Polski (PL)</strong>, <strong>English (EN)</strong>, <strong>Русский (RU)</strong> and <strong>中文 (ZH)</strong>.
          <ul>
            <li>The entire interface, exercises, social stories and built-in ~420 AAC cards switch to your chosen language immediately.</li>
            <li>To keep the main installer lightweight, neural offline Piper voices for <strong>EN / RU / ZH</strong> (~63 MB each, e.g. <code>en_US-ljspeech-medium</code>) are downloaded on demand with one click, installed offline from a <code>.zip</code> pack in <em>Settings</em>, or skipped (using Windows SAPI system voices immediately).</li>
          </ul>
        </li>
        <li><strong>Default Caregiver PIN is <code>1234</code>:</strong> Protects the Caregiver Panel and prevents accidental exit from full-screen Child Mode. Go to <strong>Settings → Security</strong> to set your own PIN and generate a <strong>One-Time PIN Recovery Code</strong> (<code>VOXA-XXXX-XXXX</code>).</li>
        <li><strong>Add a Child Profile:</strong> Click <strong>+ Add child</strong> and complete the 17-question <em>“Get to know the child”</em> intake interview. AC Uklara Kids recommends safe sensory settings, pacing and tile counts automatically, explaining every suggestion.</li>
      </ol>
    </section>

    <section class="card" id="modes">
      <h2>2. Installed Mode, Portable USB Mode &amp; Demo Mode</h2>
      <table>
        <thead>
          <tr><th>Mode</th><th>How to run</th><th>Where child data is stored</th><th>Best for</th></tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>Standard Installation</strong></td>
            <td>Run <code>AC_Uklara_Kids_v.…_Setup.exe</code> and launch from Desktop / Start Menu</td>
            <td><code>%LOCALAPPDATA%\\VoxaKids</code> (updates &amp; reinstalls never erase photos, recordings or progress)</td>
            <td>Families at home on a laptop or Windows touch tablet</td>
          </tr>
          <tr>
            <td><strong>Portable (USB stick)</strong></td>
            <td>Unpack <code>portable.zip</code> (contains <code>portable.txt</code> next to <code>VoxaKids.exe</code>) or pass <code>--portable</code></td>
            <td><code>data\\</code> folder right next to <code>VoxaKids.exe</code> on the USB drive</td>
            <td>Carrying the child's AAC board between home, grandparents and school</td>
          </tr>
          <tr>
            <td><strong>Consultant DEMO</strong></td>
            <td>Run <code>VoxaKids_Demo.bat</code> or <code>VoxaKids.exe --demo</code></td>
            <td>Isolated <code>demo\\</code> database pre-populated with 3 sample profiles and 14 days of history</td>
            <td>Clinicians, workshops and presentations (never touches real family data)</td>
          </tr>
        </tbody>
      </table>
    </section>

    <section class="card" id="profiles">
      <h2>3. Five Therapeutic Profiles</h2>
      <table>
        <thead>
          <tr><th>Profile</th><th>Visual &amp; Grid Setup</th><th>Audio, Pacing &amp; Safety</th></tr>
        </thead>
        <tbody>
          <tr><td><strong>Autism Spectrum (ASD)</strong></td><td>Low-Stimulation muted palette, 6 tiles, pinned Core Vocabulary bar, fixed session ritual</td><td>No animations or loud cheers — maximum predictability</td></tr>
          <tr><td><strong>Developmental Aphasia</strong></td><td>High contrast, 6 tiles, Fitzgerald Key part-of-speech colour coding</td><td>Slower speech rate (85%) and clear pauses</td></tr>
          <tr><td><strong>Environmental Delay</strong></td><td>Warm colours, 8 tiles, prioritises recorded parent voice</td><td>Encouraging spoken praise and gentle rewards</td></tr>
          <tr><td><strong>Calm / Neuro</strong></td><td>Greyscale palette, screen dimming, <strong>1 large tile</strong> per screen</td><td>Voice &amp; breath mic games locked until neurologist approval; 0 animations</td></tr>
          <tr><td><strong>General / Enrichment</strong></td><td>Full colour palette, 12 tiles, all school &amp; logic exercises active</td><td>Standard pacing and spoken praise</td></tr>
        </tbody>
      </table>
    </section>

    <section class="card" id="modules">
      <h2>4. Complete Reference of All 13 Modules</h2>
      <table>
        <thead>
          <tr><th>Module</th><th>Capabilities &amp; “Tiny Steps to Big Steps” Progression</th></tr>
        </thead>
        <tbody>
          <tr><td><strong>💬 AAC Communication Board</strong></td><td>~420 vocabulary cards across 5 levels &amp; 14 categories, 38 built-in offline SVG symbols, real home photos and recorded family voices. Pinned 6-word <em>Core Vocabulary</em> bar for Motor Planning + multi-word sentence strip.</td></tr>
          <tr><td><strong>🔤 Syllable Path</strong></td><td>26 structured lessons across 5 stages (vowels with mouth-posture diagrams → sound words → open syllables → words → short sentences) + custom lesson creator.</td></tr>
          <tr><td><strong>📖 Letters &amp; Reading (12 modes)</strong></td><td>Meet the letter, Find the letter, Uppercase &amp; lowercase match, First letter, What starts with…?, Last letter, Missing letter, Alphabet train order, Vowel or consonant, Build word from syllables, Sight-word reading, Sentence building (adapted for EN, PL, RU, and word/sentence reading in ZH).</td></tr>
          <tr><td><strong>🧮 Maths &amp; 9 World Methods</strong></td><td>5 difficulty levels &amp; 10 modes (counting, comparing <code>&gt; = &lt;</code>, making 10, <code>+</code>, <code>−</code>, <code>×</code>, <code>÷</code>, interactive <strong>Soroban Studio</strong>, maths stories, World Tour). Visual step-by-step demonstrations from 9 cultures: <strong>Singapore</strong> (Ten-Frame &amp; CPA bar model), <strong>Japan</strong> (Soroban abacus), <strong>Korea</strong> (Chisanbop finger counting 0–99), <strong>Maya</strong> (dots, bars of 5 &amp; shell zero), <strong>Austria</strong> (shopkeeper counting-up subtraction), <strong>Japanese crossing lines</strong>, <strong>Gelosia lattice</strong>, <strong>Ancient Egypt</strong> (doubling) and <strong>Dutch/Singapore</strong> chunk division.</td></tr>
          <tr><td><strong>✍️ Letter &amp; Digit Tracing</strong></td><td>5 graphomotor levels with touch or mouse: L1 wide pre-writing paths → L2 digits 0–9 → L3 simple uppercase → L4 full alphabet → L5 syllables &amp; words. Leaving the line never triggers an error; includes 1-tap stroke assist.</td></tr>
          <tr><td><strong>🕒 Clock &amp; Shop Game</strong></td><td>5 life-skills levels: parts of the day, reading analogue clocks, interactive clock-hand setting, counting coins &amp; banknotes, paying exact prices on the counter, and calculating shopkeeper change.</td></tr>
          <tr><td><strong>🧠 Patterns &amp; Logic</strong></td><td>Left-hemisphere left-to-right sequencing (5 levels): ABAB/AABB/ABC rhythms, <em>Odd one out</em> categorisation, 3-step temporal &amp; size ordering, functional analogies, and 2×2 / 3×3 <strong>Picture Sudoku</strong>.</td></tr>
          <tr><td><strong>🎤 Voice Biofeedback &amp; Breath</strong></td><td>12 microphone-controlled games (phonation length, syllable rhythm, F0 pitch modulation, <code>sss</code> vs <code>zzz</code>, volume control, RAM-only Echo Parrot) + <strong>🌙 Put the Pet to Sleep</strong> nasal/oral breathing game + 4 mic-free calming exercises.</td></tr>
          <tr><td><strong>👂 Speech Comprehension</strong></td><td><em>“Show me where is…”</em> receptive vocabulary practice with gentle hints after 2 misses + <em>Minimal Pairs</em> phonemic contrast training.</td></tr>
          <tr><td><strong>📚 Social Stories (Offline)</strong></td><td>7 built-in graded stories (too loud, brushing teeth, schedule change, waiting for my turn, hairdresser, doctor visit, shopping) with optional comprehension check + custom story builder with family photos &amp; voice.</td></tr>
          <tr><td><strong>📋 Daily Schedule / First–Then</strong></td><td>2-step <em>First–Then</em> board or 2–6 step visual schedule with a silent disappearing colour bar timer and direct activity launch.</td></tr>
          <tr><td><strong>🏥 Clinic ↔ Home &amp; A4 Printouts</strong></td><td>Privacy-safe <code>.voxa</code> homework packages, 1-click hard-words review pack, pseudonymised PDF/CSV progress reports (<code>ID-001</code>), printable AAC cards, and <strong>300 DPI A4 Printable Worksheets</strong> (tracing, digits, world maths, clocks &amp; logic).</td></tr>
          <tr><td><strong>🔘 1-Button Switch Access</strong></td><td>Automatic tile scanning (2.8 s / 1.8 s / 1.1 s, WCAG-safe &lt; 1 Hz) triggered by <code>Space</code> or <code>Enter</code> (USB/Bluetooth therapy switch), safely skipping PIN exit and STOP buttons.</td></tr>
        </tbody>
      </table>
    </section>

    <section class="card" id="scenarios">
      <h2>5. Eight Practical Real-World Scenarios</h2>
      <div class="scenario-grid">

        <div class="scenario">
          <h3>Scenario 1: First AAC Words at Home — Non-Speaking Toddler or Beginner</h3>
          <p><strong>Goal:</strong> Help a young child discover that touching a picture communicates a real need immediately.</p>
          <ol>
            <li>In <em>Child &amp; Profile</em>, select <strong>Level 1 (First words)</strong> and set screen density to <strong>2 or 4 tiles</strong>.</li>
            <li>In <em>AAC Cards</em>, attach real photos of the child's favourite cup, snack and parents, and record a warm family voice on those tiles.</li>
            <li>Create a dedicated <strong>Desktop shortcut for this child</strong> so launching opens their AAC board directly in full screen.</li>
            <li><strong>Model without pressure (Aided Language Stimulation):</strong> Touch <code>I want</code> + <code>water</code> yourself as you hand over the drink. Never force the child's hand; celebrate every intentional tap by fulfilling the request right away.</li>
          </ol>
        </div>

        <div class="scenario">
          <h3>Scenario 2: Autism Spectrum (ASD) — Predictability, Routines &amp; Preparing for Change</h3>
          <p><strong>Goal:</strong> Reduce anxiety around transitions, new places (doctor, hairdresser) and mistakes during tasks.</p>
          <ol>
            <li>Enable the <strong>Session Ritual</strong> so every session begins and ends with the exact same calm greeting and “what comes after” message.</li>
            <li>Build a <strong>First–Then</strong> visual plan (e.g. <em>First: Patterns &amp; Logic ➜ Then: Toy trains</em>) with a silent visual bar timer (no ticking, no alarm).</li>
            <li>Before a haircut or check-up, read the matching <strong>Social Story</strong> together (or duplicate it to insert photos of your actual clinic).</li>
            <li>Show the child the <strong>🔁 Start Over</strong> button: if they make a slip, they can restart the round cleanly on their own — aborted attempts never lower accuracy in reports.</li>
          </ol>
        </div>

        <div class="scenario calm">
          <h3>Scenario 3: Epilepsy, Photosensitivity or Sensory Overload (“Calm / Neuro” Profile)</h3>
          <p><strong>Goal:</strong> Provide ultra-safe communication and regulation with zero visual or respiratory triggers.</p>
          <ol>
            <li>Select <strong>Calm / Neuro</strong> (or answer <em>yes</em> to seizures/light sensitivity in the intake interview): AC Uklara Kids activates a <strong>greyscale palette</strong>, screen dimming (e.g. 70%), <strong>1 tile per screen</strong>, zero animations, and locks voice/hyperventilation games.</li>
            <li>Turn on Windows <em>Focus / Do Not Disturb</em> before starting, and set a clinician-approved <strong>Session Time Limit</strong> (e.g. 5 minutes).</li>
            <li>When time expires or the parent taps <strong>■ STOP</strong>, the static <strong>“Quiet”</strong> screen appears with 4 crisis-need tiles (<em>Too loud, I need a break, It hurts, I want my caregiver</em>).</li>
            <li>Mic-free calming exercises remain safely available; only enable microphone breath detection if explicitly cleared by the child's neurologist.</li>
          </ol>
        </div>

        <div class="scenario">
          <h3>Scenario 4: Developmental Aphasia &amp; Speech Delay — Receptive Language to Syllables</h3>
          <p><strong>Goal:</strong> Strengthen phonemic discrimination, syllable production and vocal control in 10–15 min daily sessions.</p>
          <ol>
            <li>Use the <strong>Aphasia</strong> profile (slower TTS rate 75–85%, high contrast, Fitzgerald colour borders).</li>
            <li>Warm up with <strong>Speech Comprehension → Minimal Pairs</strong>, then run one stage of the <strong>Syllable Path</strong> using visual mouth-posture cues.</li>
            <li>Finish with 3 minutes of <strong>Voice Biofeedback</strong>: <em>🎈 Balloon</em> (sustained vowels), <em>🐍 Snake &amp; Bee</em> (voiceless vs voiced fricatives) or <em>✈️ Airplane</em> (pitch contour).</li>
            <li>Export a 1-click <strong>Hard Words <code>.voxa</code> Pack</strong> in <em>Clinic ↔ Home</em> for targeted home review.</li>
          </ol>
        </div>

        <div class="scenario">
          <h3>Scenario 5: Preschool &amp; School Readiness — World Maths, Tracing, Clock &amp; Logic</h3>
          <p><strong>Goal:</strong> Build handwriting, reading, number sense and everyday money/time skills step by step across Levels 1–5.</p>
          <ol>
            <li><strong>Graphomotor Tracing:</strong> Progress from L1 wide pre-writing curves to L2 digits, L3–L4 letters and L5 short words.</li>
            <li><strong>World Calculation Methods:</strong> Let visual learners explore numbers through <strong>Singapore Ten-Frames</strong>, interactive <strong>Japanese Soroban</strong> beads, <strong>Korean Chisanbop</strong> two-hand counting (0–99), <strong>Maya</strong> dots &amp; 5-bars, <strong>Austrian counting-up</strong> subtraction (zero-borrowing free!), <strong>Japanese crossing lines</strong> and <strong>Gelosia</strong> multiplication grids.</li>
            <li><strong>Life Skills &amp; Logic:</strong> Pair Austrian counting-up with the <strong>Shopkeeper Money Game</strong> and analogue clock setting, plus left-to-right pattern sequences and 3×3 <strong>Picture Sudoku</strong>.</li>
          </ol>
        </div>

        <div class="scenario">
          <h3>Scenario 6: Cerebral Palsy or Motor Impairments — 1-Button Switch Access</h3>
          <p><strong>Goal:</strong> Enable independent communication and learning using a single external USB/Bluetooth therapy switch.</p>
          <ol>
            <li>Connect any switch sending <code>Space</code> or <code>Enter</code>.</li>
            <li>In <em>Child &amp; Profile</em>, set <strong>1-button Switch Access</strong> to <em>“very slow – every 2.8 s”</em> and keep 2–4 large tiles per page.</li>
            <li>A high-contrast frame highlights active buttons top-to-bottom, left-to-right while automatically excluding the PIN exit button and emergency <code>■ STOP</code>. In Tracing, the switch can activate the 1-tap stroke helper.</li>
          </ol>
        </div>

        <div class="scenario">
          <h3>Scenario 7: Clinic ↔ Home Collaboration &amp; Screen-Free Table Worksheets</h3>
          <p><strong>Goal:</strong> Connect speech therapists, schools and parents without sending personal child data over email.</p>
          <ol>
            <li>Therapists export weekly homework as a single <code>.voxa</code> file (custom cards, syllable lessons, schedules, custom social stories — zero personal identifiers). Parents import it in one click.</li>
            <li>Use <strong>🖨 Generate A4 Worksheet (PDF)…</strong> in <em>Clinic ↔ Home</em> to print 300 DPI pencil-and-paper sheets (tracing, digits &amp; ten-frames, Soroban/Maya/Gelosia maths, clocks &amp; coins, logic sequences) alongside laminated AAC cards.</li>
            <li>Tick <em>Pseudonymise child's name (ID-001)</em> before exporting 30-day PDF or Excel CSV reports for clinic consultations.</li>
          </ol>
        </div>

        <div class="scenario">
          <h3>Scenario 8: Multilingual Families (PL / EN / RU / ZH), Offline Clinics &amp; Encrypted Backups</h3>
          <p><strong>Goal:</strong> Run AC Uklara Kids in English, Russian or Chinese — even on air-gapped clinic PCs — and protect family media.</p>
          <ol>
            <li>Switch languages anytime in <em>Settings → Language</em>; download the ~63 MB neural Piper voice online or install a pre-built <code>voxa_lang_en.zip</code> / <code>ru.zip</code> / <code>zh.zip</code> pack from a USB stick offline.</li>
            <li>Create monthly <strong>💾 Encrypted AES-256 ZIP Backups</strong> in <em>Settings</em> to safeguard custom family photos and voice recordings.</li>
          </ol>
        </div>

      </div>
    </section>

    <section class="card" id="shortcuts">
      <h2>6. Keyboard Shortcuts, Command-Line Options &amp; FAQ</h2>
      <table>
        <thead>
          <tr><th>Shortcut / Command</th><th>Action</th></tr>
        </thead>
        <tbody>
          <tr><td><code>Ctrl + Shift + Q</code></td><td>Open Caregiver PIN dialog in Child Mode (same as top-right <em>✕ Close</em>)</td></tr>
          <tr><td><code>Esc</code> / <code>Alt + F4</code></td><td>Blocked inside Child Mode so children cannot exit without PIN</td></tr>
          <tr><td><code>Space</code> / <code>Enter</code></td><td>Activate highlighted tile when 1-button Switch Access is enabled</td></tr>
          <tr><td><code>VoxaKids.exe --child="Name"</code></td><td>Boot straight into Child Mode for the specified child name or ID</td></tr>
          <tr><td><code>VoxaKids.exe --portable</code></td><td>Store all data in local <code>data\\</code> folder next to the executable</td></tr>
          <tr><td><code>VoxaKids.exe --demo</code></td><td>Launch isolated consultant Demo Mode with 3 sample profiles</td></tr>
        </tbody>
      </table>
      <h3>Quick Troubleshooting</h3>
      <ul>
        <li><strong>Forgotten PIN:</strong> Click the Recovery Code option in the PIN dialog and enter your saved <code>VOXA-XXXX-XXXX</code> code to set a new PIN without losing data.</li>
        <li><strong>Microphone sensitivity:</strong> Open <em>Voice Games → Microphone Test</em> in a quiet room and lower the dB threshold to 5–6 dB for soft voices.</li>
      </ul>
    </section>

{FOOTER_COMMUNITY}
    <footer>
      <strong>License:</strong> {APP_BRAND} | {APP_NAME} — Source Available License (Free Home Use). Free for parents and caregivers at home; therapists, clinics, schools and any commercial use require written permission from the author (<code>contact@aquariuscodex.com</code>). Full text in <code>LICENSE</code> and <code>LICENCJA.txt</code>.
    </footer>
"""


# ==============================================================================
# 3. РУССКИЙ (rukovodstvo_ru.html)
# ==============================================================================
BODY_RU = f"""
    <div class="hero">
      <h1>Руководство для родителей, опекунов и специалистов · AC Uklara Kids</h1>
      <p class="lead">Подробная инструкция по работе с программой и 8 практических сценариев занятий дома, в детском саду, школе и логопедическом кабинете.</p>
      <div class="badges">
        <span class="badge">100% Офлайн и защита данных</span>
        <span class="badge">Безошибочное обучение (без звуков ошибки)</span>
        <span class="badge">5 терапевтических профилей</span>
        <span class="badge">От маленьких шагов к большим (Уровни 1–5)</span>
        <span class="badge">Безопасность WCAG 2.3.1</span>
      </div>
    </div>

    <div class="callout warn">
      <strong>Важное клиническое примечание:</strong> AC Uklara Kids дополняет терапию и повседневное общение между кабинетом специалиста и домом. Программа не заменяет медицинскую диагностику и занятия с логопедом или неврологом.
    </div>

    <nav class="toc">
      <h2>Содержание</h2>
      <ol>
        <li><a href="#start">Первый запуск, языковые модули и PIN-код опекуна</a></li>
        <li><a href="#modes">Режимы работы: Установка, Portable (флешка) и Демо</a></li>
        <li><a href="#profiles">5 терапевтических профилей и анкета «Познакомимся с ребёнком»</a></li>
        <li><a href="#modules">Обзор всех 13 модулей программы</a></li>
        <li><a href="#scenarios">8 практических сценариев использования</a></li>
        <li><a href="#shortcuts">Горячие клавиши, параметры запуска и частые вопросы</a></li>
        <li><a href="#community">Сообщество, поддержка и лицензия</a></li>
      </ol>
    </nav>

    <section class="card" id="start">
      <h2>1. Первый запуск, выбор языка и PIN-код опекуна</h2>
      <ol>
        <li><strong>Выбор языка при первом старте:</strong> При первом запуске <code>VoxaKids.exe</code> открывается окно выбора языка: <strong>Polski (PL)</strong>, <strong>English (EN)</strong>, <strong>Русский (RU)</strong> или <strong>中文 (ZH)</strong>.
          <ul>
            <li>Интерфейс, все упражнения, социальные истории и стартовый словарь из ~420 карточек АДК (AAC) сразу переключаются на русский язык.</li>
            <li>Чтобы основная программа оставалась лёгкой, нейронный офлайн-голос Piper (<code>ru_RU-denis-medium</code>, ~63 МБ) загружается по запросу одной кнопкой, устанавливается офлайн из <code>.zip</code>-архива в <em>Настройках</em> или пропускается (тогда сразу используется системный русский голос Windows SAPI).</li>
          </ul>
        </li>
        <li><strong>PIN-код по умолчанию — <code>1234</code>:</strong> Он защищает Панель Опекуна и выход из полноэкранного Режима Ребёнка. Сразу откройте <strong>Настройки → Безопасность</strong>, смените PIN и сохраните <strong>Одноразовый код восстановления PIN</strong> (<code>VOXA-XXXX-XXXX</code>).</li>
        <li><strong>Создание профиля ребёнка:</strong> Нажмите <strong>+ Добавить ребёнка</strong> и заполните анкету из 17 вопросов. Программа сама подберёт безопасный профиль, темп, размер сетки карточек и объяснит каждую рекомендацию.</li>
      </ol>
    </section>

    <section class="card" id="modes">
      <h2>2. Режимы работы: Установка, Portable (флешка) и Демо</h2>
      <table>
        <thead>
          <tr><th>Режим</th><th>Как запустить</th><th>Где хранятся данные ребёнка</th><th>Назначение</th></tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>Установка (по умолчанию)</strong></td>
            <td>Установщик <code>AC_Uklara_Kids_v.…_Setup.exe</code> и ярлык на Рабочем столе / в меню «Пуск»</td>
            <td><code>%LOCALAPPDATA%\\VoxaKids</code> (обновление или переустановка не затрагивает фотографии, записи голоса и дневник)</td>
            <td>Домашний ноутбук или сенсорный планшет на Windows</td>
          </tr>
          <tr>
            <td><strong>Portable (на флешке)</strong></td>
            <td>Распакуйте <code>portable.zip</code> (с файлом <code>portable.txt</code> рядом с <code>VoxaKids.exe</code>) или флаг <code>--portable</code></td>
            <td>Папка <code>data\\</code> на самой флешке рядом с программой</td>
            <td>Перенос коммуникативной доски ребёнка между домом, бабушкой и садом</td>
          </tr>
          <tr>
            <td><strong>Режим ДЕМО</strong></td>
            <td>Запустите <code>VoxaKids_Demo.bat</code> или <code>VoxaKids.exe --demo</code></td>
            <td>Отдельная база <code>demo\\</code> с 3 готовыми профилями и 14-дневной историей занятий</td>
            <td>Консультации, обучение специалистов и презентации (не затрагивает личные данные)</td>
          </tr>
        </tbody>
      </table>
    </section>

    <section class="card" id="profiles">
      <h2>3. Пять терапевтических профилей</h2>
      <table>
        <thead>
          <tr><th>Профиль</th><th>Визуальная среда</th><th>Звук, темп и безопасность</th></tr>
        </thead>
        <tbody>
          <tr><td><strong>Спектр аутизма (РАС)</strong></td><td>Приглушённые тона Low-Stim, 6 карточек, закреплённая панель базовых слов, постоянный ритуал</td><td>Без анимаций и громких возгласов — максимальная предсказуемость</td></tr>
          <tr><td><strong>Афазия / алалия</strong></td><td>Высокий контраст, 6 карточек, цветовой Ключ Фицджеральда по частям речи</td><td>Замедленный чёткий диктор (85%) и увеличенные паузы</td></tr>
          <tr><td><strong>Средовая задержка речи</strong></td><td>Тёплые цвета, 8 карточек, приоритет записанного голоса мамы или папы</td><td>Тёплая голосовая похвала и мягкие награды</td></tr>
          <tr><td><strong>Спокойный / нейро</strong></td><td>Чёрно-бело-серая палитра, приглушение яркости, <strong>1 крупная карточка</strong> на экране</td><td>Голосовые и дыхательные микрофонные игры выключены до решения невролога; 0 анимаций</td></tr>
          <tr><td><strong>Развивающий (без трудностей)</strong></td><td>Полная палитра, 12 карточек, все школьные и логические модули</td><td>Обычный темп и полный набор упражнений</td></tr>
        </tbody>
      </table>
    </section>

    <section class="card" id="modules">
      <h2>4. Обзор всех 13 модулей программы</h2>
      <table>
        <thead>
          <tr><th>Модуль</th><th>Что развивает («от маленьких шагов к большим»)</th></tr>
        </thead>
        <tbody>
          <tr><td><strong>💬 Доска АДК (AAC)</strong></td><td>~420 слов на 5 уровнях в 14 категориях, 38 встроенных векторных символов SVG, собственные фото и голос родителей. Постоянная строка из 6 базовых слов (<em>да, нет, хочу, ещё, помоги, конец</em>) и лента составления предложений.</td></tr>
          <tr><td><strong>🔤 Слоговая дорожка</strong></td><td>26 уроков в 5 этапах (гласные со схемой губ → звукоподражания → открытые слоги → слова → фразы) + конструктор своих уроков.</td></tr>
          <tr><td><strong>📖 Буквы и чтение (12 игр)</strong></td><td>Русский кириллический алфавит (33 буквы), английский и польский: знакомство с буквой, поиск буквы, заглавная и строчная, первая/последняя/пропущенная буква, поезд алфавита, гласная или согласная, сборка слов из слогов, глобальное чтение и составление предложений.</td></tr>
          <tr><td><strong>🧮 Математика и 9 методов мира</strong></td><td>5 уровней сложности и 10 режимов (счёт, сравнение <code>&gt; = &lt;</code>, дополнение, <code>+</code>, <code>−</code>, <code>×</code>, <code>÷</code>, интерактивная <strong>Мастерская Соробана</strong>, задачи-истории, путешествие по методам мира): <strong>Сингапур</strong> (рамка 10 и полоски CPA), <strong>Япония</strong> (счёты Соробан), <strong>Корея</strong> (счёт на пальцах Чисанбоп 0–99), <strong>Майя</strong> (точки и полоски по 5), <strong>Австрия</strong> (вычитание дополнением вверх «как сдача в магазине»), <strong>японские линии</strong>, <strong>сетка Джелозия</strong>, <strong>Древний Египет и Русь</strong> (удвоение) и <strong>Голландия</strong> (деление частями).</td></tr>
          <tr><td><strong>✍️ Письмо по контуру</strong></td><td>5 уровней графомоторики пальцем или мышью: широкие дорожки и узоры → цифры 0–9 → простые заглавные буквы → строчные буквы → слоги и короткие слова. Выход за линию не считается ошибкой; есть кнопка помощи в одно касание.</td></tr>
          <tr><td><strong>🕒 Часы и магазин</strong></td><td>5 уровней бытовых навыков: время суток, чтение и интерактивная установка стрелок часов, монеты и купюры, оплата покупок на прилавке и расчёт сдачи австрийским методом.</td></tr>
          <tr><td><strong>🧠 Ряды и логика</strong></td><td>Тренировка левого полушария слева направо: ритмы ABAB/AABB/ABC, категории <em>«Что здесь лишнее?»</em>, порядок из 3 шагов по времени и размеру, смысловые аналогии и <strong>Картиночное Судоку</strong> 2×2 / 3×3.</td></tr>
          <tr><td><strong>🎤 Голосовые игры и дыхание</strong></td><td>12 логопедических игр с микрофоном (длительность фонации, ритм слогов, высота голоса F0, <code>с-с-с</code> и <code>з-з-з</code>, контроль громкости, Попугай Эхо только в ОЗУ) + дыхательная игра <strong>🌙 Укладываем мишку спать</strong> и 4 тихих упражнения без микрофона.</td></tr>
          <tr><td><strong>👂 Понимание речи</strong></td><td><em>«Покажи, где…»</em> на карточках ребёнка с мягкой подсказкой и фонематические <em>Минимальные пары</em>.</td></tr>
          <tr><td><strong>📚 Социальные истории</strong></td><td>7 встроенных офлайн-историй (шум, чистка зубов, смена плана дня, ожидание очереди, парикмахер, врач, магазин) с вопросом на понимание + редактор собственных историй с фото и голосом родителей.</td></tr>
          <tr><td><strong>📋 План дня / Сначала–Потом</strong></td><td>Доска из 2 шагов (<em>Сначала урок ➜ Потом игра</em>) или расписание до 6 шагов с беззвучной цветной полоской таймера.</td></tr>
          <tr><td><strong>🏥 Кабинет ↔ Дом и печать A4</strong></td><td>Домашние задания <code>.voxa</code> без личных данных, авто-пакет из трудных слов, отчёты PDF/CSV с псевдонимизацией (<code>ID-001</code>), печать карточек АДК и <strong>Генератор рабочих листов PDF A4 (300 DPI)</strong> для занятий карандашом за столом.</td></tr>
          <tr><td><strong>🔘 Сканирование 1 кнопкой (Switch)</strong></td><td>Последовательная подсветка карточек (2,8 с / 1,8 с / 1,1 с) с выбором клавишей <code>Пробел</code> или <code>Enter</code> (внешняя кнопка-свитч USB/BT) без риска случайного закрытия сессии.</td></tr>
        </tbody>
      </table>
    </section>

    <section class="card" id="scenarios">
      <h2>5. Восемь практических сценариев использования</h2>
      <div class="scenario-grid">

        <div class="scenario">
          <h3>Сценарий 1: Первые слова дома — неговорящий малыш и старт АДК</h3>
          <ol>
            <li>Во вкладке <em>Ребёнок и профиль</em> выберите <strong>Уровень 1 (Первые слова)</strong> и оставьте на экране <strong>2 или 4 крупные карточки</strong>.</li>
            <li>Добавьте реальные фотографии любимой чашки, игрушки и членов семьи, запишите родной голос мамы или папы.</li>
            <li>Создайте <strong>Ярлык на Рабочем столе для ребёнка</strong>, чтобы доска открывалась сразу на весь экран.</li>
            <li><strong>Моделируйте речь без давления:</strong> Перед тем как дать воду, сами нажмите на экране <code>хочу</code> + <code>вода</code> и сразу дайте попить. Ребёнок быстро поймёт силу коммуникации!</li>
          </ol>
        </div>

        <div class="scenario">
          <h3>Сценарий 2: Ребёнок с РАС — предсказуемость, ритуалы и подготовка к переменам</h3>
          <ol>
            <li>Включите <strong>Постоянный ритуал сессии</strong> и используйте доску <strong>Сначала – Потом</strong> с беззвучным визуальным таймером.</li>
            <li>За день до похода к врачу, парикмахеру или в магазин прочитайте вместе соответствующую <strong>Социальную историю</strong> (или скопируйте её и вставьте реальные фотографии места).</li>
            <li>Кнопка <strong>🔁 Заново</strong> позволяет ребёнку самостоятельно перезапустить упражнение после случайной ошибки без штрафов в статистике.</li>
          </ol>
        </div>

        <div class="scenario calm">
          <h3>Сценарий 3: Эпилепсия, светочувствительность и сенсорная перегрузка (Профиль «Спокойный / нейро»)</h3>
          <ol>
            <li>Профиль <strong>Спокойный / нейро</strong> включает <strong>чёрно-бело-серую палитру</strong>, снижение яркости (70%), <strong>1 карточку на экране</strong>, полное отсутствие анимаций и блокирует микрофонные/дыхательные игры во избежание гипервентиляции.</li>
            <li>Перед занятием включите режим <em>Фокусировка / Не беспокоить</em> в Windows и задайте согласованный со специалистом <strong>Лимит времени сессии</strong> (например, 5 минут).</li>
            <li>По истечении времени или нажатии кнопки <strong>■ STOP</strong> открывается спокойный экран <strong>«Тишина»</strong> с 4 кнопками базовых потребностей (<em>Слишком громко, Хочу перерыв, Мне больно, Хочу к взрослому</em>).</li>
          </ol>
        </div>

        <div class="scenario">
          <h3>Сценарий 4: Алалия, афазия и задержка речевого развития</h3>
          <ol>
            <li>Используйте профиль <strong>Афазия</strong> (замедленный диктор 75–85%, высокий контраст, цветовой Ключ Фицджеральда).</li>
            <li>Проводите короткие ежедневные сессии по 10–12 минут: <em>Понимание речи / Минимальные пары</em> → <em>Слоговая дорожка</em> со схемой артикуляции → 2–3 минуты <em>Голосовых игр</em> (🎈 Шарик, 🐍 Змея и пчела, ✈️ Самолёт).</li>
            <li>Раз в неделю формируйте пакет повторения одной кнопкой <strong>🎯 Пакет из трудных слов…</strong>.</li>
          </ol>
        </div>

        <div class="scenario">
          <h3>Сценарий 5: Подготовка к школе — письмо по контуру, чтение, математика 9 культур, часы и логика</h3>
          <ol>
            <li>Переходите от широких узоров Уровня 1 к цифрам, буквам и словам в модуле <strong>Письмо по контуру</strong>, закрепляя чтение в 12 играх модуля <strong>Буквы и чтение</strong>.</li>
            <li>В <strong>Математике</strong> покажите ребёнку наглядные способы счёта: сингапурскую рамку 10, японские счёты <strong>Соробан</strong>, корейский пальцевый счёт <strong>Чисанбоп</strong> (до 99 на двух руках), пятёрки-полоски <strong>Майя</strong>, безошибочное <strong>австрийское вычитание вверх</strong> (как сдача в модуле <em>Часы и магазин</em>), японские линии и сетку Джелозия.</li>
            <li>Развивайте последовательное мышление в модуле <strong>Ряды и логика</strong> и <strong>Картиночном Судоку 3×3</strong>.</li>
          </ol>
        </div>

        <div class="scenario">
          <h3>Сценарий 6: ДЦП и двигательные нарушения — управление одной кнопкой (Switch Access)</h3>
          <ol>
            <li>Подключите внешнюю кнопку-свитч (отправляющую <code>Пробел</code> или <code>Enter</code>) и включите в профиле <strong>Сканирование 1 кнопкой</strong> в темпе <em>2,8 с</em>.</li>
            <li>Контрастная рамка плавно обходит активные карточки, пропуская кнопки PIN и <code>■ STOP</code>, чтобы ребёнок не закрыл занятие случайно.</li>
          </ol>
        </div>

        <div class="scenario">
          <h3>Сценарий 7: Связь «Кабинет ↔ Дом» и печатные рабочие листы A4 без экрана</h3>
          <ol>
            <li>Логопед отправляет родителям файл <code>.voxa</code> с заданиями на неделю (без персональных данных ребёнка), а родители присылают псевдонимизированный отчёт PDF/CSV (<code>ID-001</code>).</li>
            <li>Кнопка <strong>🖨 Создать рабочий лист A4 (PDF)…</strong> печатает чёткие листы 300 DPI для работы карандашом за столом (обводка букв и цифр, Соробан и Майя, часы и монеты, логические ряды).</li>
          </ol>
        </div>

        <div class="scenario">
          <h3>Сценарий 8: Многоязычная семья (RU / PL / EN / ZH), офлайн-кабинет и резервные копии</h3>
          <ol>
            <li>Скачайте голосовой модуль (~63 МБ) онлайн в один клик или перенесите готовый архив <code>voxa_lang_ru.zip</code> на флешке в кабинет без интернета (<em>Настройки → Установить модуль из файла .zip…</em>).</li>
            <li>Регулярно сохраняйте зашифрованную резервную копию AES-256 (<strong>💾 Создать резервную копию .zip</strong>).</li>
          </ol>
        </div>

      </div>
    </section>

    <section class="card" id="shortcuts">
      <h2>6. Горячие клавиши и параметры командной строки</h2>
      <table>
        <thead>
          <tr><th>Клавиши / Команда</th><th>Действие</th></tr>
        </thead>
        <tbody>
          <tr><td><code>Ctrl + Shift + Q</code></td><td>Окно ввода PIN-кода опекуна для выхода из Режима Ребёнка</td></tr>
          <tr><td><code>Esc</code> / <code>Alt + F4</code></td><td>Заблокированы в Режиме Ребёнка</td></tr>
          <tr><td><code>Пробел</code> / <code>Enter</code></td><td>Нажатие подсвеченной карточки в режиме Switch Access</td></tr>
          <tr><td><code>VoxaKids.exe --child="Имя"</code></td><td>Прямой запуск Режима Ребёнка для выбранного профиля</td></tr>
          <tr><td><code>VoxaKids.exe --portable</code></td><td>Портативный режим (все данные в папке <code>data\\</code> рядом с <code>.exe</code>)</td></tr>
          <tr><td><code>VoxaKids.exe --demo</code></td><td>Демонстрационный режим с 3 примерами профилей</td></tr>
        </tbody>
      </table>
    </section>

{FOOTER_COMMUNITY}
    <footer>
      <strong>Лицензия:</strong> {APP_BRAND} | {APP_NAME} — Source Available License (Free Home Use). Бесплатно для домашнего использования родителями и опекунами; использование логопедами, клиниками, школами и любое коммерческое применение требует письменного разрешения автора (<code>contact@aquariuscodex.com</code>). Полный текст в файлах <code>LICENSE</code> и <code>LICENCJA.txt</code>.
    </footer>
"""


# ==============================================================================
# 4. 简体中文 (zhinan_zh.html)
# ==============================================================================
BODY_ZH = f"""
    <div class="hero">
      <h1>家长、照护者与康复治疗师完整使用指南 · AC Uklara Kids</h1>
      <p class="lead">从零开始的图文操作说明与 8 大真实家庭及康复课堂应用场景——涵盖 AAC 辅助沟通、世界多元数学计算法、描红书写、社交故事与单键扫描。</p>
      <div class="badges">
        <span class="badge">100% 离线运行与隐私保护</span>
        <span class="badge">无错化教学（零错误提示音）</span>
        <span class="badge">5 种专业康复配置档案</span>
        <span class="badge">从小步子到大步子（1–5 级阶梯）</span>
        <span class="badge">符合 WCAG 2.3.1 防闪烁安全标准</span>
      </div>
    </div>

    <div class="callout warn">
      <strong>临床说明：</strong> AC Uklara Kids 用于辅助家庭日常沟通与康复机构课后巩固练习，不能替代医学诊断或专业言语治疗师、神经科医生的临床诊疗。
    </div>

    <nav class="toc">
      <h2>目录</h2>
      <ol>
        <li><a href="#start">首次启动、多语言语音模块与家长 PIN 码</a></li>
        <li><a href="#modes">安装版、U盘便携版（Portable）与演示模式（Demo）</a></li>
        <li><a href="#profiles">5 种康复档案与“了解孩子”引导问卷</a></li>
        <li><a href="#modules">全部 13 大功能模块详解</a></li>
        <li><a href="#scenarios">8 大典型应用场景实战指南</a></li>
        <li><a href="#shortcuts">快捷键、命令行参数与常见问题</a></li>
        <li><a href="#community">社区支持与许可协议</a></li>
      </ol>
    </nav>

    <section class="card" id="start">
      <h2>1. 首次启动、多语言模块与家长 PIN 码</h2>
      <ol>
        <li><strong>首次启动语言选择：</strong> 第一次运行 <code>VoxaKids.exe</code> 时会弹出欢迎窗口，可选择 <strong>Polski (PL)</strong>、<strong>English (EN)</strong>、<strong>Русский (RU)</strong> 或 <strong>中文 (ZH)</strong>。
          <ul>
            <li>选择<strong>中文</strong>后，整个软件界面、全部练习模块、社交故事以及约 420 张内置 AAC 沟通卡片会立即切换为中文。</li>
            <li>中文界面与练习已就绪，朗读使用 Windows 自带的中文语音（SAPI）。</li>
          </ul>
        </li>
        <li><strong>默认家长 PIN 码为 <code>1234</code>：</strong> 用于保护家长控制面板及退出全屏儿童模式。首次进入后请前往 <strong>设置 → 安全</strong> 修改 PIN 码，并生成保存<strong>一次性 PIN 恢复码</strong>（<code>VOXA-XXXX-XXXX</code>）。</li>
        <li><strong>创建孩子档案：</strong> 点击顶部 <strong>+ 添加孩子</strong>，完成 17 道“了解孩子”问卷，系统会自动匹配最温和安全的感官配置、语速与卡片数量，并附上每一项建议的原因。</li>
      </ol>
    </section>

    <section class="card" id="modes">
      <h2>2. 安装版、U盘便携版与演示模式</h2>
      <table>
        <thead>
          <tr><th>运行模式</th><th>启动方式</th><th>数据保存位置</th><th>适用场景</th></tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>标准安装版（默认）</strong></td>
            <td>运行 <code>AC_Uklara_Kids_v.…_Setup.exe</code> 安装后从桌面或开始菜单启动</td>
            <td><code>%LOCALAPPDATA%\\VoxaKids</code>（升级或重装软件绝不会删除孩子的照片、录音与训练记录）</td>
            <td>家庭日常电脑或 Windows 触屏平板</td>
          </tr>
          <tr>
            <td><strong>U盘便携版（Portable）</strong></td>
            <td>解压 <code>portable.zip</code>（主程序旁含 <code>portable.txt</code>）或加参数 <code>--portable</code></td>
            <td>主程序同级目录下的 <code>data\\</code> 文件夹</td>
            <td>随身携带孩子的专属沟通板往返于家庭、老人家中与幼儿园</td>
          </tr>
          <tr>
            <td><strong>顾问演示模式（Demo）</strong></td>
            <td>双击 <code>VoxaKids_Demo.bat</code> 或运行 <code>VoxaKids.exe --demo</code></td>
            <td>独立隔离的 <code>demo\\</code> 数据库（内置 3 个不同档案及 14 天历史记录）</td>
            <td>康复师教学演示、机构培训（完全不触碰真实家庭数据）</td>
          </tr>
        </tbody>
      </table>
    </section>

    <section class="card" id="profiles">
      <h2>3. 五种康复配置档案</h2>
      <table>
        <thead>
          <tr><th>档案名称</th><th>视觉与界面布局</th><th>语音节奏与感官保护</th></tr>
        </thead>
        <tbody>
          <tr><td><strong>自闭症谱系（ASD）</strong></td><td>低刺激柔和配色、每页 6 张卡片、固定核心词栏、固定开场与结束仪式</td><td>无动画、无突兀欢呼声——提供高度可预测性</td></tr>
          <tr><td><strong>发育性失语症</strong></td><td>高对比度、每页 6 张卡片、菲茨杰拉德词性颜色编码边框</td><td>放慢朗读语速（85%），字词间隔清晰</td></tr>
          <tr><td><strong>环境性语言迟缓</strong></td><td>温暖明亮配色、每页 8 张卡片、优先播放父母真实录音</td><td>亲切语音鼓励与温和星星奖励</td></tr>
          <tr><td><strong>平静 / 神经保护</strong></td><td>纯黑白灰配色、屏幕亮度调暗、每屏仅显示 <strong>1 张大卡片</strong></td><td>默认锁定麦克风发声与呼吸游戏（需神经科医生许可才可开启），零闪烁零动画</td></tr>
          <tr><td><strong>日常综合巩固</strong></td><td>完整色彩、每页 12 张卡片、全部学前与入学准备模块开放</td><td>标准节奏与完整互动反馈</td></tr>
        </tbody>
      </table>
    </section>

    <section class="card" id="modules">
      <h2>4. 全部 13 大功能模块一览</h2>
      <table>
        <thead>
          <tr><th>模块名称</th><th>核心功能与“从小步子到大步子”阶梯设计</th></tr>
        </thead>
        <tbody>
          <tr><td><strong>💬 AAC 辅助沟通板</strong></td><td>14 个分类、5 个等级约 420 个常用词，内置 38 个离线矢量 SVG 符号，支持拍摄真实物品照片与录制家人声音。顶部固定 6 个核心词（<em>是、不、我想要、还要、帮帮我、结束</em>）保障运动规划记忆，并配组句栏。</td></tr>
          <tr><td><strong>🔤 音节阶梯训练</strong></td><td>5 个阶段共 26 节循序渐进发音课（带口型示意图）及自定义课程与家长录音编辑器。</td></tr>
          <tr><td><strong>📖 字母与阅读（12种练习）</strong></td><td>字母认读、大小写配对、首尾及缺失字母、字母小火车顺序、音节拼词、整体认读词语与排词成句（中文模式下自动专注词语认读与句子排列，英文/波兰文/俄文支持完整字母训练）。</td></tr>
          <tr><td><strong>🧮 数学与 9 种世界计算法</strong></td><td>5 个难度级别与 10 种题型（数数、比大小 <code>&gt; = &lt;</code>、凑整、加减乘除、互动<strong>日式算盘工坊</strong>、数学故事、世界计算法之旅）。直观展示全球 9 种智慧计算文化：<strong>新加坡</strong>（凑十格与 CPA 条形图）、<strong>日本算盘 Soroban</strong>（上1下4）、<strong>韩国指算 Chisanbop</strong>（双手数 0–99）、<strong>玛雅记数</strong>（圆点=1、横杠=5、贝壳=0）、<strong>奥地利商店找零补数减法</strong>（无需退位借位！）、<strong>中日交叉画线乘法</strong>、<strong>格子乘法 Gelosia</strong>、<strong>古埃及倍增法</strong>及<strong>荷兰分块除法</strong>。</td></tr>
          <tr><td><strong>✍️ 描红与运笔书写</strong></td><td>5 级触屏/鼠标运笔练习：超宽基础线条 → 数字 0–9 → 简单大写字母 → 小写字母 → 音节与短词。画出轨道外绝不报错，支持一键辅助画笔。</td></tr>
          <tr><td><strong>🕒 时钟与小商店</strong></td><td>5 级生活自理技能：认识早/中/晚/夜、认读与亲手拨动模拟时钟、认识硬币与纸币、在柜台上凑出准确金额付款，以及用补数跳跃法计算找零。</td></tr>
          <tr><td><strong>🧠 序列与左脑逻辑</strong></td><td>从左到右序列思维训练（5级）：ABAB/AABB/ABC 规律推理、<em>找不同类</em>分类、3 步时间与大小排序、功能类比配对以及 2×2 / 3×3 <strong>图形数独</strong>。</td></tr>
          <tr><td><strong>🎤 语音生物反馈与呼吸</strong></td><td>12 款麦克风声音控制小游戏（训练发声时长、音节节奏、F0 音高起伏、清浊擦音、音量控制、仅存于内存的回声小鹦鹉）+ <strong>🌙 哄小熊入睡</strong>呼吸训练与 4 项无麦克风静心练习。</td></tr>
          <tr><td><strong>👂 语言理解与最小对立对</strong></td><td><em>“指一指哪里是……”</em>听觉理解练习（两次未点中温和发光提示）与语音最小对立对辨音。</td></tr>
          <tr><td><strong>📚 离线社交故事</strong></td><td>内置 7 篇分级社交故事（太吵时怎么办、一步步刷牙、日程改变、等待轮流、去理发店、看医生、超市购物），附可选理解问答，支持插入家庭实景照片与父母配音自建故事。</td></tr>
          <tr><td><strong>📋 每日计划 / 先–后板</strong></td><td>两步“先……后……”视觉提示板或最多 6 步日程表，配无声渐变计时条与一键启动练习。</td></tr>
          <tr><td><strong>🏥 机构 ↔ 家庭与 A4 打印</strong></td><td>不含任何孩子个人隐私的 <code>.voxa</code> 家庭作业包、一键错词复习包、可匿名化（<code>ID-001</code>）的 PDF/CSV 进度报告、AAC 塑封卡片排版打印，以及 <strong>300 DPI 无屏幕桌面 A4 练习纸生成器</strong>。</td></tr>
          <tr><td><strong>🔘 单键扫描（Switch Access）</strong></td><td>专为脑瘫或精细动作障碍儿童设计：按 2.8秒 / 1.8秒 / 1.1秒平稳高亮扫描按钮，按<code>空格</code>或<code>回车</code>（外接 USB/蓝牙单键开关）即可触发，自动跳过 PIN 退出键和紧急 STOP 键。</td></tr>
        </tbody>
      </table>
    </section>

    <section class="card" id="scenarios">
      <h2>5. 八大典型应用场景实战指南</h2>
      <div class="scenario-grid">

        <div class="scenario">
          <h3>场景 1：家庭沟通起步 —— 无口语幼儿的第一次 AAC 表达</h3>
          <ol>
            <li>在<em>孩子与档案</em>中选择<strong>第 1 级（最初的词汇）</strong>，将每屏卡片数设为 <strong>2 或 4 张</strong>。</li>
            <li>拍下孩子平时真正喝水的杯子、最喜欢的玩具和爸爸妈妈的照片绑定到卡片，并录下温柔的家人声音。</li>
            <li>点击生成<strong>该孩子的专属桌面快捷方式</strong>，双击即可直达全屏儿童沟通板。</li>
            <li><strong>无压力示范法：</strong> 递水前家长先在屏幕上轻点 <code>我想要</code> + <code>水</code>，并立刻把水杯递给孩子，让孩子在自然互动中体会“点击图片就能表达愿望”。</li>
          </ol>
        </div>

        <div class="scenario">
          <h3>场景 2：自闭症谱系（ASD）—— 建立秩序感、应对日程变化与新环境</h3>
          <ol>
            <li>开启<strong>固定课堂仪式</strong>与<strong>先–后视觉计划板</strong>（配无滴答声的静音色彩计时条）。</li>
            <li>去理发、看医生或去超市前一天，和孩子一起阅读对应的<strong>社交故事</strong>（可复制模板换上真实门店照片）。</li>
            <li>向孩子展示右下角的 <strong>🔁 重新开始</strong> 按钮：点错时孩子可随时自主重来，中途重来绝不会计入错误率。</li>
          </ol>
        </div>

        <div class="scenario calm">
          <h3>场景 3：癫痫、光敏感或易感官过载儿童（“平静 / 神经保护”档案）</h3>
          <ol>
            <li>启用<strong>平静 / 神经保护</strong>档案：界面自动切换为<strong>黑白灰低对比配色</strong>、调暗亮度（如 70%）、<strong>每屏仅 1 张大卡片</strong>、关闭全部动画，并锁定发声/深呼吸麦克风游戏以防止过度换气诱发发作。</li>
            <li>开始前开启 Windows 系统的<em>专注 / 勿扰模式</em>，并设定与医生商定的<strong>单次时长上限</strong>（如 5 分钟）。</li>
            <li>时间到达或家长点击左下角 <strong>■ STOP</strong> 时，立即进入静止的<strong>“安静休息”</strong>界面，提供 4 个基础需求按钮（<em>太吵了、我想休息、我不舒服、我要找大人</em>）。</li>
          </ol>
        </div>

        <div class="scenario">
          <h3>场景 4：发育性失语症与语言发育迟缓 —— 听觉理解与发音诱发</h3>
          <ol>
            <li>选用<strong>失语症档案</strong>（75%–85% 慢速清晰朗读 + 高对比度 + 词性颜色边框）。</li>
            <li>每日 10–12 分钟微练习：<em>语言理解 / 最小对立对</em> → <em>音节阶梯</em>看口型跟读 → 2–3 分钟<em>语音生物反馈游戏</em>（吹气球练长音、小蛇与蜜蜂练擦音、小飞机练声调起伏）。</li>
            <li>每周在<em>机构 ↔ 家庭</em>页面点击一键生成<strong>🎯 易错词复习包</strong>。</li>
          </ol>
        </div>

        <div class="scenario">
          <h3>场景 5：幼小衔接循序渐进 —— 运笔描红、多元文化数学、认钟表与逻辑</h3>
          <ol>
            <li><strong>运笔描红：</strong> 开启“超宽描红轨道”，从第 1 级直线波浪平稳过渡到数字 0–9、字母与短词。</li>
            <li><strong>世界数学智慧：</strong> 借助<strong>新加坡凑十格</strong>理解进位，在<strong>日式算盘工坊</strong>和<strong>玛雅五进制横杠圆点</strong>中建立“一眼识五”的数感，学会<strong>韩式双手 0–99 指算</strong>，并用<strong>奥地利向上补数法</strong>轻松解决退位减法与<strong>小商店找零</strong>；视觉型孩子还可用交叉画线法和格子法轻松做两位数乘法。</li>
            <li>配合<strong>序列与逻辑</strong>及 <strong>3×3 图形数独</strong>强化条理与推理能力。</li>
          </ol>
        </div>

        <div class="scenario">
          <h3>场景 6：脑瘫或肢体运动障碍 —— 单键开关扫描（Switch Access）</h3>
          <ol>
            <li>连接发送<code>空格</code>或<code>回车</code>信号的 USB/蓝牙康复单键开关，在孩子档案中将<strong>单键扫描</strong>设为<em>“非常慢 —— 每 2.8 秒”</em>。</li>
            <li>醒目外框会按从上到下、从左到右顺序循环高亮卡片，并自动避开 PIN 关闭键与紧急 STOP 键，确保孩子独立操作安全无忧。</li>
          </ol>
        </div>

        <div class="scenario">
          <h3>场景 7：康复机构 ↔ 家庭联动与无屏幕 A4 桌面练习纸</h3>
          <ol>
            <li>治疗师将一周的练习卡片、音节课、社交故事与计划打包为单个不含隐私信息的 <code>.voxa</code> 文件发给家长；家长复诊前勾选<em>匿名化姓名（ID-001）</em>导出 PDF/Excel 进度报告。</li>
            <li>点击 <strong>🖨 生成 A4 练习纸 (PDF)…</strong> 即可打印 300 DPI 高清纸质描红、十格阵、算盘与玛雅算术、时钟硬币与逻辑序列练习纸，让孩子离开屏幕用铅笔巩固。</li>
          </ol>
        </div>

        <div class="scenario">
          <h3>场景 8：多语言双语家庭（中 / 英 / 波 / 俄）、无网教室离线安装与加密备份</h3>
          <ol>
            <li>在有网时一键下载约 63 MB 离线语音模块，或用 U 盘将 <code>voxa_lang_zh.zip</code> 拷入无网康复室点击<strong>📦 从 .zip 文件安装模块…</strong>即可永久离线发声。</li>
            <li>每月在<em>设置</em>中创建一次 <strong>💾 AES-256 加密备份压缩包</strong>，妥善保护家庭照片与语音数据。</li>
          </ol>
        </div>

      </div>
    </section>

    <section class="card" id="shortcuts">
      <h2>6. 常用快捷键与启动参数</h2>
      <table>
        <thead>
          <tr><th>快捷键 / 命令</th><th>功能说明</th></tr>
        </thead>
        <tbody>
          <tr><td><code>Ctrl + Shift + Q</code></td><td>在儿童模式中呼出家长 PIN 码验证窗口</td></tr>
          <tr><td><code>Esc</code> / <code>Alt + F4</code></td><td>儿童模式下已屏蔽，防止误触退出</td></tr>
          <tr><td><code>空格 (Space)</code> / <code>回车 (Enter)</code></td><td>单键扫描（Switch Access）模式下触发当前高亮卡片</td></tr>
          <tr><td><code>VoxaKids.exe --child="姓名"</code></td><td>直接进入指定孩子的全屏儿童模式</td></tr>
          <tr><td><code>VoxaKids.exe --portable</code></td><td>便携模式（所有数据保存在程序旁的 <code>data\\</code> 目录）</td></tr>
          <tr><td><code>VoxaKids.exe --demo</code></td><td>启动独立隔离的顾问演示模式</td></tr>
        </tbody>
      </table>
    </section>

{FOOTER_COMMUNITY}
    <footer>
      <strong>许可协议：</strong> {APP_BRAND} | {APP_NAME} — Source Available License（家庭免费使用许可）。父母与家庭照护者在家庭内部免费使用；康复治疗师、诊所、学校、机构及任何商业用途须事先获得作者书面授权（<code>contact@aquariuscodex.com</code>）。完整条款见 <code>LICENSE</code> 与 <code>LICENCJA.txt</code>。
    </footer>
"""


# ==============================================================================
# 5. INDEX HUB (index.html)
# ==============================================================================
BODY_INDEX = f"""
    <div class="hero">
      <h1>Poradnik · User Guide · Руководство · 使用指南</h1>
      <p class="lead">Wybierz język poradnika · Choose your guide language · Выберите язык руководства · 请选择指南语言</p>
      <div class="badges">
        <span class="badge">{APP_BRAND} · {APP_NAME} v{APP_VERSION}</span>
        <span class="badge">100% Offline HTML</span>
        <span class="badge">PL · EN · RU · ZH</span>
      </div>
    </div>

    <div class="lang-cards">
      <a class="lang-card" href="poradnik_pl.html">
        <span class="flag">🇵🇱</span>
        <span class="title">Polski – Poradnik</span>
        <span class="sub">Pełna instrukcja obsługi wszystkich 13 modułów oraz 8 scenariuszy dla rodziców i terapeutów.</span>
      </a>
      <a class="lang-card" href="guide_en.html">
        <span class="flag">🇬🇧</span>
        <span class="title">English – User Guide</span>
        <span class="sub">Complete guide to all 13 modules and 8 practical home, school &amp; clinic scenarios.</span>
      </a>
      <a class="lang-card" href="rukovodstvo_ru.html">
        <span class="flag">🇷🇺</span>
        <span class="title">Русский – Руководство</span>
        <span class="sub">Полное описание всех 13 модулей и 8 практических сценариев для дома и логопеда.</span>
      </a>
      <a class="lang-card" href="zhinan_zh.html">
        <span class="flag">🇨🇳</span>
        <span class="title">中文 – 完整使用指南</span>
        <span class="sub">涵盖全部 13 大功能模块详解与 8 大家庭及康复机构实战应用场景。</span>
      </a>
    </div>

{FOOTER_COMMUNITY}
"""


PAGES = [
    ("index.html", "pl", "index", "Start / Language", BODY_INDEX),
    ("poradnik_pl.html", "pl", "pl", "Poradnik użytkownika i terapeuty", BODY_PL),
    ("guide_en.html", "en", "en", "User, Parent & Therapist Guide", BODY_EN),
    ("rukovodstvo_ru.html", "ru", "ru", "Руководство пользователя и специалиста", BODY_RU),
    ("zhinan_zh.html", "zh-CN", "zh", "家长与康复治疗师使用指南", BODY_ZH),
]


def build_all(target_dirs=None) -> list:
    if target_dirs is None:
        workspace = os.path.dirname(ROOT)
        target_dirs = [
            os.path.join(ROOT, "docks"),
            os.path.join(workspace, "docks"),
        ]
    written = []
    for d in target_dirs:
        os.makedirs(d, exist_ok=True)
        for fname, lang_attr, key, title, body in PAGES:
            full = os.path.join(d, fname)
            content = _page_shell(lang_attr, key, title, body)
            with open(full, "w", encoding="utf-8") as f:
                f.write(content)
            written.append(full)
    return written


if __name__ == "__main__":
    files = build_all()
    print(f"Wygenerowano {len(files)} plików HTML poradnika:")
    for p in files:
        print(" ", p)
