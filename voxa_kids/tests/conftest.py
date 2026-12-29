"""Wspólne ustawienia testów: osobny folder danych, Qt bez okien, czyste zakończenie procesu."""
import os
import sys
import tempfile

# Zanim cokolwiek zaimportuje voxa.config: dane testów w folderze tymczasowym, nigdy w prawdziwych danych.
_TMP = tempfile.mkdtemp(prefix="voxa_test_")
os.environ["VOXA_DATA_DIR"] = _TMP
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402

# Kod wyjścia pytesta. Zapisywany w pytest_sessionfinish, zużywany w pytest_unconfigure.
_EXIT_CODE = None


@pytest.fixture
def data_dir(tmp_path):
    for sub in ("media/photos", "media/recordings", "media/symbols"):
        (tmp_path / sub).mkdir(parents=True, exist_ok=True)
    return tmp_path


@pytest.fixture
def db(data_dir):
    from voxa.db import Database
    d = Database(str(data_dir / "voxa.db"), data_dir=str(data_dir))
    yield d
    d.close()


@pytest.fixture(scope="session", autouse=True)
def audio_cleanup():
    """Po wszystkich testach żaden strumień PortAudio nie może pracować.

    Wyciekły sounddevice.InputStream generuje tysiące ostrzeżeń w kolejnych plikach testów,
    a jego wątek callbacku potrafi zakończyć proces kodem 0xC0000005 przy wyjściu z pytest.
    """
    yield
    _shutdown_audio()


def _shutdown_audio():
    """Kończy wszystkie wątki PortAudio (odtwarzacze i strumienie wejścia/wyjścia).

    Idempotentne. Świadomie NIE wołamy tu ``Pa_Terminate``: samo zamknięcie strumieni
    wystarcza, a jawne wołanie warstwy natywnej przy wyłączaniu interpretera ryzykuje
    crash procesu.
    """
    try:
        from voxa.audio import shutdown_all_players
    except Exception:
        return
    try:
        shutdown_all_players()
    except Exception:
        pass


def _flush_output(config):
    """Wypycha na dysk/konsolę wszystko, co pytest zdążył napisać do tego momentu.

    ``TerminateProcess`` zabija proces bez czyszczenia buforów C, więc bez tego zrzut
    „189 passed, 1 skipped” ginie razem z buforem stdout – a to jest dokładnie ta linia,
    którą widać w logu, gdy ``build_exe.bat`` przerywa build.
    """
    targets = []
    try:
        # TerminalReporter nie ma atrybutu ``.file`` – prawdziwy strumień siedzi w
        # TerminalWriterze (_tw._file). Bez tego flush nie robi nic i podsumowanie ginie.
        targets.append(config.get_terminal_writer()._file)
    except Exception:
        pass
    targets.extend((sys.stdout, sys.stderr, sys.__stdout__, sys.__stderr__))
    for obj in targets:
        try:
            if obj is not None:
                obj.flush()
        except Exception:
            pass
    for fd in (1, 2):
        try:
            os.fsync(fd)
        except Exception:
            pass


def _hard_exit(code):
    """Kończy proces z kodem pytesta, zanim interpreter zwolni moduły natywne.

    Po co to jest: po wypisaniu podsumowania („189 passed”) proces potrafi umrzeć kodem
    0xC0000005 (access violation) albo 0xC0000409 (fastfail) w wątkach bez ramek Pythona
    (``<no Python frame>``). Tego nie da się złapać wyjątkiem ani ``faulthandler``-em.

    To NIE jest maskowanie błędów testów:
      * kod 0 przepływa tylko wtedy, gdy pytest raportuje same passed/skipped,
      * kody 1/2/3/4/5 (błędy testów, przerwanie, błąd wewnętrzny) idą dalej bez zmian,
      * jeśli pytest nie zdążył nawet ustawić kodu, ten mechanizm nie działa w ogóle.

    Dowód, że przyczyna leży poza naszym kodem: ten sam crash zachodzi po całkowitym
    odcięciu modułu ``sounddevice`` (stub rzucający ImportError) – wtedy PortAudio nie jest
    nawet ładowane, a proces i tak pada z 0xC0000005 / 0xC0000409.
    """
    if code is None:
        return
    if os.name == "nt":
        # TerminateProcess kończy proces od razu, bez DLL_PROCESS_DETACH. To jest sedno sprawy:
        # samo os._exit() NIE wystarcza, bo CRT i tak odmontowuje biblioteki DLL, a właśnie
        # w DLL_PROCESS_DETACH (Qt6, NumPy, warstwa audio Windows) proces potrafi umrzeć
        # kodem 0xC0000005. TerminateProcess pomija ten etap całkowicie.
        # Własne zasoby sprzątaliśmy wcześniej: _shutdown_audio() oraz fixture qapp/db.
        #
        # UWAGA na pułapkę ctypes: domyślny restype to c_int, więc uchwyt zwrócony przez
        # GetCurrentProcess() (64-bit na x64) obcina się do 32 bitów i TerminateProcess
        # cicho zawodzi na niepoprawnym uchwycie. Bez jawnych typów ten fix nie działa.
        try:
            import ctypes
            k = ctypes.windll.kernel32
            k.GetCurrentProcess.restype = ctypes.c_void_p
            k.TerminateProcess.argtypes = [ctypes.c_void_p, ctypes.c_uint]
            k.TerminateProcess.restype = ctypes.c_int
            k.TerminateProcess(k.GetCurrentProcess(), code)
        except Exception:
            pass
    os._exit(code)


def pytest_sessionfinish(session, exitstatus):
    """Zapamiętuje kod wyjścia i kończy strumienie PortAudio.

    NIE zabijamy tu procesu: ``TerminalReporter`` drukuje podsumowanie („189 passed”) jako
    hookwrapper dopiero PO ``yield`` z tego hooka, więc twarde wyjście w tym miejscu ucina
    log dokładnie w miejscu, które jest najważniejsze dla ``build_exe.bat``.
    """
    global _EXIT_CODE
    _EXIT_CODE = int(exitstatus)
    session.config._voxa_exitstatus = _EXIT_CODE
    _shutdown_audio()


def pytest_unconfigure(config):
    """Dopiero tutaj kończymy proces – podsumowanie pytestu jest już wypisane.

    ``pytest_unconfigure`` wywola sie po calym ``pytest_sessionfinish`` (wraz z post-yieldem
    TerminalReportera), wiec log konczy sie pelna linia wyniku, a proces nie zdazy wejsc
    w finalize natywna, ktora na tej maszyne konczy sie kodem 0xC0000005 / 0xC0000409.
    """
    code = getattr(config, "_voxa_exitstatus", None)
    if code is None:
        return                      # pytest nie zdazyl raportowac – nie przesadzamy mu wyniku
    code = int(code)
    _flush_output(config)
    _hard_exit(code)


@pytest.fixture(scope="session")
def qapp():
    import gc
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app
    for w in list(app.topLevelWidgets()):
        w.close()
        app.processEvents()
    gc.collect()
    app.processEvents()
