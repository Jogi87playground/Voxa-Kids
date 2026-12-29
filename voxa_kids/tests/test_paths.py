"""Tryb Instalacja / Portable i migracja danych ze starego folderu data."""
import os
import sqlite3

from voxa.config import migrate_legacy_data, resolve_data_dir, user_data_root


def test_install_mode_uses_localappdata(tmp_path):
    env = {"LOCALAPPDATA": r"C:\Users\Ola\AppData\Local"}
    d, mode = resolve_data_dir(["VoxaKids.exe"], str(tmp_path), env, "win32")
    assert mode == "install"
    assert d == os.path.join(r"C:\Users\Ola\AppData\Local", "VoxaKids")


def test_portable_flag_and_marker(tmp_path):
    d, mode = resolve_data_dir(["VoxaKids.exe", "--portable"], str(tmp_path), {}, "win32")
    assert (d, mode) == (os.path.join(str(tmp_path), "data"), "portable")
    (tmp_path / "portable.txt").write_text("")
    d, mode = resolve_data_dir(["VoxaKids.exe"], str(tmp_path), {}, "win32")
    assert mode == "portable"


def test_env_override(tmp_path):
    d, mode = resolve_data_dir([], str(tmp_path), {"VOXA_DATA_DIR": str(tmp_path / "x")}, "win32")
    assert mode == "env" and d.endswith("x")


def test_linux_default(tmp_path):
    assert user_data_root({"XDG_DATA_HOME": "/home/a/.local/share"}, "linux") == "/home/a/.local/share/VoxaKids"


def _legacy(tmp_path):
    legacy = tmp_path / "app" / "data"
    (legacy / "media" / "photos").mkdir(parents=True)
    (legacy / "media" / "photos" / "a.png").write_bytes(b"x")
    con = sqlite3.connect(legacy / "voxa.db")
    con.execute("CREATE TABLE t(x)")
    con.execute("INSERT INTO t VALUES (42)")
    con.commit()
    con.close()
    return legacy


def test_migration_copies_db_and_media(tmp_path):
    legacy = _legacy(tmp_path)
    new = tmp_path / "local" / "VoxaKids"
    assert migrate_legacy_data(str(legacy), str(new))
    assert (new / "media" / "photos" / "a.png").exists()
    con = sqlite3.connect(new / "voxa.db")
    assert con.execute("SELECT x FROM t").fetchone()[0] == 42
    con.close()
    assert (legacy / "voxa.db").exists()            # oryginał zostaje
    assert (new / "PRZENIESIONO_Z.txt").exists()


def test_migration_never_overwrites_existing_data(tmp_path):
    legacy = _legacy(tmp_path)
    new = tmp_path / "local"
    new.mkdir()
    (new / "voxa.db").write_bytes(b"moje dane")
    assert not migrate_legacy_data(str(legacy), str(new))
    assert (new / "voxa.db").read_bytes() == b"moje dane"


def test_no_migration_without_legacy_db(tmp_path):
    assert not migrate_legacy_data(str(tmp_path / "brak"), str(tmp_path / "new"))
