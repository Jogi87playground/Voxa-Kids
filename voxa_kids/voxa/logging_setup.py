"""Lekki, rotujący log techniczny (DATA_DIR/voxa.log) do diagnozy błędów w trybie bez konsoli.

Zasada RODO: logujemy wyłącznie zdarzenia techniczne (wyjątki, błędy audio/TTS) — bez imion
dzieci, treści kart, ścieżek do zdjęć czy nagrań.
"""
import logging
import os
import sys
from logging.handlers import RotatingFileHandler

MAX_BYTES = 512 * 1024  # 512 KB
BACKUP_COUNT = 1
_installed_path = None


def install_logging(data_dir: str) -> str:
    """Konfiguruje rotujący zapis błędów do ``data_dir/voxa.log`` i przechwytuje nieobsłużone wyjątki."""
    global _installed_path
    os.makedirs(data_dir, exist_ok=True)
    log_path = os.path.join(data_dir, "voxa.log")
    logger = logging.getLogger("voxa")
    logger.setLevel(logging.WARNING)
    if _installed_path != log_path:
        for h in list(logger.handlers):
            logger.removeHandler(h)
            try:
                h.close()
            except Exception:
                pass
        handler = RotatingFileHandler(log_path, maxBytes=MAX_BYTES, backupCount=BACKUP_COUNT, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s",
                                               datefmt="%Y-%m-%d %H:%M:%S"))
        logger.addHandler(handler)
        _installed_path = log_path

        orig_hook = sys.excepthook

        def _hook(exc_type, exc_val, exc_tb):
            if not issubclass(exc_type, KeyboardInterrupt):
                logger.error("Nieobsłużony wyjątek:", exc_info=(exc_type, exc_val, exc_tb))
            orig_hook(exc_type, exc_val, exc_tb)

        sys.excepthook = _hook
    return log_path
