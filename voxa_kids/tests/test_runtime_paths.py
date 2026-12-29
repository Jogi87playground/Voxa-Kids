"""Audyt uruchomienia: ścieżki zasobów runtime, parametr --child i bezpieczeństwo rozpakowywania.

Trzy grupy regresji z audytu „runtime PyInstallera (_internal) vs dane użytkownika”:
  1. BUNDLED_DIR / APP_VOICES_DIR – w źródłach to katalog projektu, w .exe to sys._MEIPASS.
  2. --child – pusta baza dzieci i nieznany profil muszą dawać komunikat, nie crash.
  3. ZIP – ochrona przed Zip Slip i czyszczenie plików -wal/-shm przy przywracaniu kopii.
"""
import ast
import importlib.util
import json
import os
import re
import sqlite3
import zipfile

import pytest

from voxa import config
from voxa.bridge import backup


# ------------------------------------------------------------------ 1. ścieżki zasobów
def test_bundled_dir_in_sources_is_project_dir():
    """W źródłach (bez sys.frozen) zasoby leżą w katalogu projektu, nie w data\\."""
    assert config.bundled_dir(False, None, r"C:\app") == r"C:\app"
    assert config.BUNDLED_DIR == config.BASE_DIR


def test_bundled_dir_frozen_uses_meipass():
    """W .exe zasoby leżą w sys._MEIPASS (PyInstaller contents_directory='_internal')."""
    assert config.bundled_dir(True, r"C:\app\_internal", r"C:\app") == r"C:\app\_internal"


def test_bundled_dir_frozen_without_meipass_falls_back_to_base():
    """Gdyby _MEIPASS nie istnieje, nie budujemy ścieżki 'None' – zostaje BASE_DIR."""
    assert config.bundled_dir(True, None, r"C:\app") == r"C:\app"


def test_app_voices_dir_in_sources_is_data_voices():
    """W źródłach głos leży w data\\voices (tak jak dziś na pendrive'ach)."""
    assert config.app_voices_dir(False, None, r"C:\app", r"C:\app\data") == os.path.join(r"C:\app\data", "voices")


def test_app_voices_dir_frozen_is_internal_voices():
    """W .exe głos leży w _internal\\voices – NIE w data\\voices (tam są dane dziecka)."""
    got = config.app_voices_dir(True, r"C:\app\_internal", r"C:\app", r"C:\app\data")
    assert got == os.path.join(r"C:\app\_internal", "voices")
    assert "data" not in got.split(os.sep)


def test_module_level_voices_dirs_are_consistent():
    """Stałe modułu muszą się zgadzać z funkcjami (inaczej testy miną się z prawdą)."""
    import sys

    assert config.APP_VOICES_DIR == config.app_voices_dir(
        getattr(sys, "frozen", False), getattr(sys, "_MEIPASS", None),
        config.BASE_DIR, config.APP_DATA_DIR,
    )
    assert config.APP_VOICES_FALLBACK_DIR == os.path.join(config.APP_DATA_DIR, "voices")


def test_default_voice_is_absolute_and_known():
    """DEFAULT_VOICE zawsze wskazuje na konkretny plik .onnx (nawet gdy go nie ma – to ścieżka docelowa)."""
    assert config.DEFAULT_VOICE.endswith(config.VOICE_NAME)
    assert os.path.isabs(config.DEFAULT_VOICE)


def test_assets_dir_follows_bundled_dir():
    assert config.ASSETS_DIR == os.path.join(config.BUNDLED_DIR, "assets")


# ------------------------------------------------- 4. wersjonowanie .exe (version_info.txt)
def test_version_info_matches_app_version():
    """version_info.txt zasila Wlasciwosci .exe - musi sie zgadzac z voxa.APP_VERSION.

    Bez tego testu podbicie wersji w voxa/__init__.py mijaloby sie z celem: .exe dalej
    pokazywalby stara wersje w Wlasciwosciach -> Szczegoly.
    """
    from voxa import APP_NAME, APP_VERSION

    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "version_info.txt")
    assert os.path.isfile(path), "brak version_info.txt - .exe bedzie bez wersji w Wlasciwosciach"
    src = open(path, encoding="utf-8").read()

    # Struktura pliku (ostatnie wyrażenie = VSVersionInfo(...)) sprawdzamy zawsze – do tego
    # wystarczy parser AST. Eval z nazwami z modułu versioninfo wymaga jednak zainstalowanego
    # PyInstallera, a testy muszą przechodzić też w środowisku bez niego.
    tree = ast.parse(src, path)
    assert isinstance(tree.body[-1], ast.Expr), "version_info.txt should end with a VSVersionInfo(...) expression"

    if importlib.util.find_spec("PyInstaller") is not None:
        from PyInstaller.utils.win32.versioninfo import (FixedFileInfo, StringFileInfo, StringStruct,
                                                         StringTable, VarFileInfo, VarStruct, VSVersionInfo)

        ns = {"VSVersionInfo": VSVersionInfo, "FixedFileInfo": FixedFileInfo,
              "StringFileInfo": StringFileInfo, "StringTable": StringTable,
              "StringStruct": StringStruct, "VarFileInfo": VarFileInfo, "VarStruct": VarStruct}
        vi = eval(compile(ast.Expression(body=tree.body[-1].value), path, "eval"), ns)
        assert isinstance(vi, VSVersionInfo)

    # Teksty widoczne w Wlasciwosciach -> Szczegoly
    assert f"StringStruct('FileVersion', '{APP_VERSION}')" in src
    assert f"StringStruct('ProductVersion', '{APP_VERSION}')" in src
    assert f"StringStruct('ProductName', '{APP_NAME}')" in src
    assert "StringStruct('OriginalFilename', 'VoxaKids.exe')" in src

    # Windows wymaga czterech liczb w filevers/prodvers
    for key in ("filevers", "prodvers"):
        line = next(ln for ln in src.splitlines() if ln.strip().startswith(key))
        nums = [int(x) for x in re.findall(r"\d+", line.split("(", 1)[1].split(")", 1)[0])]
        assert len(nums) == 4, f"{key} musi miec cztery liczby, jest {nums}"

    # ASCII-only: bootloader nie gwarantuje kodowania zasobu w EXE
    assert src.isascii(), "version_info.txt powinien byc w ASCII (bez polskich znakow diakrytycznych)"


def test_instance_server_name_depends_on_data_dir(tmp_path):
    """Nazwa gniazda QLocalServer musi być unikalna per katalog danych.

    Dzięki temu równoległe uruchomienia (--demo, --portable, druga kopia programu na dysku)
    nie blokują się nawzajem, a dwa katalogi dające ten sam hash po normalizacji (wielkość
    liter na Windows, „.” w ścieżce) dają JEDNO gniazdo – bez tego jedno okno nie wysunęłoby
    drugiego.
    """
    import main

    a = main._instance_server_name(str(tmp_path))
    assert a.startswith("AquariusCodex.VoxaKids.")
    assert len(a.rsplit(".", 1)[1]) == 16, "hash musi mieć 16 znaków (skrócony sha256)"

    # inny katalog danych -> inna nazwa (inaczej --demo zablokowałby Panel Opiekuna)
    assert main._instance_server_name(str(tmp_path / "podkatalog")) != a
    assert main._instance_server_name(str(tmp_path.parent / "obcy_katalog")) != a

    # ta sama lokalizacja zapisana różnośnie -> DOKŁADNIE ta sama nazwa
    assert main._instance_server_name(str(tmp_path).upper()) == a
    assert main._instance_server_name(os.path.join(str(tmp_path), ".")) == a
    assert main._instance_server_name(str(tmp_path) + os.sep) == a


# ------------------------------------------------------------------ 2. parametr --child
def _empty_children(db):
    """Database() przy tworzeniu bazy sam dodaje profil „Dziecko” (db.py), więc do testu pustej
    bazy trzeba go najpierw usunąć – inaczej test minąłby się z prawdą."""
    for c in list(db.list_children()):
        db.delete_child(c["id"])
    assert db.list_children() == []
    return db


def test_parse_child_arg_variants():
    import main

    assert main.parse_child_arg(["main.py"]) is main.NO_CHILD
    assert main.parse_child_arg(["main.py", "--child"]) is None
    assert main.parse_child_arg(["main.py", "--child=Ola"]) == "Ola"
    assert main.parse_child_arg(["main.py", "--child", "2"]) == "2"
    assert main.parse_child_arg(["main.py", "--child", "--portable"]) is None


def test_resolve_child_no_flag_touches_nothing(db):
    """Bez --child nie pytamy bazy o profile (nie budujemy listy dzieci)."""
    import main

    class Boom:
        def list_children(self):
            raise AssertionError("nie powinno pytać o dzieci bez --child")

    assert main.resolve_child(Boom(), main.NO_CHILD) == (None, "")


def test_resolve_child_empty_database_gives_message(db):
    """--child przy pustej bazie: komunikat, NIE find_child(None) i nie crash."""
    import main

    _empty_children(db)
    child, note = main.resolve_child(db, None)
    assert child is None
    assert "Brak profili dzieci" in note


def test_resolve_child_empty_database_with_name_gives_message(db):
    """Imię przy pustej bazie: nadal czytelny komunikat o braku profili (nie „nie znaleziono”)."""
    import main

    _empty_children(db)
    child, note = main.resolve_child(db, "Ola")
    assert child is None
    assert "Brak profili dzieci" in note


def test_resolve_child_picks_first_profile(db):
    """Sam --child bierze PIERWSZY profil z bazy (najstarszy), bez pytania o imię."""
    import main

    _empty_children(db)
    first = db.add_child("Ola")
    db.add_child("Piotrek")
    child, note = main.resolve_child(db, None)
    assert (child["id"], note) == (first, "")


def test_resolve_child_by_name_and_id(db):
    import main

    cid = db.add_child("Ola")
    assert main.resolve_child(db, "ola")[0]["id"] == cid
    assert main.resolve_child(db, str(cid))[0]["id"] == cid


def test_resolve_child_unknown_lists_available(db):
    """Nieznany profil: komunikat z listą dostępnych profili (rodzic od razu wie, co wpisać)."""
    import main

    db.add_child("Ola")
    db.add_child("Piotrek")
    child, note = main.resolve_child(db, "Frania")
    assert child is None
    assert "Frania" in note and "Ola" in note and "Piotrek" in note


# ------------------------------------------------------------------ 3. ZIP: Zip Slip i WAL
def _db_zip(path, extra_names=()):
    """Kopia z poprawną bazą (tabela children) + opcjonalne wrogie wpisy ZIP."""
    path = str(path)
    tmp = path + ".tmp"
    with zipfile.ZipFile(path, "w") as zf:
        con = sqlite3.connect(tmp)
        con.execute("CREATE TABLE children(id INTEGER PRIMARY KEY, name TEXT)")
        con.execute("INSERT INTO children(name) VALUES ('Ola')")
        con.commit()
        con.close()
        zf.write(tmp, "voxa.db")
        os.remove(tmp)
        for name, data in extra_names:
            zf.writestr(name, data)
    return path


def test_safe_target_rejects_parent_escape(tmp_path):
    """_safe_target to druga warstwa obrony: nawet przy poluzowanym _allowed nic nie wyjdzie poza stage."""
    stage = tmp_path / "stage"
    stage.mkdir()
    assert backup._safe_target(str(stage), "voxa.db") == os.path.join(str(stage), "voxa.db")
    with pytest.raises(backup.BackupError):
        backup._safe_target(str(stage), "../../Windows/zly.txt")


def test_safe_target_keeps_relative_walk_inside_stage(tmp_path):
    """Wpis z „..” może wskazać WEWNĄTRZ stage – to bezpieczne; liczy się tylko ucieczka na zewnątrz."""
    stage = tmp_path / "stage"
    stage.mkdir()
    target = backup._safe_target(str(stage), "media/photos/../../voxa.db-wal")
    assert os.path.realpath(target) == os.path.realpath(os.path.join(str(stage), "voxa.db-wal"))


def test_safe_target_rejects_root_itself(tmp_path):
    stage = tmp_path / "stage"
    stage.mkdir()
    with pytest.raises(backup.BackupError):
        backup._safe_target(str(stage), "voxa.db/..")


def test_allowed_rejects_paths_outside_media():
    assert backup._allowed("voxa.db")
    assert backup._allowed("media/photos/a.png")
    assert not backup._allowed("../voxa.db")
    assert not backup._allowed("data/voxa.db")
    assert not backup._allowed("media/photos/../photos/a.png")
    assert not backup._allowed("C:/Windows/zly.txt")


def test_stage_restore_never_writes_outside_stage(tmp_path, data_dir):
    """Zip Slip w kopii: wrogie wpisy są pomijane, a nic nie ląduje poza _przywracanie."""
    outside = tmp_path / "poza"
    outside.mkdir()
    victim = outside / "zly.txt"
    z = _db_zip(tmp_path / "kopia.zip", [
        ("../poza/zly.txt", b"zle"),
        ("../../poza/zly2.txt", b"zle2"),
        ("data/voxa.db", b"dupa"),
    ])
    backup.stage_restore(str(z), str(data_dir))
    assert not victim.exists()
    assert not (tmp_path / "zly.txt").exists()
    assert os.path.isfile(os.path.join(str(data_dir), backup.PENDING, "voxa.db"))


def test_apply_pending_restore_moves_wal_and_shm_away(tmp_path, data_dir):
    """Po przywróceniu obok voxa.db NIE zostają stare -wal/-shm (inaczej SQLite dokleiłby starą treść)."""
    z = _db_zip(tmp_path / "kopia.zip")
    backup.stage_restore(str(z), str(data_dir))

    # „stare” dane z aktywnym WAL/SHM – dokładnie tak wygląda praca programu przed restarem
    for suffix in ("-wal", "-shm"):
        with open(os.path.join(str(data_dir), f"voxa.db{suffix}"), "wb") as f:
            f.write(b"stary")

    old = backup.apply_pending_restore(str(data_dir))
    assert old, "restore miał coś przywrócić"

    assert os.path.isfile(os.path.join(str(data_dir), "voxa.db"))
    for suffix in ("-wal", "-shm"):
        assert not os.path.exists(os.path.join(str(data_dir), f"voxa.db{suffix}")), \
            f"voxa.db{suffix} został obok przywróconej bazy"
        assert os.path.isfile(os.path.join(old, f"voxa.db{suffix}")), \
            f"voxa.db{suffix} nie trafił do archiwum _przed_przywroceniem"


def test_apply_pending_restore_without_marker_is_noop(data_dir):
    assert backup.apply_pending_restore(str(data_dir)) == ""


def test_restore_rejects_zip_without_database(tmp_path, data_dir):
    z = tmp_path / "bez_bazy.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.writestr("coś.txt", b"nie kopia")
    with pytest.raises(backup.BackupError):
        backup.stage_restore(str(z), str(data_dir))


def test_create_backup_only_packs_data_dir(tmp_path, db, data_dir):
    """Kopia bierze wyłącznie dane z DATA_DIR – po rozdzieleniu na _internal nic spoza nich nie wjedzie."""
    outside = tmp_path / "_internal"
    outside.mkdir()
    (outside / "sekretny.txt").write_bytes(b"zasoby programu")
    (data_dir / "media" / "photos" / "fota.png").write_bytes(b"\x89PNG")

    dest = tmp_path / "kopia.zip"
    backup.create_backup(db, str(dest))
    with zipfile.ZipFile(dest) as zf:
        names = zf.namelist()
    assert "voxa.db" in names
    assert "media/photos/fota.png" in names
    assert not any("sekretny" in n or "_internal" in n for n in names)


def test_backup_marker_and_stage_names_are_inside_data_dir(data_dir):
    """PENDING i MARKER to nazwy względne – nigdy nie mogą wskazywać poza DATA_DIR."""
    assert not os.path.isabs(backup.PENDING) and not backup.PENDING.startswith("..")
    assert not os.path.isabs(backup.MARKER) and not backup.MARKER.startswith("..")
