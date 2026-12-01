"""Renderer-independent speech poses, timed in seconds on the audio clock.

Timed vowels win over acoustic guesses. Untimed speech has modest shape
variation, with a noise gate and no forced full opening on a quiet clip.
Rigs blend these controls; discrete packs choose their own declared frames.
"""
import numpy as np

from .control import VOWELS

POSES = {'aa': (.9, .15, 0), 'ee': (.4, .9, 0), 'ih': (.45, .5, 0),
         'oh': (.65, 0, .8), 'ou': (.3, 0, 1)}


def levels(samples, rate, hop_s=.02):
    hop = max(1, int(rate * hop_s))
    # Include a short clip and the final partial frame; neither may vanish.
    audio = np.asarray(samples, dtype=np.float32).reshape(-1)
    return hop, [float(np.sqrt(np.mean(audio[i:i + hop] ** 2)))
                 for i in range(0, len(audio), hop)] or [0.0]


def envelope(rms):
    reference = max(.06, max(rms))
    return [min(1.0, max(0.0, (value - .003) / (reference - .003)) ** .7) for value in rms]


def shapes(samples, rate, marks=(), hop_s=.02):
    samples = np.asarray(samples, dtype=np.float32).reshape(-1)
    hop, rms = levels(samples, rate, hop_s)
    result = []
    for i, energy in enumerate(envelope(rms)):
        t = i * hop / rate
        vowels = dict.fromkeys(VOWELS, 0.0)
        shape = dict(wide=0.0, round=0.0, teeth=0.0, shut=0.0, tuck=0.0,
                     vowels=vowels, viseme='open' if energy > .08 else 'rest')
        for a, b, kind in marks:
            if kind in VOWELS:
                # 35 ms coarticulation into/out of adjacent vowels. Normalize
                # overlaps so two poses never double the mouth's range.
                weight = max(0.0, min(1.0, (t - a + .035) / .035, (b + .035 - t) / .035))
                vowels[kind] = max(vowels[kind], weight)
            elif kind in ('p', 'f'):
                weight = max(0.0, min(1.0, (t - a + .015) / .015, (b + .02 - t) / .02))
                key = 'shut' if kind == 'p' else 'tuck'
                shape[key] = max(shape[key], weight)
        total = sum(vowels.values())
        if total and energy > .02:
            vowels.update({k: v / max(1.0, total) for k, v in vowels.items()})
            shape['wide'] = sum(POSES[k][1] * v for k, v in vowels.items())
            shape['round'] = sum(POSES[k][2] * v for k, v in vowels.items())
            shape['viseme'] = max(vowels, key=vowels.get)
        elif energy > .02:
            # A spectrum is not a phoneme recognizer. Keep fallback shapes
            # subtle; bass energy alone must not turn every syllable into OO.
            window = samples[i * hop:(i + 1) * hop]
            power = abs(np.fft.rfft(window * np.hanning(len(window)))) ** 2
            hz = np.fft.rfftfreq(len(window), 1 / rate)
            lo = float(power[(hz >= 200) & (hz < 1000)].sum())
            hi = float(power[(hz >= 1000) & (hz < 3500)].sum())
            ratio = hi / max(1e-10, lo + hi)
            shape.update(wide=.25 * ratio, round=.18 * (1 - ratio))
        else:
            vowels.update(dict.fromkeys(VOWELS, 0.0))
        shape['teeth'] = shape['tuck']
        if shape['shut'] > .5:
            shape.update(wide=0.0, round=0.0, teeth=0.0, viseme='p')
        elif shape['tuck'] > .5:
            shape['viseme'] = 'f'
        result.append(shape)
    return result


def discrete_mouth(state, available, default=''):
    """A pack's declared vowel/closure if present, otherwise open/closed.

    Unrecognized pack-specific state names retain the pack's default.
    """
    opened = state.get('speaking') and state.get('jaw', 0) > .10 and state.get('shut', 0) < .5
    candidates = ([state.get('viseme', ''), 'open'] if opened else ['p' if state.get('shut', 0) > .5 else 'rest', 'closed'])
    return next((key for key in candidates if key in available), default)
