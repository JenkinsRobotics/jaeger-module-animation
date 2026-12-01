"""One look of a pack, as the data the renderer page reads.

    look_data(folder, key)   # {id, name, defaultProfile, defaultRepresentation, profiles, representations: [that look]}

The shape is the one `web/pack-library.js` (charactersFromPacks) takes: a pack reduced to a single look, with its
asset as an address under /packs/<pack>/, where the host server hands out the pack's files. The field names are
those JaegerAvatar's catalog gives its own page (jaeger_avatar/catalog.py); a test compares the two for every look.

A live rig, a picture or a video is given as itself. A screen look is a face style, not a body: the data given is
the screen body that wears it (another pack in the same catalog), with `wear` naming the style.
"""
from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

from .looks import read_pack
from .character import dynamics
from .packs import SCREEN_LOOK, PackError, local_path, screen_look

PICTURES, VIDEOS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}, {".mp4", ".webm"}


def asset_url(folder: Path, path: Path) -> str:
    return "/packs/" + quote(folder.name) + "/" + quote(str(path.relative_to(folder.resolve())), safe="/")


#: The screen body a screen look is shown on, by the display it was approved for: (pack, the rig preset of that pack's look).
SCREEN_BODIES = {"wide": ("momo", "momo"), "square": ("jp01", "jp01")}


def _worn(folder: Path, pack: dict, key: str, rep: dict) -> dict:
    """A screen look is a face style, not a body: it is shown worn by a screen body from the catalog it sits in. The
    page gets that body's data, plus `wear`: the style to put on its screen."""
    look = screen_look(local_path(folder, rep["root"]), rep["presentation"].get("render", {}))
    for display in ("wide", "square"):
        if display not in look["displays"]:
            continue
        body_pack, preset = SCREEN_BODIES[display]
        body_folder = folder.parent / body_pack
        if not (body_folder / "avatar.yaml").is_file():
            continue
        body = read_pack(body_folder)
        for body_key, body_rep in body["representations"].items():
            render = body_rep["presentation"].get("render", {})
            if body_rep["format"] == "avatar/rig-v1" and render.get("adapter") == "kin-momo" and render.get("preset") == preset:
                data = look_data(body_folder, body_key)
                data["wear"] = {"id": pack["avatar"], "name": pack["name"], "renderer": look["renderer"], "style": look["style"]}
                return data
    raise PackError(f"{pack['avatar']}/{key} is a screen look: it needs a screen body beside it to wear it (the momo or jp01 pack)")


def look_data(folder: Path, key: str | None = None) -> dict:
    folder = Path(folder)
    pack = read_pack(folder)
    key = key or pack.get("default_representation")
    if key not in pack.get("representations", {}):
        raise PackError(f"{folder}/avatar.yaml: no look {key!r}; has {sorted(pack.get('representations', {}))}")
    rep = pack["representations"][key]
    if rep["format"] == SCREEN_LOOK:
        return _worn(folder, pack, key, rep)
    presentation = rep["presentation"]
    render = presentation.get("render", {})
    entry = {"id": key, "name": rep.get("name"), "format": rep["format"], "adapter": render.get("adapter", ""),
             "preset": render.get("preset"), "look": render.get("look", {}), "defaults": presentation.get("defaults", {}),
             "supported": rep["format"] == "avatar/rig-v1", "status": "Live rig"}
    if "controls" in presentation:
        entry["controls"] = presentation["controls"]
    if render.get('performance_asset'):
        entry['performanceAsset'] = asset_url(folder, local_path(local_path(folder, rep['root']), render['performance_asset']))
    if render.get("asset"):
        path = local_path(local_path(folder, rep["root"]), render["asset"])
        entry["asset"] = asset_url(folder, path)
        if path.suffix.lower() in PICTURES | VIDEOS:
            video = path.suffix.lower() in VIDEOS
            entry.update(supported=True, status="Video" if video else "Portrait", adapter="media", mediaType="video" if video else "image")
    if not entry["supported"]:
        raise PackError(f"{pack['avatar']}/{key} has nothing the renderer page can draw")
    return {"id": pack["avatar"], "name": pack["name"], "description": pack.get("description", ""),
            "defaultProfile": pack.get("default_profile"), "defaultRepresentation": key,
            "profiles": [{"id": name, "character": profile["character"], "dynamics": dynamics(profile["character"])} for name, profile in pack.get("profiles", {}).items()],
            "representations": [entry]}
