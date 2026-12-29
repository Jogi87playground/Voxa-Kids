"""Buduje samodzielne paczki modułów językowych (.zip) gotowe do wrzucenia na serwer / GitHub Releases.

Użycie:
    python scripts/build_lang_pack.py en
    python scripts/build_lang_pack.py ru --download-voice
    python scripts/build_lang_pack.py all --download-voice

Wygenerowane paczki trafiają do folderu ``dist_lang_packs/voxa_lang_<kod>.zip``.
Aby aplikacja pobierała je z Twojego własnego serwera zamiast z HuggingFace, utwórz obok
``VoxaKids.exe`` plik ``lang/sources.json``:
{
  "pack_url_template": "https://aquariuscodex.com/downloads/voxa/voxa_lang_{code}.zip"
}
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from voxa import lang_packs  # noqa: E402


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dl_voice = "--download-voice" in sys.argv[1:]
    target = args[0] if args else "all"
    codes = ["en", "ru", "zh"] if target == "all" else [target]
    out_dir = os.path.join(ROOT, "dist_lang_packs")
    os.makedirs(out_dir, exist_ok=True)

    for code in codes:
        if dl_voice and not lang_packs.is_voice_installed(code):
            print(f"[{code}] Pobieram model głosu Piper...")
            lang_packs.download_language_module(
                code,
                on_progress=lambda d, t, fn: print(f"\r  {fn}: {d / 1048576:.1f} MB", end=""),
            )
            print()
        out_zip = os.path.join(out_dir, f"voxa_lang_{code}.zip")
        lang_packs.create_offline_pack(code, out_zip)
        sz = os.path.getsize(out_zip) / (1024 * 1024)
        print(f"[{code}] Utworzono paczkę modułu: {out_zip} ({sz:.2f} MB)")


if __name__ == "__main__":
    main()
