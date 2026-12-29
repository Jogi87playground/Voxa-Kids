"""Voxa Lektor: mały, samodzielny program, który zamienia tekst na mowę silnikiem Piper.

Copyright (C) 2026 Michał Chałupczak (@jogin87)

Ten program jest wolnym oprogramowaniem: możesz go rozpowszechniać i zmieniać na warunkach
GNU General Public License w wersji 3 albo (według wyboru) dowolnej późniejszej, opublikowanej
przez Free Software Foundation. Program jest rozpowszechniany BEZ ŻADNEJ GWARANCJI.
Pełny tekst licencji: plik COPYING.

Użycie:
    voxa_lektor --model glos.onnx < zadania.jsonl

Każdy wiersz wejścia to jedno zadanie w JSON:
    {"text": "Dzień dobry", "output_file": "dzien_dobry.wav", "length_scale": 1.0}
Po każdym zadaniu program wypisuje jeden wiersz: "ok" albo "error: opis". Koniec wejścia kończy program.
"""
import argparse
import json
import sys
import wave

from piper_tts import PiperVoice, SynthesisConfig


def main() -> int:
    parser = argparse.ArgumentParser(prog="voxa_lektor", description="Text to speech with Piper (GPL-3.0-or-later)")
    parser.add_argument("-m", "--model", required=True, help="Piper voice model (.onnx)")
    args = parser.parse_args()
    for stream in (sys.stdin, sys.stdout):
        stream.reconfigure(encoding="utf-8")

    voice = PiperVoice.load(args.model)
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            job = json.loads(line)
            config = SynthesisConfig(length_scale=float(job.get("length_scale", 1.0)))
            with wave.open(job["output_file"], "wb") as wav:
                voice.synthesize_wav(job["text"], wav, syn_config=config)
            answer = "ok"
        except Exception as exc:
            answer = "error: " + " ".join(f"{type(exc).__name__}: {exc}".split())
        print(answer, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
