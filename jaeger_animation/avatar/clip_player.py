"""The adapters (pictures, sprites, GIFs, video, bitmaps, math, mscript), played into a stream channel.

    ClipPlayer(wanted, channel, name).start()     # wanted: () -> (adapter, asset path, params), asked again every frame

The bridge beside the renderer page: a reader of the channel cannot tell which of the two drew a frame. Whoever
makes the player says what should be playing: a clip-style look answers with the expression its controller's state
names (pack_body.py), a single file with itself (asset_body.py). When the answer changes, what plays changes.
Nothing is drawn while nobody is reading the channel.
"""
import threading

from ..play import resolve_adapter

IDLE_S = 0.1          # how often an unread channel is looked at again
FALLBACK_MS = 33      # a frame that names no duration


class ClipPlayer:
    def __init__(self, wanted, channel, name="clip", state=None):
        self.wanted, self.channel, self.name, self.state = wanted, channel, name, state
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True, name=f"clip-player-{name}")

    def start(self):
        self._thread.start()
        return self

    def close(self):
        self._stop.set()
        self._thread.join(timeout=2)

    def _run(self):
        try:
            while not self._stop.is_set():
                if not self.channel.readers:
                    self._stop.wait(IDLE_S)
                    continue
                self._play(self.wanted())
                self._stop.wait(1 / self.channel.fps)   # between passes: an expression that yields no frame must not spin
        except (Exception, SystemExit) as exc:  # noqa: BLE001  whatever stops it is said on the channel; it does not die silently
            self.channel.status = f"{self.name}: {exc}"

    def _play(self, command):
        """One pass of one thing: until it ends, something else is wanted, or the last reader leaves."""
        adapter, asset, params = command
        _, player = resolve_adapter(asset, adapter)
        player.open(asset, width=self.channel.width, height=self.channel.height, params=params)
        try:
            t = 0.0
            while not self._stop.is_set() and self.channel.readers and self.wanted() == command:
                if self.state and hasattr(player, 'set_runtime_param'):
                    # Procedural packs receive controls without reopening their
                    # script or restarting its blink/animation clock each frame.
                    state = self.state()
                    player.set_runtime_param('state', state)
                    player.set_runtime_param('mouth', {k: state.get(k) for k in
                        ('speaking', 'jaw', 'wide', 'round', 'teeth', 'shut', 'tuck', 'vowels', 'viseme')})
                    player.set_runtime_param('amplitude', state.get('jaw', 0))
                frame = player.next_frame(t)
                if frame is None:
                    return
                self.channel.put(bytes(frame.data))
                self.channel.status = ""
                seconds = (frame.duration_ms or FALLBACK_MS) / 1000
                t += seconds
                self._stop.wait(max(seconds, 1 / self.channel.fps))
                if frame.is_final:
                    return
        finally:
            player.close()
