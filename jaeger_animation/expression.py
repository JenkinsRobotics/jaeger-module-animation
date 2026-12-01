"""What to play to show one of a character's expressions: (adapter, asset path, params).

A character declares its expressions in its manifest; this turns one of them into the call an adapter takes, for
every kind (a sprite cell, a clip chosen by mouth state, a procedural preset). The artwork's layout stays in the
pack. Whoever plays it decides where the frames go: the bus node, or a stream channel.

Moved from Mochi's modules/jaeger_animation.py (`play`) on November 30, 2026: every body needs it, so it lives here.
"""
from __future__ import annotations

from collections.abc import Mapping

from .characters import Character, CharacterError

FIT = {"fit": "contain", "fill": "cover", "stretch": "fill"}   # character/v1 kept the v3 words for framing


def command_for(character: Character, expression: str = "", mouth: str = "") -> tuple[str, str, dict]:
    expr = expression or character.default_expression
    state = mouth or character.default_mouth
    if expr not in character.expressions:
        raise CharacterError(f"{character.name}: unknown expression {expr!r}; has {sorted(character.expressions)}")
    spec = character.expressions[expr]
    asset = str(spec.get("asset", character.render["asset"]))
    adapter = str(spec.get("adapter", character.adapter))
    params = dict(spec.get("params") or {})
    # Framing is character data, not a preview preference: a wide video character is letterboxed, not stretched square.
    framing = str(character.render.get("framing", "fit")).lower()
    params.setdefault("fit", FIT.get(framing, framing))

    if character.kind == "sprite_sheet":
        if "src" in spec:
            params["src"] = spec["src"]
        elif "cell" in spec:
            params["cell"] = int(spec["cell"])
            params["grid"] = tuple(spec.get("grid") or character.grid or ())
        else:
            params.update(character.play_params(expr, state))
    elif character.kind == "clip_set":
        clips = spec.get("clips")
        if isinstance(clips, Mapping):
            asset = str(clips.get(state) or clips.get("default") or "")
        elif isinstance(clips, str):
            asset = clips
        if not asset:
            raise CharacterError(f"{character.name}: expression {expr!r} has no clip for state {state!r}")
        params.setdefault("loop", bool(spec.get("loop", True)))
    elif character.kind != "procedural":   # a procedural asset's adapter owns its parameter vocabulary
        raise CharacterError(f"{character.name}: kind {character.kind!r} is not played by the clip players")
    return adapter, str(character.root / asset), params
