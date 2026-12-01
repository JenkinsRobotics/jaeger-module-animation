"""A look as the data the renderer page reads: the same fields JaegerAvatar's catalog gives its own page."""
import importlib.util
import os
import pathlib
import sys

import pytest

from jaeger_animation.avatar.look_data import look_data
from jaeger_animation.avatar.packs import PackError

CATALOG = pathlib.Path(os.environ.get("JAEGER_AVATARS", pathlib.Path.home() / "GITHUB/JaegerAvatar/avatars"))
needs_catalog = pytest.mark.skipif(not CATALOG.is_dir(), reason=f"NO PACK CATALOG at {CATALOG}: set JAEGER_AVATARS")


@needs_catalog
def test_a_vrm_look_carries_its_model_address():
    data = look_data(CATALOG / "vita", "nori_demo")
    (rep,) = data["representations"]
    assert (data["id"], data["defaultRepresentation"]) == ("vita", "nori_demo")
    assert (rep["adapter"], rep["preset"], rep["asset"], rep["supported"]) == (
        "nori-vrm", "vita", "/packs/vita/sources/nori_demo/model.vrm", True)


@needs_catalog
def test_the_default_look_is_taken_when_none_is_named():
    assert look_data(CATALOG / "vita")["representations"][0]["id"] == "nori_demo"


@needs_catalog
def test_unknown_key_is_a_pack_error():
    with pytest.raises(PackError, match="nope"):
        look_data(CATALOG / "vita", "nope")


@needs_catalog
def test_a_screen_look_is_given_as_the_screen_body_that_wears_it():
    data = look_data(CATALOG / "bender", "screen")
    (rep,) = data["representations"]
    assert (data["id"], rep["adapter"], rep["preset"]) == ("momo", "kin-momo", "momo")
    assert data["wear"]["id"] == "bender" and data["wear"]["renderer"] == "screen-face/1" and "eye" in data["wear"]["style"]


@needs_catalog
def test_fields_match_jaeger_avatars_catalog_for_every_look_its_page_draws():
    app = CATALOG.parent
    if not (app / "jaeger_avatar/catalog.py").is_file():
        pytest.skip("NO JaegerAvatar beside the catalog to compare with")
    sys.path.insert(0, str(app))
    try:
        theirs = importlib.import_module("jaeger_avatar.catalog").catalog(CATALOG)
    finally:
        sys.path.remove(str(app))
    compared, differ = 0, []
    for pack in theirs:
        for rep in pack["representations"]:
            if not rep["supported"]:
                continue
            (mine,) = look_data(CATALOG / pack["id"], rep["id"])["representations"]
            compared += 1
            for field in ("format", "adapter", "preset", "look", "defaults", "asset", "status", "mediaType", "controls"):
                if mine.get(field) != rep.get(field):
                    differ.append(f"{pack['id']}/{rep['id']}.{field}: {mine.get(field)!r} != {rep.get(field)!r}")
    assert differ == []
    assert compared >= 59
    print(f"\n{compared} looks compared")
