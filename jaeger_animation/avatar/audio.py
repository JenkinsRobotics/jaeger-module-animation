"""The audio stream beside the video: her voice, for any reader, as it is handed to the speaker.

    audio = AudioChannel()
    speaker = Tee(Speaker(), audio)          # what the body's Player plays on: the real speaker (or None) and the stream
    for wire in audio.read(): ...            # a reader: a web page, a robot's amplifier

A wire chunk is 8 bytes (the sample rate and the number of bytes that follow, both 32-bit, little-endian) and then
that many bytes of signed 16-bit mono sound. A chunk of 0 bytes means "stop what you are playing": she was
interrupted. A chunk with rate 0 is silence passing (sent every few seconds of quiet) and is ignored. A reader hears only what is said after it joined. Nothing here knows what is reading.
"""
import queue
import struct
import threading

import numpy as np

HEAD = struct.Struct("<II")
QUIET_S = 5                               # how long a silence lasts before a reader is sent a chunk of nothing
BACKLOG = 64                              # chunks a slow reader may fall behind by before the oldest are dropped


def chunk(rate, pcm=b""):
    return HEAD.pack(int(rate), len(pcm)) + pcm


QUIET = chunk(0)                          # rate 0: not sound and not a stop; a reader ignores it


class AudioChannel:
    def __init__(self):
        self._readers, self._lock, self._closed = set(), threading.Lock(), False

    @property
    def readers(self):
        return len(self._readers)

    def _send(self, wire):
        with self._lock:
            for q in self._readers:
                if q.full():
                    q.get_nowait()        # a reader that cannot keep up loses the oldest sound, not the newest
                q.put_nowait(wire)

    def put(self, samples, rate):
        """One clip: floats from -1 to 1, mono, as the voice gives them."""
        pcm = (np.clip(np.asarray(samples, dtype=np.float32).reshape(-1), -1, 1) * 32767).astype("<i2").tobytes()
        self._send(chunk(rate, pcm))

    def stop(self, rate=0):
        """She was interrupted. What a reader had not yet taken is thrown away with it, so the stop is never the chunk lost."""
        with self._lock:
            for q in self._readers:
                while not q.empty():
                    q.get_nowait()
                q.put_nowait(chunk(rate))

    def read(self):
        q = queue.Queue(BACKLOG)
        with self._lock:
            if self._closed:
                return
            self._readers.add(q)
        try:
            while True:
                try:
                    wire = q.get(timeout=QUIET_S)
                except queue.Empty:
                    wire = QUIET               # nothing said: a chunk of nothing, so a reader that has gone is noticed and let go
                if wire is None:
                    return
                yield wire
        finally:
            with self._lock:
                self._readers.discard(q)

    def close(self):
        with self._lock:
            self._closed = True
            for q in self._readers:
                while q.full():
                    q.get_nowait()
                q.put_nowait(None)


class Tee:
    """A speaker that also feeds the stream. `speaker` may be None: the stream alone carries her voice."""
    def __init__(self, speaker, audio):
        self.speaker, self.audio = speaker, audio

    def play(self, samples, rate):
        self.audio.put(samples, rate)
        if self.speaker:
            self.speaker.play(samples, rate)

    def stop(self):
        self.audio.stop()
        if self.speaker:
            self.speaker.stop()
