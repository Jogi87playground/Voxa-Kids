"""Wycina z Noto Color Emoji tylko obrazki użyte w aplikacji i wstawia je do czcionka.css.

Użycie: python czcionka_emoji.py <NotoColorEmoji.ttf> <folder assets>
Dzięki temu na każdym tablecie dziecko widzi te same obrazki, bez internetu.
"""
import base64
import pathlib
import re
import subprocess
import sys
import tempfile

from fontTools.ttLib import TTFont

font, assets = sys.argv[1], pathlib.Path(sys.argv[2])
text = "".join(p.read_text("utf-8") for p in sorted([*assets.glob("*.js"), *assets.glob("jezyki/*.js")]))
text = re.sub(r"\\u([0-9A-Fa-f]{4})", "", text)
chars = {c for c in text if ord(c) >= 0x2190} | {"\ufe0f", "\u200d", "\u20e3"}
# strzałki, kółka i trójkąty tekstowe zostają zwykłym pismem
chars -= set("→←↑↓↺↶●○▶◀☰✕✓✔▬◯◻⌫★·−–…•")
chars &= set(map(chr, TTFont(font, lazy=True).getBestCmap()))          # bez chińskich znaków z tłumaczeń
with tempfile.TemporaryDirectory() as tmp:
    out = pathlib.Path(tmp) / "e.ttf"
    subprocess.run([sys.executable, "-m", "fontTools.subset", font, "--output-file=" + str(out), "--layout-features=*",
                    "--glyph-names", "--unicodes=" + ",".join(f"{ord(c):X}" for c in chars)], check=True)
    data = base64.b64encode(out.read_bytes()).decode()
rng = ",".join(f"U+{ord(c):X}" for c in sorted(chars))
(assets / "czcionka.css").write_text(
    '@font-face { font-family:"Voxa Emoji"; src:url(data:font/ttf;base64,' + data + ') format("truetype"); unicode-range:' + rng + "; }\n", "utf-8")
print(len(chars), "znaków,", len(data) // 1024, "KB")
