# Moved from JaegerAvatar; keep the app copy in sync until it imports this module.
"""Read and validate avatar/v1 without importing renderers or agent engines."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import re

import yaml

SCHEMA = "avatar/v1"
ID = re.compile(r"^[a-z][a-z0-9_]*$")
PROFILE_FIELDS = ("identity", "prompt", "traits", "lore", "level", "revision", "neutral", "performance")
PRESENTATION_FIELDS = (
    "kind", "assets", "default_asset", "render", "expressions", "mouth_states",
    "default_expression", "default_mouth", "motion_scripts", "moods", "animation_sets",
)


SCREEN_LOOK = "avatar/screen-look-v1"
SCREEN_STYLE = {"eye": {"pill", "anime", "visor"}, "mouth": {"none", "smile", "cat", "grille", "wave"}}


class PackError(ValueError):
    """An unsupported or incomplete portable pack."""


def check_vector_clip(path: Path) -> None:
    """A bounded drawing vocabulary, with no script or external resource references."""
    if path.stat().st_size > 16_000_000:
        raise PackError('Vector clip asset exceeds 16 MB')
    data = json.loads(path.read_text())
    check_data(data)
    if not isinstance(data, dict) or data.get('schema') != 'vector-clip/v1':
        raise PackError('Expected vector-clip/v1')
    size = data.get('viewbox', [])
    if not isinstance(size, list) or len(size) != 2 or not all(type(n) in (int, float) and 0 < n <= 8192 for n in size):
        raise PackError('Invalid vector viewbox')
    inks = data.get('ink_colors', [])
    if not isinstance(inks, list) or len(inks) > 16 or any(not isinstance(c, str) or not re.fullmatch(r'#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})', c) for c in inks):
        raise PackError('Invalid vector ink colors')
    commands, drawings, clips = (data.get(k) for k in ('commands', 'drawings', 'clips'))
    if not isinstance(commands, list) or len(commands) > 100000 or not isinstance(drawings, list) or len(drawings) > 10000:
        raise PackError('Invalid vector drawing tables')
    calls = set('arc beginPath bezierCurveTo clip closePath ellipse fill fillRect fillText lineTo moveTo quadraticCurveTo rect restore rotate roundRect save scale setTransform stroke translate'.split())
    props = set('fillStyle font globalAlpha globalCompositeOperation lineCap lineJoin lineWidth shadowBlur shadowColor strokeStyle textAlign textBaseline'.split())
    for c in commands:
        if not isinstance(c, list) or not c or not isinstance(c[0], str) or not (c[0] in calls or c[0] == 'set' and len(c) == 3 and isinstance(c[1], str) and c[1] in props):
            raise PackError('Unsupported vector drawing operation')
        if c[0] == 'set' and isinstance(c[2], dict):
            g = c[2]
            if g.get('gradient') not in ('createConicGradient', 'createRadialGradient') or not isinstance(g.get('args'), list) or not isinstance(g.get('stops'), list):
                raise PackError('Invalid vector gradient')
    for d in drawings:
        if not isinstance(d, list) or len(d) > 20000:
            raise PackError('Invalid vector drawing')
        depth = 0
        for index in d:
            if type(index) is not int or not 0 <= index < len(commands):
                raise PackError('Missing vector command')
            op = commands[index][0]
            depth += 1 if op == 'save' else -1 if op == 'restore' else 0
            if depth < 0:
                raise PackError('Unbalanced vector state')
        if depth:
            raise PackError('Unbalanced vector state')
    if not isinstance(clips, dict) or not 0 < len(clips) <= 200 or data.get('default_clip') not in clips:
        raise PackError('Missing vector clip')
    for name, clip in clips.items():
        if not ID.fullmatch(name) or len(name) > 64 or not isinstance(clip, dict):
            raise PackError('Invalid vector clip name')
        duration, fps, frames = (clip.get(k) for k in ('duration_s', 'fps', 'frames'))
        if type(duration) not in (int, float) or not 0 < duration <= 600 or type(fps) not in (int, float) or not 0 < fps <= 120:
            raise PackError('Invalid vector timeline')
        if not isinstance(frames, list) or len(frames) != math.ceil(duration * fps) or any(type(i) is not int or not 0 <= i < len(drawings) for i in frames):
            raise PackError('Missing vector drawing')


def read_yaml(path: Path) -> dict:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise PackError(f"{path}: expected a mapping")
    return data


def local_path(root: Path, relative: str, *, must_exist: bool = True) -> Path:
    """Only package-local references; no absolute paths, URLs or escaping links."""
    if not isinstance(relative, str) or not relative or "\\" in relative:
        raise PackError(f"Invalid relative path: {relative!r}")
    path = PurePosixPath(relative)
    if path.is_absolute() or ".." in path.parts or ":" in relative:
        raise PackError(f"Non-local path: {relative!r}")
    resolved = (root / relative).resolve()
    if not resolved.is_relative_to(root.resolve()):
        raise PackError(f"Path escapes pack: {relative!r}")
    if must_exist and not resolved.exists():
        raise PackError(f"Missing asset: {root / relative}")
    return resolved


def check_data(value: object) -> None:
    if isinstance(value, float) and not math.isfinite(value):
        raise PackError("Pack numbers must be finite")
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise PackError("Mapping keys must be strings")
            check_data(item)
    elif isinstance(value, list):
        for item in value:
            check_data(item)
    elif value is not None and not isinstance(value, (str, int, float, bool)):
        raise PackError(f"Unsupported data type: {type(value).__name__}")


LOOK_FILTERS = {"hue", "saturate", "brightness", "contrast", "sepia", "grayscale"}
LOOK_COLOURS = {"hairTip", "ring", "brow", "lash", "cloth", "clothSh", "rim"}
LOOK_PAIRS = {"skin", "hair", "iris"}  # [light, shadow]


def check_capsule_rig(rig: dict) -> None:
    """Bounded appearance data for the trusted Nexus capsule painter; no executable pack code."""
    check_data(rig)
    if not isinstance(rig, dict) or rig.get("schema") != "capsule-face-rig/v1" or rig.get("units") != 1024:
        raise PackError("Expected capsule-face-rig/v1")
    geometry = rig.get("geometry", {})
    if not isinstance(geometry, dict):
        raise PackError("Capsule geometry must be a mapping")
    for key in ("shell_width", "shell_height", "eye_spread", "eye_width", "eye_height", "mouth_y"):
        n = geometry.get(key)
        if type(n) not in (int, float) or not 0 < n <= 1024:
            raise PackError("Invalid capsule geometry: " + key)
    def style(data):
        if not isinstance(data, dict):
            raise PackError("Capsule style must be a mapping")
        for key, value in data.items():
            if key in ("tint", "accent", "shell_color", "eye_color"):
                valid = isinstance(value, list) and len(value) == 3 and all(type(n) in (int, float) and 0 <= n <= 255 for n in value)
            elif key == "pixel_density":
                valid = type(value) in (int, float) and 0 <= value <= 1
            elif key == "shell_mode":
                valid = value in ("auto", "obsidian", "pearl", "ceramic")
            elif key == "framing":
                valid = value in ("auto", "full", "close")
            elif key in ("waveform", "glitch_degradation"):
                valid = type(value) is bool
            else:
                valid = False
            if not valid:
                raise PackError("Unsupported capsule style: " + key)
    style(rig.get("style"))
    variants = rig.get("variants")
    if not isinstance(variants, dict) or set(variants) != {"obsidian", "pearl", "ceramic", "screen"}:
        raise PackError("Missing capsule variants")
    for value in variants.values():
        style(value)
    actions = rig.get("actions")
    if not isinstance(actions, dict) or len(actions) > 32:
        raise PackError("Invalid capsule actions")
    for name, action in actions.items():
        if not ID.fullmatch(name) or not isinstance(action, dict):
            raise PackError("Invalid capsule action")
        if action.get("kind") == "style":
            style(action.get("style"))
        elif action.get("kind") == "clock":
            if type(action.get("duration_ms")) not in (int, float) or not 1200 <= action["duration_ms"] <= 60000:
                raise PackError("Invalid clock duration")
        elif action.get("kind") != "reset":
            raise PackError("Unsupported capsule action")


def check_face_rig(rig: dict) -> None:
    """Data-only vector head rig, kept with the character that owns it."""
    check_data(rig)
    if not isinstance(rig, dict) or rig.get('schema') != 'vector-face-rig/v1' or rig.get('units') != 256:
        raise PackError('Unsupported vector face rig (256-unit vector-face-rig/v1 required)')
    def number(x):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    def vector(v, n): return isinstance(v, list) and len(v) == n and all(number(x) for x in v)
    try:
        for name in ('shell', 'horn', 'screen', 'crest', 'ear'):
            commands = rig['paths'][name]
            if not isinstance(commands, list) or not commands:
                raise ValueError('empty path')
            for command in commands:
                if not isinstance(command, list) or not command or command[0] not in {'M','L','C','Q','Z'}:
                    raise ValueError('path command')
                if not vector(command[1:], {'M':2,'L':2,'C':6,'Q':4,'Z':0}[command[0]]):
                    raise ValueError('path coordinates')
        if not all(number(rig['faceBounds'][k]) for k in ('x','y','w','h')) or min(rig['faceBounds']['w'],rig['faceBounds']['h']) <= 0:
            raise ValueError('face bounds')
        if not all(re.fullmatch(r'#[0-9a-fA-F]{6}', rig['palette'][k]) for k in ('shell','face','screen','outline','accent')):
            raise ValueError('palette')
        eyes = rig['eyes']
        if not vector(eyes['centres'],2) or not vector(eyes['gaze'],2) or not number(eyes['y']):
            raise ValueError('eyes')
        for name in ('neutral','happy','angry','sad','sleepy','surprised','love','evil'):
            if not vector(eyes['poses'][name],26):
                raise ValueError('eye contour')
        effects = rig['effects']
        if not all(number(effects[k]) and 0 <= effects[k] <= 10 for k in ('glow_radius','glow_opacity','edge_width','accent_mix')):
            raise ValueError('face effects')
        if not vector(rig['mouth']['centre'],2):
            raise ValueError('mouth centre')
        for name in ('rest','closed','happy','sad','angry','evil','aa','ee','ih','oh','ou','f'):
            if not vector(rig['mouth']['poses'][name],26):
                raise ValueError('mouth pose')
        for poses in (eyes['poses'], rig['mouth']['poses']):
            if len(poses) > 64 or any(not ID.fullmatch(k) or not vector(v,26) for k,v in poses.items()):
                raise ValueError('additional face contour')
        expressions, colors = rig.get('expressions', {}), rig.get('color_styles', {})
        if not isinstance(expressions, dict) or not isinstance(colors, dict) or len(expressions) + len(colors) > 48:
            raise ValueError('face styles')
        for name, e in expressions.items():
            if not ID.fullmatch(name) or not isinstance(e, dict) or e.get('eye') not in eyes['poses'] or e.get('mouth') not in rig['mouth']['poses'] or not number(e.get('duration_s')) or not .5 <= e['duration_s'] <= 60:
                raise ValueError('expression preset')
        valid_color = lambda c: isinstance(c, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', c)
        for name, c in colors.items():
            if not ID.fullmatch(name) or name in expressions or not isinstance(c, dict) or c.get('mode') not in ('accent', 'solid', 'emotion', 'cycle'):
                raise ValueError('color style')
            if c['mode'] == 'solid' and not valid_color(c.get('color')):
                raise ValueError('solid color')
            if c['mode'] == 'emotion' and (not number(c.get('mix')) or not 0 <= c['mix'] <= 1):
                raise ValueError('emotion color mix')
            if c['mode'] == 'cycle' and (not isinstance(c.get('colors'), list) or not 2 <= len(c['colors']) <= 16 or not all(valid_color(v) for v in c['colors']) or not number(c.get('period_s')) or not .5 <= c['period_s'] <= 120):
                raise ValueError('color cycle')
    except (KeyError, TypeError, ValueError) as exc:
        raise PackError(f'Incomplete vector face rig: {exc}') from exc


def screen_look(root: Path, render: dict) -> dict:
    """A character's locked screen look: style data for one renderer version, plus the frame fingerprints it was approved with."""
    data = json.loads(local_path(root, render.get("look_file")).read_text(encoding="utf-8"))
    style, rgb = data.get("style"), lambda c: isinstance(c, list) and len(c) == 3 and all(isinstance(n, int) and 0 <= n <= 255 for n in c)
    if data.get("renderer") != "screen-face/1" or not data.get("displays") or set(data["displays"]) - {"square", "wide"}:
        raise PackError("A screen look needs renderer screen-face/1 and square and/or wide displays")
    if not isinstance(style, dict) or set(style) - {*SCREEN_STYLE, "tint", "tint_mix", "accent"} or any(style.get(k) not in v for k, v in SCREEN_STYLE.items()):
        raise PackError("Unknown screen look style")
    if not all(rgb(style[k]) for k in ("tint", "accent") if k in style) or not 0 <= style.get("tint_mix", .5) <= 1:
        raise PackError("Screen look colours are [r, g, b] 0-255 and tint_mix 0-1")
    if not isinstance(data.get("frames"), dict):
        raise PackError("A screen look needs its frame fingerprints")
    return data


def check_controls(presentation: dict) -> None:
    """The controls an agent may drive this body with: names only, the engine performs them."""
    controls = presentation.get("controls", {})
    ok = isinstance(controls, dict) and not set(controls) - {"emotions", "reactions", "actions"} and all(
        isinstance(v, list) and len(v) <= 64 and len(set(v)) == len(v) and all(isinstance(n, str) and ID.match(n) for n in v)
        for v in controls.values())
    if not ok:
        raise PackError("controls lists names: emotions, reactions, actions")


def check_look(render: dict) -> None:
    """A pack restyles a built-in rig with data only: colour filters, and named colours on anime rigs."""
    look = render.get("look", {})
    if not isinstance(look, dict) or set(look) - {"filter", "palette"}:
        raise PackError("render.look takes only filter and palette")
    filters, palette = look.get("filter", {}), look.get("palette", {})
    number = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    if not isinstance(filters, dict) or set(filters) - LOOK_FILTERS or not all(map(number, filters.values())):
        raise PackError(f"render.look.filter takes numbers for {sorted(LOOK_FILTERS)}")
    if not isinstance(palette, dict) or set(palette) - LOOK_COLOURS - LOOK_PAIRS:
        raise PackError("Unknown render.look.palette colour")
    if palette and render.get("adapter") != "nori-anime":
        raise PackError("render.look.palette is only for nori-anime rigs")
    rgb = lambda c: isinstance(c, list) and len(c) == 3 and all(number(n) and 0 <= n <= 1 for n in c)
    for key, colour in palette.items():
        if not (rgb(colour) if key in LOOK_COLOURS else isinstance(colour, list) and len(colour) == 2 and all(map(rgb, colour))):
            raise PackError(f"render.look.palette.{key} must be [r, g, b] in 0..1" + (", as a [light, shadow] pair" if key in LOOK_PAIRS else ""))


def presentation_references(presentation: dict):
    """Known character/v1 asset fields, preserved inside a representation."""
    for key in ("assets", "render", "expressions", "motion_scripts", "animation_sets"):
        if not isinstance(presentation.get(key, {}), dict):
            raise PackError(f"presentation.{key} must be a mapping")
    for asset in presentation.get("assets", {}).values():
        if isinstance(asset, str):
            yield asset
        elif isinstance(asset, dict):
            for key in ("file", "root", "properties"):
                if asset.get(key):
                    yield asset[key]
    if presentation.get("render", {}).get("asset"):
        yield presentation["render"]["asset"]
    if presentation.get("render", {}).get("performance_asset"):
        yield presentation["render"]["performance_asset"]
    for expression in presentation.get("expressions", {}).values():
        if isinstance(expression, dict):
            for key in ("clips", "src", "asset"):
                value = expression.get(key)
                if isinstance(value, str):
                    yield value
                elif isinstance(value, list):
                    yield from value
                elif isinstance(value, dict):
                    # Clip sets may select a file per mouth/variant state.
                    for ref in value.values():
                        if not isinstance(ref, str):
                            raise PackError("Expression clip choices must be paths")
                        yield ref
    for value in presentation.get("motion_scripts", {}).values():
        if isinstance(value, str):
            yield value
    for animation in presentation.get("animation_sets", {}).values():
        if not isinstance(animation, dict):
            raise PackError("animation_sets entries must be mappings")
        if animation.get("asset"):
            yield animation["asset"]
        yield from animation.get("transitions", {}).values()


def load_pack(folder: Path, *, verify_sources: bool = False) -> dict:
    folder = Path(folder)
    data = read_yaml(folder / "avatar.yaml")
    check_data(data)
    if data.get("schema") != SCHEMA:
        raise PackError(f"Expected {SCHEMA}, got {data.get('schema')!r}")
    if not isinstance(data.get("avatar"), str) or not ID.fullmatch(data["avatar"]):
        raise PackError("avatar must be a lowercase identifier")
    for key in ("name", "version"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise PackError(f"Missing {key}")
    allowed = {"schema", "avatar", "name", "version", "description", "profiles",
               "representations", "default_profile", "default_representation", "sources"}
    if set(data) - allowed:
        raise PackError(f"Unknown top-level fields: {sorted(set(data) - allowed)}")
    sources = data.get("sources", {})
    if not isinstance(sources, dict):
        raise PackError("sources must be a mapping")
    for collection, default in (("profiles", "default_profile"),
                                ("representations", "default_representation")):
        variants = data.get(collection, {})
        if not isinstance(variants, dict):
            raise PackError(f"{collection} must be a mapping")
        if variants and data.get(default) not in variants:
            raise PackError(f"{default} must select an existing variant")
        if not variants and data.get(default) is not None:
            raise PackError(f"{default} must be null when {collection} is empty")
        for key, variant in variants.items():
            if not ID.fullmatch(key) or not isinstance(variant, dict):
                raise PackError(f"Invalid {collection} variant: {key}")
            if variant.get("source") is not None and variant["source"] not in sources:
                raise PackError(f"Unknown source in {collection}.{key}")
    if not data.get("profiles") and not data.get("representations"):
        raise PackError("A pack needs a profile or representation")
    for profile in data.get("profiles", {}).values():
        if not isinstance(profile.get("character"), dict):
            raise PackError("A profile needs character data")
        permitted = {"name", "description", "author", "license", *PROFILE_FIELDS}
        if set(profile["character"]) - permitted:
            raise PackError("Unsupported profile data; runtime state does not belong in a pack")
        sounds = profile["character"].get("performance", {}).get("sounds", {})
        if not isinstance(sounds, dict) or not all(ID.fullmatch(k) and isinstance(v, str) and len(v) <= 200 for k, v in sounds.items()):
            raise PackError("performance.sounds maps expression names to short lines")
        for field in ("identity", "prompt", "traits", "lore", "performance"):
            if not isinstance(profile["character"].get(field, {}), dict):
                raise PackError(f"character.{field} must be a mapping")
        if profile.get("card"):
            local_path(folder, profile["card"])
    for representation in data.get("representations", {}).values():
        if "name" in representation and (not isinstance(representation["name"], str) or not representation["name"].strip()):
            raise PackError("Representation name must be a nonempty string")
        root = local_path(folder, representation.get("root"))
        presentation = representation.get("presentation")
        if not root.is_dir() or not isinstance(presentation, dict):
            raise PackError("A representation needs a directory root and presentation mapping")
        if representation.get("format") not in {"character/v1", "avatar/rig-v1", SCREEN_LOOK}:
            raise PackError("Unsupported presentation format")
        if representation.get("format") == SCREEN_LOOK:
            screen_look(root, presentation.get("render", {}))
        if representation.get("format") == "avatar/rig-v1":
            render = presentation.get("render", {})
            presets = {
                "nori-vrm": {"vita", "aster"}, "kin-vrm": {"vita"},
                "nori-anime": {"nori", "ace", "sol"},
                "nori-3d": {"astro", "cube", "droid", "human", "truth"},
                "jaeger-study": {'daft_punk_2', 'tars', 'kamina', 'jarvis', 'eve', 'patric', 'helldiver', 'anakin_skywalker', 'glados', 'daft_punk_1', 'simon', 'hal_9000', 'paul_atreides', 'eren_yeager', 'bender', 'lelouch'},
                "jaeger-head": {"2d", "3d", "led"},
                "pillbot": {"obsidian", "pearl", "ceramic", "screen"},
                "vector-clip": {"screen"},
                "nori-led": {"mochi", "visor"}, "kin-momo": {"momo", "jp01"},
            }
            if render.get("preset") not in presets.get(render.get("adapter"), set()):
                raise PackError("Unknown built-in avatar rig or preset")
            if render["adapter"].endswith("vrm") and not render.get("asset"):
                raise PackError("VRM representations require a model asset")
            if render['adapter'] == 'jaeger-head':
                if not render.get('asset'):
                    raise PackError('Jaeger head representations require a pack-local rig asset')
                rig = json.loads(local_path(root, render['asset']).read_text())
                check_face_rig(rig)
                if render.get('performance_asset'):
                    check_vector_clip(local_path(root, render['performance_asset']))
            if render['adapter'] == 'pillbot':
                check_capsule_rig(json.loads(local_path(root, render.get('asset')).read_text()))
            if render['adapter'] == 'vector-clip':
                check_vector_clip(local_path(root, render.get('asset')))
            check_look(render)
        check_controls(presentation)
        for relative in presentation_references(presentation):
            local_path(root, relative)
        for alias, relative in representation.get("path_aliases", {}).items():
            local_path(folder, alias, must_exist=False)
            local_path(folder, relative)
    if verify_sources:
        for source in sources.values():
            if not isinstance(source, dict) or not isinstance(source.get("files", {}), dict):
                raise PackError("A source needs a files mapping")
            for relative, expected in source.get("files", {}).items():
                path = local_path(folder, relative)
                actual = hashlib.sha256(path.read_bytes()).hexdigest()
                if actual != expected:
                    raise PackError(f"Source snapshot changed: {path}")
    return data


def resolve_reference(folder: Path, representation: str, reference: str) -> Path:
    """Resolve local assets and explicit historical MScript path prefixes."""
    data = load_pack(folder)
    variant = data["representations"][representation]
    # Validate before alias matching; an alias never permits escaping the pack.
    local_path(folder, reference, must_exist=False)
    for prefix, target in sorted(variant.get("path_aliases", {}).items(),
                                 key=lambda item: -len(item[0])):
        if reference == prefix or reference.startswith(prefix + "/"):
            suffix = reference[len(prefix):].lstrip("/")
            return local_path(local_path(folder, target), suffix or ".")
    return local_path(local_path(folder, variant["root"]), reference)


def validate_catalog(root: Path, *, verify_sources: bool = True) -> list[dict]:
    packs = [load_pack(p.parent, verify_sources=verify_sources)
             for p in sorted(Path(root).glob("*/avatar.yaml"))]
    if not packs:
        raise PackError(f"No avatar packs found at {root}")
    ids = [pack["avatar"] for pack in packs]
    if len(ids) != len(set(ids)):
        raise PackError("Duplicate avatar identifiers")
    return packs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("validate", "list"))
    parser.add_argument("root", type=Path, nargs="?", default=Path("avatars"))
    args = parser.parse_args()
    try:
        packs = validate_catalog(args.root)
    except (PackError, OSError, yaml.YAMLError) as exc:
        parser.exit(1, f"{exc}\n")
    if args.command == "list":
        print(json.dumps([{key: p[key] for key in
                           ("avatar", "name", "default_profile", "default_representation")}
                          for p in packs], indent=2))
    else:
        print(f"Validated {len(packs)} avatar packs, "
              f"{sum(len(p['profiles']) for p in packs)} persona profiles and "
              f"{sum(len(p['representations']) for p in packs)} representations.")


if __name__ == "__main__":
    main()
