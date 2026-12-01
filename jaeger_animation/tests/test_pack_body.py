"""A body opened from a pack folder: any look, one stream, nothing drawn until someone reads."""
import os
import pathlib
import shutil
import time
import urllib.error
import urllib.request

import pytest

from jaeger_animation.avatar import open_body
from jaeger_animation.avatar.looks import looks
from jaeger_animation.avatar.packs import PackError
from jaeger_animation.avatar.stream import parse

CATALOG = pathlib.Path(os.environ.get("JAEGER_AVATARS", pathlib.Path.home() / "GITHUB/JaegerAvatar/avatars"))
pytestmark = pytest.mark.skipif(not CATALOG.is_dir(), reason=f"NO PACK CATALOG at {CATALOG}: set JAEGER_AVATARS")


def picture(body, within=25.0):
    """The first frame with something in it: (width, height, rgb). Fails with the body's own status when none comes."""
    deadline = time.monotonic() + within
    for w, h, _number, rgb in body.frames():
        if w and any(rgb):
            return w, h, rgb
        if body.status or time.monotonic() > deadline:
            pytest.fail(f"no picture: {body.status or 'timed out'}")


@pytest.fixture
def opened():
    bodies = []
    def make(*args, **kwargs):
        bodies.append(open_body(*args, **kwargs))
        return bodies[-1]
    yield make
    for body in bodies:
        body.close()


def post(url, body=b""):
    try:
        return urllib.request.urlopen(urllib.request.Request(url, data=body, method="POST"), timeout=5).status
    except urllib.error.HTTPError as error:
        return error.code


def test_a_clip_look_streams_frames_at_the_asked_size(opened):
    body = opened(pack=CATALOG / "orbs", width=64, height=48)
    w, h, rgb = picture(body)
    assert (w, h, len(rgb)) == (64, 48, 64 * 48 * 3)
    assert body._view is None                                # no browser for a clip look
    assert body.offers["emotions"][0] == "neutral" and "working" in body.offers["emotions"]


def test_nothing_renders_until_someone_reads(opened):
    body = opened(pack=CATALOG / "orbs", width=32, height=32).start()
    time.sleep(0.5)
    assert body.channel._number == 0
    picture(body)
    assert body.channel._number > 0


def test_a_clip_look_changes_expression_when_told(opened):
    body = opened(pack=CATALOG / "orbs", width=32, height=32)
    picture(body)
    assert body.control("emotion", "working", 5000) == {"ok": True}
    assert body.control("emotion", "no-such-feeling", 5000)["ok"] is False
    picture(body)


def test_the_stream_is_readable_from_another_process_by_address(opened):
    body = opened(pack=CATALOG / "orbs", width=16, height=16)
    with urllib.request.urlopen(body.stream_url, timeout=10) as reader:
        for _ in range(50):
            w, h, _n = parse(reader.read(8))
            rgb = reader.read(w * h * 3)
            if w and any(rgb):
                break
        else:
            pytest.fail("no picture over the address")
    assert (w, h) == (16, 16)


def test_a_wrong_sized_or_unsigned_frame_is_refused(opened):
    body = opened(pack=CATALOG / "orbs", width=4, height=4).start()
    good = body.server.address("/frame", w=4, h=4)
    assert post(good, b"\x01" * 64) == 200
    assert post(good, b"\x01" * 63) == 400
    assert post(body.server.address("/frame", w=8, h=8), b"\x01" * 256) == 400
    assert post(good.replace(body.server.token, "wrong"), b"\x01" * 64) == 403
    assert post(body.server.address("/nowhere")) == 404
    assert body.channel.status == ""


def test_a_pack_file_cannot_be_read_outside_the_catalog(opened):
    body = opened(pack=CATALOG / "orbs", width=4, height=4).start()
    base = f"http://127.0.0.1:{body.server.http.server_port}"
    assert urllib.request.urlopen(base + "/packs/orbs/avatar.yaml", timeout=5).status == 200
    for path in ("/packs/vita/avatar.yaml", "/packs/orbs%00/avatar.yaml", "/packs/" + "x" * 5000,   # another pack; names no file system takes
                 "/packs/../README.md", "/packs/orbs/../../README.md", "/packs/%2e%2e/README.md", "/packs//etc/passwd"):
        with pytest.raises(urllib.error.HTTPError):
            urllib.request.urlopen(base + path, timeout=5)


def test_a_request_under_another_name_is_refused(opened):
    """A web page elsewhere that points its own name at this machine (DNS rebinding) must not reach the body."""
    body = opened(pack=CATALOG / "orbs", width=4, height=4).start()
    request = urllib.request.Request(f"http://127.0.0.1:{body.server.http.server_port}/packs/orbs/avatar.yaml", headers={"Host": "evil.example"})
    with pytest.raises(urllib.error.HTTPError) as refused:
        urllib.request.urlopen(request, timeout=5)
    assert refused.value.code == 403


def test_offers_come_only_from_a_live_looks_page_and_never_remove_neutral(opened):
    clip = opened(pack=CATALOG / "orbs", width=4, height=4).start()
    before = clip.offers
    assert post(clip.server.address("/offers"), b'{"reactions": ["x"]}') == 400
    assert clip.offers == before and clip.control("emotion", "neutral", 1000) == {"ok": True}
    live = opened(pack=CATALOG / "maya", width=4, height=4)
    live.server.start()                                      # the server without its page: this test plays the page
    assert post(live.server.address("/offers"), b'{"emotions": ["joy"], "actions": ["wave"]}') == 200
    assert live.offers == {"emotions": ["neutral", "joy"], "reactions": [], "actions": ["wave"]}
    for bad in (b'{"emotions": "joy"}', b'{"emotions": [1]}', b'[]', b'not json', ('{"emotions": [' + ",".join(['"a"'] * 500) + "]}").encode()):
        assert post(live.server.address("/offers"), bad) == 400
    assert live.offers["emotions"] == ["neutral", "joy"]


def test_a_refused_size_leaves_nothing_running():
    import threading
    before = threading.active_count()
    with pytest.raises(ValueError):
        open_body(pack=CATALOG / "orbs", width=0, height=64)
    assert threading.active_count() == before


def test_who_she_is_comes_from_her_pack(opened):
    body = opened(pack=CATALOG / "mochi", representation="mochi", width=4, height=4)
    assert body.name == "Mochi" and body.character == {"voice": "af_nicole", "dynamics": 1.33}
    assert body.sheet["identity"]["voice_id"] == "af_nicole"
    assert set(body.activity.values()) <= set(body.offers["emotions"])


def test_a_pack_folder_given_as_the_bundle_opens_a_pack_body(opened):
    body = opened(CATALOG / "orbs", width=8, height=8)       # as Jaeger Agent's Device hands it over: positionally, as the bundle
    assert type(body).__name__ == "PackBody" and (body.key, body.channel.width) == ("mochi", 8)


def test_a_body_asked_for_as_a_dict_gets_its_look_and_its_stream(opened):
    body = opened({"pack": CATALOG / "vita", "representation": "kin_demo", "width": 48, "height": 32, "fps": 15})
    assert (body.key, body.channel.width, body.channel.height, body.channel.fps) == ("kin_demo", 48, 32, 15)
    for bad in ({"representation": "kin_demo"}, {"pack": CATALOG / "vita", "colour": "red"}):
        with pytest.raises(ValueError):
            open_body(bad)


@pytest.mark.gpu
def test_a_live_looks_offers_are_its_pages(opened):
    assert "joy" in opened(pack=CATALOG / "maya", width=32, height=32).offers["emotions"]   # asked first, before any reader


def test_an_unknown_look_is_refused_by_name():
    with pytest.raises(PackError, match="nope"):
        open_body(pack=CATALOG / "vita", representation="nope")


@pytest.mark.gpu
def test_a_screen_look_plays_worn_by_a_screen_body(opened):
    body = opened(pack=CATALOG / "bender", representation="screen", width=96, height=96)
    assert picture(body)[:2] == (96, 96) and body.status == ""


def test_her_voice_is_a_stream_beside_the_video(opened):
    import struct
    import numpy as np
    body = opened(pack=CATALOG / "orbs", width=8, height=8).start()
    with urllib.request.urlopen(body.server.address("/audio"), timeout=10) as reader:
        while not body.audio.readers:
            time.sleep(0.01)
        body.player.speaker.play(np.array([0.5, -0.5], dtype=np.float32), 24000)
        rate, size = struct.unpack("<II", reader.read(8))
        assert (rate, size, len(reader.read(size))) == (24000, 4, 4)


@pytest.mark.gpu
def test_a_live_look_streams_frames(opened):
    body = opened(pack=CATALOG / "vita", width=128, height=128)
    assert picture(body)[:2] == (128, 128)
    assert "joy" in body.offers["emotions"]                  # the page said what its look can be told


@pytest.mark.gpu
def test_a_control_reaches_the_page(opened):
    body = opened(pack=CATALOG / "maya", width=96, height=96)
    picture(body)
    assert body.control("emotion", "joy", 5000) == {"ok": True}
    before = body.channel._number
    time.sleep(1.0)
    assert body.channel._number > before and body.status == ""


@pytest.mark.gpu
def test_a_missing_model_is_reported_not_black(opened, tmp_path):
    shutil.copytree(CATALOG / "vita", tmp_path / "vita")
    body = opened(pack=tmp_path / "vita", width=64, height=64)
    (tmp_path / "vita/sources/nori_demo/model.vrm").unlink()   # after it validated: the file goes missing under a running body
    reader = body.frames()
    deadline = time.monotonic() + 15
    while not body.status and time.monotonic() < deadline:
        next(reader)
    reader.close()
    assert body.status, "a look whose model is gone must say so"


@pytest.mark.gpu
@pytest.mark.slow
def test_every_look_in_the_catalog_gives_a_picture():
    failures, drawn, worn, expected = [], 0, [], 0
    for manifest in sorted(CATALOG.glob("*/avatar.yaml")):
        for row in looks(manifest.parent):
            expected += 1
            name = f"{row['pack']}/{row['key']}"
            if row["format"] == "avatar/screen-look-v1":
                worn.append(name)
            body = None
            try:
                body = open_body(pack=manifest.parent, representation=row["key"], width=64, height=64)
                deadline = time.monotonic() + 25
                for w, _h, _n, rgb in body.frames():
                    if w and any(rgb):
                        drawn += 1
                        break
                    if body.status or time.monotonic() > deadline:
                        failures.append(f"{name}: {body.status or 'no picture in 25 s'}")
                        break
            except Exception as exc:  # noqa: BLE001  one run shows every look that fails
                failures.append(f"{name}: {type(exc).__name__}: {exc}")
            finally:
                if body:
                    body.close()
    print(f"\n{drawn} looks drew a picture, {len(worn)} of them screen looks worn by a screen body: {worn}")
    assert not failures, "\n".join(failures)
    assert expected > 0 and drawn == expected


@pytest.mark.gpu
def test_a_three_js_look_draws_with_webgpu_and_with_webgl_when_asked(opened):
    """The KIN stage (JP01, Momo, Vita's KIN look) uses WebGPU where the browser has it, and WebGL when told to."""
    for gpu, least in (("webgpu", {"webgpu", "webgl"}), ("webgl", {"webgl"})):     # a machine without WebGPU falls back by itself
        body = opened(pack=CATALOG / "jp01", width=96, height=96, gpu=gpu)
        picture(body)
        assert body.renderer in least and body.status == ""
    with pytest.raises(ValueError):
        open_body(pack=CATALOG / "jp01", gpu="vulkan")


def test_sprite_pack_mouth_rows_follow_speech_and_closure(opened):
    body = opened(pack=CATALOG / 'emotes', representation='mochi', width=64, height=64)
    resting = body._expression()
    body.control('speaking', True)
    body.control('jaw', .8)
    talking = body._expression()
    assert talking[2]['cell'] != resting[2]['cell']
    body.control('shut', 1)
    assert body._expression() == resting


def test_procedural_pack_receives_mouth_without_restarting_script(tmp_path):
    import threading
    from jaeger_animation.avatar.clip_player import ClipPlayer
    from jaeger_animation.avatar.stream import Channel
    script = tmp_path / 'face.py'
    script.write_text('''from jaeger_animation.adapters.math_adapter import MathScript
class Face(MathScript):
    def on_enter(self, **kw): self.frames = 0
    def render_into(self, t, rgb):
        self.frames += 1
        rgb[:] = [min(255,self.frames), int(self.mouth_param['jaw']*200), 0]
''')
    channel = Channel(16, 16, 30)
    state = {'jaw': .2}
    player = ClipPlayer(lambda: ('math', str(script), {}), channel, state=lambda: state).start()
    frames=[]
    def read():
        for frame in channel.read():
            if len(frame)>8: frames.append(frame[8:11])
    thread = threading.Thread(target=read, daemon=True);thread.start()
    try:
        deadline=time.monotonic()+3
        while len(frames)<3 and time.monotonic()<deadline: time.sleep(.01)
        assert len(frames)>=3, channel.status
        before=frames[-1][0]
        state['jaw']=.8
        while (not frames or frames[-1][1]!=160) and time.monotonic()<deadline: time.sleep(.01)
        assert frames[-1][1]==160 and frames[-1][0]>before
    finally:
        channel.close();player.close();thread.join(1)


def test_bitmap_clip_pack_changes_pixels_for_speech_and_closure(tmp_path, opened):
    import json
    import yaml
    for name, byte in [('closed', 0), ('open', 255)]:
        (tmp_path / (name + '.json')).write_text(json.dumps({'width': 8, 'height': 8, 'data': [byte] * 8}))
    manifest = {'schema': 'avatar/v1', 'avatar': 'bitmap_test', 'name': 'Bitmap test', 'version': '1.0.0',
        'profiles': {}, 'default_profile': None, 'default_representation': 'face', 'sources': {},
        'representations': {'face': {'format': 'character/v1', 'root': '.', 'presentation': {
            'kind': 'clip_set', 'render': {'adapter': 'bitmap', 'asset': 'closed.json'},
            'expressions': {'neutral': {'clips': {'closed': 'closed.json', 'open': 'open.json'}}},
            'mouth_states': {'closed': 0, 'open': 1}, 'default_mouth': 'closed', 'default_expression': 'neutral'}}}}
    (tmp_path / 'avatar.yaml').write_text(yaml.safe_dump(manifest))
    body = opened(pack=tmp_path, width=16, height=16)
    reader = body.frames()
    def wait_for(lit):
        deadline = time.monotonic() + 2
        for w, h, number, rgb in reader:
            if w and bool(any(rgb)) == lit: return
            assert time.monotonic() < deadline, body.status or 'mouth pixels did not change'
    try:
        wait_for(False)
        body.control('speaking', True); body.control('jaw', .8)
        wait_for(True)
        body.control('shut', 1)
        wait_for(False)
    finally:
        reader.close()


def test_framing_is_how_she_is_seen_and_is_checked(opened):
    body = opened(pack=CATALOG / "maya", width=8, height=8)
    assert body.view == {"turn": 0.0, "full": False, "zoom": 1.0}
    assert body.frame(turn=1.5708, zoom=2) == {"turn": 1.5708, "full": False, "zoom": 2.0}
    assert body.frame(full=True)["turn"] == 1.5708                       # only what is given changes
    for bad in (dict(turn="left"), dict(turn=99), dict(full=1), dict(zoom=0.5), dict(zoom=9), dict(zoom=float("nan"))):
        with pytest.raises(ValueError):
            body.frame(**bad)
    assert body.view == {"turn": 1.5708, "full": True, "zoom": 2.0}
    assert body.controller.snapshot()["emotion"] == "neutral"            # her state is not her framing


def test_the_pointer_over_her_window_is_a_glance(opened):
    body = opened(pack=CATALOG / "maya", width=8, height=8)
    assert body.point(0.5, -0.25) == {"ok": True}
    assert body.controller.snapshot()["gaze"] == [0.5, -0.25]
    body.point(7, -7)
    assert body.controller.snapshot()["gaze"] == [1.0, -1.0]              # held to the edge of the window
    with pytest.raises(ValueError):
        body.point("left", 0)


def test_her_window_reaches_her_only_with_her_token(opened):
    body = opened(pack=CATALOG / "maya", width=8, height=8)
    body.server.start()
    assert post(body.server.address("/view"), b'{"turn": 0.65, "zoom": 1.5}') == 200
    assert (body.view["turn"], body.view["zoom"]) == (0.65, 1.5)
    assert post(body.server.address("/pointer"), b'{"x": 0.2, "y": 0.1}') == 200
    assert body.controller.snapshot()["gaze"] == [0.2, 0.1]
    for bad in (b'{"zoom": 99}', b'{"colour": "red"}', b'[1, 2]', b'not json'):
        assert post(body.server.address("/view"), bad) == 400
    assert post(body.server.address("/view").replace(body.server.token, "wrong"), b'{"zoom": 2}') == 403
    import json
    with urllib.request.urlopen(body.server.address("/state"), timeout=5) as reply:
        assert json.loads(reply.read())["view"] == {"turn": 0.65, "full": False, "zoom": 1.5, "can": {"turn": False, "full": False}}
    clip = opened(pack=CATALOG / "orbs", width=8, height=8)
    clip.server.start()
    assert post(clip.server.address("/view"), b'{"zoom": 2}') == 400       # a clip look has no framing to set
