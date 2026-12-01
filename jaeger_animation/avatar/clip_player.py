"""A clip-style look, played into a stream channel by the adapters (pictures, sprites, GIFs, video, bitmaps, math).

    ClipPlayer(character, channel, controller).start()

The bridge beside the renderer page: a reader of the channel cannot tell which of the two drew a frame. The look's
expressions are its emotions: when the controller's state names one, that expression plays. Nothing is drawn while
nobody is reading the channel.
"""
import threading
import time

from ..expression import command_for
from ..play import resolve_adapter

IDLE_S = 0.1          # how often an unread channel is looked at again
FALLBACK_MS = 33      # a frame that names no duration


class ClipPlayer:
    def __init__(self, character, channel, controller):
        self.character, self.channel, self.controller = character, channel, controller
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True, name=f"clip-player-{character.name}")

    def start(self):
        self._thread.start()
        return self

    def close(self):
        self._stop.set()
        self._thread.join(timeout=2)

    def _wanted(self):
        """The expression the state asks for; the look's default when the state names none of its own."""
        emotion = self.controller.snapshot()["emotion"]
        return emotion if emotion in self.character.expressions else self.character.default_expression

    def _run(self):
        try:
            while not self._stop.is_set():
                if not self.channel.readers:
                    self._stop.wait(IDLE_S)
                    continue
                self._play(self._wanted())
                self._stop.wait(1 / self.channel.fps)   # between passes: an expression that yields no frame must not spin
        except Exception as exc:  # noqa: BLE001  a look that cannot play says why on its channel; it does not die silently
            self.channel.status = f"{self.character.name}: {exc}"

    def _play(self, expression):
        """One pass of one expression: until it ends, the state asks for another, or the last reader leaves."""
        adapter, asset, params = command_for(self.character, expression)
        _, player = resolve_adapter(asset, adapter)
        player.open(asset, width=self.channel.width, height=self.channel.height, params=params)
        try:
            t = 0.0
            while not self._stop.is_set() and self.channel.readers and self._wanted() == expression:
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
