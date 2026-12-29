"""Pobiera polski głos Piper (pl_PL-gosia-medium, ok. 63 MB) do data/voices/.

Uruchom raz:  python scripts\\download_voice.py   [nazwa_głosu]
Dostępne m.in.: pl_PL-gosia-medium, pl_PL-darkman-medium, pl_PL-mc_speech-medium
"""
import os
import sys
import urllib.request

BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VOICES = os.path.join(ROOT, "data", "voices")


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "pl_PL-gosia-medium"
    lang, speaker, quality = name.split("-")
    os.makedirs(VOICES, exist_ok=True)
    for ext in (".onnx", ".onnx.json"):
        url = f"{BASE}/{lang.split('_')[0]}/{lang}/{speaker}/{quality}/{name}{ext}"
        dst = os.path.join(VOICES, name + ext)
        if os.path.exists(dst) and os.path.getsize(dst) > 1000:
            print("Jest już:", dst)
            continue
        print("Pobieram", url)

        def hook(n, bs, total):
            if total > 0:
                print(f"\r  {min(100, n * bs * 100 // total)}%", end="")
        urllib.request.urlretrieve(url, dst + ".part", hook)
        os.replace(dst + ".part", dst)
        print("\n  zapisano", dst)
    print("Gotowe. Uruchom: python main.py")


if __name__ == "__main__":
    main()
