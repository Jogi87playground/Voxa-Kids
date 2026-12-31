Voxa Lektor
===========

PL: Osobny program na licencji GNU GPL 3.0 lub nowszej (plik COPYING). Zamienia tekst na mowę.
Możesz go kopiować, zmieniać i przekazywać, także bez AC Uklara Kids.

EN: A separate program under the GNU GPL 3.0 or later (see COPYING). It turns text into speech.
You may copy, change and share it, also without AC Uklara Kids.

Kod źródłowy / Source code:
- voxa_lektor.py, VoxaLektor.spec: w tym folderze / in this folder
- Piper 1.9.0 (z / with espeak-ng): https://github.com/OHF-Voice/piper1-gpl/tree/v1.9.0
  https://pypi.org/project/piper-tts/1.9.0/#files (piper_tts-1.9.0.tar.gz)
- ONNX Runtime 1.32.0 (MIT): https://github.com/microsoft/onnxruntime/tree/v1.32.0
- NumPy 2.5.5 (BSD-3-Clause): https://github.com/numpy/numpy/tree/v2.5.5

Budowanie / Build: pyinstaller VoxaLektor.spec
