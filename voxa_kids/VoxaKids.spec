# -*- mode: python ; coding: utf-8 -*-
import importlib.util
import os
from PyInstaller.utils.hooks import collect_all

# version_info.txt lezy OBOK tym specem. Sciezka wzgledna zalezalaby od katalogu, z ktorego
# wywolano PyInstallera, i cicho dawala .exe bez wersji w Wlasciwosciach.
_SPEC_DIR = os.path.abspath(globals().get("SPECPATH") or os.getcwd())
_VERSION_INFO = os.path.join(_SPEC_DIR, "version_info.txt")


def _safe_collect(pkg_name):
    if importlib.util.find_spec(pkg_name) is None:
        return [], [], []
    return collect_all(pkg_name)


# W datas TRZYMAJMY WYŁĄCZNIE zasoby wbudowane w .exe (sys._MEIPASS).
# lang\ oraz licencje kopiują się OBOK VoxaKids.exe (patrz build_exe.bat), żeby można je było
# podmieniać bez przebudowy programu – dublowanie ich w _internal dałoby dwie rozjechane kopie.
datas = [('assets', 'assets')]

binaries = []
hiddenimports = ['PySide6.QtSvg', 'PySide6.QtNetwork']

for pkg in (
    'sounddevice',
    '_sounddevice_data',
    'pyzipper',
    'Cryptodome',
    'Crypto',
):
    d, b, h = _safe_collect(pkg)
    datas += d
    binaries += b
    hiddenimports += h

hiddenimports = list(dict.fromkeys(hiddenimports))

excludes = [
    'pytest',
    '_pytest',
    'tkinter',
    'unittest',
    'pydoc',
    'doctest',
    # Piper jest na GPL i działa jako osobny program (lektor_piper\\VoxaLektor.spec) – nie dołączaj go tutaj.
    'piper',
    'piper_tts',
    'onnxruntime',
    # SelfTest to kilka MB testów jednostkowych kryptografii – w .exe są bezużyteczne
    # i sypią ostrzeżeniami o brakujących modułach testowych przy każdym buildzie.
    'Cryptodome.SelfTest',
    'Crypto.SelfTest',
]

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=0,
)
# Biblioteki, których program nie używa, a których licencja nie pasuje do licencji AC Uklara Kids:
#  - Qt Virtual Keyboard jest tylko na GPL-3.0 (reszta użytego Qt na LGPL-3.0); PyInstaller dokłada
#    ją sam razem z Qt Quick i Qt Qml, które są potrzebne wyłącznie jej,
#  - PortAudio z ASIO zawiera kod Steinberga; sounddevice i tak ładuje zwykłe libportaudio64bit.dll.
_UNWANTED = ('qt6virtualkeyboard', 'qtvirtualkeyboardplugin', 'qt6quick', 'qt6qml',
             'libportaudio32bit', 'libportaudioarm64', 'libportaudio64bit-asio', 'libportaudio.dylib')


def _wanted(entry):
    return not os.path.basename(entry[0].replace('\\', '/')).lower().startswith(_UNWANTED)


a.binaries = [e for e in a.binaries if _wanted(e)]
a.datas = [e for e in a.datas if _wanted(e)]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='VoxaKids',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['assets/voxa.ico'],
    version=_VERSION_INFO if os.path.isfile(_VERSION_INFO) else None,
    contents_directory='_internal',
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='VoxaKids',
)
