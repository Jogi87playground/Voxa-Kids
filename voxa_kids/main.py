"""AC Uklara Kids – uruchomienie.

    python main.py                      Panel Opiekuna (po wpisaniu PIN-u)
    python main.py --child              od razu Tryb Dziecka (pierwszy profil)
    python main.py --child="Ola"        od razu Tryb Dziecka dla profilu „Ola”
    python main.py --child=2            … albo dla profilu o ID 2
    python main.py --portable           dane w folderze data obok programu (pendrive)
    python main.py --demo               tryb pokazowy dla konsultantów (3 profile z historią, osobna baza)

Ten sam zestaw parametrów działa z VoxaKids.exe (np. w skrótach na pulpicie).
"""
import hashlib
import logging
import os
import sys

NO_CHILD = object()


def parse_child_arg(argv):
    """Wartość parametru --child: NO_CHILD (brak), None (sam --child) albo tekst (imię/ID)."""
    for i, a in enumerate(argv[1:], start=1):
        if a == "--child":
            nxt = argv[i + 1] if i + 1 < len(argv) else None
            return nxt if nxt and not nxt.startswith("--") else None
        if a.startswith("--child="):
            return a.split("=", 1)[1].strip().strip('"').strip("'") or None
    return NO_CHILD


def _instance_server_name(data_dir):
    """Unikalna nazwa gniazda per katalog danych (nie blokuje równoległego --demo / --portable)."""
    digest = hashlib.sha256(os.path.abspath(data_dir).lower().encode("utf-8")).hexdigest()[:16]
    return f"AquariusCodex.VoxaKids.{digest}"


def _acquire_single_instance(server_name, on_raise):
    """Zwraca (already_running, server). Jeśli instancja już działa, prosi ją o wysunięcie okna."""
    from PySide6.QtNetwork import QLocalServer, QLocalSocket

    probe = QLocalSocket()
    probe.connectToServer(server_name)
    if probe.waitForConnected(200):
        probe.write(b"RAISE")
        probe.flush()
        probe.waitForBytesWritten(200)
        probe.disconnectFromServer()
        return True, None

    QLocalServer.removeServer(server_name)
    server = QLocalServer()
    if not server.listen(server_name):
        return False, None

    def _handle_connection():
        while server.hasPendingConnections():
            conn = server.nextPendingConnection()
            if conn is not None:
                conn.waitForReadyRead(100)
                conn.readAll()
                conn.disconnectFromServer()
                conn.deleteLater()
        on_raise()

    server.newConnection.connect(_handle_connection)
    return False, server


def _raise_active_window(app, win_ref):
    target = win_ref[0]
    if target is None:
        visible = [w for w in app.topLevelWidgets() if w.isVisible()]
        target = visible[0] if visible else None
    if target is not None:
        if target.isMinimized():
            target.showNormal()
        target.raise_()
        target.activateWindow()


def resolve_child(db, child_spec):
    """Profil dla parametru --child: (profil albo None, komunikat dla użytkownika).

    Wyodrębnione z main(), żeby dało się to przetestować bez GUI i bez budowania okna:
    pusta baza dzieci oraz nieznany profil muszą dawać czytelny komunikat, a nie crash.
    """
    from voxa import i18n

    if child_spec is NO_CHILD:
        return None, ""
    kids = db.list_children()
    if not kids:
        return None, i18n.tr("Brak profili dzieci w bazie. Dodaj profil w Panelu Opiekuna.")
    if child_spec is None:
        return kids[0], ""
    child = db.find_child(child_spec)
    if child is None:
        names = ", ".join(f"{c['name']} (ID {c['id']})" for c in kids)
        return None, i18n.tr(
            "Nie znaleziono profilu „{spec}”. Dostępne profile: {names}."
        ).format(spec=child_spec, names=names)
    return child, ""


def _shutdown_speaker(speaker):
    if speaker is None:
        return
    for method_name in ("shutdown", "close", "stop"):
        fn = getattr(speaker, method_name, None)
        if callable(fn):
            try:
                fn()
            except Exception:
                pass
            break


def main():
    from PySide6.QtGui import QFont, QIcon
    from PySide6.QtWidgets import QApplication, QMessageBox

    from voxa import APP_NAME, i18n, lang_packs
    from voxa.config import ICON_PATH, IS_DEMO, MIGRATED_FROM, DATA_DIR, THERAPY_NOTE
    from voxa.bridge.backup import apply_pending_restore
    from voxa.db import Database
    from voxa.demo import seed_demo
    from voxa.logging_setup import install_logging
    from voxa.speaker import Speaker
    from voxa.tts import TTSEngine
    from voxa.ui import wheel_guard
    from voxa.ui.lang_dialog import LanguageWelcomeDialog
    from voxa.ui.main_window import MainWindow
    from voxa.ui.widgets import PinDialog

    if os.name == "nt":
        try:  # własna ikona na pasku zadań Windows (zamiast ikony Pythona)
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("AquariusCodex.VoxaKids")
        except Exception:
            pass

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    if os.path.exists(ICON_PATH):
        app.setWindowIcon(QIcon(ICON_PATH))
    app.setFont(QFont("Segoe UI", 10))
    wheel_guard.install(app)          # v0.6.2: rolka nie zmienia pól bez kliknięcia

    win_ref = [None]
    already_running, instance_server = _acquire_single_instance(
        _instance_server_name(DATA_DIR),
        lambda: _raise_active_window(app, win_ref),
    )
    if already_running:
        sys.exit(0)

    restored_from = None
    restore_error = None
    try:
        restored_from = apply_pending_restore(DATA_DIR)   # przed otwarciem logu i bazy
    except Exception as exc:
        restore_error = exc

    install_logging(DATA_DIR)
    if restore_error is not None:
        logging.getLogger(__name__).exception("Błąd przywracania kopii zapasowej", exc_info=restore_error)
        QMessageBox.critical(
            None,
            APP_NAME,
            i18n.tr("Nie udało się przywrócić kopii zapasowej:\n{err}").format(err=restore_error),
        )

    db = None
    speaker = None
    rc = 0
    try:
        db = Database()
        if IS_DEMO:
            seed_demo(db)
        child_arg = parse_child_arg(sys.argv)
        if child_arg is NO_CHILD and not IS_DEMO and db.get_setting("language_chosen") != "1":
            ldlg = LanguageWelcomeDialog(current_code=db.get_setting("language") or "pl")
            if os.path.exists(ICON_PATH):
                ldlg.setWindowIcon(QIcon(ICON_PATH))
            if not ldlg.exec():
                sys.exit(0)
            db.set_setting("language", ldlg.selected_code)
            db.set_setting("language_chosen", "1")
        lang = i18n.set_language(db.get_setting("language") or "pl")   # v0.9: plik lang/xx.json

        child, note = resolve_child(db, child_arg)

        # Weryfikacja PIN przed budową MainWindow i ładowaniem modelu TTS
        if child is None:
            if not IS_DEMO and db.get_setting("pin_on_start", "1") == "1":
                hint = i18n.tr("Domyślny PIN to 1234 – zmień go w Ustawieniach.") if db.pin_is_default() else ""
                if note:
                    hint = (note + "\n" + hint).strip()
                dlg = PinDialog(db.try_pin, None, mode="startup", hint=hint)
                if os.path.exists(ICON_PATH):
                    dlg.setWindowIcon(QIcon(ICON_PATH))
                if not dlg.exec():
                    sys.exit(0)
            elif note:
                QMessageBox.warning(None, APP_NAME, note)

        model = lang_packs.resolve_voice_model(db, lang)
        speaker = Speaker(TTSEngine(model))

        win = MainWindow(db, speaker)
        win_ref[0] = win

        if child is not None:
            # Skrót „Tryb Dziecka”: przełączamy widok PRZED pokazaniem okna, żeby Panel Opiekuna
            # nie błysnął ani na ułamek sekundy. enter_child() woła showFullScreen() na jeszcze
            # niewidocznym oknie, więc potem NIE wolamy show_fitted() (showMaximized() nadpisałoby
            # pełny ekran i dziecko widziało pasek zadań).
            cid = child["id"]
            win.start_session(cid, lambda: win.enter_child(cid))
            if not win.isVisible():
                win.showFullScreen()
        else:
            win.show_fitted()
            if restored_from:
                QMessageBox.information(
                    win,
                    APP_NAME,
                    i18n.tr(
                        "Przywrócono dane z kopii zapasowej.\nPoprzednie dane zachowano w:\n{path}"
                    ).format(path=restored_from),
                )
            if not IS_DEMO and db.get_setting("therapy_note_v06") != "1":
                # v0.6: jednorazowa informacja, że program uzupełnia terapię (także w stopce i raportach)
                QMessageBox.information(win, APP_NAME, i18n.tr(THERAPY_NOTE))
                db.set_setting("therapy_note_v06", "1")
            if MIGRATED_FROM:
                QMessageBox.information(
                    win,
                    APP_NAME,
                    i18n.tr(
                        "Dane programu zostały skopiowane do nowego, bezpiecznego miejsca:\n"
                        "{new_dir}\n\nStary folder (nie został zmieniony):\n{old_dir}"
                    ).format(new_dir=DATA_DIR, old_dir=MIGRATED_FROM),
                )

        rc = app.exec()
    finally:
        _shutdown_speaker(speaker)
        if instance_server is not None:
            instance_server.close()
        if db is not None:
            db.close()
    sys.exit(rc)


if __name__ == "__main__":
    main()
