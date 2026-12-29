"""RODO: kasowanie karty / profilu / lekcji usuwa z dysku osierocone zdjęcia i nagrania."""
import os
import time


def touch(data_dir, rel, age_s=0):
    p = data_dir / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b"\x89PNG data")
    if age_s:
        t = time.time() - age_s
        os.utime(p, (t, t))
    return p


def test_delete_card_removes_photo_and_recording(db, data_dir):
    img = touch(data_dir, "media/photos/kubek.png")
    wav = touch(data_dir, "media/recordings/kubek.wav")
    cid = db.save_card({"label": "kubek", "image_path": "media/photos/kubek.png",
                        "audio_path": "media/recordings/kubek.wav"})
    removed = db.delete_card(cid)
    assert not img.exists() and not wav.exists()
    assert set(removed) == {"media/photos/kubek.png", "media/recordings/kubek.wav"}


def test_shared_file_is_kept_until_last_card(db, data_dir):
    img = touch(data_dir, "media/photos/pies.png")
    a = db.save_card({"label": "pies", "image_path": "media/photos/pies.png"})
    b = db.save_card({"label": "Burek", "image_path": "media/photos/pies.png"})
    db.delete_card(a)
    assert img.exists()
    db.delete_card(b)
    assert not img.exists()


def test_arasaac_cache_is_never_deleted(db, data_dir):
    pic = touch(data_dir, "media/arasaac/img/2349_300.png")
    cid = db.save_card({"label": "pić", "image_path": "media/arasaac/img/2349_300.png"})
    db.delete_card(cid)
    assert pic.exists()


def test_paths_outside_media_are_ignored(db, data_dir):
    secret = touch(data_dir, "voxa_secret.png")
    cid = db.save_card({"label": "x", "image_path": "media/photos/../../voxa_secret.png"})
    db.delete_card(cid)
    assert secret.exists()
    cid = db.save_card({"label": "y", "image_path": str(secret)})
    db.delete_card(cid)
    assert secret.exists()


def test_replacing_photo_deletes_old_file(db, data_dir):
    old = touch(data_dir, "media/photos/old.png")
    new = touch(data_dir, "media/photos/new.png")
    cid = db.save_card({"label": "auto", "image_path": "media/photos/old.png"})
    card = db.get_card(cid)
    card["image_path"] = "media/photos/new.png"
    db.save_card(card)
    assert not old.exists() and new.exists()
    card = db.get_card(cid)
    card["audio_path"] = None
    card["image_path"] = None
    db.save_card(card)
    assert not new.exists()


def test_delete_child_removes_its_cards_media_and_settings(db, data_dir):
    kid = db.add_child("Ola", "asd")
    other = db.add_child("Kuba", "asd")
    mine = touch(data_dir, "media/photos/ola_kubek.png")
    rec = touch(data_dir, "media/recordings/ola_mama.wav")
    shared = touch(data_dir, "media/photos/wspolne.png")
    plan_img = touch(data_dir, "media/photos/plan.png")
    db.save_card({"label": "kubek Oli", "child_id": kid, "image_path": "media/photos/ola_kubek.png",
                  "audio_path": "media/recordings/ola_mama.wav"})
    db.save_card({"label": "kubek", "child_id": None, "image_path": "media/photos/wspolne.png"})
    db.save_card({"label": "kubek Kuby", "child_id": other, "image_path": "media/photos/wspolne.png"})
    db.save_schedule({"child_id": kid, "name": "Rano", "steps": [{"label": "myć", "image_path": "media/photos/plan.png"}]})
    db.set_bio(kid, {"sensitivity_db": 8})
    db.log(kid, "card_tap", {"label": "kubek Oli"})
    db.delete_child(kid)
    assert not mine.exists() and not rec.exists() and not plan_img.exists()
    assert shared.exists()
    assert db.get_setting(f"bio:{kid}") is None
    assert db.list_events(kid) == []
    assert db.list_schedules(kid) == []


def test_delete_lesson_removes_recordings(db, data_dir):
    wav = touch(data_dir, "media/recordings/syl_pa.wav")
    lid = db.save_lesson({"name": "Moja", "stage": 3, "items": [{"display": "pa", "audio": "media/recordings/syl_pa.wav"}]})
    db.delete_lesson(lid)
    assert not wav.exists()


def test_sweep_respects_grace_period(db, data_dir):
    fresh = touch(data_dir, "media/recordings/swieze.wav")
    stale = touch(data_dir, "media/recordings/stare.wav", age_s=3600)
    used = touch(data_dir, "media/photos/uzywane.png", age_s=3600)
    db.save_card({"label": "u", "image_path": "media/photos/uzywane.png"})
    removed = db.sweep_orphan_media(min_age_s=600)
    assert removed == ["media/recordings/stare.wav"]
    assert fresh.exists() and used.exists() and not stale.exists()
