"""Paczki terapeutyczne .voxa (ZIP + manifest.json).

Logopeda w gabinecie wybiera lekcje sylabowe, własne karty (ze zdjęciami i nagraniami), plany dnia
i własne pary minimalne → jeden plik .voxa → mail do rodzica → „Importuj zadanie domowe”.

W paczce NIE MA danych dziecka: imion, profili, dziennika, postępów ani ustawień.
Import jest ostrożny: przyjmuje tylko pliki wymienione w manifeście, o bezpiecznych nazwach,
w rozsądnych rozmiarach (ochrona przed „zip-bombą” i path traversal).
"""
import hashlib
import json
import os
import re
import zipfile
from datetime import datetime

from .. import APP_NAME, APP_VERSION
from ..i18n import tr

FORMAT = "voxa-package"
VERSION = 1
MAX_FILE = 30 * 1024 * 1024          # pojedynczy plik
MAX_TOTAL = 400 * 1024 * 1024        # cała paczka po rozpakowaniu
MAX_ENTRIES = 3000
_MEDIA_RE = re.compile(r"^media/[0-9a-f]{40}\.(svg|png|jpg|jpeg|webp|bmp|wav)$")
_MAGIC = {"png": (b"\x89PNG",), "jpg": (b"\xff\xd8",), "jpeg": (b"\xff\xd8",), "webp": (b"RIFF",),
          "bmp": (b"BM",), "wav": (b"RIFF",), "svg": (b"<svg", b"<?xml")}


class PackageError(Exception):
    pass


def _abs(db, rel):
    if not rel:
        return None
    from ..speaker import abs_media
    if not os.path.isabs(rel):
        p = os.path.join(db.data_dir, rel)
        if os.path.exists(p):
            return p
    return abs_media(rel)


class _Media:
    def __init__(self, db, zf):
        self.db, self.zf, self.done = db, zf, {}

    def add(self, rel):
        p = _abs(self.db, rel)
        if not p or not os.path.isfile(p):
            return None
        if p in self.done:
            return self.done[p]
        ext = os.path.splitext(p)[1].lower().lstrip(".") or "bin"
        with open(p, "rb") as f:
            data = f.read()
        name = f"media/{hashlib.sha1(data).hexdigest()}.{ext}"
        if name not in self.zf.namelist():
            self.zf.writestr(name, data)
        self.done[p] = name
        return name


def export_package(db, path, card_ids=(), lesson_ids=(), schedule_ids=(), include_pairs=False,
                   title="", note="", story_ids=()):
    """Zapisuje paczkę .voxa. Zwraca liczniki."""
    cats = {c["id"]: c for c in db.list_categories()}
    man = {"format": FORMAT, "version": VERSION, "app": f"{APP_NAME} {APP_VERSION}",
           "created": datetime.now().isoformat(timespec="seconds"), "title": title, "note": note,
           "categories": [], "cards": [], "lessons": [], "schedules": [], "pairs": [], "stories": []}
    tmp = path + ".part"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
        media = _Media(db, zf)
        used_cats = set()
        for cid in card_ids:
            c = db.get_card(cid)
            if not c:
                continue
            cat = cats.get(c.get("category_id"))
            if cat:
                used_cats.add(cat["id"])
            man["cards"].append({"label": c["label"], "category": cat["name"] if cat else None,
                                 "emoji": c.get("emoji"), "level": c.get("level") or 1, "pos": c.get("pos"),
                                 "image": media.add(c.get("image_path")), "audio": media.add(c.get("audio_path"))})
        man["categories"] = [{"name": cats[i]["name"], "emoji": cats[i].get("emoji")} for i in sorted(used_cats)]
        lesson_index = {}
        for lid in lesson_ids:
            les = db.get_lesson(lid)
            if not les:
                continue
            items = []
            for it in les["items"]:
                it = {k: v for k, v in it.items() if k in ("display", "say", "audio")}
                if it.get("audio"):
                    it["audio"] = media.add(it["audio"])
                items.append(it)
            lesson_index[lid] = len(man["lessons"])
            man["lessons"].append({"name": les["name"], "stage": les["stage"], "items": items})
        story_index = {}
        for stid in story_ids:
            st_obj = db.get_story(stid)
            if not st_obj:
                continue
            slides = []
            for sl in st_obj.get("slides", []):
                sl_out = {"text": str(sl.get("text") or ""), "emoji": str(sl.get("emoji") or "📖")}
                img = media.add(sl.get("image_path"))
                aud = media.add(sl.get("audio_path"))
                if img:
                    sl_out["image_path"] = img
                if aud:
                    sl_out["audio_path"] = aud
                slides.append(sl_out)
            story_index[stid] = len(man["stories"])
            man["stories"].append({
                "title": st_obj["title"], "emoji": st_obj.get("emoji") or "📖",
                "level": int(st_obj.get("level") or 1), "slides": slides,
                "question": st_obj.get("question"),
            })
        for sid in schedule_ids:
            sch = db.get_schedule(sid)
            if not sch:
                continue
            steps = []
            for st in sch["steps"]:
                st = dict(st)
                st["image_path"] = media.add(st.get("image_path"))
                st["audio_path"] = media.add(st.get("audio_path"))
                act = st.get("action") or None
                if act and act.get("type") == "lesson":
                    if act.get("id") in lesson_index:
                        act = {"type": "lesson", "ref": lesson_index[act["id"]]}
                    else:
                        les = db.get_lesson(act.get("id"))
                        act = {"type": "lesson", "builtin_name": les["name"]} if les and les.get("builtin") else None
                elif act and act.get("type") == "story":
                    if act.get("id") in story_index:
                        act = {"type": "story", "ref": story_index[act["id"]]}
                    else:
                        sobj = db.get_story(act.get("id"))
                        act = {"type": "story", "builtin_title": sobj["title"]} if sobj and sobj.get("builtin") else None
                st["action"] = act
                steps.append(st)
            man["schedules"].append({"name": sch["name"], "kind": sch["kind"], "steps": steps})
        if include_pairs:
            man["pairs"] = db.get_json("comp_pairs", []) or []
        zf.writestr("manifest.json", json.dumps(man, ensure_ascii=False, indent=1))
    os.replace(tmp, path)
    counts = {k: len(man[k]) for k in ("cards", "lessons", "schedules", "pairs")}
    if man["stories"]:
        counts["stories"] = len(man["stories"])
    return counts


# ------------------------------------------------------------------ import
def _read_entry(zf, name, limit=MAX_FILE):
    """Odczytuje plik z ZIP ze strumieniowym limitem bajtów (odporność na sfałszowany nagłówek)."""
    with zf.open(name) as src:
        data = src.read(limit + 1)
    if len(data) > limit:
        raise PackageError(tr("Paczka jest za duża."))
    return data


def read_manifest(path):
    try:
        zf = zipfile.ZipFile(path)
    except (zipfile.BadZipFile, OSError) as e:
        raise PackageError(tr("To nie jest poprawna paczka .voxa (uszkodzony plik ZIP).")) from e
    try:
        infos = zf.infolist()
        if len(infos) > MAX_ENTRIES:
            raise PackageError(tr("Paczka ma za dużo plików."))
        if sum(i.file_size for i in infos) > MAX_TOTAL or any(i.file_size > MAX_FILE for i in infos):
            raise PackageError(tr("Paczka jest za duża."))
        try:
            man = json.loads(_read_entry(zf, "manifest.json", MAX_FILE).decode("utf-8"))
        except (KeyError, ValueError) as e:
            raise PackageError(tr("W paczce brakuje poprawnego pliku manifest.json.")) from e
        if man.get("format") != FORMAT:
            raise PackageError(tr("To nie jest paczka AC Uklara Kids."))
        if int(man.get("version", 0)) > VERSION:
            raise PackageError(tr("Paczka pochodzi z nowszej wersji AC Uklara Kids. Zaktualizuj program."))
        return zf, man
    except Exception:
        zf.close()
        raise


def describe(man) -> str:
    parts = [tr("karty: {cards}", cards=len(man.get('cards', []))), tr("lekcje: {lessons}", lessons=len(man.get('lessons', []))),
             tr("plany: {schedules}", schedules=len(man.get('schedules', []))), tr("pary minimalne: {pairs}", pairs=len(man.get('pairs', [])))]
    if man.get("stories"):
        parts.append(tr("historyjki: {n}", n=len(man['stories'])))
    head = man.get("title") or tr("Zadanie domowe")
    note = tr("\n\nNotatka od terapeuty:\n{note}", note=man['note']) if man.get("note") else ""
    return f"{head}\n({man.get('created', '')[:10]}, {man.get('app', '')})\n" + ", ".join(parts) + note


def import_package(db, path, child_id=None, only_for_child=True):
    """Importuje paczkę. Karty i plany trafiają do wskazanego dziecka. Zwraca podsumowanie."""
    zf, man = read_manifest(path)
    try:
        names = set(zf.namelist())
        photos = os.path.join(db.data_dir, "media", "photos")
        recs = os.path.join(db.data_dir, "media", "recordings")
        for d in (photos, recs):
            os.makedirs(d, exist_ok=True)
        written = {}
        total_read = 0

        def media(name):
            nonlocal total_read
            if not name:
                return None
            if not isinstance(name, str) or not _MEDIA_RE.match(name) or name not in names:
                return None
            if name in written:
                return written[name]
            data = _read_entry(zf, name, MAX_FILE)
            total_read += len(data)
            if total_read > MAX_TOTAL:
                raise PackageError(tr("Paczka jest za duża."))
            ext = name.rsplit(".", 1)[1]
            head = data[:256].lstrip()
            if ext == "svg":
                if b"<svg" not in head.lower() and not head.startswith(b"<?xml"):
                    return None
            elif not any(data.startswith(m) for m in _MAGIC[ext]):
                return None
            h = name[6:18]
            if ext == "wav":
                rel = f"media/recordings/imp_{h}.wav"
            else:
                rel = f"media/photos/imp_{h}.{ext}"
            dst = os.path.join(db.data_dir, *rel.split("/"))
            if not os.path.exists(dst):
                with open(dst + ".part", "wb") as f:
                    f.write(data)
                os.replace(dst + ".part", dst)
            written[name] = rel
            return rel

        cats = {c["name"]: c["id"] for c in db.list_categories()}
        for c in man.get("categories", []):
            if c.get("name") and c["name"] not in cats:
                cats[c["name"]] = db.add_category(str(c["name"])[:60], str(c.get("emoji") or "")[:8])
        summary = {"cards": 0, "skipped": 0, "lessons": 0, "schedules": 0, "pairs": 0}
        owner = child_id if (only_for_child and child_id) else None
        for c in man.get("cards", []):
            label = str(c.get("label") or "").strip()[:80]
            if not label:
                continue
            img = media(c.get("image"))
            aud = media(c.get("audio"))
            cat_id = cats.get(c.get("category"))
            dup = db.conn.execute(
                "SELECT id FROM cards WHERE lower(label)=lower(?) AND category_id IS ? AND "
                "(child_id IS ? OR child_id IS NULL) AND COALESCE(image_path,'')=? AND COALESCE(audio_path,'')=?",
                (label, cat_id, owner, img or "", aud or "")).fetchone()
            if dup:
                summary["skipped"] += 1
                continue
            pos = c.get("pos") if c.get("pos") in ("person", "verb", "noun", "adj", "social", "misc") else None
            db.save_card({"label": label, "category_id": cat_id, "child_id": owner, "emoji": c.get("emoji"),
                          "image_path": img, "audio_path": aud, "level": max(1, min(5, int(c.get("level") or 1))),
                          "pos": pos, "active": 1})
            summary["cards"] += 1
        existing = {l["name"] for l in db.list_lessons()}
        lesson_ids = []
        for les in man.get("lessons", []):
            name = str(les.get("name") or tr("Lekcja"))[:80]
            while name in existing:
                name += tr(" (zadanie domowe)")
            existing.add(name)
            items = []
            for it in les.get("items", []):
                if not isinstance(it, dict) or not it.get("display"):
                    continue
                item = {"display": str(it["display"])[:60]}
                if it.get("say"):
                    item["say"] = str(it["say"])[:60]
                a = media(it.get("audio"))
                if a:
                    item["audio"] = a
                items.append(item)
            if not items:
                lesson_ids.append(None)
                continue
            lesson_ids.append(db.save_lesson({"name": name, "stage": max(1, min(5, int(les.get("stage") or 1))),
                                              "items": items}))
            summary["lessons"] += 1
        existing_stories = {s["title"] for s in db.list_stories()}
        story_ids = []
        stories_imported = 0
        for st_in in man.get("stories", []):
            title_s = str(st_in.get("title") or tr("Historyjka"))[:100]
            while title_s in existing_stories:
                title_s += tr(" (zadanie domowe)")
            existing_stories.add(title_s)
            slides = []
            for sl in (st_in.get("slides") or [])[:8]:
                if not isinstance(sl, dict) or not str(sl.get("text") or "").strip():
                    continue
                sl_d = {"text": str(sl["text"])[:260], "emoji": str(sl.get("emoji") or "📖")[:12]}
                img = media(sl.get("image_path"))
                aud = media(sl.get("audio_path"))
                if img:
                    sl_d["image_path"] = img
                if aud:
                    sl_d["audio_path"] = aud
                slides.append(sl_d)
            if len(slides) < 2:
                story_ids.append(None)
                continue
            q = st_in.get("question")
            if not isinstance(q, dict) or not q.get("prompt") or not isinstance(q.get("options"), list):
                q = None
            story_ids.append(db.save_story({
                "title": title_s, "emoji": str(st_in.get("emoji") or "📖")[:12],
                "level": max(1, min(3, int(st_in.get("level") or 1))),
                "slides": slides, "question": q,
            }))
            stories_imported += 1
        if man.get("stories"):
            summary["stories"] = stories_imported
        builtin = {l["name"]: l["id"] for l in db.list_lessons() if l.get("builtin")}
        builtin_stories = {s["title"]: s["id"] for s in db.list_stories() if s.get("builtin")}
        from ..modules.lifeskills.data import MODES as LIFE_MODES
        from ..modules.logic.data import MODES as LOGIC_MODES
        from ..modules.math.data import MODES as MATH_MODES
        from ..modules.reading.data import MODES as READING_MODES
        from ..modules.tracing.data import MODES as TRACING_MODES
        for sch in man.get("schedules", []):
            if not child_id:
                break
            steps = []
            for st in sch.get("steps", [])[:6]:
                if not isinstance(st, dict):
                    continue
                step = {"label": str(st.get("label") or "")[:60], "emoji": str(st.get("emoji") or "")[:8],
                        "image_path": media(st.get("image_path")), "audio_path": media(st.get("audio_path")),
                        "minutes": float(st.get("minutes") or 0)}
                act = st.get("action") or None
                if act:
                    t = act.get("type")
                    if t == "lesson":
                        lid = None
                        if isinstance(act.get("ref"), int) and 0 <= act["ref"] < len(lesson_ids):
                            lid = lesson_ids[act["ref"]]
                        elif act.get("builtin_name") in builtin:
                            lid = builtin[act["builtin_name"]]
                        act = {"type": "lesson", "id": lid} if lid else None
                    elif t == "story":
                        stid = None
                        if isinstance(act.get("ref"), int) and 0 <= act["ref"] < len(story_ids):
                            stid = story_ids[act["ref"]]
                        elif act.get("builtin_title") in builtin_stories:
                            stid = builtin_stories[act["builtin_title"]]
                        act = {"type": "story", "id": stid} if stid else None
                    elif t == "game":
                        act = {"type": "game", "key": str(act.get("key"))}
                    elif t == "comp":
                        act = {"type": "comp", "mode": "pairs" if act.get("mode") == "pairs" else "show"}
                    elif t == "reading":
                        mode = act.get("mode") if act.get("mode") in READING_MODES else "alphabet"
                        act = {"type": "reading", "mode": mode}
                    elif t == "math":
                        mode = act.get("mode") if act.get("mode") in MATH_MODES else "add"
                        act = {"type": "math", "mode": mode}
                    elif t == "tracing":
                        mode = act.get("mode") if act.get("mode") in TRACING_MODES else "lines"
                        act = {"type": "tracing", "mode": mode}
                    elif t == "lifeskills":
                        mode = act.get("mode") if act.get("mode") in LIFE_MODES else "day_parts"
                        act = {"type": "lifeskills", "mode": mode}
                    elif t == "logic":
                        mode = act.get("mode") if act.get("mode") in LOGIC_MODES else "patterns"
                        act = {"type": "logic", "mode": mode}
                    elif t == "aac":
                        act = {"type": "aac"}
                    else:
                        act = None
                step["action"] = act
                steps.append(step)
            if steps:
                db.save_schedule({"child_id": child_id, "name": str(sch.get("name") or tr("Plan"))[:80],
                                  "kind": "first_then" if sch.get("kind") == "first_then" and len(steps) == 2 else "day",
                                  "steps": steps})
                summary["schedules"] += 1
        if man.get("pairs"):
            have = db.get_json("comp_pairs", []) or []
            keys = {(p["a"]["label"], p["b"]["label"]) for p in have}
            for p in man["pairs"]:
                try:
                    a, b = p["a"], p["b"]
                    key = (str(a["label"])[:40], str(b["label"])[:40])
                except (KeyError, TypeError):
                    continue
                if key in keys:
                    continue
                have.append({"contrast": str(p.get("contrast") or "")[:20],
                             "a": {"label": key[0], "emoji": str(a.get("emoji") or "⬜")[:8]},
                             "b": {"label": key[1], "emoji": str(b.get("emoji") or "⬜")[:8]}})
                keys.add(key)
                summary["pairs"] += 1
            db.set_json("comp_pairs", have)
    finally:
        zf.close()
    if child_id:
        db.log(child_id, "package_imported", {"label": man.get("title") or os.path.basename(path), **summary})
    db.log_audit("package_imported", tr("Zaimportowano paczkę: {title} (karty: {cards}, lekcje: {lessons})", title=man.get('title') or os.path.basename(path), cards=summary['cards'], lessons=summary['lessons']))
    return summary


def export_hard_words_package(db, child_id, path, days=30, now=None):
    """Tworzy paczkę .voxa z kart odpowiadających trudnym słowom dziecka z modułu Rozumienia mowy."""
    from . import report
    rep = report.build_report(db, child_id, days=days, now=now, pseudonymize=True)
    hard_words = [w for w, _n in rep.get("comp_hard", [])]
    if not hard_words:
        raise PackageError(tr("Brak zapisanych trudnych słów z modułu Rozumienia mowy w wybranym okresie."))
    cards = db.list_cards(child_id=child_id, include_inactive=True)
    by_lbl = {}
    for c in cards:
        k = (c.get("label") or "").strip().lower()
        if k and k not in by_lbl:
            by_lbl[k] = c["id"]
    card_ids = [by_lbl[w.strip().lower()] for w in hard_words if w.strip().lower() in by_lbl]
    if not card_ids:
        raise PackageError(tr("Nie znaleziono pasujących kart AAC dla trudnych słów z raportu."))
    stamp = (now or datetime.now()).strftime("%d.%m.%Y")
    title = tr("Powtórka trudnych słów ({stamp})", stamp=stamp)
    note = (tr("Automatycznie wygenerowany zestaw słów sprawiających trudność w Rozumieniu mowy: ")
            + ", ".join(hard_words) + tr(". Paczka nie zawiera danych osobowych dziecka."))
    counts = export_package(db, path, card_ids=card_ids, title=title, note=note)
    counts["words"] = hard_words
    return counts
