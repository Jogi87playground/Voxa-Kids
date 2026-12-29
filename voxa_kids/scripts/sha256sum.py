"""Suma kontrolna SHA256 dużych plików (paczek portable) — liczone strumieniowo.

Używane przez build_exe.bat. Poprzednia wersja czytała cały ZIP do pamięci
(`open(p,'rb').read()`), co przy paczce ~170 MB dawało zbędny skok RAM-u.

    python scripts/sha256sum.py sciezka/do/paczki.zip [katalog_na_SHA256SUMS.txt]

Domyślnie dopisuje wiersz `<hash>  <nazwa_pliku>` do SHA256SUMS.txt obok pliku.
"""
import hashlib
import os
import sys

CHUNK = 8 * 1024 * 1024


def sha256_file(path: str, chunk: int = CHUNK) -> str:
    """SHA256 pliku, czytając go blokami (stałe zużycie pamięci niezależnie od rozmiaru)."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            block = f.read(chunk)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print("Uzycie: python scripts/sha256sum.py PLIK [PLIK...]", file=sys.stderr)
        return 2
    for path in argv:
        if not os.path.isfile(path):
            print(f"Brak pliku: {path}", file=sys.stderr)
            return 1
        digest = sha256_file(path)
        sums = os.path.join(os.path.dirname(os.path.abspath(path)), "SHA256SUMS.txt")
        with open(sums, "a", encoding="utf-8") as f:
            f.write(f"{digest}  {os.path.basename(path)}\n")
        print(f"{digest}  {os.path.basename(path)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
