"""Turns a spoken phrase into the voice of an old talking computer: own signal processing only, no copy
of any device, film or speaker.

`lpc`: linear prediction with twelve coefficients at 9 kHz, a buzzing pulse or noise through the
filter, one flat pitch. The way the first speech chips of the late 1970s worked.
`vocoder`: a sawtooth chord shaped by the speech, band by band. The robot choir of old science fiction.
`flat`: the voice itself on one single note, with the metallic ring of a short echo.
"""

import numpy as np

from tones import RATE


def resample(x, old, new):
    n = int(len(x) * new / old)
    spectrum = np.fft.rfft(x)
    out = np.zeros(n // 2 + 1, complex)
    k = min(len(spectrum), len(out))
    out[:k] = spectrum[:k]
    return np.fft.irfft(out, n) * n / len(x)


def lpc(x, pitch, order=12, rate=9000, frame=0.02):
    x = resample(np.append(x, np.zeros(RATE // 20)), RATE, rate)
    plain, x = x, np.append(x[0], x[1:] - 0.9375 * x[:-1])
    hop, width = int(frame * rate), int(1.5 * frame * rate)
    window, lags = np.hanning(width), slice(rate // 330, rate // 65)
    grid = np.abs(np.subtract.outer(np.arange(order), np.arange(order)))
    frames = []
    for start in range(0, len(x) - width, hop):
        part = x[start : start + width] * window
        r = np.correlate(part, part, "full")[width - 1 :]
        if r[0] < 1e-6:
            frames.append((np.zeros(order), 0.0, False))
            continue
        a = np.linalg.solve(r[grid] + np.eye(order) * r[0] * 1e-4, r[1 : order + 1])
        gain = np.sqrt(max(r[0] - a @ r[1 : order + 1], 0) / (window**2).sum())
        # Voiced: the plain signal repeats itself, and most of it lies low.
        low = plain[max(0, start - hop) : start + width + hop]
        c = np.correlate(low, low, "full")[len(low) - 1 :]
        buzz = c[lags].max() / (c[0] + 1e-9) > 0.35 and (np.diff(low) ** 2).sum() < 0.9 * (low**2).sum()
        # Loudness in coarse steps, as the few bits per frame of those chips gave it.
        frames.append((a, 2 ** (np.round(np.log2(gain + 1e-9) * 2) / 2), buzz))
    out, memory, phase, i = np.zeros(len(x)), np.zeros(order), 0.0, 0
    noise = np.random.default_rng(1978)
    for a, loud, buzz in frames:
        for _ in range(hop):
            phase += pitch / rate
            push = (np.sqrt(rate / pitch) if phase >= 1 else 0.0) if buzz else noise.standard_normal()
            phase %= 1
            out[i] = loud * push + a @ memory
            memory = np.append(out[i], memory[:-1])
            i += 1
    for i in range(1, len(out)):
        out[i] += 0.75 * out[i - 1]
    return resample(out - out.mean(), rate, RATE)


def bands(x, edges):
    spectrum, freq = np.fft.rfft(x), np.fft.rfftfreq(len(x), 1 / RATE)
    for low, high in zip(edges, edges[1:]):
        yield np.fft.irfft(spectrum * np.exp(-((np.log(np.maximum(freq, 1) / np.sqrt(low * high)) / np.log(high / low)) ** 4) * 8), len(x))


def smooth(x, hertz):
    spectrum, freq = np.fft.rfft(np.abs(x)), np.fft.rfftfreq(len(x), 1 / RATE)
    return np.maximum(np.fft.irfft(spectrum / (1 + (freq / hertz) ** 4), len(x)), 0)


def vocoder(x, pitch, chord=(1.0, 1.5, 2.0)):
    x = np.append(x, np.zeros(RATE // 10))
    t = np.arange(len(x)) / RATE
    carrier = sum(2 * ((t * pitch * step * (1 + d)) % 1) - 1 for step in chord for d in (0, 0.004))
    carrier = carrier + 0.12 * np.random.default_rng(7).standard_normal(len(x)) * len(chord)
    edges = np.geomspace(120, 7500, 23)
    out = np.zeros(len(x))
    for voice, tone in zip(bands(x, edges), bands(carrier, edges)):
        out += tone / (np.sqrt((tone**2).mean()) + 1e-9) * smooth(voice, 45)
    # Hiss of the consonants stays clear.
    spectrum, freq = np.fft.rfft(x), np.fft.rfftfreq(len(x), 1 / RATE)
    hiss = np.fft.irfft(spectrum / (1 + (3800 / np.maximum(freq, 1)) ** 8), len(x))
    return out / np.abs(out).max() + 0.5 * hiss / np.abs(x).max()


def flat(x, pitch, floor=60, ceiling=400):
    import parselmouth
    from parselmouth.praat import call

    sound = parselmouth.Sound(x.astype(np.float64), RATE)
    manipulation = call(sound, "To Manipulation", 0.01, floor, ceiling)
    tier = call("Create PitchTier", "note", 0, sound.duration)
    call(tier, "Add point", 0, pitch)
    call([tier, manipulation], "Replace pitch tier")
    x = call(manipulation, "Get resynthesis (overlap-add)").values[0]
    x = np.append(x, np.zeros(RATE // 12))
    for delay, much in ((0.0062, 0.6), (0.0097, 0.45), (0.0149, 0.3)):
        n = int(delay * RATE)
        x = x + much * np.append(np.zeros(n), x[:-n])
    return x
