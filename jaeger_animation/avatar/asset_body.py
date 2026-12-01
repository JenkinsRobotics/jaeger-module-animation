"""One asset file, played into a stream: a math animation, a GIF, a video, a picture, a bitmap, an mscript.

    body = AssetBody("assets/math/rainbow.py", width=64, height=64, fps=30)      # the adapter is told from the file's name
    for w, h, number, rgb in body.frames(): ...      # or body.viewer (a page), body.stream_url (another process)
    body.status                                      # '' or why there is no picture
    body.close()

The same stream a look has (stream.py), so a virtual player, an editor's preview and a robot's panel read an asset
exactly as they read an avatar. It has no feelings to be told: it plays what it is.
"""
from pathlib import Path

from ..adapters import ADAPTERS, EXTENSION_MAP, adapter_for_path
from .clip_player import ClipPlayer
from .control import Controller
from .host_server import HostServer
from .stream import Channel, parse


class AssetBody:
    live = False

    def __init__(self, asset, *, adapter=None, params=None, width=256, height=256, fps=30):
        self.asset = Path(asset).resolve()
        if not self.asset.is_file():
            raise ValueError(f"There is no asset file at {asset}")
        if not adapter and self.asset.suffix.lower() not in EXTENSION_MAP:
            raise ValueError(f"Nothing here plays a {self.asset.suffix or 'nameless'} file; it plays {', '.join(sorted(EXTENSION_MAP))}")
        self.adapter = adapter or adapter_for_path(str(self.asset))
        if self.adapter not in ADAPTERS:
            raise ValueError(f"There is no player called {self.adapter!r}; there are {', '.join(sorted(ADAPTERS))}")
        self.params = dict(params or {})
        self.name = self.asset.name
        self.channel = Channel(width, height, fps)
        self.manifest = {"avatar": "asset", "name": self.name, "capabilities": {"emotions": [], "reactions": [], "actions": [], "clips": {}}}
        self.controller = Controller(self.manifest)                   # the stream server reports a state; an asset's never changes
        self.server = HostServer(self.asset.parent, (), lambda: None, self.controller, self.channel, self._no_offers)
        self._player = None

    @staticmethod
    def _no_offers(_offers):
        raise ValueError("An asset has no page to say what it offers")

    @property
    def offers(self):
        return {"emotions": [], "reactions": [], "actions": []}

    def control(self, op, value=None, ttl_ms=5000):
        return {"ok": op == "offers", "offers": self.offers} if op == "offers" else {"ok": False, "error": "An asset plays what it is; it takes no commands", "offers": self.offers}

    def start(self):
        if self._player is None:
            self.server.start()
            self._player = ClipPlayer(lambda: (self.adapter, str(self.asset), self.params), self.channel, self.name).start()
        return self

    @property
    def status(self):
        return self.channel.status

    @property
    def viewer(self):
        self.start()
        return self.server.address("/view/index.html")

    @property
    def stream_url(self):
        self.start()
        return self.server.address("/stream")

    def frames(self):
        self.start()
        for wire in self.channel.read():
            yield (*parse(wire), wire[8:])

    def close(self):
        self.channel.close()
        for part in (self._player, self.server):
            if part:
                part.close()
