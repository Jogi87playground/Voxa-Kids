"""Modułowy system pakietów językowych i głosów lektora (PL wbudowany, EN/RU/ZH na żądanie).

Architektura „lekkiego rdzenia + modułów na żądanie”:
1. Główna aplikacja zawiera od razu pełny język polski (wraz z modelem głosu Piper
   ``pl_PL-gosia-medium.onnx``, ok. 63 MB) oraz lekkie słowniki tekstowe ``lang/{en,ru,zh}.json``
   (łącznie ~0,15 MB), dzięki czemu interfejs i wszystkie ćwiczenia działają w 4 językach natychmiast.
2. Ciężkie modele neuronowe głosu dla języków dodatkowych (EN, RU, ZH – po ok. 63 MB każdy,
   łącznie ~190 MB) NIE obciążają głównego instalatora: pobierają się na żądanie przy wyborze
   języka (albo w Ustawieniach) do ``DATA_DIR/voices/`` (``%LOCALAPPDATA%\\VoxaKids\\voices`` lub
   ``data\\voices`` w trybie Portable).
3. Źródła pobierania:
   - opcjonalny plik ``lang/sources.json`` obok ``VoxaKids.exe`` pozwala wskazać własny serwer
     (np. ``https://aquariuscodex.com/voxa-kids/packs/voxa_lang_{code}.zip``) zawierający zarówno
     zaktualizowany plik ``lang/{code}.json``, jak i głos ``.onnx``;
   - domyślnie (bez konfiguracji własnego serwera) program pobiera oficjalny model głosu Piper
     bezpośrednio z repozytorium HuggingFace ``rhasspy/piper-voices``;
   - w środowiskach bez internetu moduł można zainstalować jednym kliknięciem z pliku ``.zip``.
"""
import json
import os
import urllib.request
import zipfile

from . import i18n
from .config import BASE_DIR, DATA_DIR, DEFAULT_VOICE, VOICES_DIR
from .i18n import tr

PIPER_CDN_BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main"
MAX_MODULE_BYTES = 260 * 1024 * 1024   # bezpiecznik rozmiaru pobieranego modułu (260 MB)
CHUNK_SIZE = 64 * 1024

LANGUAGE_MODULES = {
    "pl": {
        "code": "pl",
        "flag": "🇵🇱",
        "native": "Polski",
        "subtitle": "Pakiet główny – wbudowany w aplikację (100% gotowy offline)",
        "voice": "pl_PL-gosia-medium",
        "bundled": True,
        "approx_mb": 63,
    },
    "en": {
        "code": "en",
        "flag": "🇬🇧",
        "native": "English",
        "subtitle": "Additional language module – UI ready, neural voice on demand (~63 MB)",
        "voice": "en_US-ljspeech-medium",
        "bundled": False,
        "approx_mb": 63,
    },
    "ru": {
        "code": "ru",
        "flag": "🇷🇺",
        "native": "Русский",
        "subtitle": "Дополнительный языковой модуль – интерфейс готов, голос по запросу (~63 МБ)",
        "voice": "ru_RU-denis-medium",
        "bundled": False,
        "approx_mb": 63,
    },
    "zh": {
        "code": "zh",
        "flag": "🇨🇳",
        "native": "中文",
        "subtitle": "附加语言模块 – 界面已就绪，使用 Windows 自带的中文语音",
        # Brak: głosy Piper zh_CN mają licencję nieznaną albo niekomercyjną, a jedyny wolny
        # (chaowen, CC0) wymaga dodatkowego modelu g2pW, którego program nie zawiera.
        "voice": "",
        "bundled": False,
        "approx_mb": 0,
    },
}


def has_piper_voice(code: str) -> bool:
    """Czy dla języka jest głos Piper z wolną licencją (inaczej czyta głos systemu Windows)."""
    return bool((LANGUAGE_MODULES.get(code) or i18n.lang_meta(code)).get("voice"))


class LangPackError(Exception):
    pass


def piper_voice_urls(voice_name: str) -> list:
    """Zwraca [(nazwa_pliku, url), ...] dla modelu Piper (.onnx oraz .onnx.json)."""
    parts = (voice_name or "").strip().split("-")
    if len(parts) != 3 or "_" not in parts[0]:
        raise LangPackError(f"Nieprawidłowa nazwa modelu Piper: {voice_name!r}")
    locale, speaker, quality = parts
    lang_short = locale.split("_", 1)[0]
    prefix = f"{PIPER_CDN_BASE}/{lang_short}/{locale}/{speaker}/{quality}/{voice_name}"
    return [
        (f"{voice_name}.onnx.json", f"{prefix}.onnx.json"),
        (f"{voice_name}.onnx", f"{prefix}.onnx"),
    ]


def server_sources(data_dir: str = None, base_dir: str = None) -> dict:
    """Wczytuje opcjonalny plik lang/sources.json z własnymi adresami serwerowymi paczek .zip."""
    dd = data_dir or DATA_DIR
    bd = base_dir or BASE_DIR
    for cand in (os.path.join(dd, "lang", "sources.json"), os.path.join(bd, "lang", "sources.json")):
        if os.path.isfile(cand):
            try:
                with open(cand, encoding="utf-8") as f:
                    d = json.load(f)
                if isinstance(d, dict):
                    return d
            except (OSError, ValueError):
                pass
    return {}


def is_voice_installed(code: str) -> bool:
    """Czy dla danego języka zainstalowany jest już lokalny model neuronowy Piper (.onnx)."""
    if code == "pl":
        return os.path.isfile(DEFAULT_VOICE)
    p = i18n.voice_path(code)
    return bool(p and os.path.isfile(p))


def resolve_voice_model(db, code: str) -> str:
    """Ścieżka modelu Piper dla języka ``code`` albo pusty napis (wtedy działa Windows SAPI w tym języku).

    Ważne: dla języków innych niż polski NIE podstawiamy polskiego głosu ``pl_PL-gosia-medium``,
    ponieważ czytałby obcy alfabet (np. cyrylicę lub znaki chińskie) z polską fonetyką.
    """
    code = (code or "pl").strip().lower()
    if code == "pl":
        custom = db.get_setting("voice_model") or ""
        return custom if os.path.isfile(custom) else DEFAULT_VOICE
    custom = db.get_setting(f"voice_model_{code}") or ""
    if custom and os.path.isfile(custom):
        return custom
    found = i18n.voice_path(code)
    return found if (found and os.path.isfile(found)) else ""


def _download_stream(url: str, dst_path: str, on_progress=None, cancel_check=None, opener=urllib.request.urlopen):
    """Pobiera pojedynczy plik strumieniowo z limitem rozmiaru i zapisem atomowym (.part)."""
    req = urllib.request.Request(url, headers={"User-Agent": "VoxaKids-LangModule/1.0"})
    tmp = dst_path + ".part"
    done = 0
    try:
        with opener(req, timeout=30) as resp:
            total = int(resp.headers.get("Content-Length") or 0)
            if total > MAX_MODULE_BYTES:
                raise LangPackError(tr("Plik modułu przekracza dopuszczalny rozmiar."))
            with open(tmp, "wb") as out:
                while True:
                    if cancel_check and cancel_check():
                        raise LangPackError(tr("Pobieranie anulowane przez użytkownika."))
                    chunk = resp.read(CHUNK_SIZE)
                    if not chunk:
                        break
                    done += len(chunk)
                    if done > MAX_MODULE_BYTES:
                        raise LangPackError(tr("Przekroczono limit rozmiaru pobieranego modułu."))
                    out.write(chunk)
                    if on_progress:
                        on_progress(done, total)
        if done < 200:
            raise LangPackError(tr("Pobrany plik jest niekompletny lub pusty."))
        os.replace(tmp, dst_path)
    except Exception:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
        raise


def download_language_module(code: str, voices_dir: str = None, data_dir: str = None,
                             on_progress=None, cancel_check=None, opener=urllib.request.urlopen) -> dict:
    """Pobiera moduł językowy dla kodu 'en' | 'ru' | 'zh'.

    1. Jeśli w ``lang/sources.json`` skonfigurowano URL paczki ``.zip`` własnego serwera
       (klucz ``packs[code]`` albo szablon ``pack_url_template``), pobiera i instaluje paczkę ``.zip``.
    2. W przeciwnym razie pobiera model głosu Piper (``.onnx.json`` + ``.onnx``) z oficjalnego CDN.
    """
    code = (code or "").strip().lower()
    if code not in LANGUAGE_MODULES or code == "pl" or not has_piper_voice(code):
        return {"code": code, "files": []}
    vdir = voices_dir or VOICES_DIR
    ddir = data_dir or DATA_DIR
    os.makedirs(vdir, exist_ok=True)

    sources = server_sources(ddir)
    pack_url = (sources.get("packs") or {}).get(code)
    if not pack_url and sources.get("pack_url_template"):
        pack_url = str(sources["pack_url_template"]).format(code=code)

    if pack_url:
        tmp_zip = os.path.join(vdir, f"_tmp_pack_{code}.zip")
        try:
            _download_stream(
                pack_url, tmp_zip,
                on_progress=lambda d, t: on_progress and on_progress(d, t, f"voxa_lang_{code}.zip"),
                cancel_check=cancel_check,
                opener=opener,
            )
            return install_offline_pack(tmp_zip, data_dir=ddir, voices_dir=vdir)
        finally:
            if os.path.exists(tmp_zip):
                try:
                    os.remove(tmp_zip)
                except OSError:
                    pass

    meta = i18n.lang_meta(code)
    voice_name = meta.get("voice") or LANGUAGE_MODULES[code]["voice"]
    files = piper_voice_urls(voice_name)
    saved = []
    for fname, url in files:
        dst = os.path.join(vdir, fname)
        if os.path.isfile(dst) and os.path.getsize(dst) > 500:
            saved.append(dst)
            continue
        _download_stream(
            url, dst,
            on_progress=lambda d, t, fn=fname: on_progress and on_progress(d, t, fn),
            cancel_check=cancel_check,
            opener=opener,
        )
        if fname.endswith(".json"):
            try:
                with open(dst, encoding="utf-8") as f:
                    json.load(f)
            except ValueError as e:
                os.remove(dst)
                raise LangPackError(tr("Pobrany plik konfiguracji głosu (.onnx.json) jest uszkodzony.")) from e
        saved.append(dst)
    return {"code": code, "voice": voice_name, "files": saved}


def install_offline_pack(zip_path: str, data_dir: str = None, voices_dir: str = None) -> dict:
    """Instaluje moduł językowy z lokalnego archiwum .zip (lang/<code>.json + voices/*.onnx*)."""
    ddir = data_dir or DATA_DIR
    vdir = voices_dir or os.path.join(ddir, "voices")
    ldir = os.path.join(ddir, "lang")
    os.makedirs(vdir, exist_ok=True)
    os.makedirs(ldir, exist_ok=True)

    try:
        zf = zipfile.ZipFile(zip_path)
    except (zipfile.BadZipFile, OSError) as e:
        raise LangPackError(tr("Wybrany plik nie jest poprawnym archiwum ZIP modułu językowego.")) from e

    installed = []
    total_written = 0
    try:
        infos = zf.infolist()
        if len(infos) > 25:
            raise LangPackError(tr("Archiwum zawiera zbyt wiele plików."))
        for info in infos:
            if info.is_dir():
                continue
            base = os.path.basename(info.filename.replace("\\", "/"))
            if not base or ".." in info.filename:
                continue
            if base.endswith(".onnx") or base.endswith(".onnx.json"):
                target_dir = vdir
            elif base in ("en.json", "ru.json", "zh.json", "de.json", "uk.json", "es.json", "fr.json"):
                target_dir = ldir
            else:
                continue
            if info.file_size > MAX_MODULE_BYTES:
                raise LangPackError(tr("Plik w paczce jest za duży."))
            dst = os.path.join(target_dir, base)
            tmp = dst + ".part"
            with zf.open(info) as src, open(tmp, "wb") as out:
                while True:
                    chunk = src.read(CHUNK_SIZE)
                    if not chunk:
                        break
                    total_written += len(chunk)
                    if total_written > MAX_MODULE_BYTES:
                        raise LangPackError(tr("Łączny rozmiar paczki przekracza dopuszczalny limit."))
                    out.write(chunk)
            if base.endswith(".json"):
                try:
                    with open(tmp, encoding="utf-8") as f:
                        json.load(f)
                except ValueError as e:
                    os.remove(tmp)
                    raise LangPackError(f"Uszkodzony plik JSON w paczce: {base}") from e
            os.replace(tmp, dst)
            installed.append(dst)
    finally:
        zf.close()

    if not installed:
        raise LangPackError(tr("W archiwum nie znaleziono plików językowych (.json) ani modelu głosu (.onnx)."))
    return {"files": installed}


def create_offline_pack(code: str, out_zip_path: str, voice_path: str = None) -> str:
    """Buduje gotową paczkę serwerową ZIP (lang/<code>.json + pobrany model głosu .onnx/.onnx.json)."""
    code = (code or "").strip().lower()
    lang_file = i18n.find_file(code)
    if not lang_file or not os.path.isfile(lang_file):
        raise LangPackError(f"Brak pliku tłumaczeń dla języka: {code}")
    vpath = voice_path or i18n.voice_path(code)
    os.makedirs(os.path.dirname(os.path.abspath(out_zip_path)), exist_ok=True)
    tmp = out_zip_path + ".part"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(lang_file, f"lang/{code}.json")
        if vpath and os.path.isfile(vpath):
            zf.write(vpath, f"voices/{os.path.basename(vpath)}")
            jpath = vpath + ".json"
            if os.path.isfile(jpath):
                zf.write(jpath, f"voices/{os.path.basename(jpath)}")
    os.replace(tmp, out_zip_path)
    return out_zip_path
