"""Własna, w 100% offline'owa biblioteka symboli AAC (SVG / PNG / JPG / WebP).

Dwie warstwy bez żadnego połączenia z internetem:
  1. Wbudowany zestaw Aquarius Codex w ``assets/symbols/`` (pakowany do .exe).
  2. Własne paczki symboli użytkownika w ``DATA_DIR/media/symbols/`` (mają pierwszeństwo –
     plik o tej samej nazwie nadpisuje wbudowany symbol).

Ścieżki względne zapisywane w bazie (cards.image_path):
  * ``symbols/<plik>``        – wbudowany symbol (albo jego nadpisanie w media/symbols/)
  * ``media/symbols/<plik>``  – symbol dodany przez użytkownika z paczki
"""
import json
import os
import re
import shutil
import unicodedata
import zipfile

from .config import ASSETS_DIR, DATA_DIR
from .i18n import tr

BUILTIN_DIR = os.path.join(ASSETS_DIR, "symbols")
ALLOWED_EXT = (".svg", ".png", ".jpg", ".jpeg", ".webp", ".bmp")
_MAGIC = {
    "png": (b"\x89PNG",),
    "jpg": (b"\xff\xd8",),
    "jpeg": (b"\xff\xd8",),
    "webp": (b"RIFF",),
    "bmp": (b"BM",),
}
MAX_PACK_FILES = 2000
MAX_PACK_FILE = 10 * 1024 * 1024      # 10 MB pojedynczy symbol
MAX_PACK_TOTAL = 200 * 1024 * 1024    # 200 MB cała paczka

_PL_MAP = str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzACELNOSZZ")


class SymbolPackError(Exception):
    pass


def normalize_text(text: str) -> str:
    """Normalizuje tekst do wyszukiwania bez polskich znaków i wielkości liter."""
    s = (text or "").translate(_PL_MAP).casefold().strip()
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s)


def user_dir(data_dir: str = None) -> str:
    return os.path.join(data_dir or DATA_DIR, "media", "symbols")


def is_symbol_file(filename: str) -> bool:
    return filename.lower().endswith(ALLOWED_EXT)


def _valid_bytes(ext: str, data: bytes) -> bool:
    if not data:
        return False
    if ext == "svg":
        head = data[:512].lstrip()
        return b"<svg" in head.lower() or head.startswith(b"<?xml")
    return any(data.startswith(m) for m in _MAGIC.get(ext, ()))


def _safe_filename(name: str) -> str | None:
    base = os.path.basename(name.replace("\\", "/")).strip()
    if not base or base in (".", "..") or not is_symbol_file(base):
        return None
    stem, ext = os.path.splitext(base)
    stem = re.sub(r"[^0-9a-zA-ZąćęłńóśźżĄĆĘŁŃÓŚŹŻ_\- ]+", "_", stem).strip()
    if not stem:
        return None
    return stem[:80] + ext.lower()


def resolve(rel_path: str, data_dir: str = None) -> str | None:
    """Zamienia ścieżkę ``symbols/<plik>`` lub ``media/symbols/<plik>`` na pełną ścieżkę na dysku."""
    if not rel_path:
        return None
    norm = rel_path.replace("\\", "/").lstrip("./")
    if ".." in norm.split("/"):
        return None
    udir = user_dir(data_dir)
    if norm.startswith("symbols/"):
        fn = norm[len("symbols/"):]
        if "/" in fn:
            return None
        for root in (udir, BUILTIN_DIR):
            p = os.path.join(root, fn)
            if os.path.isfile(p):
                return p
        return None
    if norm.startswith("media/symbols/"):
        fn = norm[len("media/symbols/"):]
        if "/" in fn:
            return None
        p = os.path.join(udir, fn)
        return p if os.path.isfile(p) else None
    return None


def _load_index(folder: str) -> dict:
    idx_path = os.path.join(folder, "index.json")
    if not os.path.isfile(idx_path):
        return {}
    try:
        raw = json.loads(open(idx_path, encoding="utf-8").read())
    except (OSError, ValueError):
        return {}
    out = {}
    if isinstance(raw, list):
        for item in raw:
            if isinstance(item, dict) and item.get("file"):
                out[item["file"]] = item
    return out


def list_all(data_dir: str = None) -> list[dict]:
    """Zwraca listę wszystkich dostępnych symboli (wbudowane + własna paczka użytkownika)."""
    entries = {}
    # 1. Wbudowane symbole Aquarius Codex
    if os.path.isdir(BUILTIN_DIR):
        idx = _load_index(BUILTIN_DIR)
        for fn in sorted(os.listdir(BUILTIN_DIR)):
            if not is_symbol_file(fn):
                continue
            meta = idx.get(fn) or {}
            stem = os.path.splitext(fn)[0].replace("_", " ").replace("-", " ")
            label = meta.get("label") or stem
            kws = list(meta.get("keywords") or [label])
            entries[fn] = {
                "id": meta.get("id") or os.path.splitext(fn)[0],
                "file": fn,
                "label": label,
                "category": meta.get("category") or "",
                "keywords": kws,
                "source": "builtin",
                "rel": "symbols/" + fn,
                "path": os.path.join(BUILTIN_DIR, fn),
            }
    # 2. Własne symbole użytkownika (mogą nadpisywać wbudowane)
    udir = user_dir(data_dir)
    if os.path.isdir(udir):
        idx = _load_index(udir)
        for fn in sorted(os.listdir(udir)):
            if not is_symbol_file(fn):
                continue
            meta = idx.get(fn) or {}
            prev = entries.get(fn) or {}
            stem = os.path.splitext(fn)[0].replace("_", " ").replace("-", " ")
            label = meta.get("label") or prev.get("label") or stem
            kws = list(meta.get("keywords") or prev.get("keywords") or [label])
            entries[fn] = {
                "id": meta.get("id") or prev.get("id") or os.path.splitext(fn)[0],
                "file": fn,
                "label": label,
                "category": meta.get("category") or prev.get("category") or "Własne",
                "keywords": kws,
                "source": "user",
                "rel": prev.get("rel") if fn in entries else ("media/symbols/" + fn),
                "path": os.path.join(udir, fn),
            }
    return sorted(entries.values(), key=lambda e: (e["source"] != "user", normalize_text(e["label"])))


def search(term: str = "", category: str = None, limit: int = 80, data_dir: str = None) -> list[dict]:
    """Natychmiastowe wyszukiwanie offline po etykiecie i słowach kluczowych."""
    items = list_all(data_dir)
    if category:
        items = [it for it in items if it.get("category") == category]
    q = normalize_text(term)
    if not q:
        return items[:limit]
    scored = []
    for it in items:
        lbl = normalize_text(it["label"])
        kws = [normalize_text(k) for k in it.get("keywords", [])]
        if lbl == q or q in kws:
            score = 0
        elif lbl.startswith(q) or any(k.startswith(q) for k in kws):
            score = 1
        elif q in lbl or any(q in k for k in kws):
            score = 2
        else:
            continue
        scored.append((score, lbl, it))
    scored.sort(key=lambda x: (x[0], x[1]))
    return [it for _, _, it in scored[:limit]]


def find_best(label: str, data_dir: str = None) -> str | None:
    """Zwraca ścieżkę względną najlepszego symbolu dla dokładnego słowa albo None."""
    q = normalize_text((label or "").strip("?!. "))
    if not q:
        return None
    for it in list_all(data_dir):
        if normalize_text(it["label"]) == q:
            return it["rel"]
    return None


def import_pack(src_path: str, data_dir: str = None) -> dict:
    """Importuje własną paczkę symboli (.zip albo folder) do DATA_DIR/media/symbols/."""
    udir = user_dir(data_dir)
    os.makedirs(udir, exist_ok=True)
    added = 0
    skipped = 0
    if os.path.isdir(src_path):
        total = 0
        count = 0
        for name in sorted(os.listdir(src_path)):
            p = os.path.join(src_path, name)
            if not os.path.isfile(p):
                continue
            if name == "index.json":
                try:
                    raw = json.loads(open(p, encoding="utf-8").read())
                    if isinstance(raw, list):
                        _merge_user_index(udir, raw)
                except (OSError, ValueError):
                    pass
                continue
            safe = _safe_filename(name)
            if not safe:
                skipped += 1
                continue
            count += 1
            if count > MAX_PACK_FILES:
                raise SymbolPackError(tr("Paczka symboli zawiera za dużo plików."))
            sz = os.path.getsize(p)
            if sz > MAX_PACK_FILE or total + sz > MAX_PACK_TOTAL:
                raise SymbolPackError(tr("Paczka symboli jest za duża."))
            data = open(p, "rb").read()
            ext = os.path.splitext(safe)[1].lstrip(".")
            if not _valid_bytes(ext, data):
                skipped += 1
                continue
            total += len(data)
            dst = os.path.join(udir, safe)
            with open(dst + ".part", "wb") as f:
                f.write(data)
            os.replace(dst + ".part", dst)
            added += 1
        return {"added": added, "skipped": skipped}

    # archiwum .zip
    try:
        zf = zipfile.ZipFile(src_path)
    except (zipfile.BadZipFile, OSError) as e:
        raise SymbolPackError(tr("To nie jest poprawny plik ZIP z symbolami.")) from e
    try:
        infos = zf.infolist()
        if len(infos) > MAX_PACK_FILES:
            raise SymbolPackError(tr("Paczka symboli zawiera za dużo plików."))
        if any(i.file_size > MAX_PACK_FILE for i in infos) or sum(i.file_size for i in infos) > MAX_PACK_TOTAL:
            raise SymbolPackError(tr("Paczka symboli jest za duża."))
        total = 0
        for info in infos:
            if info.is_dir():
                continue
            base = os.path.basename(info.filename.replace("\\", "/"))
            if base == "index.json":
                with zf.open(info) as src:
                    raw_b = src.read(MAX_PACK_FILE + 1)
                if len(raw_b) <= MAX_PACK_FILE:
                    try:
                        raw = json.loads(raw_b.decode("utf-8"))
                        if isinstance(raw, list):
                            _merge_user_index(udir, raw)
                    except ValueError:
                        pass
                continue
            safe = _safe_filename(base)
            if not safe:
                skipped += 1
                continue
            with zf.open(info) as src:
                data = src.read(MAX_PACK_FILE + 1)
            if len(data) > MAX_PACK_FILE or total + len(data) > MAX_PACK_TOTAL:
                raise SymbolPackError(tr("Paczka symboli jest za duża."))
            ext = os.path.splitext(safe)[1].lstrip(".")
            if not _valid_bytes(ext, data):
                skipped += 1
                continue
            total += len(data)
            dst = os.path.join(udir, safe)
            with open(dst + ".part", "wb") as f:
                f.write(data)
            os.replace(dst + ".part", dst)
            added += 1
    finally:
        zf.close()
    return {"added": added, "skipped": skipped}


def _merge_user_index(udir: str, new_items: list):
    existing = _load_index(udir)
    for item in new_items:
        if isinstance(item, dict) and item.get("file"):
            safe = _safe_filename(item["file"])
            if safe:
                existing[safe] = {
                    "id": str(item.get("id") or os.path.splitext(safe)[0])[:60],
                    "file": safe,
                    "label": str(item.get("label") or os.path.splitext(safe)[0])[:80],
                    "category": str(item.get("category") or "Własne")[:60],
                    "keywords": [str(k)[:40] for k in (item.get("keywords") or [])[:12]],
                }
    dst = os.path.join(udir, "index.json")
    with open(dst + ".part", "w", encoding="utf-8") as f:
        json.dump(list(existing.values()), f, ensure_ascii=False, indent=1)
    os.replace(dst + ".part", dst)


# ---------- renderowanie SVG i rastrów dla Qt ----------
def load_image(path: str, size: int = 512):
    """Wczytuje obrazek (SVG wektorowo przez QSvgRenderer albo raster przez QImage)."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QImage, QPainter
    if not path or not os.path.isfile(path):
        return None
    if path.lower().endswith(".svg"):
        from PySide6.QtSvg import QSvgRenderer
        r = QSvgRenderer(path)
        if not r.isValid():
            return None
        img = QImage(size, size, QImage.Format_ARGB32_Premultiplied)
        img.fill(Qt.transparent)
        p = QPainter(img)
        r.render(p)
        p.end()
        return img
    img = QImage(path)
    return None if img.isNull() else img


def load_pixmap(path: str, size: int = 256, grey: bool = False):
    """Zwraca QPixmap dla pliku SVG/PNG/JPG (opcjonalnie w skali szarości)."""
    from PySide6.QtGui import QImage, QPixmap
    img = load_image(path, size=size)
    if img is None:
        return None
    if grey:
        argb = img.convertToFormat(QImage.Format_ARGB32)
        g = argb.convertToFormat(QImage.Format_Grayscale8).convertToFormat(QImage.Format_ARGB32)
        g.setAlphaChannel(argb.convertToFormat(QImage.Format_Alpha8))
        return QPixmap.fromImage(g)
    return QPixmap.fromImage(img)
