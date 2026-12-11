"""A character's body opened straight from its pack folder: any look, into one stream.

    body = PackBody(pack_folder, "nori_demo", width=256, height=256, fps=30)
    body.offers                      # what this look can be told, as the look itself says
    body.control("emotion", "joy")   # avatar-control/v1, as on a bundle's Body
    for w, h, number, rgb in body.frames(): ...   # the stream; or read body.stream_url from another process
    body.status                      # '' or why there is no picture
    body.close()

A clip-style look (pictures, sprites, GIFs, video, bitmaps, math) is drawn by the adapters; a live look (a 2D or 3D
rig) by the renderer page, in the host's own window (body.serve()) or in a hidden browser. Either way the frames
land in the same channel, and nothing is drawn while nobody reads it.
"""
import math
import threading
from pathlib import Path

from ..expression import command_for
from .audio import AudioChannel, Tee
from .body import Body, Player
from .clip_player import ClipPlayer
from .control import Controller
from .character import dynamics
from .host_server import HostServer
from .look_data import look_data
from .looks import open_from, read_pack
from .packs import PackError
from .stream import Channel, parse
from .speech import discrete_mouth
from .view import HiddenView

OFFERS = ("emotions", "reactions", "actions")
MOST_OFFERS, LONGEST_NAME = 200, 64
POINTER_MS = 900                     # how long she keeps looking where the pointer last was
PAGE_LOADS_S = 20                    # how long a live look's page is given to load its model and say what it offers
ACTIVITY = {"thinking": "thinking", "listening": "listening", "error": "confused", "failed": "confused"}   # what the speaker is doing -> the feeling shown, as bundles map it


class PackBody(Body):
    compute = "the engine's clip players, or its renderer page on this machine's GPU"

    def __init__(self, pack, representation=None, *, width=256, height=256, fps=30, speaker=None, delay_s=0.0, gpu="webgpu"):
        """gpu: "webgpu" (the default: used where the browser has it, WebGL otherwise) or "webgl" to keep to WebGL."""
        if gpu not in ("webgpu", "webgl"):
            raise ValueError("gpu is webgpu or webgl")
        self.gpu, self.renderer = gpu, ""                # asked for; and what the page then found and uses ('' until it has loaded)
        self.folder = Path(pack).resolve()
        data = read_pack(self.folder)
        self.key = representation or data.get("default_representation")
        if self.key not in data.get("representations", {}):
            raise PackError(f"{self.folder}/avatar.yaml: no look {self.key!r}; has {sorted(data.get('representations', {}))}")
        self.live = data["representations"][self.key]["format"] != "character/v1"
        self.look = None if self.live else open_from(self.folder, data, self.key)
        shared = set()
        if self.live:
            drawn = look_data(self.folder, self.key)     # refused now, by name, when the page could not draw it
            shared.add(drawn["id"])                      # a screen look is worn by another pack's screen body: the one case of a second pack
        self.channel = Channel(width, height, fps)       # first: a size that is refused must leave nothing running
        profile = data.get("profiles", {}).get(data.get("default_profile"), {})
        self.sheet = profile.get("character", {})        # who she is, as her pack says: for whoever gives her a mind and a voice
        emotions = ["neutral"] + [name for name in (self.look.expressions if self.look else ()) if name != "neutral"]
        voice = (self.sheet.get("identity") or {}).get("voice_id")
        self.manifest = {"avatar": data["avatar"], "name": data["name"], "version": data["version"],
                         "character": {**({"voice": voice} if voice else {}), "dynamics": dynamics(self.sheet)},   # her persona's words are built by whoever gives her a mind, from `sheet`
                         "capabilities": {"emotions": emotions, "reactions": [], "actions": [], "clips": {}}}
        if self.look is not None and self.look.kind == 'procedural':
            declared=data['representations'][self.key]['presentation'].get('controls',{})
            for key in ('reactions','actions'):
                self.manifest['capabilities'][key]=list(declared.get(key,[]))
        self.controller = Controller(self.manifest)
        self.on_cue = lambda call: None
        self.audio = AudioChannel()                      # her voice as a stream, beside the video: whatever the Player plays goes here too
        self.player = Player(self.control, lambda call: self.on_cue(call), Tee(speaker, self.audio), delay_s)
        self.faces = []
        self.server = HostServer(self.folder.parent, {self.folder.name} | shared, lambda: look_data(self.folder, self.key) if self.live else None,
                                 self.controller, self.channel, self._offered, self.audio)
        self.view = {"turn": 0.0, "full": False, "zoom": 1.0}     # the framing she is shown with (web/host/framing.js)
        self.view_can = {"turn": False, "full": False}            # what this look's renderer can do with it; its page says
        if self.live:                                    # her window's pointer and framing bar reach her through her own server
            self.server.view = lambda: {**self.view, "can": self.view_can}
            self.server.pointer, self.server.frame = self.point, self.frame
        self._offered_at = threading.Event()             # set when a live look's page has said what it offers
        self._started = self._shown = False
        self._clips = self._view = None

    def _offered(self, offers):
        """The page says what its look can be told, once it has loaded it. Only a live look has a page to say so."""
        named = lambda names: isinstance(names, list) and len(names) <= MOST_OFFERS and all(isinstance(n, str) and 0 < len(n) <= LONGEST_NAME for n in names)  # noqa: E731
        if not self.live or not isinstance(offers, dict) or not all(named(offers[k]) for k in OFFERS if k in offers):
            raise ValueError("Offers are short lists of names, from a live look's page")
        given = {k: list(offers[k]) for k in OFFERS if k in offers}
        if "emotions" in given and "neutral" not in given["emotions"]:
            given["emotions"].insert(0, "neutral")       # the state at rest is always one she can be in
        self.manifest["capabilities"] = {**self.manifest["capabilities"], **given}   # replaced whole: a reader never sees it half changed
        can = offers.get("view")
        if isinstance(can, dict):
            self.view_can = {"turn": can.get("turn") is True, "full": can.get("full") is True}
        if offers.get("renderer") in ("webgpu", "webgl", "canvas"):
            self.renderer = offers["renderer"]           # what the page is drawing with, as it found the machine
        self._offered_at.set()

    @property
    def offers(self):
        """What this look can be told. A live look says so itself once its page has loaded it: the first time this
        is asked the look is started and waited for, so whoever builds her persona names what she can really do."""
        if self.live and not self._offered_at.is_set():
            self.start()
            self._offered_at.wait(PAGE_LOADS_S)
        return super().offers

    @property
    def activity(self):
        return {doing: feeling for doing, feeling in ACTIVITY.items() if feeling in self.manifest["capabilities"]["emotions"]}

    def _expression(self):
        """What a clip-style look should be playing: the expression its state names, or its default for a feeling it has none for."""
        state = self.controller.snapshot()
        emotion = state['emotion'] if state['emotion'] in self.look.expressions else self.look.default_expression
        choices = self.look.mouth_states or self.look.expressions[emotion].get('clips', {})
        mouth = discrete_mouth(state, choices, self.look.default_mouth) if isinstance(choices, dict) else self.look.default_mouth
        return command_for(self.look, emotion, mouth)

    def frame(self, turn=None, full=None, zoom=None):
        """Set the framing: turn (radians: 0 front, 1.5708 side, 3.14159 back), full (whole body), zoom (1 to 4).
        Only what is given changes. It is how she is seen, not what she does: her state is untouched."""
        number = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)   # noqa: E731
        if turn is not None and not (number(turn) and -math.tau <= turn <= math.tau):
            raise ValueError("turn is an angle in radians, within one whole turn either way")
        if full is not None and not isinstance(full, bool):
            raise ValueError("full is true or false")
        if zoom is not None and not (number(zoom) and 1 <= zoom <= 4):
            raise ValueError("zoom is from 1 to 4")
        self.view = {"turn": self.view["turn"] if turn is None else float(turn), "full": self.view["full"] if full is None else full,
                     "zoom": self.view["zoom"] if zoom is None else float(zoom)}
        return self.view

    def point(self, x, y):
        """The pointer over her window, from -1 to 1 each way (up and right positive): she looks there for a moment.
        It is a gaze command like any other, so the next one from whoever drives her replaces it."""
        number = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)   # noqa: E731
        if not (number(x) and number(y)):
            raise ValueError("The pointer is two numbers")
        return self.control("gaze", [max(-1.0, min(1.0, float(x))), max(-1.0, min(1.0, float(y)))], POINTER_MS)

    @property
    def page(self):
        return self.server.address("/host/index.html", w=self.channel.width, h=self.channel.height, fps=self.channel.fps, gpu=self.gpu)

    @property
    def stream_url(self):
        """The stream for a reader in another process on this machine: wire frames (see stream.py), until it disconnects."""
        self.start()
        return self.server.address("/stream")

    @property
    def viewer(self):
        """A page that shows the stream, pixel for pixel: for a pop-out window or a browser tab on this machine."""
        self.start()
        return self.server.address("/view/index.html")

    @property
    def status(self):
        return self.channel.status or (self._view.error if self._view else "")

    def serve(self):
        """The renderer page, for a host that shows it in a window of its own: then no hidden browser is started."""
        if not self.live:
            raise PackError(f"{self.manifest['avatar']}/{self.key} is drawn by the clip players and has no page: read its stream")
        self._shown = True
        self.server.start()
        return self.page

    def start(self):
        if self._started:
            return self
        self._started = True
        self.server.start()
        if not self.live:
            self._clips = ClipPlayer(self._expression, self.channel, self.look.name, state=self.controller.snapshot).start()
        elif not self._shown:
            self._view = HiddenView(self.page, on_error=lambda text: setattr(self.channel, "status", text))   # held before it starts: close() during a slow launch still finds it
            self._view.start()
        return self

    def frames(self):
        """(width, height, number, rgb) for one reader, newest first, at the stream's rate."""
        self.start()
        for wire in self.channel.read():
            yield (*parse(wire), wire[8:])

    def panel(self, **options):
        raise PackError("A body opened from a pack has one stream for every display: read frames() and convert them for the panel")

    def close(self):
        self.player.close()
        self.channel.close()
        self.audio.close()
        for part in (self._clips, self._view, self.server):
            if part:
                part.close()
