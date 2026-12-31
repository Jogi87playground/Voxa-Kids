"""Kreator instalatora Windows (Setup Wizard) dla Aquarius Codex · AC Uklara Kids.

Obsługuje:
  1. Graficzny, wielojęzyczny instalator krok po kroku (PL / EN / RU / ZH):
     - powitanie i akceptacja licencji (LICENCJA.txt / LICENSE),
     - wybór katalogu docelowego (domyślnie %LOCALAPPDATA%\\Programs\\Aquarius Codex\\Voxa Kids –
       działa bez uprawnień administratora; można wskazać dowolny folder),
     - skrót na Pulpicie oraz folder w Menu Start (AC Uklara Kids, Tryb Demo, Poradnik HTML, Odinstaluj),
     - rejestracja w systemie Windows („Zainstalowane aplikacje” / HKCU Uninstall),
     - wygenerowanie bezpiecznego deinstalatora Uninstall_VoxaKids.bat (usuwa pliki programu,
       NIGDY nie kasuje danych terapeutycznych dziecka w %LOCALAPPDATA%\\VoxaKids),
     - opcja uruchomienia programu oraz otwarcia Poradnika HTML (docks/) po zakończeniu.
  2. Tryb cichy (CLI / weryfikacja automatyczna):
     VoxaKids_Setup.exe --silent [--dir="C:\\sciezka"] [--no-shortcuts] [--no-registry]
"""
import argparse
import os
import shutil
import subprocess
import sys
import threading
import webbrowser
import zipfile

APP_BRAND = "Aquarius Codex"
APP_NAME = "AC Uklara Kids"
APP_VERSION = "1.0.1"
UNINSTALL_REG_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\AquariusCodex_VoxaKids"

GUIDE_BY_LANG = {
    "pl": "poradnik_pl.html",
    "en": "guide_en.html",
    "ru": "rukovodstvo_ru.html",
    "zh": "zhinan_zh.html",
}

UI_STRINGS = {
    "pl": {
        "win_title": f"Instalator · {APP_BRAND} {APP_NAME} v{APP_VERSION}",
        "subtitle": "Offline'owa tablica komunikacyjna AAC i pakiet ćwiczeń terapeutycznych",
        "step1": "1. Umowa licencyjna",
        "accept": "Akceptuję warunki umowy licencyjnej (bezpłatny użytek domowy; gabinety za zgodą autora)",
        "step2": "2. Miejsce instalacji i skróty",
        "dir_lbl": "Folder instalacyjny:",
        "browse": "Przeglądaj…",
        "cb_desktop": "Utwórz skrót „AC Uklara Kids” na Pulpicie",
        "cb_startmenu": "Utwórz skróty w Menu Start (Program, Tryb Demo, Poradnik HTML, Odinstaluj)",
        "data_note": "Dane dzieci (zdjęcia, nagrania, postępy) są trzymane osobno w %LOCALAPPDATA%\\VoxaKids – reinstalacja ani aktualizacja nigdy ich nie usuwa.",
        "install_btn": "Zainstaluj ▶",
        "cancel_btn": "Anuluj",
        "installing": "Instalowanie plików programu, głosu offline i poradników HTML…",
        "done_title": "Instalacja zakończona pomyślnie!",
        "cb_launch": "Uruchom AC Uklara Kids po zamknięciu instalatora",
        "cb_guide": "Otwórz ilustrowany Poradnik HTML (docks\\poradnik_pl.html)",
        "finish_btn": "Zakończ",
        "err_title": "Błąd instalacji",
    },
    "en": {
        "win_title": f"Setup · {APP_BRAND} {APP_NAME} v{APP_VERSION}",
        "subtitle": "Offline AAC communication board & neuro-therapeutic exercise suite",
        "step1": "1. License Agreement",
        "accept": "I accept the license terms (free home use; clinics & commercial use require permission)",
        "step2": "2. Destination Folder & Shortcuts",
        "dir_lbl": "Destination folder:",
        "browse": "Browse…",
        "cb_desktop": "Create “AC Uklara Kids” shortcut on Desktop",
        "cb_startmenu": "Create Start Menu shortcuts (App, Demo Mode, HTML Guide, Uninstall)",
        "data_note": "Child profiles, photos & recordings live separately in %LOCALAPPDATA%\\VoxaKids — upgrading or reinstalling never erases them.",
        "install_btn": "Install ▶",
        "cancel_btn": "Cancel",
        "installing": "Extracting program files, offline neural voice and HTML guides…",
        "done_title": "Installation completed successfully!",
        "cb_launch": "Launch AC Uklara Kids when Setup finishes",
        "cb_guide": "Open offline HTML User Guide (docks\\guide_en.html)",
        "finish_btn": "Finish",
        "err_title": "Installation Error",
    },
    "ru": {
        "win_title": f"Установка · {APP_BRAND} {APP_NAME} v{APP_VERSION}",
        "subtitle": "Офлайн-доска коммуникации АДК (AAC) и комплекс развивающих упражнений",
        "step1": "1. Лицензионное соглашение",
        "accept": "Я принимаю условия лицензии (бесплатно для дома; для кабинетов с разрешения автора)",
        "step2": "2. Папка установки и ярлыки",
        "dir_lbl": "Папка установки:",
        "browse": "Обзор…",
        "cb_desktop": "Создать ярлык «AC Uklara Kids» на Рабочем столе",
        "cb_startmenu": "Создать ярлыки в меню «Пуск» (Программа, Демо, HTML-руководство, Удаление)",
        "data_note": "Данные детей (фото, записи голоса, дневник) хранятся отдельно в %LOCALAPPDATA%\\VoxaKids — обновление их не удаляет.",
        "install_btn": "Установить ▶",
        "cancel_btn": "Отмена",
        "installing": "Распаковка файлов программы, голосового пакета и HTML-руководств…",
        "done_title": "Установка успешно завершена!",
        "cb_launch": "Запустить AC Uklara Kids после закрытия установщика",
        "cb_guide": "Открыть офлайн HTML-руководство (docks\\rukovodstvo_ru.html)",
        "finish_btn": "Готово",
        "err_title": "Ошибка установки",
    },
    "zh": {
        "win_title": f"安装向导 · {APP_BRAND} {APP_NAME} v{APP_VERSION}",
        "subtitle": "离线 AAC 辅助沟通板与儿童言语及认知康复训练系统",
        "step1": "1. 许可协议",
        "accept": "我阅读并同意许可协议条款（家庭内部免费使用；机构及商业用途需获作者授权）",
        "step2": "2. 安装路径与快捷方式",
        "dir_lbl": "目标安装文件夹：",
        "browse": "浏览…",
        "cb_desktop": "在桌面上创建“AC Uklara Kids”快捷方式",
        "cb_startmenu": "在“开始”菜单创建快捷方式（主程序、演示模式、离线 HTML 指南、卸载程序）",
        "data_note": "孩子的照片、录音与训练记录独立保存在 %LOCALAPPDATA%\\VoxaKids 中，升级或重装不会丢失数据。",
        "install_btn": "立即安装 ▶",
        "cancel_btn": "取消",
        "installing": "正在安装程序文件、离线语音模型与多语言 HTML 使用指南…",
        "done_title": "安装已成功完成！",
        "cb_launch": "关闭向导后立即启动 AC Uklara Kids",
        "cb_guide": "打开离线 HTML 使用指南 (docks\\zhinan_zh.html)",
        "finish_btn": "完成",
        "err_title": "安装错误",
    },
}


def _resource_dir() -> str:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))


def default_install_dir() -> str:
    local = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local")
    return os.path.join(local, "Programs", "Aquarius Codex", "Voxa Kids")


def find_payload_zip(explicit_path: str = None) -> str:
    if explicit_path and os.path.isfile(explicit_path):
        return explicit_path
    cand = os.path.join(_resource_dir(), "payload.zip")
    if os.path.isfile(cand):
        return cand
    raise FileNotFoundError(f"Brak archiwum instalacyjnego payload.zip ({cand}).")


def read_license_text(lang: str) -> str:
    rdir = _resource_dir()
    preferred = {"pl": "LICENCJA.txt", "en": "LICENSE"}.get(lang, f"LICENSE_{lang}.txt")
    for name in (preferred, "LICENSE", "LICENCJA.txt"):
        for base in (rdir, os.path.dirname(rdir)):
            p = os.path.join(base, name)
            if os.path.isfile(p):
                with open(p, encoding="utf-8", errors="replace") as f:
                    return f.read()
    return f"{APP_BRAND} | {APP_NAME} v{APP_VERSION} — Source Available License (Free Home Use).\nhttps://aquariuscodex.com"


def _create_shortcut(lnk_path: str, target_path: str, work_dir: str, icon_path: str, args: str = ""):
    if os.name != "nt":
        return
    os.makedirs(os.path.dirname(lnk_path), exist_ok=True)
    ps = (
        "$ws = New-Object -ComObject WScript.Shell; "
        "$s = $ws.CreateShortcut($env:VOXA_LNK); "
        "$s.TargetPath = $env:VOXA_TGT; "
        "$s.WorkingDirectory = $env:VOXA_WD; "
        "if ($env:VOXA_ARGS) { $s.Arguments = $env:VOXA_ARGS }; "
        "if ($env:VOXA_ICO) { $s.IconLocation = $env:VOXA_ICO }; "
        "$s.Save()"
    )
    env = os.environ.copy()
    env.update({
        "VOXA_LNK": lnk_path,
        "VOXA_TGT": target_path,
        "VOXA_WD": work_dir,
        "VOXA_ARGS": args,
        "VOXA_ICO": icon_path,
    })
    subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", ps],
        env=env, check=False, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def _write_uninstaller(target_dir: str) -> str:
    uninst_path = os.path.join(target_dir, "Uninstall_VoxaKids.bat")
    script = f"""@echo off
setlocal EnableExtensions
chcp 65001 >nul
echo ========================================================
echo   Odinstalowywanie / Uninstalling {APP_BRAND} {APP_NAME}
echo   Katalog programu: "%~dp0"
echo   (Dane dzieci w %%LOCALAPPDATA%%\\VoxaKids pozostaja bezpieczne)
echo ========================================================
reg delete "HKCU\\{UNINSTALL_REG_KEY}" /f >nul 2>nul
if exist "%USERPROFILE%\\Desktop\\AC Uklara Kids.lnk" del /f /q "%USERPROFILE%\\Desktop\\AC Uklara Kids.lnk" >nul 2>nul
if exist "%USERPROFILE%\\Desktop\\Voxa Kids.lnk" del /f /q "%USERPROFILE%\\Desktop\\Voxa Kids.lnk" >nul 2>nul
if exist "%APPDATA%\\Microsoft\\Windows\\Start Menu\\Programs\\AC Uklara Kids" (
  rmdir /s /q "%APPDATA%\\Microsoft\\Windows\\Start Menu\\Programs\\AC Uklara Kids" >nul 2>nul
)
if exist "%APPDATA%\\Microsoft\\Windows\\Start Menu\\Programs\\Aquarius Codex Voxa Kids" (
  rmdir /s /q "%APPDATA%\\Microsoft\\Windows\\Start Menu\\Programs\\Aquarius Codex Voxa Kids" >nul 2>nul
)
set "SELFDIR=%~dp0"
start "" /min cmd /c "ping 127.0.0.1 -n 3 >nul & rmdir /s /q \\"%SELFDIR:~0,-1%\\""
exit /b 0
"""
    with open(uninst_path, "w", encoding="utf-8") as f:
        f.write(script)
    return uninst_path


def _register_windows_uninstall(target_dir: str, exe_path: str, uninst_path: str, size_kb: int):
    if os.name != "nt":
        return
    import winreg
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, UNINSTALL_REG_KEY, 0, winreg.KEY_WRITE) as key:
        winreg.SetValueEx(key, "DisplayName", 0, winreg.REG_SZ, f"{APP_BRAND} · {APP_NAME}")
        winreg.SetValueEx(key, "DisplayVersion", 0, winreg.REG_SZ, APP_VERSION)
        winreg.SetValueEx(key, "Publisher", 0, winreg.REG_SZ, APP_BRAND)
        winreg.SetValueEx(key, "InstallLocation", 0, winreg.REG_SZ, target_dir)
        winreg.SetValueEx(key, "DisplayIcon", 0, winreg.REG_SZ, f"{exe_path},0")
        winreg.SetValueEx(key, "UninstallString", 0, winreg.REG_SZ, f'"{uninst_path}"')
        winreg.SetValueEx(key, "URLInfoAbout", 0, winreg.REG_SZ, "https://aquariuscodex.com")
        winreg.SetValueEx(key, "NoModify", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(key, "NoRepair", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(key, "EstimatedSize", 0, winreg.REG_DWORD, max(1024, int(size_kb)))


def install_payload(payload_zip: str, target_dir: str, create_desktop: bool = True,
                    create_startmenu: bool = True, register_uninstall: bool = True,
                    lang: str = "pl", on_progress=None) -> dict:
    """Rozpakowuje payload.zip do target_dir, tworzy odinstalator i opcjonalne skróty."""
    target_dir = os.path.abspath(target_dir)
    os.makedirs(target_dir, exist_ok=True)
    total_bytes = 0
    extracted_files = 0

    with zipfile.ZipFile(payload_zip, "r") as zf:
        infos = [i for i in zf.infolist() if not i.is_dir()]
        count = max(1, len(infos))
        for idx, info in enumerate(infos, start=1):
            rel = info.filename.replace("\\", "/")
            # Jeśli archiwum ma wspólny prefiks VoxaKids/, zdejmij go
            if rel.startswith("VoxaKids/"):
                rel = rel[len("VoxaKids/"):]
            if not rel or ".." in rel.split("/"):
                continue
            # W trybie instalacyjnym NIE kopiujemy znacznika portable.txt
            if rel.lower() == "portable.txt":
                continue
            dst = os.path.join(target_dir, *rel.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with zf.open(info) as src, open(dst, "wb") as out:
                while True:
                    chunk = src.read(256 * 1024)
                    if not chunk:
                        break
                    out.write(chunk)
                    total_bytes += len(chunk)
            extracted_files += 1
            if on_progress:
                on_progress(idx, count, rel)

    exe_path = os.path.join(target_dir, "VoxaKids.exe")
    uninst_path = _write_uninstaller(target_dir)
    guide_rel = os.path.join("docks", GUIDE_BY_LANG.get(lang, "index.html"))
    guide_full = os.path.join(target_dir, guide_rel)
    if not os.path.isfile(guide_full):
        guide_full = os.path.join(target_dir, "docks", "index.html")

    if register_uninstall:
        try:
            _register_windows_uninstall(target_dir, exe_path, uninst_path, total_bytes // 1024)
        except OSError:
            pass

    if create_desktop and os.name == "nt":
        desktop = os.path.join(os.environ.get("USERPROFILE") or os.path.expanduser("~"), "Desktop")
        old_lnk = os.path.join(desktop, "Voxa Kids.lnk")       # skrót sprzed zmiany nazwy programu
        if os.path.isfile(old_lnk):
            os.remove(old_lnk)
        _create_shortcut(os.path.join(desktop, "AC Uklara Kids.lnk"), exe_path, target_dir, f"{exe_path},0")

    if create_startmenu and os.name == "nt":
        appdata = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Roaming")
        sm_dir = os.path.join(appdata, "Microsoft", "Windows", "Start Menu", "Programs", "AC Uklara Kids")
        shutil.rmtree(os.path.join(os.path.dirname(sm_dir), "Aquarius Codex Voxa Kids"), ignore_errors=True)  # stara nazwa
        _create_shortcut(os.path.join(sm_dir, "AC Uklara Kids.lnk"), exe_path, target_dir, f"{exe_path},0")
        _create_shortcut(os.path.join(sm_dir, "AC Uklara Kids (Demo).lnk"), exe_path, target_dir, f"{exe_path},0", "--demo")
        if os.path.isfile(guide_full):
            _create_shortcut(os.path.join(sm_dir, "Poradnik - User Guide (HTML).lnk"), guide_full, target_dir, f"{exe_path},0")
        _create_shortcut(os.path.join(sm_dir, "Uninstall AC Uklara Kids.lnk"), uninst_path, target_dir, f"{exe_path},0")

    return {
        "target_dir": target_dir,
        "exe_path": exe_path,
        "guide_path": guide_full,
        "uninstaller": uninst_path,
        "files": extracted_files,
        "bytes": total_bytes,
    }


def run_gui(payload_zip: str):
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    root = tk.Tk()
    root.geometry("720x590")
    root.minsize(680, 560)
    root.configure(bg="#FFF9F0")
    ico = os.path.join(_resource_dir(), "voxa.ico")
    if os.path.isfile(ico):
        try:
            root.iconbitmap(ico)
        except Exception:
            pass

    lang_var = tk.StringVar(value="pl")
    accept_var = tk.BooleanVar(value=False)
    dir_var = tk.StringVar(value=default_install_dir())
    desktop_var = tk.BooleanVar(value=True)
    startmenu_var = tk.BooleanVar(value=True)
    launch_var = tk.BooleanVar(value=True)
    guide_var = tk.BooleanVar(value=True)

    # Nagłówek + przełącznik języka
    head = tk.Frame(root, bg="#FFFFFF", bd=0, highlightthickness=1, highlightbackground="#E8D8C3")
    head.pack(fill="x")
    head_left = tk.Frame(head, bg="#FFFFFF")
    head_left.pack(side="left", padx=18, pady=12)
    tk.Label(head_left, text=f"{APP_BRAND} · {APP_NAME} v{APP_VERSION}", font=("Segoe UI", 16, "bold"),
             bg="#FFFFFF", fg="#2C241B").pack(anchor="w")
    lbl_sub = tk.Label(head_left, text="", font=("Segoe UI", 10), bg="#FFFFFF", fg="#6B5E4F")
    lbl_sub.pack(anchor="w")

    lang_bar = tk.Frame(head, bg="#FFFFFF")
    lang_bar.pack(side="right", padx=16, pady=12)

    body = tk.Frame(root, bg="#FFF9F0")
    body.pack(fill="both", expand=True, padx=20, pady=12)

    # Sekcja 1: licencja
    lbl_s1 = tk.Label(body, text="", font=("Segoe UI", 11, "bold"), bg="#FFF9F0", fg="#E87D24")
    lbl_s1.pack(anchor="w")
    lic_frame = tk.Frame(body, bg="#FFFFFF", highlightthickness=1, highlightbackground="#E8D8C3")
    lic_frame.pack(fill="both", expand=True, pady=(4, 6))
    lic_scroll = ttk.Scrollbar(lic_frame)
    lic_scroll.pack(side="right", fill="y")
    lic_text = tk.Text(lic_frame, height=8, wrap="word", font=("Consolas", 9),
                       yscrollcommand=lic_scroll.set, bg="#FFFFFF", fg="#2C241B", relief="flat", padx=8, pady=6)
    lic_text.pack(side="left", fill="both", expand=True)
    lic_scroll.config(command=lic_text.yview)

    cb_accept = tk.Checkbutton(body, variable=accept_var, text="", bg="#FFF9F0", activebackground="#FFF9F0",
                               font=("Segoe UI", 10, "bold"))
    cb_accept.pack(anchor="w", pady=(0, 8))

    # Sekcja 2: katalog i skróty
    lbl_s2 = tk.Label(body, text="", font=("Segoe UI", 11, "bold"), bg="#FFF9F0", fg="#E87D24")
    lbl_s2.pack(anchor="w")
    dir_row = tk.Frame(body, bg="#FFF9F0")
    dir_row.pack(fill="x", pady=4)
    lbl_dir = tk.Label(dir_row, text="", font=("Segoe UI", 10), bg="#FFF9F0")
    lbl_dir.pack(side="left", padx=(0, 8))
    ent_dir = ttk.Entry(dir_row, textvariable=dir_var)
    ent_dir.pack(side="left", fill="x", expand=True, padx=(0, 8))
    btn_browse = ttk.Button(dir_row, text="")
    btn_browse.pack(side="right")

    cb_desk = tk.Checkbutton(body, variable=desktop_var, text="", bg="#FFF9F0", activebackground="#FFF9F0",
                             font=("Segoe UI", 10))
    cb_desk.pack(anchor="w")
    cb_sm = tk.Checkbutton(body, variable=startmenu_var, text="", bg="#FFF9F0", activebackground="#FFF9F0",
                           font=("Segoe UI", 10))
    cb_sm.pack(anchor="w")
    lbl_note = tk.Label(body, text="", wraplength=670, justify="left", font=("Segoe UI", 9),
                        bg="#FFF9F0", fg="#6B5E4F")
    lbl_note.pack(anchor="w", pady=(4, 6))

    prog_lbl = tk.Label(body, text="", font=("Segoe UI", 9), bg="#FFF9F0", fg="#2C241B")
    prog_bar = ttk.Progressbar(body, orient="horizontal", mode="determinate", maximum=100)

    # Stopka
    foot = tk.Frame(root, bg="#FFFFFF", highlightthickness=1, highlightbackground="#E8D8C3")
    foot.pack(fill="x", side="bottom")
    btn_cancel = ttk.Button(foot, text="", command=root.destroy)
    btn_cancel.pack(side="left", padx=18, pady=12)
    btn_install = tk.Button(
        foot, text="", font=("Segoe UI", 11, "bold"), bg="#E87D24", fg="#FFFFFF",
        activebackground="#D16B17", activeforeground="#FFFFFF", relief="flat", padx=22, pady=7,
    )
    btn_install.pack(side="right", padx=18, pady=10)

    installed_result = {}

    def update_btn_state(*_):
        btn_install.config(state=("normal" if accept_var.get() else "disabled"),
                           bg=("#E87D24" if accept_var.get() else "#C8BEB2"))

    accept_var.trace_add("write", update_btn_state)

    def apply_lang(code: str):
        lang_var.set(code)
        t = UI_STRINGS[code]
        root.title(t["win_title"])
        lbl_sub.config(text=t["subtitle"])
        lbl_s1.config(text=t["step1"])
        cb_accept.config(text=t["accept"])
        lbl_s2.config(text=t["step2"])
        lbl_dir.config(text=t["dir_lbl"])
        btn_browse.config(text=t["browse"])
        cb_desk.config(text=t["cb_desktop"])
        cb_sm.config(text=t["cb_startmenu"])
        lbl_note.config(text=t["data_note"])
        btn_install.config(text=t["install_btn"])
        btn_cancel.config(text=t["cancel_btn"])
        lic_text.config(state="normal")
        lic_text.delete("1.0", "end")
        lic_text.insert("1.0", read_license_text(code))
        lic_text.config(state="disabled")
        update_btn_state()

    for code, label in (("pl", "🇵🇱 PL"), ("en", "🇬🇧 EN"), ("ru", "🇷🇺 RU"), ("zh", "🇨🇳 ZH")):
        tk.Button(
            lang_bar, text=label, font=("Segoe UI", 9, "bold"), relief="groove", padx=8, pady=3,
            command=lambda c=code: apply_lang(c),
        ).pack(side="left", padx=2)

    def pick_dir():
        chosen = filedialog.askdirectory(initialdir=dir_var.get() or os.path.expanduser("~"))
        if chosen:
            dir_var.set(os.path.normpath(chosen))

    btn_browse.config(command=pick_dir)

    def show_done_view():
        t = UI_STRINGS[lang_var.get()]
        for w in body.winfo_children():
            w.pack_forget()
        done_box = tk.Frame(body, bg="#FFFFFF", highlightthickness=1, highlightbackground="#E8D8C3", padx=24, pady=24)
        done_box.pack(fill="both", expand=True, pady=12)
        tk.Label(done_box, text="✓  " + t["done_title"], font=("Segoe UI", 16, "bold"),
                 bg="#FFFFFF", fg="#278048").pack(anchor="w", pady=(0, 10))
        tk.Label(done_box, text=installed_result.get("target_dir", ""), font=("Consolas", 10),
                 bg="#FFFFFF", fg="#6B5E4F").pack(anchor="w", pady=(0, 18))
        tk.Checkbutton(done_box, variable=launch_var, text=t["cb_launch"], bg="#FFFFFF",
                       activebackground="#FFFFFF", font=("Segoe UI", 11)).pack(anchor="w", pady=4)
        tk.Checkbutton(done_box, variable=guide_var, text=t["cb_guide"], bg="#FFFFFF",
                       activebackground="#FFFFFF", font=("Segoe UI", 11)).pack(anchor="w", pady=4)

        def finish():
            if guide_var.get() and os.path.isfile(installed_result.get("guide_path", "")):
                webbrowser.open("file:///" + installed_result["guide_path"].replace("\\", "/"))
            if launch_var.get() and os.path.isfile(installed_result.get("exe_path", "")):
                subprocess.Popen([installed_result["exe_path"]], cwd=installed_result["target_dir"])
            root.destroy()

        btn_cancel.pack_forget()
        btn_install.config(text=t["finish_btn"], state="normal", bg="#278048", command=finish)

    def start_install():
        if not accept_var.get():
            return
        t = UI_STRINGS[lang_var.get()]
        btn_install.config(state="disabled")
        btn_cancel.config(state="disabled")
        btn_browse.config(state="disabled")
        prog_lbl.config(text=t["installing"])
        prog_lbl.pack(anchor="w", pady=(4, 2))
        prog_bar.pack(fill="x", pady=(0, 6))

        state = {"pct": 0, "file": "", "done": False, "err": None}

        def worker():
            try:
                res = install_payload(
                    payload_zip,
                    dir_var.get(),
                    create_desktop=desktop_var.get(),
                    create_startmenu=startmenu_var.get(),
                    register_uninstall=True,
                    lang=lang_var.get(),
                    on_progress=lambda i, tot, fn: state.update(pct=int(i * 100 / tot), file=fn),
                )
                installed_result.update(res)
            except Exception as exc:
                state["err"] = str(exc)
            finally:
                state["done"] = True

        def poll():
            prog_bar["value"] = state["pct"]
            if state["file"]:
                prog_lbl.config(text=f"{t['installing']} ({state['pct']}%)  {state['file'][:56]}")
            if state["done"]:
                if state["err"]:
                    messagebox.showerror(t["err_title"], state["err"])
                    btn_cancel.config(state="normal")
                    btn_install.config(state="normal")
                else:
                    show_done_view()
                return
            root.after(60, poll)

        threading.Thread(target=worker, daemon=True).start()
        root.after(60, poll)

    btn_install.config(command=start_install)
    apply_lang("pl")
    root.mainloop()


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    norm_argv = ["--silent" if a in ("/S", "/s", "/SILENT", "/VERYSILENT") else a for a in argv]
    ap = argparse.ArgumentParser(prog="VoxaKids_Setup")
    ap.add_argument("--silent", action="store_true", help="Instalacja cicha bez GUI")
    ap.add_argument("--dir", default="", help="Katalog docelowy instalacji")
    ap.add_argument("--payload", default="", help="Jawna ścieżka do payload.zip (do testów)")
    ap.add_argument("--lang", default="pl", choices=["pl", "en", "ru", "zh"])
    ap.add_argument("--no-shortcuts", action="store_true")
    ap.add_argument("--no-registry", action="store_true")
    ns, _ = ap.parse_known_args(norm_argv)

    payload = find_payload_zip(ns.payload or None)
    if ns.silent:
        target = ns.dir or default_install_dir()
        install_payload(
            payload,
            target,
            create_desktop=not ns.no_shortcuts,
            create_startmenu=not ns.no_shortcuts,
            register_uninstall=not ns.no_registry,
            lang=ns.lang,
        )
        return 0

    run_gui(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
