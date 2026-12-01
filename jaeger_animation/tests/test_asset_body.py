"""One asset file as a stream: the same stream a look has."""
import pathlib

import pytest
from PIL import Image

from jaeger_animation.avatar import AssetBody

MATH = pathlib.Path(__file__).resolve().parents[1] / "procedural"


def picture(body, tries=120):
    for _ in range(tries):
        w, h, _n, rgb = next(body._reader)
        if w and any(rgb):
            return w, h, rgb
        if body.status:
            pytest.fail(body.status)
    pytest.fail("no picture")


@pytest.fixture
def opened():
    bodies = []
    def make(*args, **kwargs):
        body = AssetBody(*args, **kwargs)
        body._reader = body.frames()
        bodies.append(body)
        return body
    yield make
    for body in bodies:
        body._reader.close(); body.close()


def test_a_picture_file_streams_at_the_asked_size(opened, tmp_path):
    Image.new("RGB", (10, 10), (0, 200, 0)).save(tmp_path / "green.png")
    body = opened(tmp_path / "green.png", width=24, height=16)
    w, h, rgb = picture(body)
    assert (w, h, len(rgb), body.adapter) == (24, 16, 24 * 16 * 3, "image")
    assert body.control("emotion", "joy")["ok"] is False and body.offers["emotions"] == []


def test_a_gif_keeps_playing_past_its_last_frame(opened, tmp_path):
    frames = [Image.new("RGB", (4, 4), c) for c in ((255, 0, 0), (0, 0, 255))]
    frames[0].save(tmp_path / "two.gif", save_all=True, append_images=frames[1:], duration=20, loop=0)
    body = opened(tmp_path / "two.gif", width=8, height=8, fps=60)
    seen = {picture(body)[2][:3] for _ in range(40)}
    assert len(seen) == 2 and body.status == ""


def test_a_missing_file_and_a_file_nothing_plays_are_refused(tmp_path):
    with pytest.raises(ValueError, match="no asset"):
        AssetBody(tmp_path / "gone.gif")
    (tmp_path / "notes.txt").write_text("hello")
    with pytest.raises(ValueError):
        AssetBody(tmp_path / "notes.txt")


def test_an_asset_that_breaks_while_playing_says_why(opened, tmp_path):
    (tmp_path / "broken.gif").write_bytes(b"not a gif at all")
    body = opened(tmp_path / "broken.gif", width=8, height=8)
    for _ in range(40):
        next(body._reader)
        if body.status:
            break
    assert "broken.gif" in body.status
