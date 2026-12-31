"""Raport postępów (ostatnie N dni) dla terapeuty i Poradni Psychologiczno-Pedagogicznej.

``build_report`` liczy wszystko z lokalnej bazy (bez Qt – łatwe do testów),
``write_csv`` zapisuje arkusz dla Excela (średnik, UTF-8 z BOM),
``write_pdf`` – czytelny raport A4 do wydruku (QTextDocument → QPdfWriter, bez nowych bibliotek).
"""
import csv
import html
import json
from collections import Counter, defaultdict
from datetime import datetime, timedelta

from .. import APP_NAME, APP_VERSION
from ..config import PROFILES, THERAPY_NOTE
from .. import intake
from ..vocabulary import LEVELS
from ..i18n import tr

DISCLAIMER = ("Raport wygenerowany lokalnie przez AC Uklara Kids. Program uzupełnia terapię i komunikację między "
              "gabinetem a domem; nie zastępuje diagnozy ani terapii logopedycznej. Dane liczbowe opisują "
              "korzystanie z programu, a nie ocenę wymowy.")
MAX_SESSION_S = 2 * 3600


def _ts(s):
    return datetime.fromisoformat(s)


def build_report(db, child_id, days=30, now=None, pseudonymize=False):
    now = now or datetime.now()
    since = (now - timedelta(days=days)).replace(hour=0, minute=0, second=0, microsecond=0)
    child = db.get_child(child_id)
    rows = db.conn.execute("SELECT ts, type, payload FROM events WHERE child_id=? AND ts>=? ORDER BY id",
                           (child_id, since.isoformat(timespec="seconds"))).fetchall()
    ev = []
    for r in rows:
        try:
            p = json.loads(r["payload"]) if r["payload"] else {}
        except ValueError:
            p = {}
        ev.append((_ts(r["ts"]), r["type"], p))

    day = defaultdict(lambda: Counter())
    secs = defaultdict(float)
    start = None
    for t, typ, p in ev:
        d = t.date().isoformat()
        if typ == "session_start":
            start = t
        elif typ == "session_end" and start is not None:
            secs[start.date().isoformat()] += min(MAX_SESSION_S, max(0.0, (t - start).total_seconds()))
            start = None
        elif typ == "card_tap":
            day[d]["taps"] += 1
        elif typ == "sentence_spoken":
            day[d]["sentences"] += 1
        elif typ == "bio_session":
            day[d]["games"] += 1
        elif typ == "lesson_session":
            day[d]["lessons"] += 1
        elif typ == "comp_session":
            day[d]["comp_trials"] += int(p.get("trials", 0))
            day[d]["comp_ok"] += int(p.get("correct_first", 0))
        elif typ == "reading_session":
            day[d]["reading_sessions"] += 1
            day[d]["reading_trials"] += int(p.get("trials", 0))
            day[d]["reading_ok"] += int(p.get("correct_first", 0))
        elif typ == "math_session":
            day[d]["math_sessions"] += 1
            day[d]["math_trials"] += int(p.get("trials", 0))
            day[d]["math_ok"] += int(p.get("correct_first", 0))
        elif typ == "tracing_session":
            day[d]["tracing_sessions"] += 1
            day[d]["tracing_trials"] += int(p.get("trials", 0))
            day[d]["tracing_ok"] += int(p.get("correct_first", 0))
        elif typ == "life_session":
            day[d]["life_sessions"] += 1
            day[d]["life_trials"] += int(p.get("trials", 0))
            day[d]["life_ok"] += int(p.get("correct_first", 0))
        elif typ == "logic_session":
            day[d]["logic_sessions"] += 1
            day[d]["logic_trials"] += int(p.get("trials", 0))
            day[d]["logic_ok"] += int(p.get("correct_first", 0))
        elif typ == "story_session":
            day[d]["story_sessions"] += 1
        elif typ == "schedule_session":
            day[d]["plans"] += 1
    daily = []
    for d in sorted(set(day) | set(secs)):
        c = day[d]
        daily.append({"day": d, "minutes": round(secs[d] / 60, 1), "taps": c["taps"], "sentences": c["sentences"],
                      "games": c["games"], "lessons": c["lessons"],
                      "comp": f"{c['comp_ok']}/{c['comp_trials']}" if c["comp_trials"] else "",
                      "reading": f"{c['reading_ok']}/{c['reading_trials']}" if c["reading_trials"] else "",
                      "reading_sessions": c["reading_sessions"],
                      "math": f"{c['math_ok']}/{c['math_trials']}" if c["math_trials"] else "",
                      "math_sessions": c["math_sessions"],
                      "tracing_sessions": c["tracing_sessions"],
                      "life_sessions": c["life_sessions"],
                      "logic_sessions": c["logic_sessions"],
                      "story_sessions": c["story_sessions"]})

    taps = Counter(p.get("label") for _, typ, p in ev if typ == "card_tap" and p.get("label"))
    mastered = {}
    for _, typ, p in ev:
        if typ in ("word_mastered", "word_unmastered") and p.get("label"):
            mastered[p["label"]] = typ == "word_mastered"
    lessons_m = {}
    for _, typ, p in ev:
        if typ in ("lesson_mastered", "lesson_unmastered") and p.get("label"):
            lessons_m[p["label"]] = typ == "lesson_mastered"
    lesson_runs = [p for _, typ, p in ev if typ == "lesson_session"]

    bio = [p for _, typ, p in ev if typ == "bio_session"]
    durs = []
    for p in bio:
        if p.get("mean_s"):
            durs.append(float(p["mean_s"]))
        elif p.get("sounds"):
            durs.append(float(p.get("voiced_s", 0)) / max(1, int(p["sounds"])))
    games = Counter(p.get("label") or p.get("game") for p in bio)
    f0s = [float(p["f0_mean"]) for p in bio if p.get("f0_mean")]

    comp = [p for _, typ, p in ev if typ == "comp_session"]
    reading = [p for _, typ, p in ev if typ == "reading_session"]
    math_runs = [p for _, typ, p in ev if typ == "math_session"]
    tracing_runs = [p for _, typ, p in ev if typ == "tracing_session"]
    life_runs = [p for _, typ, p in ev if typ == "life_session"]
    logic_runs = [p for _, typ, p in ev if typ == "logic_session"]
    story_runs = [p for _, typ, p in ev if typ == "story_session"]
    math_methods = Counter(m for p in math_runs for m in (p.get("methods_used") or []) if m)
    comp_total = sum(int(p.get("trials", 0)) for p in comp)
    comp_ok = sum(int(p.get("correct_first", 0)) for p in comp)
    hard = Counter(i.get("target") for p in comp for i in p.get("items", []) if not i.get("ok"))
    plans = [p for _, typ, p in ev if typ == "schedule_session"]
    restarts = [p for _, typ, p in ev if typ == "exercise_restart"]
    calm_end = Counter(p.get("reason") or "stop" for _, typ, p in ev if typ == "session_calm_end")
    calm_needs = Counter(p.get("need") for _, typ, p in ev if typ == "calm_need" and p.get("need"))

    summ = db.level_summary(child_id)
    level = int(child.get("current_level") or 1)
    display_child = f"ID-{int(child_id):03d}" if pseudonymize else child["name"]
    return {
        "child": display_child, "pseudonymized": bool(pseudonymize),
        "profile": tr(PROFILES.get(child["profile"], {}).get("name", child["profile"])),
        "level": level, "level_name": tr(LEVELS.get(level, ("", ""))[0]),
        "from": since.date().isoformat(), "to": now.date().isoformat(), "days": days,
        "generated": now.strftime("%Y-%m-%d %H:%M"),
        "active_days": len([d for d in daily if d["minutes"] or d["taps"] or d["games"] or d["lessons"]
                            or d["comp"] or d["reading_sessions"] or d.get("math_sessions")
                            or d.get("tracing_sessions") or d.get("life_sessions")
                            or d.get("logic_sessions") or d.get("story_sessions")]),
        "total_minutes": round(sum(secs.values()) / 60, 1),
        "taps": sum(taps.values()), "sentences": sum(d["sentences"] for d in daily),
        "top_cards": taps.most_common(10),
        "words_mastered": sorted(tr(k) for k, v in mastered.items() if v),
        "levels": {lv: summ.get(lv, (0, 0)) for lv in sorted(LEVELS)},
        "lesson_sessions": len(lesson_runs),
        "lesson_finished": sum(1 for p in lesson_runs if p.get("finished")),
        "lessons_mastered": sorted(tr(k) for k, v in lessons_m.items() if v),
        "bio_sessions": len(bio), "bio_games": games.most_common(),
        "mean_phonation_s": round(sum(durs) / len(durs), 2) if durs else 0.0,
        "longest_phonation_s": round(max((float(p.get("longest_s", 0)) for p in bio), default=0.0), 2),
        "f0_mean": round(sum(f0s) / len(f0s)) if f0s else 0,
        "comp_sessions": len(comp), "comp_trials": comp_total, "comp_correct": comp_ok,
        "comp_accuracy": round(100 * comp_ok / comp_total) if comp_total else None,
        "comp_hard": hard.most_common(8),
        "plan_sessions": len(plans), "plan_steps_done": sum(int(p.get("done", 0)) for p in plans),
        "plan_steps": sum(int(p.get("steps", 0)) for p in plans),
        "daily": daily,
        "session_minutes": int(child.get("session_minutes") or 0),
        "voice_games": bool(child.get("voice_games", 1)),
        "ended_by_limit": calm_end.get("limit", 0), "ended_by_stop": calm_end.get("stop", 0),
        "calm_needs": calm_needs.most_common(6),
        # v1.0: „Od nowa” – przerwane próby NIE wchodzą do wyników, liczone osobno
        "restarts": len(restarts),
        "restarts_after_mistake": sum(1 for p in restarts if p.get("after_mistake")),
        # v0.8: litery i czytanie
        "reading_sessions": len(reading),
        "reading_trials": sum(int(p.get("trials", 0)) for p in reading),
        "reading_correct": sum(int(p.get("correct_first", 0)) for p in reading),
        # v1.1: matematyka i metody liczenia ze świata
        "math_sessions": len(math_runs),
        "math_trials": sum(int(p.get("trials", 0)) for p in math_runs),
        "math_correct": sum(int(p.get("correct_first", 0)) for p in math_runs),
        "math_methods": math_methods.most_common(9),
        # v1.3: grafomotoryka, zegar i sklepik, szeregi logiczne, historyjki społeczne
        "tracing_sessions": len(tracing_runs),
        "tracing_trials": sum(int(p.get("trials", 0)) for p in tracing_runs),
        "tracing_correct": sum(int(p.get("correct_first", 0)) for p in tracing_runs),
        "life_sessions": len(life_runs),
        "life_trials": sum(int(p.get("trials", 0)) for p in life_runs),
        "life_correct": sum(int(p.get("correct_first", 0)) for p in life_runs),
        "logic_sessions": len(logic_runs),
        "logic_trials": sum(int(p.get("trials", 0)) for p in logic_runs),
        "logic_correct": sum(int(p.get("correct_first", 0)) for p in logic_runs),
        "story_sessions": len(story_runs),
        "story_finished": sum(1 for p in story_runs if p.get("finished")),
        # v0.7: odpowiedzi z wywiadu „Poznajmy dziecko” (kontekst dla terapeuty)
        "intake": intake.summary_lines(intake.loads(child.get("intake"))),
        "intake_at": (child.get("intake_at") or "")[:10],
    }


def write_csv(rep, path):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow([tr("{app_name} – raport postępów", app_name=APP_NAME), rep["child"]])
        w.writerow([tr("Okres"), f"{rep['from']} – {rep['to']}"])
        w.writerow([])
        w.writerow([tr("Podsumowanie"), tr("Wartość")])
        for k, v in summary_rows(rep):
            w.writerow([k, v])
        w.writerow([])
        w.writerow([tr("Dzień"), tr("Minuty ćwiczeń"), tr("Dotknięcia kart"), tr("Zdania"), tr("Gry głosowe"), tr("Lekcje sylabowe"),
                    tr("Rozumienie (dobrze/próby)"), tr("Czytanie (dobrze/próby)"), tr("Matematyka (dobrze/próby)")])
        for d in rep["daily"]:
            w.writerow([d["day"], str(d["minutes"]).replace(".", ","), d["taps"], d["sentences"], d["games"],
                        d["lessons"], d["comp"], d.get("reading", ""), d.get("math", "")])
        w.writerow([])
        w.writerow([tr("Najczęściej używane karty AAC"), tr("Liczba")])
        for label, n in rep["top_cards"]:
            w.writerow([label, n])
    return path


def summary_rows(rep):
    acc = f"{rep['comp_accuracy']}% ({rep['comp_correct']}/{rep['comp_trials']})" if rep["comp_trials"] else "–"
    return [
        (tr("Profil"), rep["profile"]),
        (tr("Poziom słownika"), f"{rep['level']} · {rep['level_name']}"),
        (tr("Dni aktywne"), rep["active_days"]),
        (tr("Łączny czas ćwiczeń (min)"), str(rep["total_minutes"]).replace(".", ",")),
        (tr("Dotknięcia kart AAC"), rep["taps"]),
        (tr("Wypowiedziane zdania"), rep["sentences"]),
        (tr("Słowa zaliczone w okresie"), len(rep["words_mastered"])),
        (tr("Lekcje sylabowe (sesje / ukończone)"), f"{rep['lesson_sessions']} / {rep['lesson_finished']}"),
        (tr("Lekcje zaliczone w okresie"), len(rep["lessons_mastered"])),
        (tr("Gry głosowe (sesje)"), rep["bio_sessions"]),
        (tr("Średnia długość dźwięku/fonacji (s)"), str(rep["mean_phonation_s"]).replace(".", ",")),
        (tr("Najdłuższa fonacja (s)"), str(rep["longest_phonation_s"]).replace(".", ",")),
        (tr("Średnia wysokość głosu F0 (Hz)"), rep["f0_mean"] or "–"),
        (tr("Rozumienie mowy – za pierwszym razem"), acc),
        (tr("Litery i czytanie (sesje, za pierwszym razem)"),
         f"{rep.get('reading_sessions', 0)} · {rep.get('reading_correct', 0)}/{rep.get('reading_trials', 0)}"
         if rep.get("reading_trials") else "–"),
        (tr("Matematyka i metody świata (sesje, za pierwszym razem)"),
         f"{rep.get('math_sessions', 0)} · {rep.get('math_correct', 0)}/{rep.get('math_trials', 0)}"
         if rep.get("math_trials") else "–"),
        (tr("Pisanie po śladzie (sesje, samodzielnie)"),
         f"{rep.get('tracing_sessions', 0)} · {rep.get('tracing_correct', 0)}/{rep.get('tracing_trials', 0)}"
         if rep.get("tracing_trials") else "–"),
        (tr("Zegar i sklepik (sesje, za pierwszym razem)"),
         f"{rep.get('life_sessions', 0)} · {rep.get('life_correct', 0)}/{rep.get('life_trials', 0)}"
         if rep.get("life_trials") else "–"),
        (tr("Szeregi i logika (sesje, za pierwszym razem)"),
         f"{rep.get('logic_sessions', 0)} · {rep.get('logic_correct', 0)}/{rep.get('logic_trials', 0)}"
         if rep.get("logic_trials") else "–"),
        (tr("Historyjki społeczne (sesje / ukończone)"),
         f"{rep.get('story_sessions', 0)} / {rep.get('story_finished', 0)}"
         if rep.get("story_sessions") else "–"),
        (tr("Plan dnia – odhaczone kroki"), f"{rep['plan_steps_done']} / {rep['plan_steps']}" if rep["plan_steps"] else "–"),
        (tr("Długość sesji (ustawiona)"), tr("{session_minutes} min", session_minutes=rep['session_minutes']) if rep.get("session_minutes") else tr("bez limitu")),
        (tr("Gry głosowe"), tr("dozwolone") if rep.get("voice_games", True) else tr("zablokowane w profilu")),
        (tr("Ćwiczenia zaczęte od nowa przez dziecko (w tym po pomyłce)"),
         f"{rep.get('restarts', 0)} ({rep.get('restarts_after_mistake', 0)})" if rep.get("restarts") else "–"),
        (tr("Sesje zakończone: limit czasu / STOP"), f"{rep.get('ended_by_limit', 0)} / {rep.get('ended_by_stop', 0)}"),
    ]


def to_html(rep):
    e = html.escape
    css = ("body{font-family:'Segoe UI',Arial;font-size:10pt;color:#222} h1{font-size:18pt;margin:0}"
           "h2{font-size:12pt;color:#B3561A;margin-top:14px} table{border-collapse:collapse;width:100%}"
           "td,th{border:1px solid #bbb;padding:3px 6px} th{background:#FDE7C2;text-align:left}"
           ".muted{color:#666;font-size:8pt}")
    out = [f"<html><head><style>{css}</style></head><body>",
           tr("<h1>Raport postępów – {x}</h1>", x=e(rep['child'])),
           tr("<p>Okres: <b>{start} – {to}</b> ({days} dni) · wygenerowano {x} · {app_name} "
               "{app_version}</p>", start=rep['from'], to=rep['to'], days=rep['days'], x=e(rep['generated']), app_name=APP_NAME, app_version=APP_VERSION),
           tr("<h2>Podsumowanie</h2><table>")]
    out += [f"<tr><td>{e(str(k))}</td><td><b>{e(str(v))}</b></td></tr>" for k, v in summary_rows(rep)]
    out.append("</table>")
    out.append(tr("<h2>Poziomy słownika (zaliczone / wszystkie słowa)</h2><table><tr>"))
    out += [f"<th>P{lv} {e(tr(LEVELS[lv][0]))}</th>" for lv in rep["levels"]]
    out.append("</tr><tr>")
    out += [f"<td>{d} / {t}</td>" for d, t in rep["levels"].values()]
    out.append("</tr></table>")
    if rep["top_cards"]:
        out.append(tr("<h2>Najczęściej używane karty AAC</h2><p>") +
                   ", ".join(f"{e(tr(l))} ({n})" for l, n in rep["top_cards"]) + "</p>")
    if rep["words_mastered"]:
        out.append(tr("<h2>Słowa zaliczone w tym okresie</h2><p>") + e(", ".join(rep["words_mastered"])) + "</p>")
    if rep["lessons_mastered"]:
        out.append(tr("<h2>Lekcje sylabowe zaliczone</h2><p>") + e(", ".join(rep["lessons_mastered"])) + "</p>")
    if rep["bio_games"]:
        out.append(tr("<h2>Gry głosowe</h2><p>") + ", ".join(f"{e(tr(str(g)))}: {n}×" for g, n in rep["bio_games"]) + "</p>")
    if rep["comp_hard"]:
        out.append(tr("<h2>Rozumienie mowy – słowa sprawiające trudność</h2><p>") +
                   ", ".join(f"{e(tr(str(w)))} ({n})" for w, n in rep["comp_hard"]) + "</p>")
    if rep.get("math_methods"):
        from ..modules.math.data import METHOD_META
        m_txt = ", ".join(f"{tr(METHOD_META.get(m, {}).get('country', m))} ({n}×)" for m, n in rep["math_methods"])
        out.append(tr("<h2>Poznane metody liczenia ze świata</h2><p>{x}</p>", x=e(m_txt)))
    if rep.get("calm_needs"):
        out.append(tr("<h2>Komunikaty z ekranu „Cisza”</h2><p>") +
                   ", ".join(f"{e(tr(str(w)))} ({n}×)" for w, n in rep["calm_needs"]) + "</p>")
    out.append(tr("<h2>Dzień po "
        "dniu</h2><table><tr><th>Dzień</th><th>Minuty</th><th>Karty</th><th>Zdania</th><th>Gry</th><t"
        "h>Lekcje</th><th>Rozumienie</th><th>Czytanie</th><th>Matematyka</th></tr>"))
    for d in rep["daily"]:
        out.append(f"<tr><td>{d['day']}</td><td>{d['minutes']}</td><td>{d['taps']}</td><td>{d['sentences']}</td>"
                   f"<td>{d['games']}</td><td>{d['lessons']}</td><td>{d['comp']}</td>"
                   f"<td>{d.get('reading', '')}</td><td>{d.get('math', '')}</td></tr>")
    if not rep["daily"]:
        out.append(tr("<tr><td colspan='9'>Brak zapisanych ćwiczeń w tym okresie.</td></tr>"))
    out.append("</table>")
    if rep.get("intake"):
        out.append(tr("<h2>Wywiad „Poznajmy dziecko” ({intake_at})</h2><table>", intake_at=e(rep.get('intake_at') or '')))
        out += [f"<tr><td>{e(q)}</td><td>{e(a)}</td></tr>" for q, a in rep["intake"]]
        out.append("</table>")
    out.append(tr("<h2>Ważne dla rodzica</h2><p>{x}</p>", x=e(tr(THERAPY_NOTE))))
    out.append(tr("<h2>Uwagi terapeuty / rodzica</h2><p>&nbsp;</p><p>&nbsp;</p><p>&nbsp;</p>"))
    out.append(f"<p class='muted'>{e(tr(DISCLAIMER))}</p></body></html>")
    return "".join(out)


def write_pdf(rep, path):
    """Wymaga działającej QApplication (Panel Opiekuna)."""
    from PySide6.QtCore import QMarginsF
    from PySide6.QtGui import QPageLayout, QPageSize, QPdfWriter, QTextDocument
    w = QPdfWriter(path)
    w.setPageSize(QPageSize(QPageSize.A4))
    w.setPageMargins(QMarginsF(15, 15, 15, 15), QPageLayout.Millimeter)
    w.setResolution(150)
    w.setTitle(tr("Raport postępów – {child}", child=rep['child']))
    w.setCreator(f"{APP_NAME} {APP_VERSION}")
    doc = QTextDocument()
    doc.setHtml(to_html(rep))
    doc.print_(w)
    return path
