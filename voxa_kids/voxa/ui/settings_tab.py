"""Zakładka „Ustawienia” w Panelu Opiekuna: PIN, kod odzyskiwania, lektor, język, biblioteka symboli i kopia zapasowa."""
import os

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout,
                               QGroupBox, QHBoxLayout, QHeaderView, QInputDialog, QLabel, QLineEdit,
                               QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from .. import APP_NAME, i18n, lang_packs, symbols
from ..config import (APP_VOICES_DIR, APP_VOICES_FALLBACK_DIR, BACKUP_DIR, DATA_DIR, VOICES_DIR,
                      data_location_text)
from ..i18n import tr
from .lang_dialog import LanguageWelcomeDialog, ModuleDownloadDialog
from .theme import muted


class SettingsTab(QWidget):
    cardsChanged = Signal()

    def __init__(self, db, speaker, parent=None):
        super().__init__(parent)
        self.db = db
        self.speaker = speaker
        self.child_id = None

        lay = QVBoxLayout(self)
        g = QGroupBox(tr("Bezpieczeństwo"))
        f = QFormLayout(g)
        self.s_pin = QLineEdit()
        self.s_pin.setEchoMode(QLineEdit.Password)
        self.s_pin.setPlaceholderText(tr("4–8 cyfr"))
        b_pin = QPushButton(tr("Zmień PIN"))
        b_pin.clicked.connect(self._change_pin)
        row = QHBoxLayout()
        row.addWidget(self.s_pin)
        row.addWidget(b_pin)
        f.addRow(tr("Nowy PIN opiekuna:"), row)
        self.s_pin_hint = QLabel()
        f.addRow("", self.s_pin_hint)

        rec_row = QHBoxLayout()
        b_rec = QPushButton(tr("🔑 Wygeneruj kod odzyskiwania PIN"))
        b_rec.setToolTip(tr("Jednorazowy kod (offline), który pozwala ustawić nowy PIN bez utraty danych."))
        b_rec.clicked.connect(self._generate_recovery_code)
        self.s_rec_hint = QLabel()
        rec_row.addWidget(b_rec)
        rec_row.addWidget(self.s_rec_hint, 1)
        f.addRow(tr("Odzyskiwanie PIN:"), rec_row)

        self.s_pin_start = QCheckBox(tr("Pytaj o PIN przy starcie programu (Panel Opiekuna)"))
        self.s_pin_start.setChecked(self.db.get_setting("pin_on_start", "1") == "1")
        self.s_pin_start.toggled.connect(lambda on: self.db.set_setting("pin_on_start", "1" if on else "0"))
        f.addRow("", self.s_pin_start)
        b_audit = QPushButton(tr("📋 Dziennik zmian opiekuna (audyt)"))
        b_audit.setToolTip(tr("Historia zmian PIN-u, profili, usuniętych kart, kopii zapasowych i importów .voxa."))
        b_audit.clicked.connect(self._show_audit)
        f.addRow(tr("Audyt zmian:"), b_audit)
        f.addRow("", QLabel(tr("<span style='color:{muted}'>PIN i kod odzyskiwania są zapisane wyłącznie jako skróty PBKDF2 "
            "z losową solą. Po 5 błędnych próbach wpisywanie blokuje się na 30 s (kolejne blokady "
            "dłużej, maks. 5 min).</span>", muted=muted())))
        lay.addWidget(g)

        g2 = QGroupBox(tr("Lektor (offline)"))
        f2 = QFormLayout(g2)
        self.s_backend = QLabel()
        f2.addRow(tr("Silnik:"), self.s_backend)
        row2 = QHBoxLayout()
        self.s_model = QLineEdit()
        self.s_model.setReadOnly(True)
        b_model = QPushButton(tr("Wybierz model .onnx…"))
        b_model.clicked.connect(self._pick_model)
        row2.addWidget(self.s_model, 1)
        row2.addWidget(b_model)
        f2.addRow(tr("Model Piper:"), row2)
        f2.addRow("", QLabel(tr("Model pobierzesz poleceniem:  <code>python scripts\\download_voice.py</code>")))
        b_t = QPushButton(tr("▶ Test lektora"))
        b_t.clicked.connect(lambda: self.speaker.speak_text(tr("Cześć! Jestem Uklara. Ja chcę się bawić."),
                                                            self._child_rate()))
        f2.addRow("", b_t)
        lay.addWidget(g2)
        lay.addWidget(self._build_language_box())

        g4 = QGroupBox(tr("Własna biblioteka symboli AAC (100% offline)"))
        f4 = QVBoxLayout(g4)
        self.s_sym_info = QLabel()
        self.s_sym_info.setWordWrap(True)
        f4.addWidget(self.s_sym_info)
        sym_row = QHBoxLayout()
        b_assign = QPushButton(tr("✨ Przypisz symbole do kart bez obrazka"))
        b_assign.clicked.connect(self._assign_symbols)
        b_imp = QPushButton(tr("📥 Importuj paczkę symboli (.zip)…"))
        b_imp.clicked.connect(self._import_symbol_pack)
        b_open_sym = QPushButton(tr("📂 Otwórz folder symboli"))
        b_open_sym.clicked.connect(self._open_symbols_dir)
        sym_row.addWidget(b_assign)
        sym_row.addWidget(b_imp)
        sym_row.addWidget(b_open_sym)
        sym_row.addStretch(1)
        f4.addLayout(sym_row)
        f4.addWidget(QLabel(tr("<span style='color:{muted}'>Program korzysta wyłącznie z wbudowanych symboli Aquarius Codex "
            "(SVG) oraz Twoich własnych grafik w folderze media\\symbols — bez pobierania zewnętrznych "
            "baz i bez ograniczeń licencyjnych NC.</span>", muted=muted())))
        lay.addWidget(g4)

        g3 = QGroupBox(tr("Dane i kopia zapasowa"))
        f3 = QVBoxLayout(g3)
        loc = QLabel(tr("Wszystko jest lokalnie, bez chmury.<br><b>Miejsce danych:</b> ") + data_location_text())
        loc.setWordWrap(True)
        loc.setTextInteractionFlags(Qt.TextSelectableByMouse)
        f3.addWidget(loc)
        f3.addWidget(QLabel(tr("<span style='color:{muted}'>Wersja na pendrive: połóż pusty plik <b>portable.txt</b> obok "
            "VoxaKids.exe (albo uruchom z <b>--portable</b>), a dane będą w folderze <b>data</b> obok "
            "programu.</span>", muted=muted())))
        self.backup_row = QHBoxLayout()
        b_bak = QPushButton(tr("💾 Utwórz kopię zapasową (.zip)…"))
        b_bak.setStyleSheet("font-weight:bold;")
        b_bak.clicked.connect(self._backup)
        b_res = QPushButton(tr("♻ Przywróć z kopii…"))
        b_res.clicked.connect(self._restore)
        self.backup_row.addWidget(b_bak)
        self.backup_row.addWidget(b_res)
        self.backup_row.addStretch(1)
        f3.addLayout(self.backup_row)
        row3 = QHBoxLayout()
        b_open = QPushButton(tr("Otwórz folder danych"))
        b_open.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(DATA_DIR)))
        b_sweep = QPushButton(tr("🧹 Usuń nieużywane zdjęcia i nagrania"))
        b_sweep.setToolTip(tr("Kasuje z dysku pliki z media\\photos i media\\recordings, których nie używa żadna karta, "
            "lekcja ani plan (np. porzucone nagrania)."))
        b_sweep.clicked.connect(self._sweep_media)
        row3.addWidget(b_open)
        row3.addWidget(b_sweep)
        row3.addStretch(1)
        f3.addLayout(row3)
        lay.addWidget(g3)
        lay.addStretch(1)
        self.refresh()

    def set_child(self, child_id):
        self.child_id = child_id

    def _child_rate(self):
        c = self.db.get_child(self.child_id) if self.child_id else None
        return float(c["speech_rate"]) if c else 1.0

    def refresh(self):
        tts = self.speaker.tts
        self.s_backend.setText(tts.describe())
        self.s_model.setText(tts.model_path)
        default = self.db.pin_is_default()
        self.s_pin_hint.setText(tr("⚠ Używasz domyślnego PIN-u 1234. Zmień go.") if default else tr("PIN ustawiony."))
        self.s_pin_hint.setStyleSheet("color:#b35a00;" if default else "color:#3a7;")
        has_rec = self.db.has_recovery_code()
        self.s_rec_hint.setText(tr("Jednorazowy kod odzyskiwania jest ustawiony.") if has_rec
                                else tr("Brak kodu – wygeneruj na wypadek zapomnienia PIN-u."))
        self.s_rec_hint.setStyleSheet("color:#3a7;" if has_rec else f"color:{muted(True)};")
        all_sym = symbols.list_all(self.db.data_dir)
        builtin_n = sum(1 for s in all_sym if s["source"] == "builtin")
        user_n = sum(1 for s in all_sym if s["source"] == "user")
        self.s_sym_info.setText(tr("Dostępne symbole: <b>{n}</b> (wbudowane: {builtin_n}, własne użytkownika: {user_n}).", n=len(all_sym), builtin_n=builtin_n, user_n=user_n))

    def _change_pin(self):
        pin = self.s_pin.text().strip()
        try:
            self.db.set_pin(pin)
        except ValueError as e:
            QMessageBox.information(self, APP_NAME, str(e))
            return
        self.s_pin.clear()
        self.refresh()
        QMessageBox.information(self, APP_NAME, tr("PIN zmieniony.\n\nWskazówka: wygeneruj i zapisz na kartce jednorazowy kod odzyskiwania PIN-u."))

    def _generate_recovery_code(self):
        if self.db.has_recovery_code():
            if QMessageBox.question(self, APP_NAME, tr("Wygenerować nowy kod odzyskiwania?\nPoprzedni kod przestanie działać.")) != QMessageBox.Yes:
                return
        code = self.db.create_recovery_code()
        self.refresh()
        box = QMessageBox(self)
        box.setWindowTitle(tr("Jednorazowy kod odzyskiwania PIN-u"))
        box.setText(tr("Twój jednorazowy kod odzyskiwania PIN-u:\n\n    {code}\n\nZapisz go w bezpiecznym miejscu (np. "
            "na kartce). Program nie przechowuje tego kodu w postaci jawnej i nie wyświetli go ponownie.", code=code))
        b_save = box.addButton(tr("💾 Zapisz do pliku .txt…"), QMessageBox.ActionRole)
        box.addButton(tr("Zamknij"), QMessageBox.AcceptRole)
        box.exec()
        if box.clickedButton() is b_save:
            path, _ = QFileDialog.getSaveFileName(self, tr("Zapisz kod odzyskiwania"),
                                                  os.path.join(os.path.expanduser("~"), "VoxaKids_kod_PIN.txt"),
                                                  tr("Plik tekstowy (*.txt)"))
            if path:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(tr("AC Uklara Kids – jednorazowy kod odzyskiwania PIN-u:\n{code}\n", code=code))

    def _assign_symbols(self):
        cards = [c for c in self.db.list_cards(include_inactive=True) if not c.get("image_path")]
        added = 0
        for c in cards:
            rel = symbols.find_best(c["label"], self.db.data_dir)
            if rel:
                c["image_path"] = rel
                self.db.save_card(c)
                added += 1
        self.cardsChanged.emit()
        QMessageBox.information(self, APP_NAME,
                                tr("Przypisano symbole z biblioteki do {added} kart.", added=added) if added
                                else tr("Wszystkie pasujące karty mają już przypisany obrazek lub symbol."))

    def _import_symbol_pack(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("Importuj paczkę symboli (.zip)"), "", tr("Archiwum ZIP (*.zip)"))
        if not path:
            return
        try:
            res = symbols.import_pack(path, self.db.data_dir)
        except Exception as e:
            QMessageBox.warning(self, APP_NAME, str(e))
            return
        self.refresh()
        self.cardsChanged.emit()
        QMessageBox.information(self, APP_NAME,
                                tr("Zaimportowano symboli: {added} (pominięto: {skipped}).\nMożesz teraz użyć ich w zakładce "
                                    "„Karty AAC” albo kliknąć „Przypisz symbole do kart bez obrazka”.", added=res['added'], skipped=res['skipped']))

    def _open_symbols_dir(self):
        d = symbols.user_dir(self.db.data_dir)
        os.makedirs(d, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(d))

    def _backup(self):
        from ..bridge import backup
        pw = ""
        if backup.password_supported():
            pw, ok = QInputDialog.getText(self, tr("Kopia zapasowa"), tr("Hasło do kopii (zostaw puste = bez hasła).\nZapamiętaj je – bez hasła kopii nie da się "
                "odtworzyć:"),
                                          QLineEdit.Password)
            if not ok:
                return
            if pw:
                pw2, ok = QInputDialog.getText(self, tr("Kopia zapasowa"), tr("Powtórz hasło:"), QLineEdit.Password)
                if not ok or pw2 != pw:
                    QMessageBox.warning(self, APP_NAME, tr("Hasła się różnią. Kopia nie została utworzona."))
                    return
        os.makedirs(BACKUP_DIR, exist_ok=True)
        path, _ = QFileDialog.getSaveFileName(self, tr("Zapisz kopię zapasową"),
                                              os.path.join(BACKUP_DIR, backup.backup_name()), "ZIP (*.zip)")
        if not path:
            return
        try:
            backup.create_backup(self.db, path, pw or None)
        except Exception as e:
            QMessageBox.warning(self, APP_NAME, tr("Nie udało się utworzyć kopii:\n{e}", e=e))
            return
        self.db.log_audit("backup_created", tr("Kopia zapasowa ({x}): {x2}", x="AES-256" if pw else tr("bez hasła"), x2=os.path.basename(path)))
        size = os.path.getsize(path) / 1024 / 1024
        extra = (tr("\n\nKopia jest zaszyfrowana (AES-256). Otworzysz ją w AC Uklara Kids albo w 7-Zip/WinRAR.")
                 if pw else tr("\n\nWskazówka: trzymaj kopię na pendrive lub dysku zewnętrznym."))
        QMessageBox.information(self, APP_NAME, tr("Zapisano kopię ({size} MB):\n{path}{extra}", size=f"{size:.1f}", path=path, extra=extra))

    def _restore(self):
        from ..bridge import backup
        path, _ = QFileDialog.getOpenFileName(self, tr("Wybierz kopię zapasową"), DATA_DIR, "ZIP (*.zip)")
        if not path:
            return
        pw = ""
        if backup.is_encrypted(path):
            pw, ok = QInputDialog.getText(self, tr("Przywracanie"), tr("Hasło do kopii:"), QLineEdit.Password)
            if not ok:
                return
        if QMessageBox.question(self, APP_NAME, tr("Przywrócić dane z kopii?\n\nObecne dane nie zostaną skasowane: trafią do folderu "
            "„_przed_przywroceniem_…”. Program zamknie się; po ponownym uruchomieniu będą dane z kopii.")) != QMessageBox.Yes:
            return
        try:
            backup.stage_restore(path, self.db.data_dir, pw or None)
        except Exception as e:
            QMessageBox.warning(self, APP_NAME, tr("Nie można przywrócić tej kopii:\n{e}", e=e))
            return
        self.db.log_audit("backup_restore_staged", tr("Zaplanowano przywrócenie kopii: {x}", x=os.path.basename(path)))
        QMessageBox.information(self, APP_NAME, tr("Kopia jest gotowa do przywrócenia. Uruchom program ponownie."))
        self.window().close()

    def _sweep_media(self):
        removed = self.db.sweep_orphan_media(min_age_s=600)
        QMessageBox.information(self, APP_NAME, tr("Usunięto nieużywanych plików: {n}.", n=len(removed)) if removed
                                else tr("Nie ma nieużywanych plików."))

    @staticmethod
    def _voices_start_dir():
        """Katalog startowy dialogu modelu: pierwszy z (VOICES_DIR, APP_VOICES_DIR,
        APP_VOICES_FALLBACK_DIR), który MA choć jeden plik *.onnx.

        Sam os.path.isdir() nic nie wnosi – config.py zawsze tworzy pusty VOICES_DIR, więc
        dialog otwierałby pusty folder zamiast _internal\voices z modelem lektora. Dopiero
        gdy nigdzie nie ma modelu, wracamy do pierwszego istniejącego katalogu.
        """
        candidates = (VOICES_DIR, APP_VOICES_DIR, APP_VOICES_FALLBACK_DIR)
        for d in candidates:
            try:
                if any(fn.lower().endswith(".onnx") for fn in os.listdir(d)):
                    return d
            except OSError:
                continue
        return next((d for d in candidates if os.path.isdir(d)), VOICES_DIR)

    def _pick_model(self):
        # Głos lektora jest zasobem programu: w .exe leży w _internal\voices, a nie w data\voices
        # (tam są dane dziecka). Otwieramy tam, gdzie faktycznie leży plik *.onnx.
        start = self._voices_start_dir()
        path, _ = QFileDialog.getOpenFileName(self, tr("Model głosu Piper"), start, "Piper (*.onnx)")
        if path:
            self.speaker.tts.set_model(path)
            lang = i18n.current()
            self.db.set_setting("voice_model" if lang == "pl" else f"voice_model_{lang}", path)
            self.refresh()

    def _show_audit(self):
        dlg = QDialog(self)
        dlg.setWindowTitle(tr("{app_name} · Dziennik zmian opiekuna", app_name=APP_NAME))
        dlg.resize(720, 440)
        lay = QVBoxLayout(dlg)
        lay.addWidget(QLabel(tr("Lokalny rejestr ważnych zmian w Panelu Opiekuna (PIN, profile, karty, kopie, importy .voxa):")))
        tbl = QTableWidget(0, 3)
        tbl.setHorizontalHeaderLabels([tr("Czas"), tr("Zdarzenie"), tr("Szczegóły")])
        tbl.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        tbl.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        tbl.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        tbl.verticalHeader().setVisible(False)
        tbl.setEditTriggers(QTableWidget.NoEditTriggers)
        rows = self.db.list_audit(200)
        tbl.setRowCount(len(rows))
        for r, item in enumerate(rows):
            tbl.setItem(r, 0, QTableWidgetItem((item.get("ts") or "").replace("T", " ")))
            tbl.setItem(r, 1, QTableWidgetItem(item.get("action") or ""))
            tbl.setItem(r, 2, QTableWidgetItem(item.get("detail") or ""))
        lay.addWidget(tbl, 1)
        bb = QDialogButtonBox(QDialogButtonBox.Close)
        bb.rejected.connect(dlg.reject)
        lay.addWidget(bb)
        dlg.exec()

    # język programu (plik lang/xx.json)
    def _build_language_box(self):
        g = QGroupBox(tr("Język interfejsu i lektora"))
        f = QFormLayout(g)
        self.s_lang = QComboBox()
        for code, name in i18n.available().items():
            label = name if code == "pl" else f"{name} · " + tr("moduł dodatkowy")
            self.s_lang.addItem(label, code)
        self.s_lang.setCurrentIndex(max(0, self.s_lang.findData(self.db.get_setting("language") or i18n.current())))
        self.s_lang.currentIndexChanged.connect(self._lang_changed)
        f.addRow(tr("Język interfejsu:"), self.s_lang)

        mod_row = QHBoxLayout()
        self.b_dl_voice = QPushButton("📥 " + tr("Pobierz moduł głosu (~63 MB)"))
        self.b_dl_voice.clicked.connect(self._download_selected_lang_module)
        self.b_zip_lang = QPushButton("📦 " + tr("Zainstaluj moduł z pliku .zip…"))
        self.b_zip_lang.clicked.connect(self._import_lang_zip)
        self.b_welcome_lang = QPushButton("🌐 " + tr("Okno wyboru języka…"))
        self.b_welcome_lang.clicked.connect(self._open_welcome_lang)
        mod_row.addWidget(self.b_dl_voice)
        mod_row.addWidget(self.b_zip_lang)
        mod_row.addWidget(self.b_welcome_lang)
        mod_row.addStretch(1)
        f.addRow(tr("Moduły językowe:"), mod_row)

        self.s_lang_info = QLabel()
        self.s_lang_info.setWordWrap(True)
        self.s_lang_info.setTextInteractionFlags(Qt.TextSelectableByMouse)
        f.addRow("", self.s_lang_info)
        self._lang_info()
        return g

    def _lang_info(self):
        code = self.s_lang.currentData() or "pl"
        m = i18n.lang_meta(code)
        voice = m.get("voice") or "Windows"
        have = lang_packs.is_voice_installed(code)
        if hasattr(self, "b_dl_voice"):
            self.b_dl_voice.setEnabled(code != "pl" and not have and lang_packs.has_piper_voice(code))
        parts = [
            tr("Każdy język to osobny plik w folderze „lang” obok programu; można go podmienić bez reinstalacji."),
            tr("Głos lektora: {voice}", voice=voice) + (
                "" if not lang_packs.has_piper_voice(code)
                else " – ✓ " + tr("moduł zainstalowany offline") if have
                else " – ☁ " + tr("moduł niepobrany (kliknij „Pobierz moduł głosu”, aby dociągnąć ~63 MB)")
            ),
        ]
        if m.get("status"):
            parts.append(tr("Stan tłumaczenia: {status}", status=m["status"]))
        self.s_lang_info.setText(f"<span style='color:{muted(True)}'>" + "<br>".join(parts) + "</span>")

    def _download_selected_lang_module(self):
        code = self.s_lang.currentData() or "pl"
        if code == "pl":
            return
        dlg = ModuleDownloadDialog(code, self)
        if dlg.exec() == QDialog.Accepted:
            self._lang_info()
            if code == i18n.current():
                self.speaker.tts.set_model(lang_packs.resolve_voice_model(self.db, code))
                self.refresh()
            QMessageBox.information(self, APP_NAME, tr("Pobrano i aktywowano moduł głosu lektora!"))
        elif dlg.error:
            QMessageBox.warning(self, APP_NAME, dlg.error)

    def _import_lang_zip(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("Zainstaluj moduł z pliku .zip…"),
                                              os.path.expanduser("~"), "ZIP (*.zip)")
        if not path:
            return
        try:
            res = lang_packs.install_offline_pack(path, data_dir=self.db.data_dir)
        except lang_packs.LangPackError as exc:
            QMessageBox.warning(self, APP_NAME, str(exc))
            return
        self._lang_info()
        cur = i18n.current()
        self.speaker.tts.set_model(lang_packs.resolve_voice_model(self.db, cur))
        self.refresh()
        QMessageBox.information(self, APP_NAME, f"OK ({len(res['files'])})")

    def _open_welcome_lang(self):
        cur = self.db.get_setting("language") or i18n.current()
        dlg = LanguageWelcomeDialog(current_code=cur, parent=self)
        if dlg.exec() == QDialog.Accepted:
            self.db.set_setting("language", dlg.selected_code)
            self.db.set_setting("language_chosen", "1")
            idx = self.s_lang.findData(dlg.selected_code)
            if idx >= 0:
                self.s_lang.blockSignals(True)
                self.s_lang.setCurrentIndex(idx)
                self.s_lang.blockSignals(False)
            self._lang_info()
            if dlg.selected_code != i18n.current():
                QMessageBox.information(self, APP_NAME, tr("Język zmieni się po ponownym uruchomieniu programu."))

    def _lang_changed(self, *_):
        self._lang_info()
        code = self.s_lang.currentData()
        if code and code != (self.db.get_setting("language") or "pl"):
            self.db.set_setting("language", code)
            QMessageBox.information(self, APP_NAME, tr("Język zmieni się po ponownym uruchomieniu programu."))
