"""Tryb demo dla konsultantów (--demo): 3 przykładowe profile z 14-dniową historią ćwiczeń.

Działa wyłącznie na odizolowanej bazie demo (DATA_MODE == 'demo' albo jawnie przekazana baza
w testach) – nigdy nie modyfikuje prawdziwych danych rodzica.
"""
import json
from datetime import datetime, timedelta


def _add_event(db, child_id, dt: datetime, typ: str, payload=None):
    db.conn.execute(
        "INSERT INTO events(child_id, ts, type, payload) VALUES (?,?,?,?)",
        (child_id, dt.isoformat(timespec="seconds"), typ,
         json.dumps(payload, ensure_ascii=False) if payload else None),
    )


def seed_demo(db, now=None) -> bool:
    """Wypełnia pustą bazę 3 fikcyjnymi profilami demo i 14-dniową historią.

    Zwraca True, jeśli zasilono bazę; False, jeśli baza była już zasilono (idempotentne).
    """
    if db.get_setting("demo_seeded") == "1":
        return False
    now = now or datetime.now().replace(hour=16, minute=0, second=0, microsecond=0)

    # Usuń domyślny pusty profil „Dziecko”, jeśli nie ma jeszcze zdarzeń
    existing = db.list_children()
    if len(existing) == 1 and existing[0]["name"] == "Dziecko":
        ev_cnt = db.conn.execute("SELECT COUNT(*) FROM events WHERE child_id=?",
                                 (existing[0]["id"],)).fetchone()[0]
        if ev_cnt == 0:
            db.conn.execute("DELETE FROM children WHERE id=?", (existing[0]["id"],))
            db.conn.commit()

    # ---------- 1. Maja (demo) – Afazja rozwojowa, Poziom 2 ----------
    maja_id = db.add_child("Maja (demo)", "afazja")
    db.apply_intake(maja_id, {
        "age": "5_6", "place": "integrated", "seizures": "no", "light": "no",
        "diagnoses": ["speech"], "overstim": "rarely", "sound": "ok", "sight": "ok",
        "tv": "lt30", "cartoons": "calm", "speech_now": "words", "understand": "partial",
        "attention": "5_10", "therapies": ["speech"], "goals": ["speech", "understanding", "reading"],
        "session": "15",
    })
    db.update_child(maja_id, current_level=2, tiles=6, fitzgerald="border", session_minutes=15)

    # ---------- 2. Leoś (demo) – Profil Spokojny / Neuro (ASD + padaczka) ----------
    leos_id = db.add_child("Leoś (demo)", "spokojny")
    db.apply_intake(leos_id, {
        "age": "3_4", "place": "special", "seizures": "controlled", "light": "yes",
        "diagnoses": ["autism"], "overstim": "often", "sound": "strong", "sight": "ok",
        "tv": "none", "cartoons": "none", "speech_now": "none", "understand": "partial",
        "attention": "2_5", "therapies": ["speech", "si", "neuro"],
        "goals": ["communication", "calm"], "session": "5",
    })
    db.update_child(leos_id, current_level=1, tiles=1, grey=1, low_stim=1,
                    voice_games=0, breath_game=0, ritual=1, ritual_after="kocyk i odpoczynek",
                    session_minutes=5)

    # ---------- 3. Zosia (demo) – Opóźnienie środowiskowe, Poziom 1 ----------
    zosia_id = db.add_child("Zosia (demo)", "deprywacja")
    db.apply_intake(zosia_id, {
        "age": "3_4", "place": "regular", "seizures": "no", "light": "no",
        "diagnoses": ["environment"], "overstim": "rarely", "sound": "ok", "sight": "ok",
        "tv": "30_60", "cartoons": "calm", "speech_now": "words", "understand": "good",
        "attention": "5_10", "therapies": ["speech"], "goals": ["communication", "speech"],
        "session": "10",
    })
    db.update_child(zosia_id, current_level=1, tiles=4, session_minutes=10)

    # Zaliczone słowa i lekcje dla realizmu raportu
    cards_by_label = {c["label"].lower(): c for c in db.list_cards(include_inactive=True)}
    for lbl in ("mama", "tata", "ja", "chcę", "tak", "nie", "pić", "jeść", "woda", "mleko", "piłka", "dom"):
        if lbl in cards_by_label:
            db.set_mastered(maja_id, cards_by_label[lbl]["id"], True)
    for lbl in ("mama", "tak", "nie", "woda"):
        if lbl in cards_by_label:
            db.set_mastered(leos_id, cards_by_label[lbl]["id"], True)
    for lbl in ("mama", "tata", "piłka", "hau hau", "miau", "woda"):
        if lbl in cards_by_label:
            db.set_mastered(zosia_id, cards_by_label[lbl]["id"], True)

    lessons = db.list_lessons()
    if len(lessons) >= 3:
        db.set_lesson_mastered(maja_id, lessons[0]["id"], True)
        db.set_lesson_mastered(maja_id, lessons[1]["id"], True)
        db.set_lesson_mastered(zosia_id, lessons[0]["id"], True)

    # Przykładowe plany dnia
    db.save_schedule({
        "child_id": maja_id, "name": "Popołudnie z logopedą (demo)", "kind": "day",
        "steps": [
            {"label": "Lekcja sylabowa", "emoji": "🔤", "action": {"type": "lesson", "id": lessons[0]["id"]}},
            {"label": "Rozumienie mowy", "emoji": "👂", "action": {"type": "comp", "mode": "show"}},
            {"label": "Balon (głos)", "emoji": "🎈", "action": {"type": "game", "key": "balloon"}},
            {"label": "Odpoczynek", "emoji": "🛋️"},
        ],
    })
    db.save_schedule({
        "child_id": leos_id, "name": "Najpierw – Potem (demo)", "kind": "first_then",
        "steps": [
            {"label": "Tablica AAC", "emoji": "💬", "action": {"type": "aac"}},
            {"label": "Kocyk i cisza", "emoji": "🤍"},
        ],
    })

    # ---------- 14 dni syntetycznych zdarzeń ----------
    maja_taps = ["chcę", "woda", "sok", "jabłko", "mama", "pić", "jeść", "jeszcze", "chleb", "zupa"]
    maja_hard_words = ["sok", "jabłko", "chleb", "zupa"]
    for d in range(13, -1, -1):
        day_dt = now - timedelta(days=d)
        # Maja: 12 aktywnych dni
        if d % 6 != 4:
            t0 = day_dt.replace(hour=16, minute=10)
            _add_event(db, maja_id, t0, "session_start")
            for k in range(5 + (d % 4)):
                lbl = maja_taps[(d + k) % len(maja_taps)]
                _add_event(db, maja_id, t0 + timedelta(seconds=25 * (k + 1)), "card_tap", {"label": lbl})
            _add_event(db, maja_id, t0 + timedelta(minutes=3), "sentence_spoken",
                       {"labels": ["ja", "chcę", maja_taps[d % len(maja_taps)]]})
            if d % 2 == 0 and lessons:
                _add_event(db, maja_id, t0 + timedelta(minutes=5), "lesson_session",
                           {"label": lessons[min(1, len(lessons) - 1)]["name"],
                            "reached": 6, "items": 6, "stars": 6, "finished": True})
            if d % 3 != 1:
                items = [
                    {"target": "woda", "ok": True},
                    {"target": "piłka", "ok": True},
                    {"target": "mama", "ok": True},
                    {"target": maja_hard_words[d % len(maja_hard_words)], "ok": False},
                    {"target": maja_hard_words[(d + 1) % len(maja_hard_words)], "ok": d % 2 == 0},
                ]
                ok_n = sum(1 for it in items if it["ok"])
                _add_event(db, maja_id, t0 + timedelta(minutes=8), "comp_session",
                           {"mode": "show", "trials": len(items), "correct_first": ok_n, "items": items})
            if d % 3 == 0:
                _add_event(db, maja_id, t0 + timedelta(minutes=10), "bio_session",
                           {"game": "balloon", "label": "Nadmuchaj balon", "seconds": 120,
                            "sounds": 9, "onsets": 9, "rewards": 4,
                            "mean_s": round(1.5 + (13 - d) * 0.06, 2),
                            "longest_s": round(2.2 + (13 - d) * 0.08, 2),
                            "f0_mean": 292 + (d % 15)})
            if d % 4 == 0:
                rmode, rlbl = ("build_word", "🧩 Złóż słowo z sylab") if d % 8 == 0 else ("pair_case", "🔠 Wielka i mała litera")
                _add_event(db, maja_id, t0 + timedelta(minutes=12), "reading_session",
                           {"mode": rmode, "label": rlbl, "trials": 6, "correct_first": 5})
            if d % 5 == 0:
                _add_event(db, maja_id, t0 + timedelta(minutes=12, seconds=40), "math_session",
                           {"mode": "add", "label": "➕ Dodawanie", "level": 2,
                            "methods_used": ["singapore", "soroban"], "trials": 6, "correct_first": 5})
            if d % 6 == 0:
                _add_event(db, maja_id, t0 + timedelta(minutes=12, seconds=50), "logic_session",
                           {"mode": "patterns", "label": "🔴🔵 Szeregi i rytmy: co będzie dalej?",
                            "level": 2, "trials": 6, "correct_first": 5})
            _add_event(db, maja_id, t0 + timedelta(minutes=13), "session_end")

        # Leoś: 8 krótkich, spokojnych sesji (max 4–5 min, bez gier głosowych)
        if d % 2 == 0:
            t0 = day_dt.replace(hour=10, minute=30)
            _add_event(db, leos_id, t0, "ritual_start")
            _add_event(db, leos_id, t0 + timedelta(seconds=10), "session_start")
            for k, lbl in enumerate(("tak", "nie", "woda", "koniec")):
                _add_event(db, leos_id, t0 + timedelta(seconds=45 * (k + 1)), "card_tap", {"label": lbl})
            if d in (2, 8):
                _add_event(db, leos_id, t0 + timedelta(minutes=3), "session_calm_end", {"reason": "stop"})
                _add_event(db, leos_id, t0 + timedelta(minutes=3, seconds=10), "calm_need",
                           {"need": "Za głośno"})
            else:
                _add_event(db, leos_id, t0 + timedelta(minutes=5), "session_calm_end", {"reason": "limit"})
            _add_event(db, leos_id, t0 + timedelta(minutes=5), "session_end")

        # Zosia: 10 sesji (AAC + zabawy głosowe + sylabki)
        if d % 5 != 3:
            t0 = day_dt.replace(hour=17, minute=15)
            _add_event(db, zosia_id, t0, "session_start")
            for k, lbl in enumerate(("mama", "piłka", "bawić się", "hau hau", "jeszcze")):
                _add_event(db, zosia_id, t0 + timedelta(seconds=30 * (k + 1)), "card_tap", {"label": lbl})
            _add_event(db, zosia_id, t0 + timedelta(minutes=4), "sentence_spoken",
                       {"labels": ["mama", "piłka"]})
            if d % 2 == 1:
                gkey, glbl = ("frog", "🐸 Skacząca żabka") if d % 4 == 1 else ("dandelion", "🌼 Dmuchawiec")
                _add_event(db, zosia_id, t0 + timedelta(minutes=6), "bio_session",
                           {"game": gkey, "label": glbl, "seconds": 95, "sounds": 11, "onsets": 11,
                            "rewards": 5, "mean_s": 1.15, "longest_s": 2.1, "f0_mean": 318})
            if d % 4 == 2:
                _add_event(db, zosia_id, t0 + timedelta(minutes=7), "math_session",
                           {"mode": "count", "label": "🍎 Policz i wskaż liczbę", "level": 1,
                            "methods_used": ["maya", "singapore"], "trials": 5, "correct_first": 5})
            if d % 4 == 0:
                _add_event(db, zosia_id, t0 + timedelta(minutes=7, seconds=20), "tracing_session",
                           {"mode": "lines", "label": "〰️ Szlaczki i pierwsze ślady", "level": 1,
                            "trials": 5, "correct_first": 5})
            _add_event(db, zosia_id, t0 + timedelta(minutes=8), "session_end")

    db.set_setting("demo_seeded", "1")
    db.conn.commit()
    return True
