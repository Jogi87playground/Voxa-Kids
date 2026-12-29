"""PIN: PBKDF2 z losową solą, migracja starego SHA-256, blokada po 5 błędach."""
import hashlib

from voxa import security
from voxa.db import DEFAULT_PIN


def test_hash_has_random_salt_and_verifies():
    a, b = security.hash_pin("4321"), security.hash_pin("4321")
    assert a != b                                   # losowa sól
    assert a.startswith("pbkdf2_sha256$")
    assert security.verify_pin("4321", a) and security.verify_pin("4321", b)
    assert not security.verify_pin("1234", a)


def test_legacy_hash_is_recognised():
    old = hashlib.sha256(b"voxa-kids::2468").hexdigest()
    assert security.is_legacy(old)
    assert security.verify_pin("2468", old)
    assert not security.verify_pin("1111", old)


def test_new_database_uses_pbkdf2_and_default_pin(db):
    assert db.get_setting("pin_hash").startswith("pbkdf2_sha256$")
    assert db.pin_is_default()
    assert db.try_pin(DEFAULT_PIN).ok


def test_legacy_hash_upgraded_after_correct_pin(db):
    db.set_setting("pin_hash", hashlib.sha256(b"voxa-kids::2468").hexdigest())
    assert db.pin_is_legacy()
    assert not db.try_pin("0000").ok
    assert db.pin_is_legacy()                       # zły PIN niczego nie zmienia
    assert db.try_pin("2468").ok
    assert db.get_setting("pin_hash").startswith("pbkdf2_sha256$")
    assert db.try_pin("2468").ok


def test_lockout_after_five_wrong_attempts(db):
    now = [1_000_000.0]
    db.clock = lambda: now[0]
    db.set_pin("5555")
    for i in range(4):
        r = db.try_pin("0000")
        assert not r.ok and r.locked_s == 0 and r.attempts_left == 4 - i
    r = db.try_pin("0000")
    assert not r.ok and r.locked_s == security.LOCK_BASE_S
    # w czasie blokady nawet dobry PIN nie przechodzi (i nie jest sprawdzany)
    now[0] += 10
    r = db.try_pin("5555")
    assert not r.ok and 0 < r.locked_s <= security.LOCK_BASE_S - 10
    assert db.pin_locked_seconds() > 0
    # po blokadzie dobry PIN działa i zeruje liczniki
    now[0] += security.LOCK_BASE_S
    assert db.try_pin("5555").ok
    assert db.get_setting("pin_fails") == "0"


def test_lockout_grows_but_is_capped(db):
    now = [0.0]
    db.clock = lambda: now[0]
    db.set_pin("5555")
    lengths = []
    for _ in range(6):
        for _ in range(security.MAX_ATTEMPTS):
            r = db.try_pin("0000")
        lengths.append(r.locked_s)
        now[0] += r.locked_s + 1
    assert lengths[:3] == [30, 60, 120]
    assert max(lengths) == security.LOCK_MAX_S


def test_set_pin_validation(db):
    import pytest
    for bad in ("12", "abcd", "123456789"):
        with pytest.raises(ValueError):
            db.set_pin(bad)
    db.set_pin("8642")
    assert not db.pin_is_default()
