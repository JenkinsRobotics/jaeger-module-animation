"""Public animation-slot entry points for a host's pack library and editors."""

from pathlib import Path
import tempfile


def describe_pack(pack):
    from .looks import read_pack

    return read_pack(Path(pack))


def pack_looks(root):
    from .looks import looks
    from .packs import PackError

    rows = []
    for manifest in sorted(Path(root).glob("*/avatar.yaml")):
        try:
            rows.extend(looks(manifest.parent))
        except (PackError, OSError) as exc:
            rows.append(
                dict(
                    pack=manifest.parent.name,
                    key="",
                    name=manifest.parent.name,
                    format="",
                    adapter="",
                    playable=False,
                    body=False,
                    reason=str(exc),
                )
            )
    return rows


def open_asset_body(path, **options):
    from .asset_body import AssetBody

    return AssetBody(path, **options)


def validate_script(text):
    """Parse a draft without executing any of the assets or code it names."""
    from ..procedural.mscript_engine import MscriptScript

    with tempfile.TemporaryDirectory() as scratch:
        path = Path(scratch) / "draft.mscript"
        path.write_text(text, encoding="utf-8")
        MscriptScript(str(path))
    return True
