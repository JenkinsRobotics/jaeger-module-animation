"""Pill-Bot uses the existing body stream and the same live speech rig."""
import json
import os
from pathlib import Path

import pytest

from jaeger_animation.avatar import open_body
from jaeger_animation.avatar.looks import read_pack
from jaeger_animation.avatar.packs import PackError, check_capsule_rig

CATALOG = Path(os.environ.get('JAEGER_AVATARS', Path.home() / 'GITHUB/JaegerAvatar/avatars'))
PACK = CATALOG / 'pill_bot'
pytestmark = pytest.mark.skipif(not PACK.exists(), reason='Pill-Bot catalog required')


def test_pack_reader_accepts_all_variants_and_refuses_script_actions():
    pack = read_pack(PACK)
    assert len(pack['representations']) == 4
    rig = json.loads((PACK / 'rigs/capsule.json').read_text())
    rig['actions']['execute'] = {'kind': 'script', 'file': 'script.js'}
    with pytest.raises(PackError):
        check_capsule_rig(rig)


@pytest.mark.gpu
@pytest.mark.parametrize('variant', ['obsidian', 'pearl', 'ceramic', 'screen'])
def test_pillbot_frame_stream_controls_and_stop(variant):
    body = open_body(pack=PACK, representation=variant, width=96, height=64, fps=24)
    try:
        reader = body.frames()
        for _ in range(100):
            w, h, n, rgb = next(reader)
            assert not body.status, body.status
            if w and any(rgb):
                break
        else:
            pytest.fail('Pill-Bot stream stayed blank')
        assert (w, h, len(rgb)) == (96, 64, 96 * 64 * 3)
        assert {'clock', 'smooth', 'matrix', 'reset'} <= set(body.offers['actions'])
        assert body.control('act', 'clock', 1000)['ok']
        assert body.control('emotion', 'joy', 5000)['ok']
        assert body.control('mouth', {'jaw': .7, 'wide': 0, 'round': 0, 'teeth': 0, 'shut': 0, 'tuck': 0, 'vowels': {'aa': .9, 'ee': 0, 'ih': 0, 'oh': 0, 'ou': 0}, 'viseme': 'aa'}, 5000)['ok']
        for _ in range(8):
            next(reader)
        assert not body.status, body.status
        body.control('stop')
        assert body.controller.snapshot()['jaw'] == 0
        reader.close()
    finally:
        body.close()
