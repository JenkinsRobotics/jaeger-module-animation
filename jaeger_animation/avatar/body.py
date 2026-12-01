# ruff: noqa: E701, E702
"""A character's body, opened from its bundle: the animation slot's direct call.

    body = open_body(bundle, speaker=Speaker())               # the folder Jaeger Avatar exports (avatar-runtime-bundle/v1)
    body.offers                                               # {emotions, reactions, actions}: what this body can be told
    body.control('emotion', 'joy', 5000)                      # avatar-control/v1; {'ok': True} or {'ok': False, 'error', 'offers'}
    body.player.play(samples, rate, marks, cues)              # her voice: the sound, the mouth, and each scene move at its moment
    url = body.serve()                                        # the face, as a page for a browser
    for w, h, number, rgb in body.panel().frames(): ...       # the face, as frames for a robot's panel

Whoever speaks through the body hands the Player each line as sound with its lip marks and its cues (a scene's moves,
each with its moment in the clip). The Player plays the sound, opens the mouth with how loud the voice is, and says
when a cue's moment has come (body.on_cue). Nothing here knows who is speaking: Jaeger Agent opens this through the
`animation` slot, and so can anything else.

Moved from JaegerAvatar (jaeger_avatar/embedded/device.py and agent_tools.py) on November 22, 2026. Until that copy is
removed, a fix made there is made here too. See dev/docs/20261122_avatar_engine_move.md.
"""
import hashlib
import json
import queue
import threading
import time
from pathlib import Path

import numpy as np

from .control import Controller, ControlError
from .speech import envelope, levels, shapes as mouth_shapes, POSES
from .panel import Panel
from .server import RuntimeServer

HOP_S = 0.02                              # the mouth follows the voice in 20 ms steps


def track(samples, rate, marks=(), cues=(), hop_s=HOP_S):
    """A clip as what the body does while it plays: [(seconds from its start, mouth opening 0..1 or None in a quiet
    stretch, the cue calls whose moment has come)]. The mouth opens with loudness against the clip's own loudest
    moment and closes on a lip mark (m, b, p). A cue lands on the first step at or after its moment."""
    hop, rms = levels(samples, rate, hop_s)
    opening = envelope(rms)
    voiced = any(opening)
    due, steps = sorted(cues, key=lambda c: c['at']), []
    for i, value in enumerate(opening):
        t, calls = i * hop / rate, []
        while due and due[0]['at'] <= t + 1e-9: calls.append(due.pop(0)['call'])
        shut = any(a <= t < b and kind == 'p' for a, b, kind in marks)
        steps.append((t, None if not voiced else 0 if shut else round(value, 3), calls))
    steps[-1][2].extend(c['call'] for c in due)
    return steps


class Speaker:
    """This computer's speaker. A robot gives its own: anything with play(samples, rate) (which returns at once) and stop()."""
    def play(self, samples, rate):
        import sounddevice
        sounddevice.play(samples, rate)

    def stop(self):
        import sounddevice
        sounddevice.stop()


class Player:
    """Plays the agent's clips in order on the speaker's clock. control(op, value, ttl_ms) moves the mouth;
    cue(call) is told each scene move as its moment comes. delay_s: how long the speaker takes to sound what it is
    handed (its buffer, a network hop), so mouth and moves wait that long too. Only the real device can say."""

    def __init__(self, control, cue, speaker=None, delay_s=0.0):
        self.control, self.cue, self.speaker, self.delay_s = control, cue, speaker, delay_s
        self.lock, self.clips, self.held, self.holding, self.playing, self.turn = threading.Lock(), queue.Queue(), [], False, False, 0
        self.left = 0                                        # clips taken in and not yet played out: the agent's microphone opens on this reaching 0
        self.idle = threading.Event(); self.idle.set()
        threading.Thread(target=self._play, daemon=True).start()

    @property
    def busy(self): return not self.idle.is_set()

    def wait(self, timeout=None): return self.idle.wait(timeout)

    def play(self, samples, rate, marks=(), cues=(), *, started_at_s=None):
        """A clip (mono floats), played after the ones before it; in a scene (hold) it waits for release."""
        if not np.isfinite(rate) or rate <= 0:
            raise ValueError('Sample rate must be positive')
        if started_at_s is not None and self.speaker and getattr(self.speaker, 'speaker', self.speaker) is not None:
            raise ValueError('An external playback clock needs a presentation-only player')
        if started_at_s is not None and not np.isfinite(started_at_s):
            raise ValueError('Playback start must be a monotonic timestamp in seconds')
        with self.lock:
            clip = (self.turn, np.asarray(samples, dtype=np.float32), rate, list(marks), list(cues), started_at_s)
            self.held.append(clip) if self.holding else self.clips.put(clip)
            self.left += 1; self.idle.clear()

    def hold(self):
        """A scene begins: its clips are held until every line is voiced (release), so no gap waits on a line."""
        with self.lock: self.holding = True; self.idle.clear()

    def release(self):
        """Everything voiced so far may play: the scene's lines are all here, or the speaker waits to hear they were played."""
        with self.lock:
            for clip in self.held: self.clips.put(clip)
            self.held, self.holding = [], False
            self._settle()

    def _settle(self):
        if not self.left and not self.holding: self.idle.set()

    def stop(self):
        """End what is playing and drop what was waiting."""
        with self.lock:
            self.turn += 1; self.held, self.holding, self.left = [], False, 0
            while not self.clips.empty(): self.clips.get_nowait()
            playing = self.playing
            self._settle()
        if playing and self.speaker: self.speaker.stop()
        self._tell('speaking', False, 1000)

    def close(self):
        self.stop(); self.clips.put(None)

    def _tell(self, op, value, ttl_ms):
        try: return self.control(op, value, ttl_ms)
        except Exception: pass                               # a body that refuses a mouth move still hears the line out

    def _play(self):
        while (clip := self.clips.get()) is not None:
            turn, samples, rate, marks, cues, started_at_s = clip
            with self.lock:
                if turn != self.turn: continue
                self.playing = True
            # Analyze before starting our speaker. An external clock is the
            # instant the owning speaker accepted this chunk, not synthesis.
            shapes = mouth_shapes(samples, rate, marks)
            steps = [*track(samples, rate, marks, cues), (len(samples) / rate, None, [])]
            with self.lock:
                if turn != self.turn:
                    self.playing = False
                    continue
                if self.speaker: self.speaker.play(samples, rate)
                start = (time.monotonic() if started_at_s is None else started_at_s) + self.delay_s
            spoke = False
            for index, (t, mouth, calls) in enumerate(steps):
                while turn == self.turn and (left := start + t - time.monotonic()) > 0: time.sleep(min(left, 0.05))
                if turn != self.turn: break
                for call in calls: self.cue(call)
                if mouth is not None:
                    shape = shapes[index]
                    vowels = shape['vowels']
                    weight = sum(vowels.values())
                    if weight:
                        mouth *= .35 + .65 * sum(POSES[k][0] * v for k, v in vowels.items()) / weight
                    # One snapshot: a renderer never sees the new jaw with
                    # the previous vowel. A stalled producer expires closed.
                    result = self._tell('mouth', {'jaw': mouth, **shape}, 300)
                    if isinstance(result, dict) and result.get('error') == 'Unknown operation':
                        # Frozen exported bundles predate atomic mouth poses.
                        self._tell('speaking', True, 300)
                        for key in ('jaw', 'wide', 'round', 'teeth'):
                            self._tell(key, mouth if key == 'jaw' else shape[key], 300)
                    spoke = True
            if spoke: self._tell('speaking', False, 1000)
            with self.lock:
                self.playing = False
                if turn == self.turn: self.left -= 1         # a clip that was stopped is already counted out
                self._settle()


def verify(bundle, checksum=None):
    """The bundle is the one that was built: each file against SHA256SUMS.json, and that list against the checksum the
    host pinned (its avatar.lock.json), when it gives one. A bundle is replaced by a new version, never edited."""
    root = Path(bundle).resolve()
    sums = root / 'SHA256SUMS.json'
    if checksum and hashlib.sha256(sums.read_bytes()).hexdigest() != checksum:
        raise ValueError('The avatar bundle does not match the pinned checksum')
    for relative, expected in json.loads(sums.read_text()).items():
        if hashlib.sha256((root / relative).read_bytes()).hexdigest() != expected:
            raise ValueError(f'Avatar bundle integrity failure: {relative}')
    return root


class Body:
    """One character's body: its face controller, what it offers, and the player for her voice."""
    compute = 'the bundle\'s own renderer (a browser page, or Node for a panel)'   # what open_part reports beside the module and version

    def __init__(self, bundle, *, checksum=None, speaker=None, delay_s=0.0):
        self.root = verify(bundle, checksum) / 'avatar_runtime'
        self.manifest = json.loads((self.root / 'manifest.json').read_text())
        self.controller = Controller(self.manifest)
        self.on_cue = lambda call: None                      # whoever speaks through the body sets this: a scene move's moment has come
        self.player = Player(self.control, lambda call: self.on_cue(call), speaker, delay_s)
        self.faces = []                                      # the face pages and panels opened from this body, closed with it

    @property
    def name(self): return self.manifest.get('name') or self.manifest['avatar']

    @property
    def character(self):
        """Who she is and her voice, as the bundle says: {'who', 'voice'}; empty for a bundle that names neither."""
        return self.manifest.get('character') or {}

    @property
    def activity(self):
        """The feeling the character's pack gives for what the speaker is doing: {'thinking': ..., 'listening': ...}."""
        return self.manifest.get('activity') or {}

    @property
    def offers(self):
        return {k: list(self.manifest['capabilities'].get(k, [])) for k in ('emotions', 'reactions', 'actions')}

    def control(self, op, value=None, ttl_ms=5000):
        """One avatar-control/v1 command to this body. 'offers' is not a move: it asks what the body can be told."""
        if op == 'offers': return {'ok': True, 'offers': self.offers}
        try:
            self.controller.send(op, value, ttl_ms or 5000)
            return {'ok': True}
        except ControlError as e:
            return {'ok': False, 'error': str(e), 'offers': self.offers}

    def serve(self):
        """The face as a page for a browser on this machine: its address."""
        face = RuntimeServer(self.root / 'public', self.controller)
        self.faces.append(face)
        return face.start()

    def panel(self, **options):
        """The face as frames for a robot's own panel (see Panel): the bundle's face program, fed this body's state."""
        panel = Panel(self.controller, **{'face': self.manifest.get('face') or 'mochi_wave', 'script': self.root / 'panel/kin/panel-run.mjs', **options})
        self.faces.append(panel)
        return panel

    def close(self):
        self.player.close()
        for face in self.faces: face.close()
        self.faces = []


def open_body(bundle=None, *, checksum=None, speaker=None, delay_s=0.0, pack=None, representation=None, width=256, height=256, fps=30, gpu="webgpu"):
    """The `animation` slot's direct call, next to make_animation_node (the bus node): a character's body from its
    bundle, for a caller that speaks through it. No bus, no agent.

    pack=<an avatar/v1 pack folder> opens the body straight from the pack instead (pack_body.py): any of its looks
    (representation; the pack's default when not named) into one stream of the size and rate asked for. A caller
    that can only hand over `bundle` (Jaeger Agent's Device) gives the pack folder there, or these same names as a
    dict: {'pack': folder, 'representation': look, 'width': 512, 'height': 512, 'fps': 30, 'gpu': 'webgpu'}.
    gpu: 'webgpu' (the default: used where the browser has it) or 'webgl'.

    speaker: anything with play(samples, rate) (which returns at once) and stop(); None plays no sound and still moves
    the mouth in time. delay_s: how long that speaker takes to sound what it is handed. Only the real device can say."""
    if pack is None and isinstance(bundle, dict):
        if not set(bundle) <= {'pack', 'representation', 'width', 'height', 'fps', 'gpu'} or 'pack' not in bundle:
            raise ValueError("A body asked for as a dict names its pack, and may name representation, width, height and fps")
        return open_body(checksum=checksum, speaker=speaker, delay_s=delay_s, **bundle)
    if pack is None and bundle is not None and (Path(bundle) / 'avatar.yaml').is_file():
        pack = bundle
    if pack is not None:
        from .pack_body import PackBody   # here, not at the top: pack_body builds on Body
        return PackBody(pack, representation, width=width, height=height, fps=fps, speaker=speaker, delay_s=delay_s, gpu=gpu)
    if bundle is None:
        raise ValueError("open_body needs a bundle or pack=")
    return Body(bundle, checksum=checksum, speaker=speaker, delay_s=delay_s)
