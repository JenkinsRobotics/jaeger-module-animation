"""The loopback server behind one body opened from a pack: it starts, gives addresses, and stops.

What it answers is host_routes.py. It listens on 127.0.0.1 only, on a port the system picks.
"""
import secrets
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

from .host_routes import handler


class RendererHTTPServer(ThreadingHTTPServer):
    # The module graph arrives in bursts, alongside state/frame connections.
    # TCPServer's five pending sockets can reset an ES-module request on macOS;
    # a single lost import leaves the whole renderer blank with no retry.
    request_queue_size = 128


class HostServer:
    def __init__(self, catalog, packs, look, controller, channel, on_offers, audio=None):
        """catalog: the folder the packs sit in. packs: the pack folders this body may hand files from (its own, and
        one whose model it shares). look: () -> the look's data for the page, or None when this body has no page."""
        self.catalog, self.packs = Path(catalog).resolve(), frozenset(packs)
        self.look, self.controller, self.channel, self.on_offers, self.audio = look, controller, channel, on_offers, audio
        self.token = secrets.token_urlsafe(24)
        self.http = RendererHTTPServer(("127.0.0.1", 0), handler(self))
        self.http.daemon_threads = True
        self.host = f"127.0.0.1:{self.http.server_port}"
        self._thread = threading.Thread(target=self.http.serve_forever, daemon=True, name="avatar-host-server")
        self.started = False

    def start(self):
        if not self.started:
            self._thread.start()
            self.started = True
        return self

    def address(self, path, **query):
        extra = "".join(f"&{k}={v}" for k, v in query.items())
        return f"http://{self.host}{path}?token={self.token}{extra}"

    def close(self):
        if self.started:
            self.http.shutdown()
            self._thread.join(timeout=2)
        self.http.server_close()
