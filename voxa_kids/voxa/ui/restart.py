"""v1.0: przycisk „Od nowa” w ćwiczeniach Trybu Dziecka.

Dziecko, które się pomyli, często chce zacząć jeszcze raz, żeby mieć „idealną” sesję.
Przycisk zaczyna bieżące ćwiczenie od początku, bez PIN-u i bez żadnego komunikatu o błędzie.

Statystyki dla terapeuty:
- przerwana próba NIE trafia do wyników (nie jest porażką i nie obniża skuteczności),
- zapisuje się osobno jako zdarzenie `exercise_restart` (moduł, dokąd dziecko doszło,
  ile było pomyłek przed restartem) – terapeuta widzi np. potrzebę „perfekcji” po pomyłce,
- sesja zapisana przy wyjściu ma pole `restarts` (ile razy dziecko zaczynało od nowa).

Profil spokojny (Low-Stimulation / paleta szara): stonowany przycisk, restart bez lektora
i bez animacji – plansza po prostu wraca do początku.
"""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QPushButton

from ..config import is_low_stim
from ..i18n import tr

RESTART_EVENT = "exercise_restart"
MIN_GAP_S = 1.0          # dwa szybkie stuknięcia = jeden restart


def restart_payload(module, label, done, total, mistakes=0, seconds=0.0, **extra):
    """Treść zdarzenia `exercise_restart` (bez Qt, łatwa do testów)."""
    p = {"module": module, "label": label, "done": int(done), "total": int(total),
         "mistakes": int(mistakes), "after_mistake": int(mistakes) > 0, "seconds": round(float(seconds), 1)}
    p.update(extra)
    return p


def restart_button(pal=None, low=False, height=80):
    """Duży, przyjazny przycisk „Od nowa”. W profilu spokojnym bez kolorowego akcentu."""
    pal = pal or {}
    b = QPushButton(("↺  " if low else "🔁  ") + tr("Od nowa"))
    b.setObjectName("restartBtn")
    b.setFocusPolicy(Qt.NoFocus)
    b.setCursor(Qt.PointingHandCursor)
    b.setToolTip(tr("Zacznij to ćwiczenie od początku"))
    b.setMinimumHeight(height)
    style_restart(b, pal, low)
    return b


def style_restart(b, pal, low):
    pal = pal or {}
    text = pal.get("text", "#333")
    tile = pal.get("tile", "#fff")
    border = pal.get("tile_border", "#999") if low else pal.get("accent", "#1D6FB8")
    b.setText(("↺  " if low else "🔁  ") + tr("Od nowa"))
    b.setStyleSheet(f"QPushButton#restartBtn {{ background:{tile}; color:{text}; border:3px solid {border};"
                    f" border-radius:18px; font-size:26px; font-weight:bold; padding:0 22px; }}"
                    f"QPushButton#restartBtn:pressed {{ background:{pal.get('bar', '#eee')}; }}")


def announce_restart(speaker, child):
    """Krótka, pozytywna zapowiedź. Profil spokojny albo wyłączone pochwały: cisza."""
    if not child or is_low_stim(child) or not child.get("praise"):
        return
    try:
        speaker.speak_text(tr("Zaczynamy od nowa!"), float(child.get("speech_rate") or 1.0))
    except Exception:
        pass
