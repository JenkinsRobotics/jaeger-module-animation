"""The audio stream: her voice as wire chunks, the same for every reader."""
import struct
import threading

import numpy as np

from jaeger_animation.avatar.audio import AudioChannel, Tee


def reading(audio):
    reader = audio.read()
    got, started = [], threading.Event()
    def run():
        started.set()
        for wire in reader:
            got.append(wire)
    thread = threading.Thread(target=run, daemon=True); thread.start(); started.wait()
    while not audio.readers:
        pass
    return got, thread


def taken(got, count, within=2.0):
    import time
    until = time.monotonic() + within
    while len(got) < count and time.monotonic() < until:
        time.sleep(0.005)
    assert len(got) >= count


def test_a_clip_arrives_as_rate_length_and_sixteen_bit_sound():
    audio = AudioChannel(); got, thread = reading(audio)
    audio.put(np.array([0.0, 1.0, -1.0, 2.0], dtype=np.float32), 24000)      # 2.0 is clipped, not wrapped
    taken(got, 1)                                                              # a stop throws away what has not been taken yet
    audio.stop(24000); taken(got, 2); audio.close(); thread.join(2)
    assert struct.unpack("<II", got[0][:8]) == (24000, 8)
    assert np.frombuffer(got[0][8:], "<i2").tolist() == [0, 32767, -32767, 32767]
    assert got[1] == struct.pack("<II", 24000, 0)                             # stop: nothing follows the header
    assert audio.readers == 0


def test_a_reader_hears_only_what_is_said_after_it_joined():
    audio = AudioChannel()
    audio.put(np.zeros(4, dtype=np.float32), 16000)                            # nobody is listening: it is not kept
    got, thread = reading(audio)
    audio.put(np.ones(2, dtype=np.float32), 16000); audio.close(); thread.join(2)
    assert len(got) == 1 and len(got[0]) == 8 + 4


def test_a_slow_reader_loses_the_oldest_sound_and_never_blocks_her():
    audio = AudioChannel()
    reader = audio.read(); first = threading.Thread(target=lambda: next(reader), daemon=True); first.start()
    while not audio.readers:
        pass
    for n in range(500):                                                      # far past the backlog, with the reader not taking them
        audio.put(np.full(1, n / 1000, dtype=np.float32), 8000)
    first.join(2)
    assert audio.readers == 1


def test_the_tee_feeds_the_speaker_and_the_stream():
    class Speaker:
        calls = []
        def play(self, samples, rate): self.calls.append(("play", len(samples), rate))
        def stop(self): self.calls.append(("stop",))
    audio = AudioChannel(); got, thread = reading(audio)
    tee = Tee(Speaker(), audio); tee.play(np.zeros(3, dtype=np.float32), 24000); taken(got, 1); tee.stop(); taken(got, 2)
    Tee(None, audio).play(np.zeros(1, dtype=np.float32), 24000)                # no speaker: the stream alone
    taken(got, 3); audio.close(); thread.join(2)
    assert Speaker.calls == [("play", 3, 24000), ("stop",)] and len(got) == 3


def test_a_stop_is_never_the_chunk_a_slow_reader_loses():
    import jaeger_animation.avatar.audio as module
    audio = AudioChannel(); reader = audio.read()
    first = threading.Thread(target=lambda: next(reader), daemon=True); first.start()
    while not audio.readers:
        pass
    for _ in range(module.BACKLOG * 3):
        audio.put(np.zeros(1, dtype=np.float32), 8000)
    first.join(2)
    audio.stop(8000)
    assert next(reader) == struct.pack("<II", 8000, 0)       # everything she was saying is dropped; the stop is what arrives


def test_a_silence_sends_a_chunk_of_nothing_so_a_gone_reader_is_noticed(monkeypatch):
    import jaeger_animation.avatar.audio as module
    monkeypatch.setattr(module, "QUIET_S", 0.05)
    reader = AudioChannel().read()
    assert next(reader) == struct.pack("<II", 0, 0)
    reader.close()
