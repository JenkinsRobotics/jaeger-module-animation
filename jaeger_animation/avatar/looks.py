"""A pack's looks, and the clip-style ones opened for the adapters to play.

    looks(folder)            # every look one pack offers, and why a look cannot play here
    open_look(folder, key)   # a character/v1 look as a Character (jaeger_animation.characters)

The pack format itself (reading and validating avatar.yaml) is packs.py. A look is built from avatar.yaml, which
is the truth, never from a sources/ snapshot. Live looks (rigs, screen looks) are listed and refused here: they
play through the renderer host.
"""
from __future__ import annotations

from pathlib import Path

import yaml

from ..characters import character_from_data
from .packs import SCREEN_LOOK, PackError, load_pack, local_path

RENDERER = "a live look: it plays through the renderer host, not the clip players"
WORN = "a face style: it plays worn by a screen body (the momo or jp01 pack), through the renderer host"


def _manifest(folder: Path, data: dict, key: str) -> dict:
    """One clip-style look as the engine's character manifest, from avatar.yaml (the truth), not a sources/ snapshot."""
    if key not in data.get("representations", {}):
        raise PackError(f"{folder}/avatar.yaml: no look {key!r}; has {sorted(data.get('representations', {}))}")
    rep = data["representations"][key]
    if rep["format"] != "character/v1":
        raise PackError(f"{data['avatar']}/{key} is {RENDERER}")
    presentation = {k: v for k, v in rep["presentation"].items() if k != "defaults"}   # browser performance defaults are not capabilities
    return {**presentation, "schema": "character/v1", "character": data["avatar"],
            "name": rep.get("name", data["name"]), "version": data["version"]}


def read_pack(folder: Path) -> dict:
    """load_pack, with unparseable YAML reported as a PackError naming the folder: a caller catches one error type."""
    try:
        return load_pack(folder)
    except yaml.YAMLError as exc:
        raise PackError(f"{folder / 'avatar.yaml'}: {exc}") from exc


def open_from(folder: Path, data: dict, key: str):
    manifest = _manifest(folder, data, key)
    try:
        return character_from_data(local_path(folder, data["representations"][key]["root"]), manifest,
                                   f"{folder / 'avatar.yaml'} ({key})")
    except (ValueError, AttributeError, TypeError, KeyError) as exc:   # CharacterError is a ValueError; the rest are a malformed expression table
        raise PackError(str(exc) or type(exc).__name__) from exc


def open_look(folder: Path, key: str):
    """A clip-style look of a pack as a Character the adapters play. PackError says why when it cannot be."""
    folder = Path(folder)
    return open_from(folder, read_pack(folder), key)


def looks(folder: Path) -> list[dict]:
    """Every look one pack offers: {pack, key, name, format, adapter, playable, body, reason}. `playable`: the clip
    players draw it (open_look). `body`: it opens as a body with a stream (open_body(pack=...)): every look but a
    screen look, which is a face style a screen body wears. A pack that does not
    validate (a missing file, a bad avatar.yaml) raises PackError for the whole pack: the caller names it."""
    folder = Path(folder)
    data = read_pack(folder)
    rows = []
    for key, rep in data.get("representations", {}).items():
        reason = ""
        try:
            open_from(folder, data, key)
        except PackError as exc:
            reason = str(exc) if rep["format"] == "character/v1" else WORN if rep["format"] == SCREEN_LOOK else RENDERER
        rows.append({"pack": data["avatar"], "key": key, "name": rep.get("name", data["name"]), "format": rep["format"],
                     "adapter": rep["presentation"].get("render", {}).get("adapter", ""), "playable": not reason,
                     "body": rep["format"] != "character/v1" or not reason, "reason": reason})
    return rows
