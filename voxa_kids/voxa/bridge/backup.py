"""Kopia zapasowa 1-klik: voxa.db + media → jeden plik .zip z datą w nazwie (opcjonalnie z hasłem).

Hasło: ZIP szyfrowany AES-256 (pakiet pyzipper); otworzysz go np. w 7-Zip lub WinRAR.
Uwaga: Eksplorator Windows nie otwiera ZIP-ów AES – to celowe, kopia zawiera dane dziecka.

Przywracanie nie podmienia bazy w trakcie pracy programu: kopia jest rozpakowywana do
``_przywracanie``, a zamiana następuje przy następnym starcie (``apply_pending_restore``).
Dotychczasowe dane trafiają do ``_przed_przywroceniem_<data>`` – nic nie ginie.
"""
import json
import os
import shutil
import sqlite3
import tempfile
import zipfile
from datetime import datetime
from ..i18n import tr

try:
    import pyzipper
except Exception:  # pakiet opcjonalny
    pyzipper = None

INCLUDE = ("media/photos", "media/recordings", "media/symbols")
PENDING = "_przywracanie"
MARKER = "przywroc_przy_starcie.json"
MAX_ENTRIES = 10_000
MAX_FILE = 250 * 1024 * 1024           # pojedynczy plik w kopii (np. duża baza SQLite)
MAX_TOTAL = 2 * 1024 * 1024 * 1024     # cała kopia po rozpakowaniu (ochrona przed zip-bombą)


class BackupError(Exception):
    pass


def password_supported() -> bool:
    return pyzipper is not None


def backup_name(now=None):
    return f"VoxaKids_kopia_{(now or datetime.now()):%Y-%m-%d_%H%M}.zip"


def create_backup(db, dest_path, password: str = None):
    """Tworzy kopię. Zwraca ścieżkę pliku."""
    if password and pyzipper is None:
        raise BackupError(tr("Kopia z hasłem wymaga pakietu pyzipper."))
    tmpdir = tempfile.mkdtemp(prefix="voxa_bak_")
    try:
        snap = os.path.join(tmpdir, "voxa.db")
        dst = sqlite3.connect(snap)
        try:
            db.conn.commit()
            db.conn.backup(dst)          # spójna migawka otwartej bazy
        finally:
            dst.close()
        part = dest_path + ".part"
        if password:
            zf = pyzipper.AESZipFile(part, "w", compression=zipfile.ZIP_DEFLATED, encryption=pyzipper.WZ_AES)
            zf.setpassword(password.encode("utf-8"))
        else:
            zf = zipfile.ZipFile(part, "w", zipfile.ZIP_DEFLATED)
        n = 0
        with zf:
            zf.write(snap, "voxa.db")
            for sub in INCLUDE:
                root = os.path.join(db.data_dir, *sub.split("/"))
                if not os.path.isdir(root):
                    continue
                for name in sorted(os.listdir(root)):
                    p = os.path.join(root, name)
                    if os.path.isfile(p) and not name.endswith(".part"):
                        zf.write(p, f"{sub}/{name}")
                        n += 1
            zf.writestr("kopia.json", json.dumps({"app": "Voxa Kids", "created": datetime.now().isoformat(
                timespec="seconds"), "files": n, "encrypted": bool(password)}, ensure_ascii=False))
        os.replace(part, dest_path)
        return dest_path
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def _open(path, password):
    try:
        if pyzipper is not None:
            zf = pyzipper.AESZipFile(path)
            if password:
                zf.setpassword(password.encode("utf-8"))
        else:
            zf = zipfile.ZipFile(path)
            if password:
                zf.setpassword(password.encode("utf-8"))
        return zf
    except (zipfile.BadZipFile, OSError) as e:
        raise BackupError(tr("To nie jest poprawny plik kopii zapasowej.")) from e


def is_encrypted(path) -> bool:
    try:
        with zipfile.ZipFile(path) as zf:
            return any(i.flag_bits & 0x1 for i in zf.infolist())
    except (zipfile.BadZipFile, OSError):
        return False


def _allowed(name: str) -> bool:
    """Tylko voxa.db i pliki bezpośrednio w znanych folderach media (bez ścieżek typu ../)."""
    if name == "voxa.db":
        return True
    folder, _, base = name.rpartition("/")
    return folder in INCLUDE and base not in ("", ".", "..") and "\\" not in base and ":" not in base


def _safe_target(stage: str, name: str) -> str:
    """Ścieżka docelowa wewnątrz ``stage`` albo BackupError (twarda ochrona przed Zip Slip).

    ``_allowed`` odrzuca nazwy spoza listy, ale to jest druga warstwa: nawet gdyby kiedyś
    zmieniła się lista dozwolonych katalogów, plik nigdy nie wyląduje POZA katalogiem
    przywracania (np. ``..\\..\\Windows`` czy ścieżka bezwzględna na innym dysku).
    """
    root = os.path.realpath(stage)
    target = os.path.realpath(os.path.join(stage, *name.split("/")))
    try:
        inside = os.path.commonpath([root, target]) == root
    except ValueError:            # różne dyski / napędy – z definicji poza katalogiem
        inside = False
    if not inside or target == root:
        raise BackupError(tr("Kopia zapasowa zawiera niedozwoloną ścieżkę pliku."))
    return target


def stage_restore(path, data_dir, password: str = None):
    """Sprawdza kopię i rozpakowuje ją do data_dir/_przywracanie. Zamiana nastąpi przy następnym starcie."""
    zf = _open(path, password)
    stage = os.path.join(data_dir, PENDING)
    try:
        infos = zf.infolist()
        if len(infos) > MAX_ENTRIES:
            raise BackupError(tr("Kopia zawiera za dużo plików."))
        if any(i.file_size > MAX_FILE for i in infos) or sum(i.file_size for i in infos) > MAX_TOTAL:
            raise BackupError(tr("Kopia jest za duża po rozpakowaniu."))
        names = [i.filename for i in infos]
        if "voxa.db" not in names:
            raise BackupError(tr("W pliku nie ma bazy voxa.db – to nie jest kopia AC Uklara Kids."))
        shutil.rmtree(stage, ignore_errors=True)
        os.makedirs(stage)
        total = 0
        for n in names:
            if _allowed(n):
                target = _safe_target(stage, n)
                os.makedirs(os.path.dirname(target), exist_ok=True)
                written = 0
                with zf.open(n) as src, open(target, "wb") as out:
                    while True:
                        chunk = src.read(65536)
                        if not chunk:
                            break
                        written += len(chunk)
                        total += len(chunk)
                        if written > MAX_FILE or total > MAX_TOTAL:
                            raise BackupError(tr("Kopia jest za duża po rozpakowaniu."))
                        out.write(chunk)
    except RuntimeError as e:   # złe hasło
        shutil.rmtree(stage, ignore_errors=True)
        raise BackupError(tr("Nieprawidłowe hasło do kopii zapasowej.") if "password" in str(e).lower() or
                          "Bad password" in str(e) else str(e)) from e
    except BackupError:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    finally:
        zf.close()
    try:
        con = sqlite3.connect(os.path.join(stage, "voxa.db"))
        ok = con.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        has = con.execute("SELECT count(*) FROM sqlite_master WHERE name='children'").fetchone()[0]
        con.close()
    except sqlite3.DatabaseError:
        ok, has = False, 0
    if not ok or not has:
        shutil.rmtree(stage, ignore_errors=True)
        raise BackupError(tr("Baza w kopii jest uszkodzona."))
    with open(os.path.join(data_dir, MARKER), "w", encoding="utf-8") as f:
        json.dump({"source": os.path.basename(path), "staged": datetime.now().isoformat(timespec="seconds")}, f)
    return stage


def apply_pending_restore(data_dir) -> str:
    """Wywoływane przy starcie, ZANIM otworzymy bazę. Zwraca folder ze starymi danymi albo ''."""
    marker = os.path.join(data_dir, MARKER)
    stage = os.path.join(data_dir, PENDING)
    if not (os.path.exists(marker) and os.path.exists(os.path.join(stage, "voxa.db"))):
        return ""
    old = os.path.join(data_dir, f"_przed_przywroceniem_{datetime.now():%Y-%m-%d_%H%M%S}")
    os.makedirs(old)
    for item in ("voxa.db", "voxa.db-wal", "voxa.db-shm", "media"):
        p = os.path.join(data_dir, item)
        if os.path.exists(p):
            shutil.move(p, os.path.join(old, item))
    shutil.move(os.path.join(stage, "voxa.db"), os.path.join(data_dir, "voxa.db"))
    if os.path.isdir(os.path.join(stage, "media")):
        shutil.move(os.path.join(stage, "media"), os.path.join(data_dir, "media"))
    for sub in INCLUDE:
        os.makedirs(os.path.join(data_dir, *sub.split("/")), exist_ok=True)
    shutil.rmtree(stage, ignore_errors=True)
    os.remove(marker)
    return old
