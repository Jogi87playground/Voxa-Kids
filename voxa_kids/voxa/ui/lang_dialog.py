"""Okno wyboru języka przy pierwszym uruchomieniu oraz pobierania modułów językowych EN/RU/ZH."""
import os
import threading

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QButtonGroup, QDialog, QFileDialog, QHBoxLayout, QLabel,
                               QMessageBox, QProgressBar, QPushButton, QRadioButton, QVBoxLayout,
                               QWidget)

from .. import APP_BRAND, APP_NAME, i18n, lang_packs


# Wielojęzyczne teksty okna startowego (zanim użytkownik wybierze język!)
_WELCOME_TEXTS = {
    "pl": {
        "btn_ok": "Dalej / Uruchom program ▶",
        "btn_dl": "📥 Pobierz moduł głosu teraz (~63 MB)",
        "btn_zip": "📦 Zainstaluj moduł z pliku .zip (offline)…",
        "btn_skip": "⏭ Uruchom bez pobierania (lekki tryb / głos Windows)",
        "ready": "✓ Gotowy offline (głos zainstalowany)",
        "module": "☁ Moduł dodatkowy (interfejs gotowy; głos ~63 MB na żądanie)",
        "ask_title": "Moduł głosu dla języka: {name}",
        "ask_body": (
            "Interfejs oraz wszystkie ćwiczenia w języku {name} są już gotowe!\n\n"
            "Aby aplikacja była lekka, naturalny głos lektora Piper ({voice}, ok. 63 MB) "
            "jest pobierany jako dodatkowy moduł tylko wtedy, gdy go potrzebujesz.\n\n"
            "Co chcesz zrobić?"
        ),
    },
    "en": {
        "btn_ok": "Continue / Start program ▶",
        "btn_dl": "📥 Download neural voice module now (~63 MB)",
        "btn_zip": "📦 Install module from .zip file (offline)…",
        "btn_skip": "⏭ Start without downloading (light mode / Windows voice)",
        "ready": "✓ Ready offline (voice installed)",
        "module": "☁ Add-on module (UI ready; ~63 MB voice on demand)",
        "ask_title": "Voice module for: {name}",
        "ask_body": (
            "The interface and exercises in {name} are ready!\n\n"
            "To keep the main app lightweight, the offline Piper neural voice ({voice}, ~63 MB) "
            "is downloaded as an optional module on demand.\n\n"
            "How would you like to proceed?"
        ),
    },
    "ru": {
        "btn_ok": "Дальше / Запустить программу ▶",
        "btn_dl": "📥 Скачать голосовой модуль сейчас (~63 МБ)",
        "btn_zip": "📦 Установить модуль из .zip файла (офлайн)…",
        "btn_skip": "⏭ Запустить без загрузки (лёгкий режим / голос Windows)",
        "ready": "✓ Готово офлайн (голос установлен)",
        "module": "☁ Дополнительный модуль (интерфейс готов; голос ~63 МБ по запросу)",
        "ask_title": "Голосовой модуль: {name}",
        "ask_body": (
            "Интерфейс и упражнения на языке «{name}» уже готовы!\n\n"
            "Чтобы основная программа оставалась лёгкой, нейронный голос Piper ({voice}, ~63 МБ) "
            "загружается как дополнительный модуль по необходимости.\n\n"
            "Выберите действие:"
        ),
    },
    "zh": {
        "btn_ok": "继续 / 启动程序 ▶",
        "btn_dl": "📥 立即下载神经语音模块（约 63 MB）",
        "btn_zip": "📦 从本地 .zip 文件安装模块（离线）…",
        "btn_skip": "⏭ 暂不下载直接启动（轻量模式 / 系统语音）",
        "ready": "✓ 离线就绪（已安装语音包）",
        "module": "☁ 附加模块（界面已就绪；约 63 MB 语音包按需下载）",
        "system": "✓ 界面已就绪（使用 Windows 中文语音）",
        "ask_title": "语音模块：{name}",
        "ask_body": (
            "{name} 界面与练习已准备就绪！\n\n"
            "为保持主程序轻量化，离线 Piper 神经语音包（{voice}，约 63 MB）作为附加模块按需下载。\n\n"
            "请选择："
        ),
    },
}


class ModuleDownloadDialog(QDialog):
    """Okno pobierania modułu językowego w tle z paskiem postępu i przyciskiem Anuluj."""

    def __init__(self, code: str, parent=None):
        super().__init__(parent)
        self.code = code
        self.error = None
        self.result = None
        self._cancel = False
        self._done = False
        self._bytes_done = 0
        self._bytes_total = 0
        self._fname = ""

        mod = lang_packs.LANGUAGE_MODULES.get(code, lang_packs.LANGUAGE_MODULES["en"])
        self.setWindowTitle(f"{APP_NAME} · {mod['flag']} {mod['native']}")
        self.setMinimumWidth(460)
        lay = QVBoxLayout(self)
        self.lbl = QLabel(f"<b>{mod['flag']} {mod['native']}</b> — pobieranie modułu / downloading module…")
        self.lbl.setWordWrap(True)
        lay.addWidget(self.lbl)

        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setValue(0)
        lay.addWidget(self.bar)

        self.sub = QLabel("")
        lay.addWidget(self.sub)

        btn_cancel = QPushButton("✕ Cancel / Anuluj")
        btn_cancel.clicked.connect(self._request_cancel)
        lay.addWidget(btn_cancel, 0, Qt.AlignRight)

        self._timer = QTimer(self, interval=80)
        self._timer.timeout.connect(self._poll)
        self._thread = threading.Thread(target=self._worker, daemon=True)

    def showEvent(self, ev):
        super().showEvent(ev)
        if not self._thread.is_alive() and not self._done:
            self._timer.start()
            self._thread.start()

    def _request_cancel(self):
        self._cancel = True

    def _on_progress(self, done: int, total: int, fname: str):
        self._bytes_done = done
        self._bytes_total = total
        self._fname = fname

    def _worker(self):
        try:
            self.result = lang_packs.download_language_module(
                self.code,
                on_progress=self._on_progress,
                cancel_check=lambda: self._cancel,
            )
        except Exception as exc:
            self.error = str(exc)
        finally:
            self._done = True

    def _poll(self):
        if self._bytes_total > 0:
            pct = min(100, int(self._bytes_done * 100 / self._bytes_total))
            self.bar.setRange(0, 100)
            self.bar.setValue(pct)
            mb_d = self._bytes_done / (1024 * 1024)
            mb_t = self._bytes_total / (1024 * 1024)
            self.sub.setText(f"{self._fname}:  {mb_d:.1f} / {mb_t:.1f} MB ({pct}%)")
        elif self._bytes_done > 0:
            self.bar.setRange(0, 0)
            mb_d = self._bytes_done / (1024 * 1024)
            self.sub.setText(f"{self._fname}:  {mb_d:.1f} MB")

        if self._done:
            self._timer.stop()
            if self.error:
                self.reject()
            else:
                self.accept()


class LanguageWelcomeDialog(QDialog):
    """Wybór języka przy pierwszym starcie programu (PL wbudowany, EN/RU/ZH jako moduły)."""

    def __init__(self, current_code: str = "pl", parent=None):
        super().__init__(parent)
        self.selected_code = current_code if current_code in lang_packs.LANGUAGE_MODULES else "pl"
        self.setWindowTitle(f"{APP_BRAND} · {APP_NAME} — Language / Język / Язык / 语言")
        self.setMinimumWidth(600)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 18, 22, 18)
        lay.setSpacing(12)

        head = QLabel(
            f"<div style='font-size:13px; color:#777;'>{APP_BRAND}</div>"
            f"<div style='font-size:24px; font-weight:bold;'>{APP_NAME}</div>"
            "<div style='font-size:15px; margin-top:4px;'>"
            "Wybierz język programu · Choose language · Выберите язык · 选择程序语言"
            "</div>"
        )
        head.setWordWrap(True)
        lay.addWidget(head)

        self.group = QButtonGroup(self)
        self._status_labels = {}
        self._radios = {}

        for code, mod in lang_packs.LANGUAGE_MODULES.items():
            card = QWidget()
            card.setObjectName("langCard")
            card.setStyleSheet(
                "QWidget#langCard { background:#FFFDF9; border:2px solid #E3D5C0; border-radius:12px; }"
            )
            cl = QHBoxLayout(card)
            cl.setContentsMargins(14, 10, 14, 10)
            rb = QRadioButton(f"{mod['flag']}   {mod['native']}")
            rb.setStyleSheet("font-size:19px; font-weight:bold;")
            rb.setChecked(code == self.selected_code)
            self.group.addButton(rb)
            self._radios[code] = rb
            rb.toggled.connect(lambda on, c=code: on and self._on_select(c))

            right_col = QVBoxLayout()
            sub = QLabel(mod["subtitle"])
            sub.setStyleSheet("color:#555; font-size:12px;")
            sub.setWordWrap(True)
            st = QLabel()
            st.setStyleSheet("font-size:12px; font-weight:bold;")
            self._status_labels[code] = st
            right_col.addWidget(sub)
            right_col.addWidget(st)

            cl.addWidget(rb, 2)
            cl.addLayout(right_col, 3)
            lay.addWidget(card)

        note = QLabel(
            "<span style='color:#666; font-size:12px;'>"
            "Polski pakiet głosowy jest wbudowany. Dodatkowe języki działają jako lekkie moduły – "
            "głos lektora EN i RU (~63 MB) możesz pobrać przy wyborze albo później w Ustawieniach. "
            "Po chińsku czyta głos systemu Windows."
            "</span>"
        )
        note.setWordWrap(True)
        lay.addWidget(note)

        btn_row = QHBoxLayout()
        self.b_zip = QPushButton()
        self.b_zip.clicked.connect(self._import_zip)
        self.b_ok = QPushButton()
        self.b_ok.setDefault(True)
        self.b_ok.setMinimumHeight(46)
        self.b_ok.setStyleSheet(
            "background:#F28C38; color:white; font-weight:bold; font-size:16px; "
            "padding:8px 22px; border-radius:10px;"
        )
        self.b_ok.clicked.connect(self._confirm)
        btn_row.addWidget(self.b_zip)
        btn_row.addStretch(1)
        btn_row.addWidget(self.b_ok)
        lay.addLayout(btn_row)

        self._refresh_statuses()
        self._on_select(self.selected_code)

    def _refresh_statuses(self):
        for code, lbl in self._status_labels.items():
            t = _WELCOME_TEXTS.get(code, _WELCOME_TEXTS["en"])
            if not lang_packs.has_piper_voice(code):
                lbl.setText(t.get("system", ""))
                lbl.setStyleSheet("color:#8A5600; font-size:12px; font-weight:bold;")
            elif lang_packs.is_voice_installed(code):
                lbl.setText(t["ready"])
                lbl.setStyleSheet("color:#278048; font-size:12px; font-weight:bold;")
            else:
                lbl.setText(t["module"])
                lbl.setStyleSheet("color:#8A5600; font-size:12px; font-weight:bold;")

    def _on_select(self, code: str):
        self.selected_code = code
        t = _WELCOME_TEXTS.get(code, _WELCOME_TEXTS["en"])
        self.b_ok.setText(t["btn_ok"])
        self.b_zip.setText(t["btn_zip"])

    def _import_zip(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Import language module (.zip)", os.path.expanduser("~"), "ZIP (*.zip)"
        )
        if not path:
            return
        try:
            res = lang_packs.install_offline_pack(path)
        except lang_packs.LangPackError as exc:
            QMessageBox.warning(self, APP_NAME, str(exc))
            return
        self._refresh_statuses()
        QMessageBox.information(self, APP_NAME, f"OK ({len(res['files'])} files installed).")

    def _confirm(self):
        code = self.selected_code
        if code != "pl" and lang_packs.has_piper_voice(code) and not lang_packs.is_voice_installed(code):
            t = _WELCOME_TEXTS.get(code, _WELCOME_TEXTS["en"])
            mod = lang_packs.LANGUAGE_MODULES[code]
            box = QMessageBox(self)
            box.setWindowTitle(t["ask_title"].format(name=mod["native"]))
            box.setText(t["ask_body"].format(name=mod["native"], voice=mod["voice"]))
            b_dl = box.addButton(t["btn_dl"], QMessageBox.AcceptRole)
            b_zip = box.addButton(t["btn_zip"], QMessageBox.ActionRole)
            b_skip = box.addButton(t["btn_skip"], QMessageBox.DestructiveRole)
            box.addButton("✕", QMessageBox.RejectRole)
            box.exec()
            clicked = box.clickedButton()
            if clicked is b_dl:
                dl = ModuleDownloadDialog(code, self)
                if dl.exec() != QDialog.Accepted:
                    QMessageBox.warning(
                        self, APP_NAME,
                        f"Nie udało się pobrać modułu głosowego / Download failed:\n{dl.error}\n\n"
                        "Program uruchomi się w trybie lekkim (możesz pobrać głos później w Ustawieniach)."
                    )
            elif clicked is b_zip:
                self._import_zip()
                if not lang_packs.is_voice_installed(code):
                    return
            elif clicked is not b_skip:
                return
        self.accept()
