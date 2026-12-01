"""One channel of the universal stream: frames in, wire frames out, the same for every look and every reader."""
import struct

import pytest

from jaeger_animation.avatar.stream import Channel, frame, parse

RED = bytes([255, 0, 0, 255]) * 4          # 2 x 2 RGBA


def first(channel, **kw):
    reader = channel.read(**kw)
    try:
        return next(reader)
    finally:
        reader.close()


def test_a_reader_gets_the_newest_frame_in_wire_form():
    c = Channel(2, 2, fps=30)
    c.put(RED)
    assert first(c) == struct.pack("<HHI", 2, 2, 1) + bytes([255, 0, 0]) * 4
    assert parse(first(c)[:8]) == (2, 2, 1)
    assert frame(2, 2, 7, b"\x00" * 12)[:8] == struct.pack("<HHI", 2, 2, 7)


def test_put_refuses_the_wrong_byte_count():
    c = Channel(2, 2, fps=30)
    for bad in (b"", RED[:-1], RED + b"\x00"):
        with pytest.raises(ValueError, match="2 x 2"):
            c.put(bad)
    with pytest.raises(ValueError):
        c.put_rgb(b"\x00" * 11)


def test_no_picture_yet_is_an_empty_frame():
    assert first(Channel(2, 2, fps=30), still=0.01) == struct.pack("<HHI", 0, 0, 0)


def test_ten_puts_before_a_read_yield_only_the_last():
    c = Channel(1, 1, fps=30)
    for value in range(10):
        c.put(bytes([value, 0, 0, 255]))
    got = first(c)
    assert parse(got[:8]) == (1, 1, 10) and got[8:] == bytes([9, 0, 0])


def test_readers_counts_open_reads_and_drops_on_close():
    c = Channel(1, 1, fps=30)
    assert c.readers == 0
    reader = c.read(still=0.01)
    next(reader)
    assert c.readers == 1
    reader.close()
    assert c.readers == 0


def test_a_closed_channel_ends_its_readers():
    c = Channel(1, 1, fps=30)
    reader = c.read(still=0.01)
    next(reader)
    c.close()
    assert list(reader) == []


def test_a_reader_gets_the_asked_rate_over_time():
    import threading
    import time
    c, stop = Channel(1, 1, fps=50), threading.Event()
    def feed():
        while not stop.wait(0.002):
            c.put(b"\x01\x00\x00\xff")
    threading.Thread(target=feed, daemon=True).start()
    reader, started = c.read(), time.monotonic()
    for _ in range(50):
        next(reader)
    took = time.monotonic() - started
    stop.set(); reader.close()
    assert 0.9 < took < 1.15, f"50 frames at 50 a second took {took:.2f} s"


def test_a_size_must_be_a_real_picture():
    for w, h, fps in ((0, 4, 30), (4, -1, 30), (4, 4, 0), (70000, 4, 30)):
        with pytest.raises(ValueError):
            Channel(w, h, fps)
