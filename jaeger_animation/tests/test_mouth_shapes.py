"""Speech shapes reach the state stream and expire safely on stop/silence."""

import numpy as np
import pytest
from jaeger_animation.avatar.body import mouth_shapes, Player
from jaeger_animation.avatar.control import Controller, ControlError

MANIFEST = {
    "avatar": "test",
    "capabilities": {"emotions": ["neutral"], "reactions": []},
}


def tone(hz, rate=24000):
    return (
        np.sin(2 * np.pi * hz * np.arange(rate // 10) / rate).astype(np.float32) * 0.5
    )


def test_vowel_spectrum_and_timed_lip_marks():
    low = mouth_shapes(tone(500), 24000)[0]
    high = mouth_shapes(tone(2200), 24000)[0]
    assert low["round"] > 0.9 and high["wide"] > 0.9
    shapes = mouth_shapes(tone(2200), 24000, [(0, 0.02, "p"), (0.02, 0.04, "f")])
    assert shapes[0] == {"wide": 0, "round": 0, "teeth": 0}
    assert shapes[1]["teeth"] == 1
    assert mouth_shapes(np.zeros(2400), 24000)[0] == shapes[0]


def test_shapes_are_normalized_expiring_and_reset_with_speech():
    now = [1000]
    c = Controller(MANIFEST, clock=lambda: now[0])
    c.send("speaking", True, 1000)
    for key in ("wide", "round", "teeth"):
        c.send(key, 0.7, 100)
        assert c.snapshot()[key] == 0.7
        for bad in (-1, 2, True, float("nan")):
            with pytest.raises(ControlError):
                c.send(key, bad)
    now[0] += 101
    assert all(c.snapshot()[k] == 0 for k in ("wide", "round", "teeth"))
    c.send("wide", 0.8)
    c.send("speaking", False)
    assert c.snapshot()["wide"] == 0


def test_player_sends_shapes_and_resets_after_playback():
    calls = []
    player = Player(lambda *args: calls.append(args), lambda call: None)
    try:
        player.play(tone(2200), 24000, marks=[(0.02, 0.04, "f")])
        assert player.wait(3)
        assert any(k == "wide" and v > 0.9 for k, v, _ in calls)
        assert any(k == "teeth" and v == 1 for k, v, _ in calls)
        assert calls[-1][:2] == ("speaking", False)
    finally:
        player.close()
