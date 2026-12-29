"""PIN opiekuna: PBKDF2-HMAC-SHA256 z losową solą + blokada czasowa po błędnych próbach.

Format zapisu (tabela settings, klucz ``pin_hash``)::

    pbkdf2_sha256$<iteracje>$<sól hex>$<skrót hex>

Stary format (v0.1–v0.3): 64 znaki hex = sha256("voxa-kids::" + PIN) ze stałą solą.
Jest nadal rozpoznawany, a po pierwszym poprawnym wpisaniu PIN-u zamieniany na PBKDF2.
"""
import hashlib
import hmac
import os
import re
import secrets
from dataclasses import dataclass

ALGO = "pbkdf2_sha256"
ITERATIONS = 240_000           # ok. 0,1–0,2 s na zwykłym laptopie
SALT_BYTES = 16
LEGACY_PREFIX = "voxa-kids::"
_LEGACY_RE = re.compile(r"^[0-9a-f]{64}$")
_RECOVERY_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"  # bez 0/O i 1/I

MAX_ATTEMPTS = 5               # po tylu błędach z rzędu włącza się blokada
LOCK_BASE_S = 30               # pierwsza blokada: 30 s, potem 60, 120, 240…
LOCK_MAX_S = 300               # …ale nigdy dłużej niż 5 minut (dziecko może „klikać” PIN)


def legacy_hash(pin: str) -> str:
    return hashlib.sha256((LEGACY_PREFIX + pin).encode("utf-8")).hexdigest()


def hash_pin(pin: str, salt: bytes = None, iterations: int = ITERATIONS) -> str:
    salt = os.urandom(SALT_BYTES) if salt is None else salt
    dk = hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), salt, iterations)
    return f"{ALGO}${iterations}${salt.hex()}${dk.hex()}"


def is_legacy(stored: str) -> bool:
    return bool(stored) and bool(_LEGACY_RE.match(stored))


def verify_pin(pin: str, stored: str) -> bool:
    """Porównanie w stałym czasie. Obsługuje nowy i stary format."""
    if not stored or pin is None:
        return False
    if is_legacy(stored):
        return hmac.compare_digest(legacy_hash(pin), stored)
    try:
        algo, it, salt_hex, dk_hex = stored.split("$")
        if algo != ALGO:
            return False
        dk = hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), bytes.fromhex(salt_hex), int(it))
        return hmac.compare_digest(dk.hex(), dk_hex)
    except (ValueError, TypeError):
        return False


def needs_upgrade(stored: str) -> bool:
    if is_legacy(stored):
        return True
    try:
        algo, it, _, _ = stored.split("$")
        return algo != ALGO or int(it) < ITERATIONS
    except (ValueError, AttributeError):
        return True


def lock_seconds(lockouts: int) -> int:
    """Długość n-tej blokady (n od 1)."""
    return int(min(LOCK_MAX_S, LOCK_BASE_S * (2 ** max(0, lockouts - 1))))


def valid_new_pin(pin: str) -> bool:
    return pin.isdigit() and 4 <= len(pin) <= 8


def generate_recovery_code() -> str:
    """Jednorazowy kod odzyskiwania PIN-u (offline), np. VOXA-4K8M-9P2Q."""
    p1 = "".join(secrets.choice(_RECOVERY_ALPHABET) for _ in range(4))
    p2 = "".join(secrets.choice(_RECOVERY_ALPHABET) for _ in range(4))
    return f"VOXA-{p1}-{p2}"


def normalize_recovery_code(code: str) -> str:
    return re.sub(r"[^0-9A-Za-z]", "", (code or "")).upper()


def hash_recovery_code(code: str) -> str:
    return hash_pin(normalize_recovery_code(code))


def verify_recovery_code(code: str, stored: str) -> bool:
    norm = normalize_recovery_code(code)
    if len(norm) < 8 or not stored:
        return False
    return verify_pin(norm, stored)


@dataclass
class PinResult:
    ok: bool
    locked_s: int = 0          # >0: blokada trwa jeszcze tyle sekund (PIN nie był sprawdzany)
    attempts_left: int = MAX_ATTEMPTS

    def message(self) -> str:
        from .i18n import tr
        if self.ok:
            return ""
        if self.locked_s > 0:
            return tr("Za dużo błędnych prób. Spróbuj ponownie za {s} s.", s=self.locked_s)
        if self.attempts_left <= 2:
            return tr("Nieprawidłowy PIN. Pozostałe próby przed blokadą: {n}.", n=self.attempts_left)
        return tr("Nieprawidłowy PIN.")
