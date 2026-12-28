"""The tones of the alerts, in three directions to choose from. Own synthesis, no samples.

Built the way warning sounds are researched (Patterson, Edworthy): bursts of pulses with at least four
harmonics between 0.5 and 5 kHz and short soft edges, so they do not startle. Urgency comes from
faster pulses, a higher pitch and a rougher spectrum. No glides and no melodies: Martin found the
first set too playful (2026-12-28).
"""

import numpy as np

RATE = 24000
_noise = np.random.default_rng(4)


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


def _saw(freq, seconds):
    return _harmonics(freq, seconds, [1 / (i + 1) for i in range(18)])


def _band(x, low, high, order=6):
    spectrum, freq = np.fft.rfft(x), np.fft.rfftfreq(len(x), 1 / RATE)
    spectrum *= 1 / np.sqrt(1 + (low / np.maximum(freq, 1)) ** order) / np.sqrt(1 + (freq / high) ** order)
    return np.fft.irfft(spectrum, len(x))


def _drive(x, amount):
    x = x / np.abs(x).max()
    return np.tanh(x * amount) / np.tanh(amount)


def _mix(*parts):
    """(start in seconds, sound) pairs, one over the other."""
    out = np.zeros(max(int(at * RATE) + len(x) for at, x in parts))
    for at, x in parts:
        i = int(at * RATE)
        out[i : i + len(x)] += x
    return out


def _repeat(x, gap, times):
    return np.concatenate([part for i in range(times) for part in ((x,) if i == times - 1 else (x, silence(gap)))])


def jet():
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
        "pullUp": headset(_repeat(_edges(rough), 0.05, 3)),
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


def airliner():
    """Struck chimes and horns with body, dry and official."""

    def chime(freq, seconds, damp):
        t = _time(seconds)
        partials = ((1, 1, 1), (2, 0.55, 1.3), (3, 0.3, 1.8), (4.02, 0.2, 2.4), (5.4, 0.1, 4))
        return _edges(sum(a * np.sin(2 * np.pi * freq * m * t) * np.exp(-t * damp * k) for m, a, k in partials), 0.002, 0.05)

    def horn(freq, seconds):
        x = _harmonics(freq, seconds, [0.7, 1, 0.9, 0.8, 0.5, 0.4, 0.3, 0.2])
        return _edges(_drive(x + 0.5 * _harmonics(freq * 1.5, seconds, [0.6, 0.6, 0.4, 0.3]), 1.8), 0.012, 0.03)

    third = _edges(chime(1046, 0.13, 4) + 0.6 * chime(1318, 0.13, 4), 0.002, 0.03)
    return {
        "pullUp": _repeat(horn(400, 0.24), 0.06, 3),
        "missile": _repeat(third, 0.02, 5),
        "shields": _repeat(np.concatenate([horn(523, 0.16), horn(392, 0.2)]), 0.08, 2),
        "hull": _repeat(chime(784, 0.16, 5), 0, 7),
        "jump": np.concatenate([horn(330, 0.18), silence(0.05), horn(330, 0.42)]),
        "vitals": _repeat(_mix((0, chime(622, 0.5, 7)), (0.16, chime(622, 0.5, 7))), 0.02, 2),
        "caution": _mix((0, chime(784, 1.0, 4)), (0, 0.5 * chime(392, 1.0, 4))),
        "feedback": chime(1175, 0.4, 9),
        "own1": np.concatenate([horn(440, 0.22), horn(587, 0.22), horn(440, 0.22)]),
        "own2": _repeat(chime(988, 0.14, 6), 0.02, 3),
        "own3": _repeat(horn(165, 0.24), 0.06, 2),
        "own4": chime(294, 1.1, 3),
    }


def ship():
    """Layered synthesizer with weight below and a short metal room."""

    def synth(freq, seconds, cut=3200, detune=0.006, sub=0.8):
        x = sum(_saw(freq * (1 + d), seconds) for d in (-detune, 0, detune * 1.1)) + sub * _harmonics(freq / 2, seconds, [1, 0.3])
        return _edges(_band(x, 90, cut), 0.006, 0.05)

    def hit(seconds=0.18):
        t = _time(seconds)
        thump = np.sin(2 * np.pi * (58 * t + 1.2 * (1 - np.exp(-t * 30)))) * np.exp(-t * 18)
        return _edges(thump + 0.25 * _band(_noise.standard_normal(len(t)), 900, 4200) * np.exp(-t * 60), 0.001, 0.03)

    def alarm(freq, seconds, times, gap, cut=3600):
        step = seconds + gap
        return _mix(*[(i * step, _drive(synth(freq, seconds, cut), 2.0)) for i in range(times)], *[(i * step, 1.1 * hit()) for i in range(times)])

    def room(x, seconds=0.35, wet=0.12):
        n = int(seconds * RATE)
        tail = _band(_noise.standard_normal(n) * np.exp(-np.arange(n) / RATE * 8.1 / seconds), 400, 5000)
        tail /= np.sqrt((tail**2).sum())
        size = len(x) + n
        return np.fft.irfft(np.fft.rfft(x, size) * (1 + wet * np.fft.rfft(tail, size)), size)

    low = [(i * 0.3, _drive(synth(233, 0.24, 2800, 0.012) + 0.6 * synth(330, 0.24, 2800, 0.012), 2.6)) for i in range(3)]
    return {
        "pullUp": room(alarm(311, 0.2, 3, 0.05, 4200), 0.3, 0.1),
        "missile": room(_mix(*[(i * 0.095, _drive(synth(740, 0.055, 5200, 0.01, 0.4), 2.2)) for i in range(8)], (0, hit()), (0.38, hit())), 0.25, 0.08),
        "shields": room(_mix(*[(at, alarm(freq, seconds, 1, 0)) for at, freq, seconds in ((0, 349, 0.17), (0.2, 262, 0.3), (0.58, 349, 0.17), (0.78, 262, 0.3))])),
        "hull": room(_mix(*low, *[(at, 1.3 * hit(0.22)) for at, _ in low]), 0.4, 0.14),
        "jump": room(_mix((0, _drive(synth(196, 0.5, 2200, 0.014, 1.2), 2.4)), (0, 1.5 * hit(0.25)), (0.14, 0.7 * _drive(synth(277, 0.36, 2600, 0.014), 2.2))), 0.5, 0.18),
        "vitals": room(_mix(*[(at, synth(440, 0.1, 3000)) for at in (0, 0.17, 0.62, 0.79)], (0, 0.9 * hit()), (0.62, 0.9 * hit())), 0.3, 0.1),
        "caution": room(_mix((0, synth(587, 0.11, 2600, 0.004, 0.3)), (0.15, synth(587, 0.2, 2600, 0.004, 0.3))), 0.35, 0.14),
        "feedback": room(_edges(_harmonics(1175, 0.09, [1, 0.35, 0.12]), 0.004, 0.05), 0.3, 0.2),
        "own1": room(_mix((0, alarm(294, 0.24, 1, 0)), (0.26, alarm(392, 0.24, 1, 0)), (0.52, alarm(294, 0.24, 1, 0)))),
        "own2": room(_mix(*[(i * 0.14, synth(784, 0.08, 4200)) for i in range(3)]), 0.3, 0.1),
        "own3": room(alarm(98, 0.24, 2, 0.06, 1800), 0.3, 0.1),
        "own4": room(_mix((0, 1.4 * hit(0.3)), (0, synth(147, 0.7, 1800, 0.008) * np.exp(-_time(0.7) * 4))), 0.6, 0.25),
    }


DIRECTIONS = {"jet": jet, "airliner": airliner, "ship": ship}
