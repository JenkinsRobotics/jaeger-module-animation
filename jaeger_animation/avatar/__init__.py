"""The avatar engine: a character's body, played from its bundle.

Commands come in (avatar-control/v1), animation comes out: a face page for a browser, frames for a robot's panel,
and a mouth that moves with her voice. It knows no agent and no speech engine. This is the part of the `animation`
slot that came from Jaeger Avatar (dev/docs/20261122_avatar_engine_move.md); the adapters and the bus node beside it
are the older engine and stay until their users have moved.
"""
from pathlib import Path

from .asset_body import AssetBody
from .body import Body, Player, Speaker, open_body, track, verify
from .control import Controller, ControlError
from .looks import looks, open_look
from .packs import PackError
from .panel import Panel
from .server import RuntimeServer

WEB = Path(__file__).resolve().parent / "web"   # the renderers and the host page, as files a loopback server hands to a browser

__all__ = ["WEB", "AssetBody", "Body", "ControlError", "Controller", "PackError", "Panel", "Player", "RuntimeServer", "Speaker", "looks", "open_body", "open_look", "track", "verify"]
