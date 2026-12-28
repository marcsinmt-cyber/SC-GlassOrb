"""The tones of the alerts, in the manner of a fighter jet's warnings (Martin's choice, 2026-12-28).
Own synthesis, no samples.

Built the way warning sounds are researched (Patterson, Edworthy): bursts of pulses with at least four
harmonics between 0.5 and 5 kHz and short soft edges, so they do not startle. Urgency comes from
faster pulses, a higher pitch and a rougher spectrum. No glides and no melodies: Martin found the
first set too playful.
"""

import numpy as np

RATE = 24000


def silence(seconds):
    return np.zeros(int(RATE * seconds))


def _time(seconds):
    return np.arange(int(RATE * seconds)) / RATE


def _edges(x, attack=0.004, release=0.02):
    a, r = max(1, int(attack * RATE)), max(1, int(release * RATE))
    gain = np.ones(len(x))
    gain[:a] = np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    gain[-r:] *= np.cos(np.linspace(0, np.pi / 2, r)) ** 2
    return x * gain


def _harmonics(freq, seconds, amps):
    t = _time(seconds)
    return sum(a * np.sin(2 * np.pi * freq * (i + 1) * t) for i, a in enumerate(amps) if freq * (i + 1) < RATE / 2 - 600)


def _square(freq, seconds):
    return _harmonics(freq, seconds, [1 / (i + 1) if i % 2 == 0 else 0 for i in range(15)])


def _band(x, low, high, order=6):
    spectrum, freq = np.fft.rfft(x), np.fft.rfftfreq(len(x), 1 / RATE)
    spectrum *= 1 / np.sqrt(1 + (low / np.maximum(freq, 1)) ** order) / np.sqrt(1 + (freq / high) ** order)
    return np.fft.irfft(spectrum, len(x))


def _drive(x, amount):
    x = x / np.abs(x).max()
    return np.tanh(x * amount) / np.tanh(amount)


def _repeat(x, gap, times):
    return np.concatenate([part for i in range(times) for part in ((x,) if i == times - 1 else (x, silence(gap)))])


def tones():
    """Hard square pulses as through a headset, dry."""

    def headset(x, amount=2.2):
        return _drive(_band(_drive(x, amount), 420, 3400, 8), 1.6)

    def pulse(freq, seconds):
        return _edges(_square(freq, seconds), 0.003, 0.008)

    def chatter(a, b, seconds, times):
        return np.concatenate([p for _ in range(times) for p in (pulse(a, seconds), pulse(b, seconds))])

    rough = _harmonics(610, 0.17, [1, 0.9, 0.8, 0.6, 0.5, 0.4]) + 0.8 * _harmonics(867, 0.17, [1, 0.7, 0.5, 0.3])
    beat = _edges(_square(466, 0.2) + 0.7 * _square(494, 0.2))
    pair = _repeat(pulse(700, 0.09), 0.06, 2)
    return {
        "collision": headset(_repeat(_edges(rough), 0.05, 3)),
        "missile": headset(_repeat(pulse(1250, 0.045), 0.035, 9)),
        "shields": headset(_repeat(np.concatenate([pulse(820, 0.11), pulse(615, 0.11)]), 0.05, 2)),
        "hull": headset(chatter(980, 740, 0.075, 6)),
        "jump": headset(_repeat(beat, 0.09, 2)),
        "vitals": headset(np.concatenate([pair, silence(0.16), pair])),
        "caution": headset(chatter(740, 1110, 0.05, 3), 1.6),
        "feedback": headset(pulse(1480, 0.05), 1.2),
        "own1": headset(chatter(620, 830, 0.16, 2)),
        "own2": headset(_repeat(pulse(990, 0.07), 0.07, 3)),
        "own3": headset(_repeat(_edges(_square(180, 0.2) + 0.8 * _square(191, 0.2)), 0.07, 2)),
        "own4": headset(pulse(520, 0.42)),
    }
