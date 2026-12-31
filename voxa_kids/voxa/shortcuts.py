"""Skrót na pulpicie „AC Uklara Kids – <imię>” uruchamiający od razu Tryb Dziecka danego profilu."""
import os
import re
import subprocess
import sys

from .config import BASE_DIR, DATA_MODE, ICON_PATH
from .i18n import tr


def launch_command(child_id: int):
    """(program, argumenty, folder roboczy) dla skrótu."""
    args = [f"--child={int(child_id)}"]
    if DATA_MODE == "portable" and "--portable" in sys.argv:
        args.append("--portable")
    if getattr(sys, "frozen", False):
        return sys.executable, args, os.path.dirname(sys.executable)
    exe = sys.executable
    if os.name == "nt":
        w = os.path.join(os.path.dirname(exe), "pythonw.exe")
        if os.path.exists(w):
            exe = w
    return exe, [os.path.join(BASE_DIR, "main.py")] + args, BASE_DIR


def safe_name(name: str) -> str:
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", name).strip() or "dziecko"


def create_desktop_shortcut(child: dict) -> str:
    """Tworzy plik .lnk na pulpicie (Windows). Zwraca jego ścieżkę."""
    if os.name != "nt":
        raise RuntimeError(tr("Skróty na pulpicie są dostępne tylko w systemie Windows."))
    target, args, workdir = launch_command(child["id"])
    lnk_name = f"AC Uklara Kids - {safe_name(child['name'])}.lnk"

    def q(s):  # literał PowerShell w apostrofach
        return "'" + str(s).replace("'", "''") + "'"

    arg_str = " ".join(f'"{a}"' if " " in a else a for a in args)
    icon = (target + ",0") if getattr(sys, "frozen", False) else ICON_PATH
    ps = (
        "$d=[Environment]::GetFolderPath('Desktop');"
        f"$p=Join-Path $d {q(lnk_name)};"
        "$s=(New-Object -ComObject WScript.Shell).CreateShortcut($p);"
        f"$s.TargetPath={q(target)};$s.Arguments={q(arg_str)};$s.WorkingDirectory={q(workdir)};"
        f"$s.IconLocation={q(icon)};$s.Description={q('AC Uklara Kids – Tryb Dziecka: ' + child['name'])};"
        "$s.Save();Write-Output $p"
    )
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                         timeout=30, creationflags=0x08000000)
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip() or tr("PowerShell zwrócił błąd."))
    return out.stdout.strip()
