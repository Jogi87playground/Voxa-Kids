"""v0.9: wersje językowe.

Każdy język to osobny, mały plik JSON w folderze `lang/` obok programu (np. lang/en.json).
Plik można podmienić albo dodać nowy bez przebudowy programu. Pierwszeństwo ma folder
`lang/` w danych użytkownika (DATA_DIR/lang), potem folder programu.

Budowa pliku:
{
  "_meta": {"code": "en", "name": "English", "voice": "en_US-ljspeech-medium", "status": "..."},
  "ui": {"tekst po polsku": "translation", ...},           # teksty programu; klucz = tekst polski
  "content": {"alphabet": [...], "order": [...], "vowels": "...", "words": [...], "sentences": [...]}
}
Brakujące tłumaczenie = tekst polski (program nigdy nie pokaże pustego napisu).
"""
import json
import os

from .config import (
    APP_DATA_DIR,
    APP_VOICES_DIR,
    APP_VOICES_FALLBACK_DIR,
    BASE_DIR,
    BUNDLED_DIR,
    DATA_DIR,
    VOICES_DIR,
)

DEFAULT = "pl"
_state = {"code": DEFAULT, "ui": {}, "content": None, "meta": {"code": "pl", "name": "Polski"}}


def lang_dirs():
    """Kolejność wyszukiwania: nadpisania użytkownika (DATA_DIR) -> lang obok VoxaKids.exe ->
    zasoby _internal -> źródła projektu -> stare data obok programu.

    `lang/` leżące OBOK .exe jest celowo PRZED `data/lang/`: to tam podmienia się tłumaczenia
    przy wydaniu, a stare pliki w data/lang (pozostałe z poprzednich wersji) nie mogą ich
    przykryć. APP_DATA_DIR jest ostatni – tylko jako zapas dla instalacji bez własnego lang.
    """
    return [
        os.path.join(DATA_DIR, "lang"),
        os.path.join(BASE_DIR, "lang"),
        os.path.join(BUNDLED_DIR, "lang"),
        os.path.join(APP_DATA_DIR, "lang"),
    ]


def _read(path):
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None


def available():
    """{kod: nazwa} dla wszystkich znalezionych plików językowych (polski zawsze jest)."""
    out = {"pl": "Polski"}
    for d in reversed(lang_dirs()):
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            if fn.endswith(".json"):
                data = _read(os.path.join(d, fn))
                if data:
                    meta = data.get("_meta") or {}
                    out[fn[:-5]] = meta.get("name") or fn[:-5]
    return out


def find_file(code):
    for d in lang_dirs():
        p = os.path.join(d, f"{code}.json")
        if os.path.exists(p):
            return p
    return None


def set_language(code):
    """Wczytuje język. Nieznany albo uszkodzony plik = polski. Zwraca kod wczytanego języka."""
    _state.update(code=DEFAULT, ui={}, content=None, meta={"code": "pl", "name": "Polski"})
    if not code or code == DEFAULT:
        return DEFAULT
    p = find_file(code)
    data = _read(p) if p else None
    if not data:
        return DEFAULT
    _state.update(code=code, ui=data.get("ui") or {}, content=data.get("content"),
                  meta=data.get("_meta") or {"code": code})
    return code


def current():
    return _state["code"]


def meta():
    return dict(_state["meta"])


def tr(text, **fmt):
    """Tłumaczy tekst polski. Formatowanie {nazwa} działa po przetłumaczeniu."""
    out = _state["ui"].get(text) or text
    if fmt:
        try:
            out = out.format(**fmt)
        except (KeyError, IndexError, ValueError):
            out = text.format(**fmt)
    return out


def content():
    """Treści do „Liter i czytania” w bieżącym języku albo None (= polskie, wbudowane)."""
    return _state["content"]


def voice_path(code=None):
    """Ścieżka do głosu Piper podanego w pliku językowym (_meta.voice), jeśli jest pobrany; inaczej None."""
    m = _state["meta"] if code in (None, _state["code"]) else ((_read(find_file(code) or "") or {}).get("_meta") or {})
    name = m.get("voice")
    if not name:
        return None
    for d in (VOICES_DIR, APP_VOICES_DIR, APP_VOICES_FALLBACK_DIR):
        p = os.path.join(d, name + ".onnx")
        if os.path.exists(p):
            return p
    return None


def lang_meta(code):
    if code == DEFAULT:
        return {"code": "pl", "name": "Polski", "voice": "pl_PL-gosia-medium"}
    return (_read(find_file(code) or "") or {}).get("_meta") or {"code": code}
