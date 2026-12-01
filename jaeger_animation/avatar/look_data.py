"""One look of a pack, as the data the renderer page reads.

    look_data(folder, key)   # {id, name, defaultProfile, defaultRepresentation, profiles, representations: [that look]}

The shape is the one `web/pack-library.js` (charactersFromPacks) takes: a pack reduced to a single look, with its
asset as an address under /packs/<pack>/, where the host server hands out the pack's files. The field names are
those JaegerAvatar's catalog gives its own page (jaeger_avatar/catalog.py); a test compares the two for every look.

Only a look that is a body is given: a live rig, or a picture or video. A screen look is a face style a screen body
wears, not a body, and is refused here by name.
"""
from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

from .looks import read_pack
from .packs import SCREEN_LOOK, PackError, local_path

PICTURES, VIDEOS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}, {".mp4", ".webm"}


def asset_url(folder: Path, path: Path) -> str:
    return "/packs/" + quote(folder.name) + "/" + quote(str(path.relative_to(folder.resolve())), safe="/")


def look_data(folder: Path, key: str | None = None) -> dict:
    folder = Path(folder)
    pack = read_pack(folder)
    key = key or pack.get("default_representation")
    if key not in pack.get("representations", {}):
        raise PackError(f"{folder}/avatar.yaml: no look {key!r}; has {sorted(pack.get('representations', {}))}")
    rep = pack["representations"][key]
    if rep["format"] == SCREEN_LOOK:
        raise PackError(f"{pack['avatar']}/{key} is a face style a screen body wears, not a body: it is not played alone")
    presentation = rep["presentation"]
    render = presentation.get("render", {})
    entry = {"id": key, "name": rep.get("name"), "format": rep["format"], "adapter": render.get("adapter", ""),
             "preset": render.get("preset"), "look": render.get("look", {}), "defaults": presentation.get("defaults", {}),
             "supported": rep["format"] == "avatar/rig-v1", "status": "Live rig"}
    if "controls" in presentation:
        entry["controls"] = presentation["controls"]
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
            "profiles": [{"id": name, "character": profile["character"]} for name, profile in pack.get("profiles", {}).items()],
            "representations": [entry]}
