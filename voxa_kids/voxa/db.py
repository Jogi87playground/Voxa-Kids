"""Lokalna baza SQLite – zero serwerów, jeden plik do kopii zapasowej."""
import json
import os
import sqlite3
import time
from datetime import datetime

from .config import DATA_DIR, DB_PATH, PROFILES
from . import security
from .security import PinResult, hash_pin, verify_pin  # noqa: F401  (hash_pin: zgodność wstecz)
from .vocabulary import CATEGORIES, VOCAB_VERSION, iter_vocab
from .modules.stories.data import BUILTIN_STORIES, STORY_VERSION
from .modules.syllables.data import BUILTIN_LESSONS, SYLLABLE_VERSION
from .i18n import tr

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT
);
CREATE TABLE IF NOT EXISTS children (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL,
    profile       TEXT NOT NULL DEFAULT 'asd',
    tiles         INTEGER NOT NULL DEFAULT 4,
    speech_rate   REAL NOT NULL DEFAULT 1.0,
    low_stim      INTEGER NOT NULL DEFAULT 0,
    high_contrast INTEGER NOT NULL DEFAULT 0,
    animations    INTEGER NOT NULL DEFAULT 1,
    praise        INTEGER NOT NULL DEFAULT 1,
    prefer_caregiver_voice INTEGER NOT NULL DEFAULT 1,
    current_level INTEGER NOT NULL DEFAULT 1,   -- odblokowany poziom słownika
    level_filter  TEXT NOT NULL DEFAULT 'all',  -- 'all' = poziomy 1..N, 'current' = tylko N
    created_at    TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS categories (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL UNIQUE,
    emoji      TEXT,
    sort_order INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS cards (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    label       TEXT NOT NULL,          -- tekst pokazywany i wypowiadany
    category_id INTEGER REFERENCES categories(id) ON DELETE SET NULL,
    child_id    INTEGER REFERENCES children(id) ON DELETE CASCADE, -- NULL = wspólna
    emoji       TEXT,                   -- emoji zastępcze, gdy brak piktogramu SVG/zdjęcia
    image_path  TEXT,                   -- własne zdjęcie lub symbol SVG (względnie do data/)
    audio_path  TEXT,                   -- nagranie głosu opiekuna (WAV)
    arasaac_id  INTEGER,                -- kolumna historyczna (nieużywana od v0.9.1)
    level       INTEGER NOT NULL DEFAULT 1, -- poziom słownika 1..5
    sort_order  INTEGER NOT NULL DEFAULT 0,
    active      INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS events (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    child_id INTEGER REFERENCES children(id) ON DELETE CASCADE,
    ts       TEXT NOT NULL,
    type     TEXT NOT NULL,     -- card_tap, sentence_spoken, session_start, session_end
    payload  TEXT
);
CREATE INDEX IF NOT EXISTS idx_events_child_ts ON events(child_id, ts);
CREATE TABLE IF NOT EXISTS lessons (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL,
    stage      INTEGER NOT NULL DEFAULT 1,   -- etap ścieżki sylabowej 1..5
    items      TEXT NOT NULL,                -- JSON: [{display, say?, audio?}]
    builtin    INTEGER NOT NULL DEFAULT 0,
    sort_order INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS lesson_progress (
    child_id  INTEGER NOT NULL REFERENCES children(id) ON DELETE CASCADE,
    lesson_id INTEGER NOT NULL REFERENCES lessons(id) ON DELETE CASCADE,
    runs      INTEGER NOT NULL DEFAULT 0,
    last_at   TEXT,
    mastered  INTEGER NOT NULL DEFAULT 0,
    mastered_at TEXT,
    PRIMARY KEY (child_id, lesson_id)
);
CREATE TABLE IF NOT EXISTS schedules (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    child_id   INTEGER REFERENCES children(id) ON DELETE CASCADE,
    name       TEXT NOT NULL,
    kind       TEXT NOT NULL DEFAULT 'first_then',   -- 'first_then' | 'day'
    steps      TEXT NOT NULL,                        -- JSON: [{label, emoji?, image_path?, action?, minutes?}]
    sort_order INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS card_progress (
    child_id    INTEGER NOT NULL REFERENCES children(id) ON DELETE CASCADE,
    card_id     INTEGER NOT NULL REFERENCES cards(id) ON DELETE CASCADE,
    mastered    INTEGER NOT NULL DEFAULT 0,  -- zaliczone przez terapeutę/opiekuna
    mastered_at TEXT,
    note        TEXT,
    PRIMARY KEY (child_id, card_id)
);
CREATE TABLE IF NOT EXISTS audit_log (
    id     INTEGER PRIMARY KEY AUTOINCREMENT,
    ts     TEXT NOT NULL,
    action TEXT NOT NULL,
    detail TEXT
);
CREATE TABLE IF NOT EXISTS exercise_runs (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    child_id     INTEGER NOT NULL REFERENCES children(id) ON DELETE CASCADE,
    exercise_key TEXT NOT NULL,
    ts           TEXT NOT NULL,
    trials       INTEGER NOT NULL DEFAULT 0,
    hits         INTEGER NOT NULL DEFAULT 0,
    meta         TEXT
);
CREATE INDEX IF NOT EXISTS idx_exercise_child_key ON exercise_runs(child_id, exercise_key, id);
CREATE TABLE IF NOT EXISTS stories (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT NOT NULL,
    emoji      TEXT,
    level      INTEGER NOT NULL DEFAULT 1,
    slides     TEXT NOT NULL,
    question   TEXT,
    builtin    INTEGER NOT NULL DEFAULT 0,
    sort_order INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
"""

DEFAULT_PIN = "1234"
# podfoldery data/media, z których wolno fizycznie kasować pliki (wspólna biblioteka symboli nie jest ruszana)
OWNED_MEDIA = ("media/photos/", "media/recordings/")


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


class Database:
    def __init__(self, path: str = DB_PATH, data_dir: str = None, clock=time.time):
        self.path = path
        self.data_dir = data_dir or (DATA_DIR if path == DB_PATH else os.path.dirname(os.path.abspath(path)))
        self.clock = clock
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.execute("PRAGMA busy_timeout = 5000")
        if path != ":memory:":
            try:
                self.conn.execute("PRAGMA journal_mode = WAL")
            except sqlite3.OperationalError:
                pass
        self.conn.executescript(SCHEMA)
        self._migrate()
        self.conn.commit()
        if int(self.get_setting("vocab_version", "0")) < VOCAB_VERSION:
            self._sync_vocab()
        if int(self.get_setting("syllable_version", "0")) < SYLLABLE_VERSION:
            self._sync_lessons()
        if int(self.get_setting("story_version", "0")) < STORY_VERSION:
            self._sync_stories()
        if self.get_setting("seeded") != "1":
            if not self.list_children():
                self.add_child("Dziecko", "asd")
            self.set_setting("pin_hash", hash_pin(DEFAULT_PIN))
            self.set_setting("seeded", "1")

    def close(self):
        """Zamyka połączenie SQLite (bezpieczne przy wielokrotnym wywołaniu)."""
        if self.conn is not None:
            try:
                self.conn.close()
            except sqlite3.Error:
                pass
            self.conn = None

    # ---------- migracje ----------
    def _columns(self, table):
        return {r["name"] for r in self.conn.execute(f"PRAGMA table_info({table})")}

    def _migrate(self):
        """Dodaje kolumny z nowszych wersji do bazy z v0.1 (dane zostają)."""
        add = {
            "cards": [("level", "INTEGER NOT NULL DEFAULT 1"),
                      ("pos", "TEXT")],                                   # v0.4: Klucz Fitzgeralda
            "children": [("current_level", "INTEGER NOT NULL DEFAULT 1"),
                         ("level_filter", "TEXT NOT NULL DEFAULT 'all'"),
                         ("fitzgerald", "TEXT NOT NULL DEFAULT 'off'"),   # v0.4
                         ("reward", "TEXT NOT NULL DEFAULT 'stars'"),     # v0.5: ulubiona nagroda
                         ("reward_photo", "TEXT"),
                         # v0.6: profil spokojny
                         ("grey", "INTEGER NOT NULL DEFAULT 0"),          # paleta szara
                         ("dim", "INTEGER NOT NULL DEFAULT 100"),         # jasność ekranu dziecka, %
                         ("voice_games", "INTEGER NOT NULL DEFAULT 1"),   # 0 = gry głosowe i mikrofon zablokowane
                         ("session_minutes", "INTEGER NOT NULL DEFAULT 0"),  # 0 = bez limitu
                         ("ritual", "INTEGER NOT NULL DEFAULT 0"),        # stałe powitanie i pożegnanie
                         ("ritual_after", "TEXT NOT NULL DEFAULT 'odpoczynek'"),
                         # v0.6.1: gra oddechowa dozwolona mimo blokady gier głosowych (decyzja opiekuna)
                         ("breath_game", "INTEGER NOT NULL DEFAULT 0"),
                         # v0.7: wywiad „Poznajmy dziecko” (odpowiedzi JSON, tylko lokalnie)
                         ("intake", "TEXT"),
                         ("intake_at", "TEXT"),
                         # v1.0-rc1: stały pasek słów rdzeniowych (Motor Planning) i przyciski na ekranie Cisza
                         ("core_bar", "INTEGER NOT NULL DEFAULT 1"),
                         ("calm_cards", "INTEGER NOT NULL DEFAULT 1"),
                         # v1.0: tempo ćwiczeń (auto = z profilu, slow / normal / fast)
                         ("pace", "TEXT NOT NULL DEFAULT 'auto'"),
                         # v1.2: skanowanie jednym przyciskiem Switch Access (0 = wyłączone, inaczej ms)
                         ("switch_scan", "INTEGER NOT NULL DEFAULT 0"),
                         # ⏩ po dobrej odpowiedzi samo przechodzi dalej, 0 = ⏸ czeka na „Dalej ▶”
                         ("auto_next", "INTEGER NOT NULL DEFAULT 1")],
        }
        for table, cols in add.items():
            have = self._columns(table)
            for name, decl in cols:
                if name not in have:
                    self.conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {decl}")

    def _sync_vocab(self):
        """Wgrywa/aktualizuje słownik startowy. Nie rusza zdjęć, nagrań ani kart własnych dziecka."""
        cur = self.conn.cursor()
        for name, emoji, order in CATEGORIES:
            cur.execute("INSERT OR IGNORE INTO categories(name, emoji, sort_order) VALUES (?,?,?)",
                        (name, emoji, order))
            cur.execute("UPDATE categories SET sort_order=? WHERE name=?", (order, name))
        cat_ids = {r["name"]: r["id"] for r in cur.execute("SELECT id, name FROM categories")}
        from . import symbols
        for level, cat, label, emoji, order in iter_vocab():
            sym = symbols.find_best(label, self.data_dir)
            row = cur.execute("SELECT id, image_path FROM cards WHERE child_id IS NULL AND lower(label)=lower(?) "
                              "ORDER BY id LIMIT 1", (label,)).fetchone()
            if row:
                img = row["image_path"] or sym
                cur.execute("UPDATE cards SET category_id=?, level=?, sort_order=?, image_path=? WHERE id=?",
                            (cat_ids[cat], level, order, img, row["id"]))
            else:
                cur.execute("INSERT INTO cards(label, category_id, emoji, image_path, sort_order, level) "
                            "VALUES (?,?,?,?,?,?)", (label, cat_ids[cat], emoji, sym, order, level))
        self.conn.commit()
        self.set_setting("vocab_version", VOCAB_VERSION)

    def _sync_lessons(self):
        """Wbudowane lekcje ścieżki sylabowej (nie nadpisuje lekcji opiekuna)."""
        have = {r["name"] for r in self.conn.execute("SELECT name FROM lessons WHERE builtin=1")}
        for i, (stage, name, items) in enumerate(BUILTIN_LESSONS):
            if name not in have:
                self.conn.execute("INSERT INTO lessons(name, stage, items, builtin, sort_order, created_at) "
                                  "VALUES (?,?,?,?,?,?)",
                                  (name, stage, json.dumps(items, ensure_ascii=False), 1, i, _now()))
        self.conn.commit()
        self.set_setting("syllable_version", SYLLABLE_VERSION)

    def _sync_stories(self):
        """Wbudowane historyjki społeczne (nie nadpisuje własnych historyjek opiekuna)."""
        have = {r["title"] for r in self.conn.execute("SELECT title FROM stories WHERE builtin=1")}
        for i, (level, title, emoji, slides, question) in enumerate(BUILTIN_STORIES):
            if title not in have:
                self.conn.execute(
                    "INSERT INTO stories(title, emoji, level, slides, question, builtin, sort_order, created_at) "
                    "VALUES (?,?,?,?,?,?,?,?)",
                    (title, emoji, int(level), json.dumps(slides, ensure_ascii=False),
                     json.dumps(question, ensure_ascii=False) if question else None, 1, i, _now()),
                )
        self.conn.commit()
        self.set_setting("story_version", STORY_VERSION)

    # ---------- historyjki społeczne ----------
    def list_stories(self):
        rows = self.conn.execute("SELECT * FROM stories ORDER BY level, builtin DESC, sort_order, id")
        out = []
        for r in rows:
            d = dict(r)
            d["slides"] = json.loads(d["slides"] or "[]")
            d["question"] = json.loads(d["question"]) if d.get("question") else None
            out.append(d)
        return out

    def get_story(self, story_id):
        r = self.conn.execute("SELECT * FROM stories WHERE id=?", (story_id,)).fetchone()
        if not r:
            return None
        d = dict(r)
        d["slides"] = json.loads(d["slides"] or "[]")
        d["question"] = json.loads(d["question"]) if d.get("question") else None
        return d

    def save_story(self, story: dict) -> int:
        slides_json = json.dumps(story.get("slides") or [], ensure_ascii=False)
        q_json = json.dumps(story["question"], ensure_ascii=False) if story.get("question") else None
        old = self.get_story(story["id"]) if story.get("id") else None
        if old:
            self.conn.execute(
                "UPDATE stories SET title=?, emoji=?, level=?, slides=?, question=? WHERE id=?",
                (story["title"], story.get("emoji") or "📖", int(story.get("level") or 1),
                 slides_json, q_json, story["id"]),
            )
            sid = story["id"]
        else:
            order = self.conn.execute("SELECT COALESCE(MAX(sort_order),0)+1 FROM stories").fetchone()[0]
            sid = self.conn.execute(
                "INSERT INTO stories(title, emoji, level, slides, question, builtin, sort_order, created_at) "
                "VALUES (?,?,?,?,?,?,?,?)",
                (story["title"], story.get("emoji") or "📖", int(story.get("level") or 1),
                 slides_json, q_json, 0, order, _now()),
            ).lastrowid
        self.conn.commit()
        if old:
            self.purge_media(self._story_media(old["slides"]) - self._story_media(story.get("slides") or []))
        return sid

    def delete_story(self, story_id):
        st = self.get_story(story_id)
        if st and st.get("builtin"):
            return []
        self.conn.execute("DELETE FROM stories WHERE id=?", (story_id,))
        self.conn.commit()
        return self.purge_media(self._story_media(st["slides"])) if st else []

    # ---------- lekcje sylabowe ----------
    def list_lessons(self, stage=None):
        q, a = "SELECT * FROM lessons", []
        if stage is not None:
            q += " WHERE stage=?"
            a.append(stage)
        rows = self.conn.execute(q + " ORDER BY stage, sort_order, id", a)
        out = []
        for r in rows:
            d = dict(r)
            d["items"] = json.loads(d["items"])
            out.append(d)
        return out

    def get_lesson(self, lesson_id):
        r = self.conn.execute("SELECT * FROM lessons WHERE id=?", (lesson_id,)).fetchone()
        if not r:
            return None
        d = dict(r)
        d["items"] = json.loads(d["items"])
        return d

    def save_lesson(self, lesson: dict) -> int:
        items = json.dumps(lesson.get("items", []), ensure_ascii=False)
        old = self.get_lesson(lesson["id"]) if lesson.get("id") else None
        if lesson.get("id"):
            self.conn.execute("UPDATE lessons SET name=?, stage=?, items=? WHERE id=?",
                              (lesson["name"], lesson["stage"], items, lesson["id"]))
            lid = lesson["id"]
        else:
            order = self.conn.execute("SELECT COALESCE(MAX(sort_order),0)+1 FROM lessons").fetchone()[0]
            lid = self.conn.execute("INSERT INTO lessons(name, stage, items, builtin, sort_order, created_at) "
                                    "VALUES (?,?,?,?,?,?)", (lesson["name"], lesson["stage"], items, 0,
                                                             order, _now())).lastrowid
        self.conn.commit()
        if old:
            self.purge_media(self._lesson_media(old["items"]) - self._lesson_media(lesson.get("items", [])))
        return lid

    def delete_lesson(self, lesson_id):
        les = self.get_lesson(lesson_id)
        self.conn.execute("DELETE FROM lessons WHERE id=?", (lesson_id,))
        self.conn.commit()
        return self.purge_media(self._lesson_media(les["items"])) if les else []

    # ---------- plany dnia / Najpierw–Potem ----------
    def list_schedules(self, child_id):
        rows = self.conn.execute("SELECT * FROM schedules WHERE child_id=? ORDER BY sort_order, id", (child_id,))
        out = []
        for r in rows:
            d = dict(r)
            d["steps"] = json.loads(d["steps"])
            out.append(d)
        return out

    def get_schedule(self, sid):
        r = self.conn.execute("SELECT * FROM schedules WHERE id=?", (sid,)).fetchone()
        if not r:
            return None
        d = dict(r)
        d["steps"] = json.loads(d["steps"])
        return d

    def save_schedule(self, sch: dict) -> int:
        steps = json.dumps(sch.get("steps", []), ensure_ascii=False)
        old = self.get_schedule(sch["id"]) if sch.get("id") else None
        if old:
            self.conn.execute("UPDATE schedules SET name=?, kind=?, steps=? WHERE id=?",
                              (sch["name"], sch.get("kind", "first_then"), steps, sch["id"]))
            sid = sch["id"]
        else:
            order = self.conn.execute("SELECT COALESCE(MAX(sort_order),0)+1 FROM schedules").fetchone()[0]
            sid = self.conn.execute(
                "INSERT INTO schedules(child_id, name, kind, steps, sort_order, created_at) VALUES (?,?,?,?,?,?)",
                (sch.get("child_id"), sch["name"], sch.get("kind", "first_then"), steps, order, _now())).lastrowid
        self.conn.commit()
        if old:
            self.purge_media(self._schedule_media(old["steps"]) - self._schedule_media(sch.get("steps", [])))
        return sid

    def delete_schedule(self, sid):
        sch = self.get_schedule(sid)
        self.conn.execute("DELETE FROM schedules WHERE id=?", (sid,))
        self.conn.commit()
        return self.purge_media(self._schedule_media(sch["steps"])) if sch else []

    # ---------- ustawienia modułów per dziecko (JSON w settings) ----------
    def get_json(self, key, default=None):
        raw = self.get_setting(key)
        if not raw:
            return default
        try:
            return json.loads(raw)
        except ValueError:
            return default

    def set_json(self, key, value):
        self.set_setting(key, json.dumps(value, ensure_ascii=False))

    def lesson_progress(self, child_id):
        rows = self.conn.execute("SELECT * FROM lesson_progress WHERE child_id=?", (child_id,))
        return {r["lesson_id"]: dict(r) for r in rows}

    def lesson_run(self, child_id, lesson_id):
        self.conn.execute(
            "INSERT INTO lesson_progress(child_id, lesson_id, runs, last_at) VALUES (?,?,1,?) "
            "ON CONFLICT(child_id, lesson_id) DO UPDATE SET runs=runs+1, last_at=excluded.last_at",
            (child_id, lesson_id, _now()))
        self.conn.commit()

    def set_lesson_mastered(self, child_id, lesson_id, mastered: bool):
        self.conn.execute(
            "INSERT INTO lesson_progress(child_id, lesson_id, mastered, mastered_at) VALUES (?,?,?,?) "
            "ON CONFLICT(child_id, lesson_id) DO UPDATE SET mastered=excluded.mastered, "
            "mastered_at=excluded.mastered_at",
            (child_id, lesson_id, int(mastered), _now() if mastered else None))
        self.conn.commit()
        les = self.get_lesson(lesson_id) or {}
        self.log(child_id, "lesson_mastered" if mastered else "lesson_unmastered",
                 {"lesson_id": lesson_id, "label": les.get("name")})

    # ---------- settings ----------
    def get_setting(self, key, default=None):
        row = self.conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row["value"] if row else default

    def set_setting(self, key, value):
        self.conn.execute("INSERT INTO settings(key, value) VALUES (?,?) "
                          "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, str(value)))
        self.conn.commit()

    # ---------- PIN opiekuna ----------
    def try_pin(self, pin: str) -> PinResult:
        """Sprawdza PIN z blokadą czasową po MAX_ATTEMPTS błędach z rzędu.

        Udane sprawdzenie zeruje licznik i (raz) podnosi stary skrót SHA-256 do PBKDF2.
        """
        now = self.clock()
        locked_until = float(self.get_setting("pin_locked_until", "0") or 0)
        if locked_until > now:
            return PinResult(False, locked_s=int(locked_until - now + 0.999), attempts_left=0)
        stored = self.get_setting("pin_hash")
        if verify_pin(pin or "", stored):
            if security.needs_upgrade(stored):
                self.set_setting("pin_hash", hash_pin(pin))
            self.set_setting("pin_fails", 0)
            self.set_setting("pin_lockouts", 0)
            self.set_setting("pin_locked_until", 0)
            return PinResult(True, attempts_left=security.MAX_ATTEMPTS)
        fails = int(self.get_setting("pin_fails", "0") or 0) + 1
        if fails >= security.MAX_ATTEMPTS:
            lockouts = int(self.get_setting("pin_lockouts", "0") or 0) + 1
            secs = security.lock_seconds(lockouts)
            self.set_setting("pin_lockouts", lockouts)
            self.set_setting("pin_locked_until", now + secs)
            self.set_setting("pin_fails", 0)
            return PinResult(False, locked_s=secs, attempts_left=0)
        self.set_setting("pin_fails", fails)
        return PinResult(False, attempts_left=security.MAX_ATTEMPTS - fails)

    def pin_locked_seconds(self) -> int:
        left = float(self.get_setting("pin_locked_until", "0") or 0) - self.clock()
        return int(left + 0.999) if left > 0 else 0

    def check_pin(self, pin: str) -> bool:
        return self.try_pin(pin).ok

    def set_pin(self, pin: str):
        if not security.valid_new_pin(pin):
            raise ValueError(tr("PIN musi mieć od 4 do 8 cyfr."))
        self.set_setting("pin_hash", hash_pin(pin))
        self.log_audit("pin_changed", "Zmieniono PIN opiekuna")

    def pin_is_default(self) -> bool:
        """Bez liczenia prób (tylko do ostrzeżenia w Ustawieniach)."""
        return verify_pin(DEFAULT_PIN, self.get_setting("pin_hash"))

    def pin_is_legacy(self) -> bool:
        return security.is_legacy(self.get_setting("pin_hash") or "")

    def create_recovery_code(self) -> str:
        """Tworzy nowy jednorazowy kod odzyskiwania PIN-u i zapisuje w bazie wyłącznie jego skrót PBKDF2."""
        code = security.generate_recovery_code()
        self.set_setting("pin_recovery_hash", security.hash_recovery_code(code))
        self.log_audit("recovery_code_created", "Wygenerowano nowy kod odzyskiwania PIN")
        return code

    def has_recovery_code(self) -> bool:
        return bool(self.get_setting("pin_recovery_hash"))

    def reset_pin_with_recovery(self, code: str, new_pin: str) -> bool:
        """Resetuje PIN przy użyciu jednorazowego kodu odzyskiwania (z poszanowaniem blokady prób)."""
        if self.pin_locked_seconds() > 0:
            return False
        if not security.valid_new_pin(new_pin or ""):
            raise ValueError(tr("PIN musi mieć od 4 do 8 cyfr."))
        stored = self.get_setting("pin_recovery_hash")
        if not stored or not security.verify_recovery_code(code or "", stored):
            fails = int(self.get_setting("pin_fails", "0") or 0) + 1
            if fails >= security.MAX_ATTEMPTS:
                lockouts = int(self.get_setting("pin_lockouts", "0") or 0) + 1
                secs = security.lock_seconds(lockouts)
                self.set_setting("pin_lockouts", lockouts)
                self.set_setting("pin_locked_until", self.clock() + secs)
                self.set_setting("pin_fails", 0)
            else:
                self.set_setting("pin_fails", fails)
            return False
        self.set_setting("pin_hash", hash_pin(new_pin))
        self.set_setting("pin_recovery_hash", "")
        self.set_setting("pin_fails", 0)
        self.set_setting("pin_lockouts", 0)
        self.set_setting("pin_locked_until", 0)
        self.log_audit("pin_reset_with_recovery", "Zresetowano PIN kodem odzyskiwania")
        return True

    def get_bio(self, child_id, defaults: dict) -> dict:
        """Ustawienia biofeedbacku dla dziecka (JSON w tabeli settings)."""
        raw = self.get_setting(f"bio:{child_id}")
        data = dict(defaults)
        if raw:
            try:
                data.update(json.loads(raw))
            except ValueError:
                pass
        return data

    def set_bio(self, child_id, data: dict):
        self.set_setting(f"bio:{child_id}", json.dumps(data))

    def bio_stats(self, child_id, limit=30):
        rows = self.conn.execute(
            "SELECT ts, payload FROM events WHERE child_id=? AND type='bio_session' "
            "ORDER BY id DESC LIMIT ?", (child_id, limit))
        return [(r["ts"], json.loads(r["payload"])) for r in rows]

    # ---------- children ----------
    def list_children(self):
        return [dict(r) for r in self.conn.execute("SELECT * FROM children ORDER BY id")]

    def get_child(self, child_id):
        r = self.conn.execute("SELECT * FROM children WHERE id=?", (child_id,)).fetchone()
        return dict(r) if r else None

    def add_child(self, name, profile="asd"):
        p = PROFILES[profile]
        core_bar = 0 if profile == "spokojny" else 1
        cur = self.conn.execute(
            "INSERT INTO children(name, profile, tiles, speech_rate, low_stim, high_contrast, "
            "animations, praise, grey, voice_games, ritual, core_bar, created_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (name, profile, p["tiles"], p["speech_rate"], int(p["low_stim"]),
             int(p["high_contrast"]), int(p["animations"]), int(p["praise"]),
             int(p.get("grey", False)), int(p.get("voice_games", True)), int(p.get("ritual", False)),
             core_bar, _now()))
        self.conn.commit()
        cid = cur.lastrowid
        self.log_audit("child_added", f"Dodano profil: {name} ({profile})")
        return cid

    def find_child(self, spec):
        """Profil po ID (\"2\") albo imieniu (bez względu na wielkość liter). None, gdy brak."""
        if spec is None:
            return None
        s = str(spec).strip()
        if not s:
            return None
        if s.isdigit():
            c = self.get_child(int(s))
            if c:
                return c
        key = s.casefold()
        for c in self.list_children():
            if c["name"].strip().casefold() == key:
                return c
        return None

    def update_child(self, child_id, **fields):
        allowed = {"name", "profile", "tiles", "speech_rate", "low_stim", "high_contrast",
                   "animations", "praise", "prefer_caregiver_voice", "current_level", "level_filter",
                   "fitzgerald", "reward", "reward_photo",
                   "grey", "dim", "voice_games", "session_minutes", "ritual", "ritual_after", "breath_game",
                   "intake", "intake_at", "core_bar", "calm_cards", "pace", "switch_scan", "auto_next"}
        fields = {k: v for k, v in fields.items() if k in allowed}
        if not fields:
            return
        old = self.get_child(child_id) if "reward_photo" in fields else None
        sets = ", ".join(f"{k}=?" for k in fields)
        self.conn.execute(f"UPDATE children SET {sets} WHERE id=?", (*fields.values(), child_id))
        self.conn.commit()
        if old and old.get("reward_photo") and old["reward_photo"] != fields["reward_photo"]:
            self.purge_media({old["reward_photo"]})   # stare zdjęcie-nagroda nie zostaje na dysku

    def apply_intake(self, child_id, answers):
        """v0.7: zapisuje odpowiedzi z wywiadu i ustawia profil zaproponowany przez wywiad.

        Bezpiecznik jak w apply_profile: wywiad nie włącza gier głosowych ani oddechowych,
        które ktoś wcześniej wyłączył. Zwraca listę powodów (do pokazania rodzicowi).
        """
        from . import intake
        _, settings, reasons = intake.recommend(answers)
        settings = intake.safe_merge(self.get_child(child_id), settings)
        self.update_child(child_id, intake=intake.dumps(answers), intake_at=_now(), **settings)
        return reasons

    def apply_profile(self, child_id, profile):
        """Wczytuje wartości startowe profilu.

        Bezpiecznik v0.6: profil może gry głosowe WYŁĄCZYĆ, ale nigdy ich nie włącza ponownie.
        Blokadę (np. zalecenie neurologa) zdejmuje tylko człowiek, ręcznie w profilu dziecka.
        Długości sesji profil nie zmienia: ustala ją rodzic z terapeutą.
        """
        p = PROFILES[profile]
        old = self.get_child(child_id) or {}
        voice = int(bool(old.get("voice_games", 1)) and p.get("voice_games", True))
        self.update_child(child_id, profile=profile, tiles=p["tiles"], speech_rate=p["speech_rate"],
                          low_stim=int(p["low_stim"]), high_contrast=int(p["high_contrast"]),
                          animations=int(p["animations"]), praise=int(p["praise"]),
                          grey=int(p.get("grey", False)), voice_games=voice, ritual=int(p.get("ritual", False)),
                          core_bar=0 if profile == "spokojny" else 1, pace="auto")

    def delete_child(self, child_id):
        """Usuwa profil, jego dziennik, karty tylko dla niego i FIZYCZNIE jego zdjęcia/nagrania."""
        paths = self._card_media(self.conn.execute("SELECT image_path, audio_path FROM cards WHERE child_id=?",
                                                   (child_id,)))
        for r in self.conn.execute("SELECT steps FROM schedules WHERE child_id=?", (child_id,)):
            paths |= self._schedule_media(r["steps"])
        row = self.get_child(child_id)
        if row and row.get("reward_photo"):
            paths.add(row["reward_photo"])
        self.conn.execute("DELETE FROM children WHERE id=?", (child_id,))
        self.conn.execute(
            "DELETE FROM settings WHERE key IN (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (f"bio:{child_id}", f"comp:{child_id}", f"reading:{child_id}", f"math:{child_id}",
             f"tracing:{child_id}", f"life:{child_id}", f"logic:{child_id}", f"stories:{child_id}",
             f"plan_active:{child_id}", f"breath_safety_ack:{child_id}", f"steps:{child_id}"),
        )
        self.conn.commit()
        if row:
            self.log_audit("child_deleted", f"Usunięto profil: {row['name']} (ID {child_id})")
        return self.purge_media(paths)

    # ---------- pliki media (RODO: nie zostawiamy osieroconych zdjęć i nagrań) ----------
    @staticmethod
    def _card_media(rows):
        out = set()
        for r in rows:
            for k in ("image_path", "audio_path"):
                if r[k]:
                    out.add(r[k])
        return out

    @staticmethod
    def _lesson_media(items_json):
        try:
            items = json.loads(items_json) if isinstance(items_json, str) else (items_json or [])
        except ValueError:
            return set()
        return {it.get("audio") for it in items if isinstance(it, dict) and it.get("audio")}

    @staticmethod
    def _schedule_media(steps_json):
        try:
            steps = json.loads(steps_json) if isinstance(steps_json, str) else (steps_json or [])
        except ValueError:
            return set()
        return {s.get(k) for s in steps if isinstance(s, dict) for k in ("image_path", "audio_path") if s.get(k)}

    @staticmethod
    def _story_media(slides_json):
        try:
            slides = json.loads(slides_json) if isinstance(slides_json, str) else (slides_json or [])
        except ValueError:
            return set()
        return {s.get(k) for s in slides if isinstance(s, dict) for k in ("image_path", "audio_path") if s.get(k)}

    def media_refs(self) -> set:
        """Wszystkie ścieżki media (względne do folderu danych), których coś jeszcze używa."""
        refs = self._card_media(self.conn.execute("SELECT image_path, audio_path FROM cards"))
        for r in self.conn.execute("SELECT items FROM lessons"):
            refs |= self._lesson_media(r["items"])
        for r in self.conn.execute("SELECT steps FROM schedules"):
            refs |= self._schedule_media(r["steps"])
        for r in self.conn.execute("SELECT slides FROM stories"):
            refs |= self._story_media(r["slides"])
        for r in self.conn.execute("SELECT reward_photo FROM children WHERE reward_photo IS NOT NULL"):
            refs.add(r["reward_photo"])
        raw = self.get_setting("comp_pairs")
        if raw:
            try:
                for p in json.loads(raw):
                    for side in (p.get("a") or {}, p.get("b") or {}):
                        if side.get("image_path"):
                            refs.add(side["image_path"])
            except (ValueError, AttributeError):
                pass
        return {self._norm_rel(r) for r in refs if r}

    @staticmethod
    def _norm_rel(rel):
        return rel.replace("\\", "/").lstrip("./") if rel else rel

    def _owned_abs(self, rel):
        """Ścieżka bezwzględna pliku, który wolno skasować; None dla wszystkiego poza photos/recordings."""
        if not rel or os.path.isabs(rel):
            return None
        rel = self._norm_rel(rel)
        if not rel.startswith(OWNED_MEDIA) or ".." in rel.split("/"):
            return None
        root = os.path.abspath(self.data_dir)
        p = os.path.abspath(os.path.join(root, rel))
        return p if os.path.commonpath([root, p]) == root else None

    def purge_media(self, rel_paths) -> list:
        """Kasuje z dysku podane pliki, o ile nic już do nich nie odsyła. Zwraca usunięte ścieżki."""
        if not rel_paths:
            return []
        refs = self.media_refs()
        removed = []
        for rel in set(rel_paths):
            if self._norm_rel(rel) in refs:
                continue
            p = self._owned_abs(rel)
            if p and os.path.isfile(p):
                try:
                    os.remove(p)
                    removed.append(self._norm_rel(rel))
                except OSError:
                    pass
        return removed

    def sweep_orphan_media(self, min_age_s: float = 600) -> list:
        """Usuwa wszystkie nieużywane pliki z media/photos i media/recordings.

        Pomija pliki młodsze niż ``min_age_s`` (świeże nagranie czeka jeszcze na „Zapisz kartę”).
        """
        refs = self.media_refs()
        now = time.time()
        removed = []
        for sub in OWNED_MEDIA:
            d = os.path.join(self.data_dir, sub)
            if not os.path.isdir(d):
                continue
            for name in os.listdir(d):
                rel = sub + name
                p = os.path.join(d, name)
                if rel in refs or not os.path.isfile(p):
                    continue
                if now - os.path.getmtime(p) < min_age_s:
                    continue
                try:
                    os.remove(p)
                    removed.append(rel)
                except OSError:
                    pass
        return removed

    # ---------- categories & cards ----------
    def list_categories(self):
        return [dict(r) for r in self.conn.execute("SELECT * FROM categories ORDER BY sort_order, id")]

    def add_category(self, name, emoji=""):
        order = self.conn.execute("SELECT COALESCE(MAX(sort_order),0)+1 FROM categories").fetchone()[0]
        cur = self.conn.execute("INSERT INTO categories(name, emoji, sort_order) VALUES (?,?,?)",
                                (name, emoji, order))
        self.conn.commit()
        return cur.lastrowid

    def list_cards(self, category_id=None, child_id=None, include_inactive=False,
                   max_level=None, only_level=None):
        q = "SELECT * FROM cards WHERE (child_id IS NULL OR child_id=?)"
        args = [child_id]
        if category_id is not None:
            q += " AND category_id=?"
            args.append(category_id)
        if max_level is not None:
            q += " AND level<=?"
            args.append(max_level)
        if only_level is not None:
            q += " AND level=?"
            args.append(only_level)
        if not include_inactive:
            q += " AND active=1"
        q += " ORDER BY level, sort_order, id"
        return [dict(r) for r in self.conn.execute(q, args)]

    def get_card(self, card_id):
        r = self.conn.execute("SELECT * FROM cards WHERE id=?", (card_id,)).fetchone()
        return dict(r) if r else None

    def save_card(self, card: dict) -> int:
        """Zapis karty. Zastąpione zdjęcie/nagranie jest kasowane z dysku, jeśli nic go nie używa."""
        cols = ["label", "category_id", "child_id", "emoji", "image_path", "audio_path",
                "sort_order", "active", "level", "arasaac_id", "pos"]
        old = self.get_card(card["id"]) if card.get("id") else None
        vals = [card.get(c) for c in cols]
        vals[cols.index("sort_order")] = card.get("sort_order") or 0
        vals[cols.index("active")] = 1 if card.get("active", 1) else 0
        vals[cols.index("level")] = int(card.get("level") or 1)
        if card.get("id"):
            self.conn.execute(f"UPDATE cards SET {', '.join(c + '=?' for c in cols)} WHERE id=?",
                              (*vals, card["id"]))
            cid = card["id"]
        else:
            cur = self.conn.execute(f"INSERT INTO cards({', '.join(cols)}) VALUES "
                                    f"({', '.join('?' * len(cols))})", vals)
            cid = cur.lastrowid
        self.conn.commit()
        if old:
            self.purge_media({old[k] for k in ("image_path", "audio_path")
                              if old.get(k) and old.get(k) != card.get(k)})
        return cid

    def delete_card(self, card_id):
        """Usuwa kartę i fizycznie jej zdjęcie oraz nagranie (jeśli nie używa ich inna karta)."""
        card = self.get_card(card_id)
        self.conn.execute("DELETE FROM cards WHERE id=?", (card_id,))
        self.conn.commit()
        if card:
            self.log_audit("card_deleted", f"Usunięto kartę: {card.get('label', '')} (ID {card_id})")
            return self.purge_media({card.get("image_path"), card.get("audio_path")} - {None, ""})
        return []

    # ---------- poziomy i postępy ----------
    def child_card_filter(self, child):
        """Argumenty list_cards dla Trybu Dziecka wg poziomu dziecka."""
        lvl = int(child.get("current_level") or 1)
        if child.get("level_filter") == "current":
            return {"only_level": lvl}
        return {"max_level": lvl}

    def set_mastered(self, child_id, card_id, mastered: bool):
        self.conn.execute(
            "INSERT INTO card_progress(child_id, card_id, mastered, mastered_at) VALUES (?,?,?,?) "
            "ON CONFLICT(child_id, card_id) DO UPDATE SET mastered=excluded.mastered, "
            "mastered_at=excluded.mastered_at",
            (child_id, card_id, int(mastered), _now() if mastered else None))
        self.conn.commit()
        self.log(child_id, "word_mastered" if mastered else "word_unmastered", {"card_id": card_id,
                 "label": (self.get_card(card_id) or {}).get("label")})

    def level_words(self, child_id, level):
        """Karty poziomu z informacją o zaliczeniu i liczbie ćwiczeń (dotknięć) dziecka."""
        rows = self.conn.execute(
            "SELECT c.*, cat.name AS category, COALESCE(p.mastered,0) AS mastered, p.mastered_at, "
            "COALESCE(ev.n, 0) AS practiced "
            "FROM cards c LEFT JOIN categories cat ON cat.id=c.category_id "
            "LEFT JOIN card_progress p ON p.card_id=c.id AND p.child_id=? "
            "LEFT JOIN ("
            "  SELECT CAST(json_extract(payload,'$.card_id') AS INTEGER) AS cid, COUNT(*) AS n "
            "  FROM events WHERE child_id=? AND type='card_tap' GROUP BY cid"
            ") ev ON ev.cid=c.id "
            "WHERE (c.child_id IS NULL OR c.child_id=?) AND c.level=? AND c.active=1 "
            "ORDER BY cat.sort_order, c.sort_order, c.id", (child_id, child_id, child_id, level))
        return [dict(r) for r in rows]

    def level_summary(self, child_id):
        """{poziom: (zaliczone, wszystkie)}"""
        rows = self.conn.execute(
            "SELECT c.level AS level, COUNT(*) AS total, SUM(COALESCE(p.mastered,0)) AS done "
            "FROM cards c LEFT JOIN card_progress p ON p.card_id=c.id AND p.child_id=? "
            "WHERE (c.child_id IS NULL OR c.child_id=?) AND c.active=1 GROUP BY c.level",
            (child_id, child_id))
        return {r["level"]: (r["done"] or 0, r["total"]) for r in rows}

    # ---------- dziennik audytowy Panelu Opiekuna ----------
    def log_audit(self, action: str, detail: str = ""):
        self.conn.execute("INSERT INTO audit_log(ts, action, detail) VALUES (?,?,?)",
                          (_now(), action, detail or ""))
        self.conn.commit()

    def list_audit(self, limit: int = 200):
        return [dict(r) for r in self.conn.execute(
            "SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,))]

    # ---------- dziennik ----------
    def log(self, child_id, type_, payload=None):
        self.conn.execute("INSERT INTO events(child_id, ts, type, payload) VALUES (?,?,?,?)",
                          (child_id, _now(), type_,
                           json.dumps(payload, ensure_ascii=False) if payload is not None else None))
        self.conn.commit()

    def list_events(self, child_id, limit=500):
        return [dict(r) for r in self.conn.execute(
            "SELECT * FROM events WHERE child_id=? ORDER BY id DESC LIMIT ?", (child_id, limit))]

    def stats(self, child_id):
        rows = self.conn.execute(
            "SELECT substr(ts,1,10) AS day, "
            "SUM(type='card_tap') AS taps, SUM(type='sentence_spoken') AS sentences "
            "FROM events WHERE child_id=? GROUP BY day ORDER BY day DESC LIMIT 30", (child_id,))
        return [dict(r) for r in rows]

    def top_cards(self, child_id, limit=10):
        rows = self.conn.execute(
            "SELECT json_extract(payload,'$.label') AS label, COUNT(*) AS n FROM events "
            "WHERE child_id=? AND type='card_tap' GROUP BY label ORDER BY n DESC LIMIT ?",
            (child_id, limit))
        return [dict(r) for r in rows]

    # ---------- v1.1: jedna miara postepow cwiczen (zob. exercise_log.py) ----------
    def log_exercise(self, child_id, key, trials, hits, meta=None):
        """Jedno bieganie cwiczenia: ile prob i ile dobrych odpowiedzi."""
        self.conn.execute(
            "INSERT INTO exercise_runs(child_id, exercise_key, ts, trials, hits, meta) "
            "VALUES (?,?,?,?,?,?)",
            (child_id, str(key), _now(), int(trials), int(hits),
             json.dumps(meta, ensure_ascii=False) if meta else None))
        self.conn.commit()

    def exercise_stats(self, child_id, key, limit=5):
        """Ostatnie biegania danego cwiczenia (najnowsze pierwsze)."""
        return [dict(r) for r in self.conn.execute(
            "SELECT id, ts, trials, hits, meta FROM exercise_runs "
            "WHERE child_id=? AND exercise_key=? ORDER BY id DESC LIMIT ?",
            (child_id, str(key), int(limit)))]

    def exercise_summary(self, child_id, limit=20):
        """Zbiorczo per cwiczenie: liczba biegow, prob, trafien i skutecznosc."""
        rows = self.conn.execute(
            "SELECT exercise_key, COUNT(*) AS runs, SUM(trials) AS trials, SUM(hits) AS hits, "
            "MAX(ts) AS last_at FROM exercise_runs WHERE child_id=? "
            "GROUP BY exercise_key ORDER BY runs DESC LIMIT ?",
            (child_id, int(limit)))
        out = []
        for r in rows:
            d = dict(r)
            trials = int(d["trials"] or 0)
            hits = int(d["hits"] or 0)
            d["accuracy"] = round(hits / trials, 3) if trials else 0.0
            out.append(d)
        return out
