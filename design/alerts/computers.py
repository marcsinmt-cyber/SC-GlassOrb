"""The two ship's computers among the voices: how a spoken phrase becomes one of them.

Both are mixes of free Kokoro voices, in the manner of the calm computers of old science fiction
films. No copy of any real speaker, and no film sound was used. They never lose their calm: each
delivery is firmer and louder than the one before, but the pitch hardly moves.

`dave`: a soft, even man, close to the microphone. `mother`: a cool, distant woman over the
loudspeakers of a corridor.
"""

import numpy as np

from tones import RATE

# Per delivery: speed, pitch, how lively it is, length, ratio of the compressor, pressure, presence (dB).
DAVE = {
    "mix": {"am_michael": 0.55, "bm_george": 0.45},
    "language": "en-us",
    "man": True,
    "calm": (0.84, 1.0, 0.5, 1.0, 1.8, 0.35, None),
    "firm": (0.90, 1.05, 0.62, 0.98, 2.6, 0.8, 3.0),
    "urgent": (0.93, 1.17, 0.8, 0.95, 3.8, 1.35, 5.0),
}
MOTHER = {
    "mix": {"bf_emma": 0.5, "af_nova": 0.5},
    "language": "en-gb",
    "man": False,
    "calm": (0.82, 0.97, 0.42, 1.0, 2.2, 0.5, 2.5),
    "firm": (0.88, 1.02, 0.52, 0.98, 3.0, 0.9, 4.0),
    "urgent": (0.92, 1.12, 0.7, 0.96, 4.0, 1.35, 5.5),
}
# How much softer the highs are (dB), and how much of the corridor is heard: less, the more it matters.
SOFT = {"calm": -4.5, "firm": -2.5, "urgent": 0}
CORRIDOR = {"calm": 0.24, "firm": 0.16, "urgent": 0.11}


def echo(x, walls):
    for delay, much in walls:
        k = int(delay * RATE)
        x[k:] += much * x[:-k].copy()
    return x


def close(x, soft):
    """Near the microphone: full below, soft above. Then the small loudspeaker in the wall."""
    n = len(x) + RATE // 20
    spectrum, freq = np.fft.rfft(x, n), np.maximum(np.fft.rfftfreq(n, 1 / RATE), 1)
    gain = 10 ** (3.5 / 20 * np.exp(-((np.log2(freq / 170) / 0.9) ** 2))) * 10 ** (soft / 20 / (1 + (2600 / freq) ** 3))
    gain = gain / np.sqrt(1 + (80 / freq) ** 6) / np.sqrt(1 + (freq / 7000) ** 10)
    return echo(np.fft.irfft(spectrum * gain, n), ((0.0067, 0.16), (0.0113, 0.13), (0.0191, 0.09), (0.0290, 0.05)))


def corridor(x, much, seconds=0.42):
    """A horn loudspeaker: the near walls, then a short tail of steel."""
    n = int(seconds * RATE)
    t, freq = np.arange(n) / RATE, np.maximum(np.fft.rfftfreq(n, 1 / RATE), 1)
    tail = np.random.default_rng(11).standard_normal(n) * np.exp(-t / seconds * 6.9)
    tail[: int(0.018 * RATE)] = 0
    tail = np.fft.irfft(np.fft.rfft(tail) / np.sqrt(1 + (300 / freq) ** 4) / np.sqrt(1 + (freq / 3200) ** 4), n)
    whole = len(x) + n
    dry = np.append(x, np.zeros(n))
    y = dry + much * np.fft.irfft(np.fft.rfft(x, whole) * np.fft.rfft(tail / np.sqrt((tail**2).sum()), whole), whole)
    for delay, wall in ((0.023, 0.30), (0.041, 0.22), (0.067, 0.15)):
        k = int(delay * RATE)
        y[k:] += wall * much * 2 * dry[:-k]
    # The tail ends early and softly, so that the next word of an alarm does not wait for it.
    y, k = y[: len(x) + int((0.12 + 0.3 * much) * RATE)], int(0.09 * RATE)
    y[-k:] *= np.linspace(1, 0, k) ** 2
    return y
