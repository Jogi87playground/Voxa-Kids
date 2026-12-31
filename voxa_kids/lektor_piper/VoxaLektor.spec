# -*- mode: python ; coding: utf-8 -*-
# Osobny program lektora (GPL-3.0-or-later). AC Uklara Kids nie zawiera Pipera, tylko uruchamia ten plik .exe.
from PyInstaller.utils.hooks import collect_all

datas, binaries, hiddenimports = [], [], []
for pkg in ('piper_tts', 'onnxruntime'):
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hiddenimports += h

a = Analysis(
    ['voxa_lektor.py'],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=['PySide6', 'tkinter', 'pytest', '_pytest', 'torch'],
)
pyz = PYZ(a.pure)
# console=True, bo program czyta zadania ze standardowego wejścia; AC Uklara Kids uruchamia go bez okna.
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='VoxaLektor', upx=False, console=True,
          contents_directory='_internal')
coll = COLLECT(exe, a.binaries, a.datas, upx=False, name='lektor')
