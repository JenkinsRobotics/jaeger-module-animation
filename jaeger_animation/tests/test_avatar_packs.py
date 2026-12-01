"""avatar/v1 packs, read straight from the pack folder: no export, no other app."""
import os
import pathlib

import numpy as np
import pytest
import yaml
from PIL import Image

from jaeger_animation import play
from jaeger_animation.avatar.looks import looks, open_look
from jaeger_animation.avatar.packs import PackError

CATALOG = pathlib.Path(os.environ.get("JAEGER_AVATARS", pathlib.Path.home() / "GITHUB/JaegerAvatar/avatars"))

STILL = {"format": "character/v1", "root": "art", "presentation": {
    "kind": "clip_set", "render": {"adapter": "image", "asset": "face.png"},
    "expressions": {"idle": {"asset": "face.png"}}, "default_expression": "idle"}}
RIG = {"format": "avatar/rig-v1", "root": "art", "presentation": {
    "kind": "rig", "render": {"adapter": "nori-3d", "preset": "cube"}}}


def pack(tmp_path, **representations):
    folder = tmp_path / "demo"
    (folder / "art").mkdir(parents=True)
    Image.new("RGBA", (4, 4), (255, 0, 0, 255)).save(folder / "art/face.png")
    (folder / "avatar.yaml").write_text(yaml.safe_dump({
        "schema": "avatar/v1", "avatar": "demo", "name": "Demo", "version": "1.0.0",
        "default_representation": next(iter(representations)), "representations": representations}, sort_keys=False))
    return folder


def lit(frames):
    return any(np.frombuffer(bytes(f.data), dtype=np.uint8).any() for f in frames)


def test_open_look_builds_a_character_from_avatar_yaml(tmp_path):
    folder = pack(tmp_path, still=STILL)
    assert not list(folder.rglob("character.yaml"))
    c = open_look(folder, "still")
    assert (c.name, c.adapter, c.version) == ("demo", "image", "1.0.0")
    assert lit(play.render(str(c.asset_path), adapter="image", width=8, height=8, max_frames=1))


def test_looks_lists_every_representation_and_says_why_one_cannot_play(tmp_path):
    rows = looks(pack(tmp_path, still=STILL, body=RIG))
    assert [(r["key"], r["format"], r["adapter"], r["playable"]) for r in rows] == [
        ("still", "character/v1", "image", True), ("body", "avatar/rig-v1", "nori-3d", False)]
    assert rows[0]["reason"] == "" and "renderer" in rows[1]["reason"]
    assert [r["body"] for r in rows] == [True, True]          # both open as a body with a stream
    assert rows[0]["pack"] == "demo"


def test_open_look_refuses_a_rig_with_a_pack_error(tmp_path):
    with pytest.raises(PackError, match="renderer"):
        open_look(pack(tmp_path, still=STILL, body=RIG), "body")


def test_open_look_names_a_missing_asset(tmp_path):
    folder = pack(tmp_path, still=STILL)
    (folder / "art/face.png").unlink()
    with pytest.raises(PackError, match="face.png"):
        open_look(folder, "still")


def test_open_look_unknown_key_is_a_pack_error(tmp_path):
    with pytest.raises(PackError, match="nope"):
        open_look(pack(tmp_path, still=STILL), "nope")


def test_a_broken_avatar_yaml_is_named_not_dropped(tmp_path):
    folder = pack(tmp_path, still=STILL)
    (folder / "avatar.yaml").write_text("schema: something/else\n")
    with pytest.raises(PackError):
        looks(folder)


def test_every_clip_style_look_in_the_catalog_renders():
    if not CATALOG.is_dir():
        pytest.skip(f"NO PACK CATALOG at {CATALOG}: set JAEGER_AVATARS to check the real packs")
    failures, played, unplayable = [], 0, []
    for manifest in sorted(CATALOG.glob("*/avatar.yaml")):
        for row in looks(manifest.parent):
            if row["format"] != "character/v1":
                continue
            name = f"{row['pack']}/{row['key']}"
            if not row["playable"]:
                unplayable.append(f"{name}: {row['reason']}")
                continue
            try:
                c = open_look(manifest.parent, row["key"])
                spec = c.expressions.get(c.default_expression) or next(iter(c.expressions.values()))
                asset = c.root / (spec.get("asset") or c.render["asset"]) if isinstance(spec.get("asset"), str) else c.asset_path
                frames = play.render(str(asset), adapter=c.adapter, width=64, height=64, max_frames=3,
                                     params=c.play_params() if c.kind == "sprite_sheet" else dict(spec.get("params") or {}))
                if not lit(frames):
                    failures.append(f"{name}: blank")
                played += 1
            except Exception as exc:  # noqa: BLE001  one run shows every broken look
                failures.append(f"{name}: {type(exc).__name__}: {exc}")
    print(f"\nplayed {played}; cannot play {len(unplayable)}:", *unplayable, sep="\n  ")
    assert not failures, "\n".join(failures)
    assert all(": " in u and u.split(": ", 1)[1] for u in unplayable)
    assert played >= 38
