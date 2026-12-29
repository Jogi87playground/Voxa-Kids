"""Gry v0.5: logika na sztucznych stanach analizatora, bufor Papugi tylko w RAM, ulubiona nagroda."""
import numpy as np
import pytest

from voxa.modules.biofeedback.analyzer import FRAME, SR, VoiceAnalyzer, VoiceState


def st(active=True, level=0.3, kind="voice", f0=0.0, pitch=0.0, events=None):
    return VoiceState(level=level, active=active, kind=kind if active else "", f0=f0, pitch=pitch,
                      events=events or [])


def run(game, state, seconds, dt=0.05):
    for _ in range(int(round(seconds / dt))):
        game.tick(state, dt)


@pytest.fixture
def mk(qapp):
    def make(key, **settings):
        from voxa.modules.biofeedback.catalog import GAME_CLASSES
        from voxa.modules.biofeedback.screen import DEFAULT_BIO
        s = dict(DEFAULT_BIO)
        s.update(settings)
        g = GAME_CLASSES[key](s, False, True)
        g.resize(800, 600)
        return g
    return make


def test_catalog_has_help_for_every_game():
    from voxa.modules.biofeedback.catalog import GAME_CLASSES, GAME_HELP, GAMES, help_html
    assert set(GAMES) == set(GAME_CLASSES) == set(GAME_HELP)
    assert len(GAMES) == 15          # v1.1: + Oddychaj z kołem, + Jedna rzecz (bez mikrofonu)
    for k in GAMES:
        assert "Jak grać" in help_html(k)


def test_mouse_moves_only_in_green_zone(mk):
    g = mk("mouse", mouse_lo=0.2, mouse_hi=0.6, mouse_need_s=2.0)
    run(g, st(level=0.1), 1.0)            # za cicho
    assert g.progress == 0 and g.zone == "quiet"
    run(g, st(level=0.9), 0.2)            # krzyk: kotek otwiera oko, myszka czeka
    assert g.zone == "loud" and g.cat_eye == 1.0
    run(g, st(level=0.4), 0.5)            # jeszcze trwa pauza po krzyku
    assert g.progress == 0
    run(g, st(level=0.4), 2.5)
    assert g.rewards == 1


def test_train_needs_silence_on_red(mk):
    g = mk("train", train_need_s=1.0, train_wait_s=1.0, train_stations=2)
    run(g, st(), 1.1)
    assert g.mode == "WAIT_SILENCE" and g.light == "red"
    run(g, st(), 2.0)                     # mówi na czerwonym: zwierzątko czeka
    assert g.rewards == 0 and g.talking_on_red
    run(g, st(active=False), 1.1)
    assert g.rewards == 1 and len(g.boarded) == 1
    run(g, st(active=False), 1.5)         # wsiadanie, potem znów zielone
    assert g.mode == "GO" and g.light == "green"


def test_rainbow_rewards_rising_and_falling_pitch(mk):
    g = mk("rainbow", rainbow_span=0.3)
    for i in range(30):                   # równy ton: nic
        g.tick(st(f0=300, pitch=0.4), 0.05)
    assert g.rewards == 0
    for i in range(30):                   # płynnie w górę
        g.tick(st(f0=300, pitch=0.4 + i * 0.012), 0.05)
    assert g.rewards == 1
    run(g, st(active=False), 3.0)         # przerwa, kierunek się odwraca
    assert g.direction == -1
    for i in range(30):
        g.tick(st(f0=300, pitch=0.8 - i * 0.012), 0.05)
    assert g.rewards == 2


def test_woodpecker_classifies_and_judges(mk):
    from voxa.modules.biofeedback.games_extra import classify_duration
    assert classify_duration(0.03) is None
    assert classify_duration(0.2) == "S" and classify_duration(0.7) == "L"
    assert classify_duration(0.38) == "S" and classify_duration(0.42) == "L"
    g = mk("woodpecker", wood_level=2)
    g.pattern = "SL"
    g.phase = "listen"
    g.tick(st(events=[("onset", 0)]), 0.05)
    g.tick(st(active=False, events=[("end", 0, 0.2)]), 0.05)
    g.tick(st(events=[("onset", 0)]), 0.05)
    g.tick(st(active=False, events=[("end", 0, 0.8)]), 0.05)
    assert g.rewards == 1 and g.friends


def test_woodpecker_ignores_sounds_without_onset_in_listen(mk):
    g = mk("woodpecker")
    g.pattern = "SS"
    g.phase = "listen"
    g.heard_onset = False
    g.tick(st(active=False, events=[("end", 0, 0.2)]), 0.05)   # echo stukania z pokazu
    assert g.got == []


def test_fog_clears_and_names_card(mk, db):
    child = db.get_child(db.list_children()[0]["id"])
    spoken = []

    class Sp:
        def speak_cards(self, cards, rate=1.0, prefer_caregiver=True):
            spoken.append(cards[0]["label"])

    g = mk("fog", fog_need_s=1.0)
    g.bind({"db": db, "child": child, "speaker": Sp(), "mic": None})
    assert g.card.get("label")
    run(g, st(level=0.5), 1.0)
    assert g.rewards == 1 and spoken == [g.card["label"]]
    assert all(g.blob_alpha(i) == 0 for i in range(g.COLS * g.ROWS))


def _tone(seconds, f=220.0, amp=0.2):
    t = np.arange(int(seconds * SR)) / SR
    return (amp * np.sin(2 * np.pi * f * t)).astype(np.float32)


def _feed(an, x):
    for i in range(0, len(x) - FRAME + 1, FRAME):
        an.process(x[i:i + FRAME])


def test_parrot_capture_stays_in_ram_and_is_cleared():
    an = VoiceAnalyzer()
    an.enable_capture(4.0)
    _feed(an, np.zeros(int(SR * 0.3), dtype=np.float32) + 1e-4)
    an.noise_db = -80.0
    _feed(an, _tone(0.6))
    assert an.take_utterance(0.8) is None             # jeszcze nie było pauzy
    _feed(an, np.zeros(int(SR * 0.9), dtype=np.float32))
    utt = an.take_utterance(0.8)
    assert utt is not None and 0.5 * SR <= len(utt) <= 1.0 * SR
    assert an.take_utterance(0.8) is None             # bufor oddany i wyczyszczony
    an.disable_capture()
    assert an._ring is None


def test_parrot_voice_is_shorter_and_normalized():
    from voxa.modules.biofeedback.games_extra import parrot_voice
    y = parrot_voice(_tone(1.0, amp=0.05), 1.25)
    assert abs(len(y) - SR / 1.25) < 5
    assert 0.7 < float(np.max(np.abs(y))) <= 0.81


def test_parrot_game_echoes_once(mk, monkeypatch):
    import voxa.modules.biofeedback.games_extra as ge
    played = []
    monkeypatch.setattr(ge, "play_array", lambda x, sr=SR: played.append(len(x)) or 0.5)

    class Mic:
        def __init__(self):
            self.analyzer = VoiceAnalyzer()
            self.n = 1

        def take_utterance(self, pause):
            if self.n:
                self.n -= 1
                return _tone(0.5)
            return None

        def clear_capture(self):
            pass

    g = mk("parrot")
    g.bind({"mic": Mic(), "child": None})
    g.tick(st(active=False), 0.05)
    assert g.phase == "speak" and len(played) == 1 and g.rewards == 1
    run(g, st(), 1.5)
    assert g.phase == "listen" and len(played) == 1


def test_reward_choice_and_photo_cleanup(db, data_dir):
    from voxa.rewards import reward_emoji, reward_kind
    cid = db.list_children()[0]["id"]
    assert reward_kind(db.get_child(cid)) == "stars"
    db.update_child(cid, reward="diggers")
    assert reward_emoji(db.get_child(cid)) == "🚜"
    db.update_child(cid, reward="photo")                 # bez zdjęcia: wracamy do gwiazdek
    assert reward_kind(db.get_child(cid)) == "stars"
    a = data_dir / "media" / "photos" / "nagroda_a.png"
    b = data_dir / "media" / "photos" / "nagroda_b.png"
    a.write_bytes(b"x")
    b.write_bytes(b"y")
    db.update_child(cid, reward_photo="media/photos/nagroda_a.png")
    assert "media/photos/nagroda_a.png" in db.media_refs()
    db.update_child(cid, reward_photo="media/photos/nagroda_b.png")
    assert not a.exists() and b.exists()                 # stare zdjęcie-nagroda skasowane
    other = db.add_child("Ola")
    db.update_child(other, reward="photo", reward_photo="media/photos/nagroda_b.png")
    db.update_child(cid, reward_photo=None)
    assert b.exists()                                    # nadal używa go inny profil
    db.delete_child(other)
    assert not b.exists()


def test_reward_icon_renders(qapp):
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtCore import QPointF
    from voxa.modules.biofeedback.games import RewardIcon
    img = QImage(100, 100, QImage.Format_ARGB32)
    img.fill(0)
    p = QPainter(img)
    RewardIcon("dinos", "🦖").draw(p, QPointF(50, 50), 20)
    RewardIcon().draw(p, QPointF(50, 50), 20)
    p.end()


def test_all_games_paint(mk):
    from PySide6.QtGui import QImage
    from voxa.modules.biofeedback.catalog import GAMES
    for key in GAMES:
        g = mk(key)
        run(g, st(f0=300, pitch=0.5), 0.5)
        img = QImage(800, 600, QImage.Format_ARGB32)
        g.render(img)
