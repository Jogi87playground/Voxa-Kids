"""Ścieżki, tryb Portable/Instalacja i profile terapeutyczne.

Gdzie są dane dziecka (baza, zdjęcia, nagrania)?
  * Instalacja (domyślnie): %LOCALAPPDATA%\\VoxaKids  (na Linux/macOS: ~/.local/share/VoxaKids).
    Dzięki temu program działa też z C:\\Program Files, gdzie zwykły użytkownik nie ma prawa zapisu.
  * Portable (pendrive): folder ``data`` obok programu, gdy:
      - program uruchomiono z flagą ``--portable``, albo
      - obok VoxaKids.exe / main.py leży plik ``portable.txt``.
  * Zmienna środowiskowa ``VOXA_DATA_DIR`` wskazuje folder danych wprost (testy, zaawansowani).

Przy pierwszym uruchomieniu w trybie Instalacja dane z dawnego folderu ``data`` obok programu
(wersje do 0.3) są automatycznie KOPIOWANE do nowego miejsca. Oryginał zostaje nietknięty.

Głos lektora (model Piper) i paczka piktogramów dołączona do .exe są zasobami programu:
szukamy ich najpierw w folderze danych, potem w ``data`` obok programu.
"""
import os
import shutil
import sys

APP_DIR_NAME = "VoxaKids"
PORTABLE_MARKER = "portable.txt"

if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def bundled_dir(frozen: bool = False, meipass: str = None, base_dir: str = None) -> str:
    """Folder z zasobami DOŁĄCZONYMI DO PROGRAMU.

    W .exe (PyInstaller, contents_directory='_internal') to ``sys._MEIPASS``, w źródłach katalog
    projektu. Wyodrębnione do funkcji, żeby dało się przetestować oba warianty bez symulowania
    całego importu modułu z ustawionym ``sys.frozen``.
    """
    if frozen and meipass:
        return meipass
    return base_dir or BASE_DIR


def app_voices_dir(frozen: bool = False, meipass: str = None, base_dir: str = None,
                   app_data_dir: str = None) -> str:
    """Folder z dołączonym głosem lektora: ``_internal\\voices`` w .exe, ``data\\voices`` w źródłach."""
    if frozen:
        return os.path.join(bundled_dir(True, meipass, base_dir), "voices")
    return os.path.join(app_data_dir or APP_DATA_DIR, "voices")


# Folder z zasobami DOŁĄCZONYMI DO PROGRAMU (nie danymi dziecka).
# W .exe (PyInstaller, contents_directory='_internal') to sys._MEIPASS; w źródłach katalog projektu.
BUNDLED_DIR = bundled_dir(getattr(sys, "frozen", False), getattr(sys, "_MEIPASS", None), BASE_DIR)

ASSETS_DIR = os.path.join(BUNDLED_DIR, "assets")
ICON_PATH = os.path.join(ASSETS_DIR, "voxa.ico")

# folder „data” obok programu: dane w trybie Portable + (w starych wersjach) zasoby dołączone do .exe
APP_DATA_DIR = os.path.join(BASE_DIR, "data")


def user_data_root(environ=None, platform=None) -> str:
    """Domyślny folder danych użytkownika dla trybu Instalacja."""
    env = os.environ if environ is None else environ
    plat = sys.platform if platform is None else platform
    if plat.startswith("win"):
        base = env.get("LOCALAPPDATA") or os.path.join(env.get("USERPROFILE") or os.path.expanduser("~"),
                                                       "AppData", "Local")
        return os.path.join(base, APP_DIR_NAME)
    import posixpath  # ścieżki macOS/Linux zawsze z „/” (także gdy liczymy je na Windows, np. w testach)
    home = os.path.expanduser("~").replace("\\", "/")
    if plat == "darwin":
        return posixpath.join(home, "Library", "Application Support", APP_DIR_NAME)
    base = env.get("XDG_DATA_HOME") or posixpath.join(home, ".local", "share")
    return posixpath.join(base, APP_DIR_NAME)


def resolve_data_dir(argv=None, base_dir=None, environ=None, platform=None):
    """Zwraca (folder_danych, tryb), tryb: 'demo' | 'portable' | 'install' | 'env'."""
    argv = sys.argv if argv is None else argv
    base_dir = BASE_DIR if base_dir is None else base_dir
    env = os.environ if environ is None else environ
    if env.get("VOXA_DATA_DIR"):
        return os.path.abspath(env["VOXA_DATA_DIR"]), "env"
    if "--demo" in argv:
        if "--portable" in argv or os.path.exists(os.path.join(base_dir, PORTABLE_MARKER)):
            return os.path.join(base_dir, "data_demo"), "demo"
        return os.path.join(user_data_root(env, platform), "demo"), "demo"
    if "--portable" in argv or os.path.exists(os.path.join(base_dir, PORTABLE_MARKER)):
        return os.path.join(base_dir, "data"), "portable"
    return user_data_root(env, platform), "install"


# co przenosimy ze starego folderu data (cache TTS odtworzy się sam, głosy zostają przy programie)
MIGRATE_ITEMS = ("voxa.db", "media")


def migrate_legacy_data(legacy_dir: str, new_dir: str) -> bool:
    """Kopiuje dane z ``legacy_dir`` do ``new_dir``, jeśli w nowym miejscu nie ma jeszcze bazy.

    Kopia, nie przeniesienie: stary folder zostaje (np. dla wersji uruchamianej z pendrive'a).
    Zwraca True, gdy coś skopiowano.
    """
    if os.path.normcase(os.path.abspath(legacy_dir)) == os.path.normcase(os.path.abspath(new_dir)):
        return False
    src_db = os.path.join(legacy_dir, "voxa.db")
    if not os.path.exists(src_db) or os.path.exists(os.path.join(new_dir, "voxa.db")):
        return False
    os.makedirs(new_dir, exist_ok=True)
    tmp = os.path.join(new_dir, "voxa.db.part")
    import sqlite3
    # spójna kopia bazy (sqlite backup API), także gdy plik ma tryb WAL
    src = sqlite3.connect(src_db)
    dst = sqlite3.connect(tmp)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()
    media = os.path.join(legacy_dir, "media")
    if os.path.isdir(media):
        shutil.copytree(media, os.path.join(new_dir, "media"), dirs_exist_ok=True)
    os.replace(tmp, os.path.join(new_dir, "voxa.db"))
    with open(os.path.join(new_dir, "PRZENIESIONO_Z.txt"), "w", encoding="utf-8") as f:
        f.write(f"Dane skopiowano automatycznie z:\n{legacy_dir}\n"
                "Stary folder nie został zmieniony. Możesz go usunąć, gdy upewnisz się, "
                "że wszystko działa.\n")
    return True


DATA_DIR, DATA_MODE = resolve_data_dir()
IS_DEMO = DATA_MODE == "demo"
MIGRATED_FROM = None
if DATA_MODE == "install":
    try:
        if migrate_legacy_data(APP_DATA_DIR, DATA_DIR):
            MIGRATED_FROM = APP_DATA_DIR
    except Exception as _e:  # migracja nie może zablokować startu
        print("[voxa] migracja danych nie powiodła się:", _e, file=sys.stderr)

DB_PATH = os.path.join(DATA_DIR, "voxa.db")
MEDIA_DIR = os.path.join(DATA_DIR, "media")          # zdjęcia i nagrania opiekuna
PHOTOS_DIR = os.path.join(MEDIA_DIR, "photos")
RECORDINGS_DIR = os.path.join(MEDIA_DIR, "recordings")
TTS_CACHE_DIR = os.path.join(DATA_DIR, "cache", "tts")
BACKUP_DIR = os.path.join(DATA_DIR, "kopie")
VOICES_DIR = os.path.join(DATA_DIR, "voices")
# Głos lektora jest ZASOBEK programu: w .exe leży w _internal\voices, w źródłach w data\voices.
# Fallback na stare rozmieszczenie (APP_DATA_DIR\voices) zachowuje zgodność z wgranymi pendrive'ami.
APP_VOICES_DIR = os.path.join(BUNDLED_DIR, "voices") if getattr(sys, "frozen", False) \
    else os.path.join(APP_DATA_DIR, "voices")
APP_VOICES_FALLBACK_DIR = os.path.join(APP_DATA_DIR, "voices")
VOICE_NAME = "pl_PL-gosia-medium.onnx"


def _first_existing(*paths):
    for p in paths:
        if os.path.exists(p):
            return p
    return paths[0]


DEFAULT_VOICE = _first_existing(
    os.path.join(VOICES_DIR, VOICE_NAME),
    os.path.join(APP_VOICES_DIR, VOICE_NAME),
    os.path.join(APP_VOICES_FALLBACK_DIR, VOICE_NAME),
)

for _d in (DATA_DIR, PHOTOS_DIR, RECORDINGS_DIR, TTS_CACHE_DIR, VOICES_DIR):
    os.makedirs(_d, exist_ok=True)


def data_location_text() -> str:
    from .i18n import tr   # import tutaj: i18n importuje ten moduł
    mode = {"demo": tr("Tryb DEMO (odizolowany folder przykładowy)"),
            "portable": tr("Portable (dane obok programu)"), "install": tr("Instalacja (dane w profilu użytkownika)"),
            "env": tr("Folder z VOXA_DATA_DIR")}[DATA_MODE]
    return f"{mode}: {DATA_DIR}"


TILE_CHOICES = [1, 2, 4, 6, 8, 12, 16]

# v0.6: długość sesji (min). 0 = bez limitu. Długość ustala rodzic z terapeutą, program jej nie narzuca.
SESSION_CHOICES = [0, 3, 5, 10, 15, 20]
DIM_MIN = 50   # najniższa jasność ekranu dziecka w % (suwak „Jasność”)

# Profile terapeutyczne = domyślne ustawienia jednego silnika.
# Klucze v0.6: grey (paleta szara), voice_games (gry głosowe dozwolone), ritual (stały rytuał sesji).
# Profil NIGDY nie ustawia długości sesji (decyzja rodzica i terapeuty) i nigdy nie odblokowuje
# gier głosowych, które ktoś świadomie zablokował (zob. Database.apply_profile).
PROFILES = {
    "asd": {
        "name": "Spektrum autyzmu (ASD)",
        "tiles": 4,
        "speech_rate": 1.0,      # 1.0 = normalnie, <1 wolniej
        "low_stim": True,        # stonowane barwy, zero animacji
        "high_contrast": False,
        "animations": False,
        "praise": False,         # brak głośnych pochwał – przewidywalność
        "grey": False, "voice_games": True, "ritual": True, "pace": "slow",
        "description": "Tryb Low-Stimulation, stonowane kolory, brak animacji, "
                       "przewidywalny układ. Tablica AAC (wymiana obrazkowa) z paskiem zdań, plan dnia.",
    },
    "afazja": {
        "name": "Afazja dziecięca (rozwojowa)",
        "tiles": 4,
        "speech_rate": 0.7,
        "low_stim": False,
        "high_contrast": True,
        "animations": True,
        "praise": True,
        "grey": False, "voice_games": True, "ritual": False, "pace": "slow",
        "description": "Zwolniona, wyraźna mowa lektora, czytelny kontrast. "
                       "Ścieżka sylabowa, rozumienie mowy i pary minimalne.",
    },
    "deprywacja": {
        "name": "Opóźnienie środowiskowe",
        "tiles": 6,
        "speech_rate": 0.9,
        "low_stim": False,
        "high_contrast": False,
        "animations": True,
        "praise": True,
        "grey": False, "voice_games": True, "ritual": False, "pace": "normal",
        "description": "Ciepłe, bogate kolory, ciepła pochwała po każdej próbie, "
                       "preferowany nagrany głos opiekuna zamiast lektora.",
    },
    "spokojny": {
        "name": "Spokojny / neuro (przebodźcowanie, padaczka)",
        "tiles": 1,
        "speech_rate": 0.85,
        "low_stim": True,
        "high_contrast": False,
        "animations": False,
        "praise": False,
        "grey": True, "voice_games": False, "ritual": True, "pace": "slow",
        "description": "Dla dziecka, któremu szkodzi nadmiar bodźców: padaczka, silne pobudzenie, "
                       "przebodźcowanie mediami. Szare barwy, jedna karta na ekranie, bez animacji i pochwał, "
                       "wolny lektor albo głos mamy, ten sam rytuał w każdej sesji. Ćwiczenia uspokajające "
                       "(usypianie misia) są zawsze dostępne. Gry głosowe (biofeedback) są wyłączone. "
                       "Długość sesji ustala rodzic z terapeutą.",
    },
    # v1.0: dziecko bez trudności z wywiadu, które chce po prostu poćwiczyć (profilaktyka, rozwój)
    "wspomagajacy": {
        "name": "Bez trudności – ćwiczenia wspomagające",
        "tiles": 6,
        "speech_rate": 1.0,
        "low_stim": False,
        "high_contrast": False,
        "animations": True,
        "praise": True,
        "grey": False, "voice_games": True, "ritual": False, "pace": "normal",
        "description": "Dla dziecka, u którego wywiad nie wskazuje trudności, a które chce ćwiczyć: "
                       "wymowa i sylaby, oddech i głos, słuch fonemowy (pary minimalne), litery i czytanie. "
                       "Pełny zestaw ćwiczeń, zwykłe tempo, pochwały. To nie jest diagnoza: gdy coś niepokoi, "
                       "warto skonsultować się z logopedą.",
    },
}

# v1.0: tempo ćwiczeń. Dziecko łatwo pobudzone – wolniej (czas na wsłuchanie się i wyciszenie),
# dziecko bardzo spokojne, wycofane – szybciej (żeby je ożywić). „auto” = tempo z profilu.
#   pre_ms  – cisza przed kluczową częścią polecenia (np. „Znajdź literę …” [pauza] „A”)
#   post_ms – pauza po tym, jak lektor SKOŃCZY czytać dobrą odpowiedź, zanim przyjdzie następna
PACES = {
    "slow": {"name": "wolne (dziecko łatwo się pobudza)", "pre_ms": 1400, "post_ms": 1200},
    "normal": {"name": "zwykłe", "pre_ms": 900, "post_ms": 500},
    "fast": {"name": "szybsze (dziecko bardzo spokojne, trzeba je ożywić)", "pre_ms": 450, "post_ms": 250},
}
PACE_CHOICES = ["auto", "slow", "normal", "fast"]

THERAPY_NOTE = ("AC Uklara Kids uzupełnia terapię, nie zastępuje jej. Najlepsze efekty daje praca w ciszy, "
                "w jednym pokoju, z jedną osobą. Dużo szybkich bajek i gier na ekranie może osłabiać skupienie "
                "i utrudniać ćwiczenia, dlatego warto ograniczyć je do krótkiej, spokojnej bajki dziennie "
                "(na przykład Miś Uszatek, Reksio, Krecik). O tym, czy dziecko z padaczką może korzystać z gier "
                "głosowych i jak długo ćwiczyć, decyduje lekarz prowadzący i terapeuta.")

# Palety kolorów dla Trybu Dziecka
PALETTE_NORMAL = {
    "bg": "#FFF8EC", "tile": "#FFFFFF", "tile_border": "#F2B84B",
    "text": "#3A2E1F", "bar": "#FDE7C2", "accent": "#F28C38",
    "cats": ["#FFD6A5", "#CAFFBF", "#9BF6FF", "#BDB2FF", "#FFC6FF", "#FDFFB6", "#A0C4FF"],
}
PALETTE_LOWSTIM = {
    "bg": "#EEF0EE", "tile": "#F8F8F6", "tile_border": "#B9C2BC",
    "text": "#37403A", "bar": "#E2E6E2", "accent": "#7D9483",
    "cats": ["#DDE3DE"] * 7,
}
# v0.6: paleta szara (czarno-biało-szara, zero kolorów kategorii) – najmniej bodźców wzrokowych
PALETTE_GREY = {
    "bg": "#E6E6E6", "tile": "#F4F4F4", "tile_border": "#A8A8A8",
    "text": "#2E2E2E", "bar": "#DADADA", "accent": "#6E6E6E",
    "cats": ["#DCDCDC"] * 7,
    "grey_images": True,     # piktogramy, emoji i zdjęcia czarno-białe
}
PALETTE_CONTRAST = {
    "bg": "#FFFFFF", "tile": "#FFFFFF", "tile_border": "#000000",
    "text": "#000000", "bar": "#FFF3B0", "accent": "#0047AB",
    "cats": ["#FFE066", "#9EE493", "#7FD1FF", "#FFB3C1", "#D0B3FF", "#FFD199", "#B8F2E6"],
}


def _dim_hex(col: str, factor: float) -> str:
    """Przyciemnia kolor #RRGGBB (factor 1.0 = bez zmian)."""
    c = col.lstrip("#")
    r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
    return "#{:02X}{:02X}{:02X}".format(*(max(0, min(255, round(v * factor))) for v in (r, g, b)))


def is_low_stim(child: dict) -> bool:
    """Spokojna wersja gier i ekranów: Low-Stimulation albo paleta szara."""
    return bool((child or {}).get("low_stim") or (child or {}).get("grey"))


def pace_of(child: dict) -> str:
    """Klucz tempa ćwiczeń dziecka: ustawiony ręcznie albo (auto) z profilu."""
    c = child or {}
    v = c.get("pace") or "auto"
    if v in PACES:
        return v
    return PROFILES.get(c.get("profile"), {}).get("pace") or ("slow" if is_low_stim(c) else "normal")


def pace_params(child: dict) -> dict:
    return PACES[pace_of(child)]


def voice_games_allowed(child: dict) -> bool:
    """False, gdy rodzic/terapeuta zablokował gry głosowe i mikrofon (np. zalecenie neurologa)."""
    v = (child or {}).get("voice_games", 1)
    return bool(1 if v is None else v)


# v1.1: ćwiczenia wyciszające. Nie używają mikrofonu, więc zalecenie neurologa (zakaz biofeedbacku)
# nie może odbierać dziecku jedynej dostępnej formy pracy. Klucze "calm_*" są zawsze dozwolone.
ALWAYS_ALLOWED = ("sleep",)
CALM_PREFIX = "calm_"


def is_calm_exercise(key) -> bool:
    """Czy ``key`` to ćwiczenie wyciszające (bez mikrofonu, dostępne przy każdej blokadzie)."""
    k = str(key or "")
    return k in ALWAYS_ALLOWED or k.startswith(CALM_PREFIX)


def game_allowed(child: dict, key: str) -> bool:
    """Czy wolno uruchomić grę ``key``. Ćwiczenia uspokajające („Usypianie misia”, klucz „calm_*”)
    są ZAWSZE dozwolone bez względu na profil dziecka. Pozostałe gry zależą od blokady w profilu."""
    if is_calm_exercise(key):
        return True
    return voice_games_allowed(child)


def palette_for(child: dict) -> dict:
    child = child or {}
    if child.get("high_contrast"):
        base = PALETTE_CONTRAST
    elif child.get("grey"):
        base = PALETTE_GREY
    elif child.get("low_stim"):
        base = PALETTE_LOWSTIM
    else:
        base = PALETTE_NORMAL
    dim = int(child.get("dim") or 100)
    if dim >= 100 or child.get("high_contrast"):
        return base
    f = max(DIM_MIN, dim) / 100
    out = dict(base)
    for k in ("bg", "tile", "bar", "tile_border"):
        out[k] = _dim_hex(base[k], f)
    out["cats"] = [_dim_hex(c, f) for c in base["cats"]]
    return out
