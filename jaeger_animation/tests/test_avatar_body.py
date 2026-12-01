"""A character's body, opened from its bundle: the slot's direct call.

Written November 22, 2026 with the move from Jaeger Avatar, and not yet run
(dev/docs/20261122_avatar_engine_move.md). The Player and track tests came
from JaegerAvatar's tests/test_device.py.
"""

from __future__ import annotations

import hashlib
import json
import time

import numpy as np
import pytest

import jaeger_animation
from jaeger_animation.avatar import Player, open_body, track

RATE = 1000
MANIFEST = {
    "schema": "avatar-runtime-bundle/v1", "avatar": "mochi", "name": "Mochi",
    "capabilities": {"emotions": ["neutral", "joy", "thinking", "listening"], "reactions": ["wink"]},
    "activity": {"thinking": "thinking", "listening": "listening"},
    "face": "mochi_wave",
    "character": {"who": "You are Mochi, an AI character.", "voice": "af_heart"},
}


def bundle(folder, manifest=MANIFEST):
    """A bundle as Jaeger Avatar exports it: the runtime folder and the list of what is in it."""
    runtime = folder / "avatar_runtime"
    (runtime / "public").mkdir(parents=True)
    (runtime / "manifest.json").write_text(json.dumps(manifest))
    (runtime / "public/index.html").write_text("<!doctype html><title>face</title>")
    sums = {str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.rglob("*")) if p.is_file()}
    (folder / "SHA256SUMS.json").write_text(json.dumps(sums))
    return folder


class Speaker:
    def __init__(self) -> None:
        self.played, self.stopped = [], 0

    def play(self, samples, rate) -> None:
        self.played.append((len(samples), rate))

    def stop(self) -> None:
        self.stopped += 1


def clip(seconds=0.06, level=0.5):
    return np.full(int(seconds * RATE), level, dtype=np.float32)


# ── the slot's direct call ───────────────────────────────────────

def test_the_slot_offers_open_body_beside_the_bus_node() -> None:
    assert callable(jaeger_animation.open_body) and callable(jaeger_animation.make_animation_node)


def test_a_body_says_what_it_offers_and_takes_only_that(tmp_path) -> None:
    body = open_body(bundle(tmp_path))
    try:
        assert body.name == "Mochi"
        assert body.character == {"who": "You are Mochi, an AI character.", "voice": "af_heart"}
        assert body.activity == {"thinking": "thinking", "listening": "listening"}
        assert body.offers == {"emotions": ["neutral", "joy", "thinking", "listening"],
                               "reactions": ["wink"], "actions": []}
        assert body.control("offers", None, 0) == {"ok": True, "offers": body.offers}
        assert body.control("emotion", "joy", 5000) == {"ok": True}
        assert body.controller.snapshot()["emotion"] == "joy"
        refused = body.control("emotion", "furious", 5000)
        assert refused["ok"] is False and refused["offers"] == body.offers   # a refusal says what it does offer
    finally:
        body.close()


def test_a_bundle_that_was_edited_is_refused(tmp_path) -> None:
    folder = bundle(tmp_path)
    pinned = hashlib.sha256((folder / "SHA256SUMS.json").read_bytes()).hexdigest()
    open_body(folder, checksum=pinned).close()
    with pytest.raises(ValueError, match="pinned checksum"):
        open_body(folder, checksum="0" * 64)
    (folder / "avatar_runtime/public/index.html").write_text("changed")
    with pytest.raises(ValueError, match="integrity"):
        open_body(folder)


def test_the_face_page_is_served_with_the_face_the_pack_chose(tmp_path) -> None:
    body = open_body(bundle(tmp_path))
    try:
        url = body.serve()
        assert url.startswith("http://127.0.0.1:") and url.endswith("&face=mochi_wave")
    finally:
        body.close()


def test_her_voice_moves_the_mouth_and_a_scene_move_is_said_at_its_moment(tmp_path) -> None:
    speaker, cues = Speaker(), []
    body = open_body(bundle(tmp_path), speaker=speaker)
    body.on_cue = cues.append                     # whoever speaks through the body makes the move
    try:
        body.player.play(clip(0.2), RATE, cues=[{"at": 0, "call": {"emotion": "joy"}}])
        assert body.player.busy
        for _ in range(100):
            if body.controller.snapshot()["speaking"]:
                break
            time.sleep(0.01)
        assert body.controller.snapshot()["speaking"] and body.controller.snapshot()["jaw"] > 0
        assert body.player.wait(2)
        assert speaker.played == [(200, RATE)] and cues == [{"emotion": "joy"}]
    finally:
        body.close()


# ── the mouth and the player (from Jaeger Avatar's tests) ────────

def test_the_mouth_follows_how_loud_the_voice_is_and_closes_on_a_lip_mark() -> None:
    samples = np.concatenate([np.full(40, 0.1), np.full(40, 0.8), np.full(20, 0.4)]).astype(np.float32)
    steps = track(samples, RATE, marks=[[0.06, 0.08, "p"]],
                  cues=[{"at": 0, "call": {"emotion": "joy"}}, {"at": 0.05, "call": {"action": "wink"}}])
    assert [round(t, 2) for t, _, _ in steps] == [0.0, 0.02, 0.04, 0.06, 0.08]
    mouth = [m for _, m, _ in steps]
    assert mouth[0] < mouth[2] and mouth[2] == 1.0          # against the clip's own loudest moment
    assert mouth[3] == 0                                     # m, b, p: the lips are closed
    assert [calls for _, _, calls in steps] == [[{"emotion": "joy"}], [], [], [{"action": "wink"}], []]


def test_a_quiet_stretch_moves_no_mouth_but_keeps_its_cues() -> None:
    steps = track(np.zeros(60, dtype=np.float32), RATE, cues=[{"at": 0, "call": {"look": "left", "hold": 3}}])
    assert [m for _, m, _ in steps] == [None, None, None]
    assert steps[0][2] == [{"look": "left", "hold": 3}]


@pytest.fixture
def player():
    controls, cues, speaker = [], [], Speaker()
    made = Player(lambda op, value, ttl: controls.append((op, value)), cues.append, speaker)
    made.controls, made.cues = controls, cues
    yield made
    made.close()


def test_clips_play_in_order_with_the_mouth_moving_and_each_cue_made_once(player) -> None:
    player.play(clip(), RATE, cues=[{"at": 0, "call": {"emotion": "joy"}}])
    player.play(clip(0.04), RATE)
    assert player.busy
    assert player.wait(2)
    assert player.speaker.played == [(60, RATE), (40, RATE)]
    assert player.cues == [{"emotion": "joy"}]
    assert any(op == "mouth" and value["jaw"] == 1 for op, value in player.controls)
    assert player.controls[-1] == ("speaking", False)        # the mouth rests when she has finished
    assert not player.busy


def test_a_scenes_clips_are_held_until_every_line_is_voiced(player) -> None:
    player.hold()
    player.play(clip(), RATE)
    time.sleep(0.15)
    assert player.speaker.played == []
    assert player.busy                                       # her turn has begun
    player.release()
    assert player.wait(2)
    assert len(player.speaker.played) == 1


def test_the_player_is_busy_until_the_last_clip_has_played_out(player) -> None:
    player.play(clip(0.2), RATE)
    player.release()                                         # asked at once, before the clip has begun
    assert player.busy
    assert not player.wait(0.1)                              # still sounding
    assert player.wait(2)


def test_stop_ends_what_is_playing_and_drops_what_was_waiting(player) -> None:
    player.play(clip(2.0), RATE)
    player.play(clip(), RATE)
    time.sleep(0.1)
    player.stop()
    assert player.wait(1)
    assert (len(player.speaker.played), player.speaker.stopped) == (1, 1)
