"""A pack-owned vector performance travels over the ordinary frame channel."""
import os
from pathlib import Path
import time

import pytest

from jaeger_animation.avatar import open_body


def test_mochi_vector_actions_and_stop_reach_stream():
    pytest.importorskip('playwright.sync_api')
    catalog = Path(os.environ.get('JAEGER_AVATARS', Path.home() / 'GITHUB/JaegerAvatar/avatars'))
    if not (catalog / 'mochi/assets/vector/classic.json').exists():
        pytest.skip('Mochi vector pack unavailable')
    body = open_body(pack=catalog / 'mochi', representation='classic_vector', width=180, height=117, fps=24)
    try:
        assert body.offers['emotions'] == ['neutral']
        assert set(body.offers['actions']) == {'squint_wink', 'pong', 'sleep_bubble', 'tongue', 'anger', 'speedometer', 'scare', 'tired', 'hearts_kiss', 'yawn'}
        frames = body.frames()
        deadline = time.monotonic() + 25
        for w, h, _, rest in frames:
            if w and any(rest):
                break
            assert not body.status and time.monotonic() < deadline
        assert (w, h) == (180, 117)
        assert body.control('act', 'pong', 10000)['ok']
        deadline = time.monotonic() + 10
        for _, _, _, rgb in frames:
            if rgb != rest:
                break
            assert time.monotonic() < deadline, 'Action did not change the vector frame'
        assert body.control('stop', None, 1000)['ok']
        deadline = time.monotonic() + 3
        for _, _, _, rgb in frames:
            if rgb == rest:
                break
            assert time.monotonic() < deadline, 'Stop did not restore the resting vector frame'
        frames.close()
        assert not body.status
    finally:
        body.close()
