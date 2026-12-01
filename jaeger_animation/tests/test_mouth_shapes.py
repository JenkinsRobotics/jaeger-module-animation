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


def test_timed_vowels_win_over_the_spectrum_and_quiet_audio_stays_quiet():
    low = mouth_shapes(tone(500), 24000)[0]
    high = mouth_shapes(tone(2200), 24000)[0]
    assert low['round'] <= .18 and high['wide'] <= .25
    rounded = mouth_shapes(tone(2200), 24000, [(0, .1, 'ou')])[2]
    wide = mouth_shapes(tone(500), 24000, [(0, .1, 'ee')])[2]
    assert rounded['round'] == 1 and wide['wide'] == .9
    shapes = mouth_shapes(tone(2200), 24000, [(0, .02, 'p'), (.02, .04, 'f')])
    assert shapes[0]['shut'] == 1 and shapes[0]['viseme'] == 'p'
    assert shapes[1]['tuck'] == 1
    assert mouth_shapes(np.zeros(2400), 24000)[0]['viseme'] == 'rest'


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
        assert any(k == "mouth" and v["wide"] > .1 for k, v, _ in calls)
        assert any(k == "mouth" and v["tuck"] == 1 for k, v, _ in calls)
        assert calls[-1][:2] == ("speaking", False)
    finally:
        player.close()


def test_atomic_pose_expires_and_rejects_partial_or_nonfinite_updates():
    now = [1000]
    c = Controller(MANIFEST, clock=lambda: now[0])
    pose = dict(jaw=.7, **mouth_shapes(tone(500), 24000, [(0, .1, 'oh')])[0])
    state = c.send('mouth', pose, 100)
    assert state['speaking'] and state['viseme'] == 'oh' and state['round'] == .8
    with pytest.raises(ControlError):
        c.send('mouth', {**pose, 'shut': float('nan')})
    assert c.snapshot()['jaw'] == .7
    now[0] += 101
    assert not c.snapshot()['speaking'] and c.snapshot()['jaw'] == 0 and c.snapshot()['vowels'] == {}
    c.send('mouth', pose)
    c.send('stop')
    assert c.snapshot()['viseme'] == 'rest' and c.snapshot()['shut'] == 0


def test_short_clips_and_noise_floor():
    from jaeger_animation.avatar.body import track
    assert track(np.full(10, .5), 24000)[0][1] == 1
    assert track(np.full(480, .001), 24000)[0][1] is None
    assert track(np.full(480, .01), 24000)[0][1] < .25


def test_external_playback_anchor_prevents_queue_drift():
    import time
    calls=[]
    player=Player(lambda *args: calls.append((time.monotonic(), args)), lambda call: None)
    try:
        # Already half played when the presentation worker gets it: end at
        # the original deadline, not a fresh full clip after enqueueing.
        start=time.monotonic()-.15
        player.play(np.full(24000//5,.5),24000,started_at_s=start)
        assert player.wait(.12)
        assert calls[-1][0] < start+.27
    finally:
        player.close()


def test_discrete_frames_use_declared_visemes_then_open_closed():
    from jaeger_animation.avatar.speech import discrete_mouth
    state={'speaking':True,'jaw':.6,'shut':0,'viseme':'ou'}
    assert discrete_mouth(state, {'closed':0,'open':1,'ou':2}, 'closed') == 'ou'
    assert discrete_mouth(state, {'closed':0,'open':1}, 'closed') == 'open'
    assert discrete_mouth({**state,'shut':1,'viseme':'p'}, {'closed':0,'open':1}, 'closed') == 'closed'
    assert discrete_mouth(state, {'primary':0}, 'primary') == 'primary'
