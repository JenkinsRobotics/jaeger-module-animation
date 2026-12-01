"""One channel of the universal video stream: what every look is drawn into and every consumer reads.

    channel = Channel(64, 64, fps=30)      # the stream's size and rate are chosen by whoever opens it
    channel.put(rgba)                      # a frame from the renderer page;  put_rgb(rgb) from a clip player
    for wire in channel.read(): ...        # a web view, a virtual player or a robot's display driver

A wire frame is 8 bytes (width and height as 16-bit numbers, then a frame number as 32-bit, little-endian)
followed by width x height x 3 bytes of red, green, blue, row by row from the top left. Nothing here knows what
is reading: turning a frame into a panel's own form (scaling, colour order, an LED map) is the reader's job.

A reader always gets the newest frame, at most `fps` a second. `readers` is how a renderer knows whether to draw
at all: with nobody reading, nothing should be rendered.

From JaegerAvatar's app/display_stream.py (November 30, 2026), made one object per channel and without its
256 x 256 limit.
"""
import struct
import threading
import time

HEAD = struct.Struct("<HHI")


def frame(width, height, number, rgb):
    return HEAD.pack(width, height, number & 0xFFFFFFFF) + rgb


def parse(head):
    """(width, height, frame number) from a wire frame's first 8 bytes."""
    return HEAD.unpack(head[:HEAD.size])


class Channel:
    def __init__(self, width, height, fps=30):
        if not (0 < width <= 0xFFFF and 0 < height <= 0xFFFF and fps > 0):
            raise ValueError(f"A stream needs a width and height from 1 to 65535 and a frame rate above 0, not {width} x {height} at {fps}")
        self.width, self.height, self.fps = width, height, fps
        self.status = ""                   # '' while all is well, otherwise why there is no picture
        self.readers = 0
        self._number, self._rgb, self._closed = 0, None, False
        self._new = threading.Condition()

    def put(self, rgba):
        self._check(rgba, 4)
        rgb = bytearray(self.width * self.height * 3)
        rgb[0::3], rgb[1::3], rgb[2::3] = rgba[0::4], rgba[1::4], rgba[2::4]
        self._set(bytes(rgb))

    def put_rgb(self, rgb):
        self._check(rgb, 3)
        self._set(bytes(rgb))

    def _check(self, data, channels):
        if len(data) != self.width * self.height * channels:
            raise ValueError(f"A frame for this stream is {self.width} x {self.height} x {channels} bytes, not {len(data)}")

    def _set(self, rgb):
        with self._new:
            self._number, self._rgb = self._number + 1, rgb
            self._new.notify_all()

    def read(self, still=1.0):
        """Wire frames for one reader. With nothing new for `still` seconds the last frame is sent again, so a
        panel that missed one recovers; before any picture that is an empty frame (0 x 0). Ends when the channel closes."""
        sent, due = 0, time.monotonic()
        with self._new:
            self.readers += 1
        try:
            while True:
                with self._new:
                    self._new.wait_for(lambda: self._closed or self._number != sent, timeout=still)
                    if self._closed:
                        return
                    sent, rgb = self._number, self._rgb
                yield frame(self.width, self.height, sent, rgb) if rgb else frame(0, 0, 0, b"")
                due = max(due + 1 / self.fps, time.monotonic() - 1 / self.fps)   # the rate over time, not a gap after each frame
                time.sleep(max(0.0, due - time.monotonic()))
        finally:
            with self._new:
                self.readers -= 1

    def close(self):
        with self._new:
            self._closed = True
            self._new.notify_all()
