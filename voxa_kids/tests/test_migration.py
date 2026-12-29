"""Migracje SQLite: baza z v0.1 otwiera się w bieżącej wersji bez utraty danych."""
import hashlib
import sqlite3

from voxa.db import Database

V01_SCHEMA = """
CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE children (
    id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, profile TEXT NOT NULL DEFAULT 'asd',
    tiles INTEGER NOT NULL DEFAULT 4, speech_rate REAL NOT NULL DEFAULT 1.0,
    low_stim INTEGER NOT NULL DEFAULT 0, high_contrast INTEGER NOT NULL DEFAULT 0,
    animations INTEGER NOT NULL DEFAULT 1, praise INTEGER NOT NULL DEFAULT 1,
    prefer_caregiver_voice INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL);
CREATE TABLE categories (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE, emoji TEXT,
    sort_order INTEGER NOT NULL DEFAULT 0);
CREATE TABLE cards (id INTEGER PRIMARY KEY AUTOINCREMENT, label TEXT NOT NULL,
    category_id INTEGER REFERENCES categories(id) ON DELETE SET NULL,
    child_id INTEGER REFERENCES children(id) ON DELETE CASCADE, emoji TEXT, image_path TEXT,
    audio_path TEXT, arasaac_id INTEGER, sort_order INTEGER NOT NULL DEFAULT 0,
    active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE events (id INTEGER PRIMARY KEY AUTOINCREMENT,
    child_id INTEGER REFERENCES children(id) ON DELETE CASCADE, ts TEXT NOT NULL, type TEXT NOT NULL,
    payload TEXT);
"""


def make_v01(path):
    con = sqlite3.connect(path)
    con.executescript(V01_SCHEMA)
    con.execute("INSERT INTO children(name, profile, created_at) VALUES ('Ola', 'asd', '2025-01-01T10:00:00')")
    con.execute("INSERT INTO categories(name, emoji, sort_order) VALUES ('Moje', '⭐', 99)")
    con.execute("INSERT INTO cards(label, category_id, child_id, emoji, image_path, audio_path) "
                "VALUES ('mój kubek', 1, 1, '🥤', 'media/photos/kubek.png', 'media/recordings/kubek.wav')")
    con.execute("INSERT INTO events(child_id, ts, type, payload) VALUES (1, '2025-01-02T10:00:00', "
                "'card_tap', '{\"card_id\": 1, \"label\": \"mój kubek\"}')")
    con.execute("INSERT INTO settings VALUES ('pin_hash', ?)", (hashlib.sha256(b"voxa-kids::9876").hexdigest(),))
    con.execute("INSERT INTO settings VALUES ('seeded', '1')")
    con.commit()
    con.close()


def cols(db, table):
    return {r["name"] for r in db.conn.execute(f"PRAGMA table_info({table})")}


def test_v01_database_is_migrated(data_dir):
    path = str(data_dir / "voxa.db")
    make_v01(path)
    db = Database(path, data_dir=str(data_dir))
    assert {"level", "pos"} <= cols(db, "cards")
    assert {"current_level", "level_filter", "fitzgerald"} <= cols(db, "children")
    tables = {r["name"] for r in db.conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"lessons", "lesson_progress", "card_progress", "schedules"} <= tables
    # dane zostały
    kids = db.list_children()
    assert [k["name"] for k in kids] == ["Ola"]
    card = db.list_cards(child_id=kids[0]["id"], category_id=1)[0]
    assert card["label"] == "mój kubek" and card["image_path"] == "media/photos/kubek.png"
    assert card["level"] == 1 and card["pos"] is None
    assert db.list_events(kids[0]["id"])[0]["type"] == "card_tap"
    assert kids[0]["fitzgerald"] == "off"
    # słownik i lekcje dograne, stary PIN dalej działa (i zostanie podniesiony do PBKDF2)
    assert len(db.list_cards(include_inactive=True)) > 300
    assert len(db.list_lessons()) >= 20
    assert db.pin_is_legacy() and db.try_pin("9876").ok and not db.pin_is_legacy()
    db.conn.close()


def test_migration_is_idempotent(data_dir):
    path = str(data_dir / "voxa.db")
    make_v01(path)
    Database(path, data_dir=str(data_dir)).conn.close()
    db = Database(path, data_dir=str(data_dir))
    n = len(db.list_cards(include_inactive=True))
    db.conn.close()
    db = Database(path, data_dir=str(data_dir))
    assert len(db.list_cards(include_inactive=True)) == n
    assert len(db.list_children()) == 1
    db.conn.close()


def test_fresh_database(db):
    assert len(db.list_children()) == 1
    assert db.get_setting("seeded") == "1"


def test_find_child_by_name_and_id(db):
    oid = db.add_child("Ola", "asd")
    kid = db.add_child("Kuba Nowak", "afazja")
    assert db.find_child("ola")["id"] == oid
    assert db.find_child(" KUBA nowak ")["id"] == kid
    assert db.find_child(str(kid))["id"] == kid
    assert db.find_child("Zosia") is None
    assert db.find_child("999") is None
