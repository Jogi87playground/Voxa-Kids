"""Buduje jednoplikowy graficzny instalator Windows: installer/Aquarius_Codex_Voxa_Kids_v.<VER>_Setup.exe (+ .sha256).

Kroki:
1. Sprawdza zbudowany katalog dist/VoxaKids (wraz z docks/*.html, lang/*.json i _internal/voices).
2. Pakuje zawartość dist/VoxaKids do skompresowanego archiwum build/installer_stage/payload.zip.
3. Kompiluje installer/setup_wizard.py przez PyInstaller (--onefile --windowed) z dołączonym
   payload.zip, ikoną assets/voxa.ico, licencjami i version_info.txt.
4. Zapisuje gotowy instalator w <ROOT>/installer/Aquarius_Codex_Voxa_Kids_v.<VER>_Setup.exe oraz liczy sumę SHA-256.
"""
import hashlib
import os
import shutil
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKSPACE = os.path.dirname(ROOT)
sys.path.insert(0, ROOT)

from voxa import APP_VERSION  # noqa: E402


def _make_payload_zip(dist_dir: str, out_zip: str):
    os.makedirs(os.path.dirname(out_zip), exist_ok=True)
    if os.path.exists(out_zip):
        os.remove(out_zip)
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for base, _, files in os.walk(dist_dir):
            for fn in sorted(files):
                if fn.lower() == "portable.txt":
                    continue
                full = os.path.join(base, fn)
                rel = os.path.relpath(full, dist_dir).replace("\\", "/")
                zf.write(full, rel)


def _write_sha256(file_path: str) -> str:
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        while True:
            chunk = f.read(8 * 1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    digest = h.hexdigest()
    sha_file = file_path + ".sha256"
    with open(sha_file, "w", encoding="utf-8") as out:
        out.write(f"{digest}  {os.path.basename(file_path)}\n")
    return digest


def build_installer() -> str:
    dist_dir = os.path.join(ROOT, "dist", "VoxaKids")
    exe_in_dist = os.path.join(dist_dir, "VoxaKids.exe")
    if not os.path.isfile(exe_in_dist):
        raise RuntimeError(f"Brak zbudowanego programu w {dist_dir}. Uruchom najpierw PyInstaller VoxaKids.spec.")

    docks_in_dist = os.path.join(dist_dir, "docks", "index.html")
    if not os.path.isfile(docks_in_dist):
        from scripts.build_docs import build_all
        build_all([os.path.join(ROOT, "docks"), os.path.join(dist_dir, "docks"), os.path.join(WORKSPACE, "docks")])

    stage = os.path.join(ROOT, "build", "installer_stage")
    if os.path.exists(stage):
        shutil.rmtree(stage)
    os.makedirs(stage, exist_ok=True)

    payload_zip = os.path.join(stage, "payload.zip")
    print("Pakuję zasoby programu do payload.zip...")
    _make_payload_zip(dist_dir, payload_zip)

    out_dir = os.path.join(WORKSPACE, "installer")
    os.makedirs(out_dir, exist_ok=True)
    setup_name = f"Aquarius_Codex_Voxa_Kids_v.{APP_VERSION}_Setup"
    target_exe = os.path.join(out_dir, f"{setup_name}.exe")
    if os.path.exists(target_exe):
        from datetime import datetime
        setup_name = f"Aquarius_Codex_Voxa_Kids_v.{APP_VERSION}_Setup_{datetime.now():%Y%m%d_%H%M}"
        target_exe = os.path.join(out_dir, f"{setup_name}.exe")

    wizard_py = os.path.join(ROOT, "installer", "setup_wizard.py")
    icon_ico = os.path.join(ROOT, "assets", "voxa.ico")
    ver_txt = os.path.join(ROOT, "version_info.txt")

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean",
        "--onefile", "--windowed",
        "--name", setup_name,
        "--distpath", out_dir,
        "--workpath", os.path.join(stage, "pyi_work"),
        "--specpath", stage,
        "--icon", icon_ico,
        "--add-data", f"{payload_zip};.",
        "--add-data", f"{icon_ico};.",
        "--add-data", f"{os.path.join(ROOT, 'LICENCJA.txt')};.",
        "--add-data", f"{os.path.join(ROOT, 'LICENSE')};.",
        "--add-data", f"{os.path.join(ROOT, 'LICENSE_*.txt')};.",
        "--exclude-module", "PySide6",
        "--exclude-module", "numpy",
        "--exclude-module", "onnxruntime",
        "--exclude-module", "sounddevice",
        "--exclude-module", "piper",
        "--exclude-module", "piper_tts",
        "--exclude-module", "pytest",
    ]
    if os.path.isfile(ver_txt):
        cmd.extend(["--version-file", ver_txt])
    cmd.append(wizard_py)

    print(f"Buduję instalator Windows: {target_exe} ...")
    subprocess.run(cmd, check=True)
    digest = _write_sha256(target_exe)
    shutil.rmtree(stage, ignore_errors=True)
    print(f"{digest}  {os.path.basename(target_exe)}")
    return target_exe


if __name__ == "__main__":
    build_installer()
