"""The renderers, moved from JaegerAvatar/app/web byte for byte: nothing here was edited on the way in."""
import hashlib
import json
import re

from jaeger_animation.avatar import WEB

RECORD = json.loads((WEB / "MOVED.json").read_text())
MOVED, CHANGED = RECORD["files"], RECORD.get("changed_here", {})   # CHANGED: files this repo has since edited, each with why


def test_every_moved_file_matches_its_recorded_hash():
    assert len(MOVED) > 20
    differ = [n for n, digest in MOVED.items() if hashlib.sha256((WEB / n).read_bytes()).hexdigest() != digest]
    assert sorted(differ) == sorted(CHANGED), "a moved file differs from its source without a line in MOVED.json's changed_here saying why"
    assert all(len(why) > 20 for why in CHANGED.values())


def test_every_relative_import_resolves_inside_web():
    missing = []
    for source in WEB.rglob("*.js"):
        if "vendor" in source.parts:
            continue
        assert source.relative_to(WEB).parts[0] in ("host", "view", "stage") or source.relative_to(WEB).as_posix() in MOVED or source.relative_to(WEB).as_posix() in RECORD.get("added_here", {}), f"{source.name} is neither moved nor the engine's own"
        for found in re.finditer(r"""(?:from|import)\s*\(?\s*['"](\.{1,2}/[^'"?]+)""", source.read_text()):
            target = (source.parent / found.group(1)).resolve()
            if not target.is_file() or not target.is_relative_to(WEB.resolve()):
                missing.append(f"{source.relative_to(WEB)} -> {found.group(1)}")
    assert missing == []
