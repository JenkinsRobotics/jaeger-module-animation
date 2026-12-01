"""What the host server answers, for one body:

    /host/index.html?token=&w=&h=&fps=   the renderer page (web/host), and the renderers it imports
    /view/index.html?token=              a page that shows the stream
    /packs/<pack>/<file>                 the body's own pack files (models, pictures), read-only
    /look.json   /state                  what the page draws, and the controller's state (+ `readers`)
    POST /frame?w=&h=   /status  /offers the page's frames, how it is going, and what its look can be told
    POST /pointer {x, y}   /view {turn, full, zoom}   from her window: where the pointer is, and the framing chosen
    /stream                              the channel, as wire frames, for any reader on this machine
    /audio                               her voice, as wire chunks (audio.py), beside it

Every request must be addressed to this server by its own loopback address (so a web page elsewhere cannot reach it
under another name), and everything but the renderer's static files and the pack's files needs the body's token.
"""
import json
from http.server import SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from .packs import PackError, local_path

WEB = Path(__file__).resolve().parent / "web"
SMALL_POST = 64 * 1024               # a status line or a list of offers
STALLED_S = 5                        # a reader that stops taking frames is let go, so its look stops being drawn


def handler(owner):
    class Handler(SimpleHTTPRequestHandler):
        timeout = STALLED_S

        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(WEB), **kwargs)

        def log_message(self, *args):
            pass

        def end_headers(self):
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def reply(self, code, body=b"", kind="application/json"):
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def ours(self):
            if self.headers.get("Host") == owner.host:
                return True
            self.reply(403, b'{"error":"host"}')
            return False

        def allowed(self, route):
            if parse_qs(route.query).get("token") == [owner.token]:
                return True
            self.reply(403, b'{"error":"token"}')
            return False

        def do_GET(self):
            route = urlparse(self.path)
            if not self.ours():
                return
            if route.path.startswith("/packs/"):
                return self.pack_file(unquote(route.path[len("/packs/"):]))
            if route.path not in ("/look.json", "/state", "/stream", "/audio"):
                return super().do_GET()              # the renderer page, the viewer and their modules
            if not self.allowed(route):
                return
            if route.path == "/stream":
                return self.stream(owner.channel.read())
            if route.path == "/audio":
                return self.stream(owner.audio.read()) if owner.audio else self.reply(404, b'{"error":"this body has no voice"}')
            if route.path == "/look.json":
                data = owner.look()
                return self.reply(200, json.dumps(data).encode()) if data else self.reply(404, b'{"error":"this body has no page"}')
            view = getattr(owner, "view", None)            # the framing a live look is shown with, when this body has one
            self.reply(200, json.dumps({**owner.controller.snapshot(), "readers": owner.channel.readers, **({"view": view()} if view else {})}).encode())

        def pack_file(self, relative):
            try:
                if relative.split("/", 1)[0] not in owner.packs:
                    raise PackError("not this body's pack")
                path = local_path(owner.catalog, relative)
                if not path.is_file():
                    raise PackError("not a file")
            except (PackError, ValueError, OSError):   # ValueError, OSError: a name the file system will not take
                return self.reply(404, b'{"error":"no such pack file"}')
            self.path = "/"                          # SimpleHTTPRequestHandler serves a path of its own choosing
            self.translate_path = lambda _path: str(path)
            super().do_GET()

        def stream(self, chunks):
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.end_headers()
            try:
                for wire in chunks:
                    self.wfile.write(wire)
                    self.wfile.flush()
            except OSError:
                pass                                 # the reader left, or stopped taking frames

        def do_POST(self):
            route = urlparse(self.path)
            if not self.ours():
                return
            if route.path not in ("/frame", "/status", "/offers", "/pointer", "/view"):
                return self.reply(404, b'{"error":"no such route"}')
            if not self.allowed(route):
                return
            try:
                length = int(self.headers.get("Content-Length") or 0)
                limit = owner.channel.width * owner.channel.height * 4 if route.path == "/frame" else SMALL_POST
                if not 0 <= length <= limit:
                    raise ValueError(f"At most {limit} bytes here")
                body = self.rfile.read(length)
                if route.path == "/frame":
                    q = parse_qs(route.query)
                    if (int(q.get("w", ["0"])[0]), int(q.get("h", ["0"])[0])) != (owner.channel.width, owner.channel.height):
                        raise ValueError(f"This stream is {owner.channel.width} x {owner.channel.height}")
                    owner.channel.put(body)
                elif route.path in ("/pointer", "/view"):
                    told = getattr(owner, "pointer" if route.path == "/pointer" else "frame", None)
                    given = json.loads(body)
                    if told is None or not isinstance(given, dict):
                        raise ValueError("This body takes no pointer or framing")
                    told(**given)
                elif route.path == "/status":
                    owner.channel.status = body.decode("utf-8", "replace")[:500]
                else:
                    owner.on_offers(json.loads(body))
            except (ValueError, TypeError) as exc:
                return self.reply(400, json.dumps({"error": str(exc)}).encode())
            self.reply(200, json.dumps({"readers": owner.channel.readers}).encode())

    return Handler
