"""Makes the sounds of the alerts (docs/concept/alerts.md): tones and spoken phrases, one mp3 each.

The tones are synthesised here. The phrases are spoken by Kokoro-82M (model and voices: Apache 2.0),
through kokoro-onnx (MIT). The app ships only the finished files, so it needs neither of them.

    pip install kokoro-onnx soundfile numpy      # and ffmpeg on the PATH
    # kokoro-v1.0.onnx and voices-v1.0.bin: from the releases of github.com/thewh1teagle/kokoro-onnx
    python make_sounds.py --model kokoro-v1.0.onnx --voices voices-v1.0.bin --out out bf_emma
"""

import argparse
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

RATE = 24000

PHRASES = {
    "pullUp": ["Pull up!", "Pull up!"],
    "missile": ["Missile!", "Countermeasures!"],
    "shields": ["Shields offline!"],
    "shieldsLow": ["Shields critical!"],
    "hull": ["Hull critical!", "Eject! Eject!"],
    "jump": ["Quantum jump interrupted."],
    "vitals": ["Oxygen low."],
    "gearDone": ["Gear down."],
    "jumpReady": ["Quantum drive ready."],
    "shieldsUp": ["Shields restored."],
    "arrival": ["Destination reached."],
}
URGENT = {"pullUp", "missile"}


def silence(seconds):
    return np.zeros(int(RATE * seconds))


def fade(x, attack, release):
    gain = np.ones(len(x))
    a, r = int(attack * RATE), int(release * RATE)
    gain[:a] = np.linspace(0, 1, a)
    gain[-r:] *= np.linspace(1, 0, r) ** 1.5
    return x * gain


def tone(start, seconds, end=None, harmonics=(1, 0.35, 0.12)):
    """A tone that glides from `start` to `end` (Hz)."""
    freq = np.linspace(start, end or start, int(RATE * seconds))
    phase = 2 * np.pi * np.cumsum(freq) / RATE
    return fade(sum(g * np.sin(phase * (i + 1)) for i, g in enumerate(harmonics)), 0.006, 0.03)


def bell(freq, seconds):
    t = np.arange(int(RATE * seconds)) / RATE
    partials = ((1, 1, 7), (2.01, 0.4, 11), (3.0, 0.15, 16))
    return fade(sum(g * np.sin(2 * np.pi * freq * m * t) * np.exp(-t * d) for m, g, d in partials), 0.003, 0.05)


def chime(low, high, seconds, delay):
    """Two bells, the second one starts while the first still rings."""
    first, second, at = bell(low, seconds), bell(high, seconds * 1.45), int(delay * RATE)
    out = np.zeros(max(len(first), at + len(second)))
    out[: len(first)] += first
    out[at : at + len(second)] += second
    return out


def tones():
    whoop = tone(420, 0.34, 980, (1, 0.5, 0.3, 0.15))
    beep = np.concatenate([tone(1480, 0.06, harmonics=(1, 0.2, 0.25)), silence(0.045)])
    horn = np.concatenate([tone(f, 0.2, harmonics=(1, 0.7, 0.5, 0.3)) for f in (370, 277)])
    short = np.concatenate([tone(784, 0.1), silence(0.09)])
    return {
        # Critical: each has its own pattern, so it is told apart by ear.
        "pullUp": np.concatenate([whoop, silence(0.07), whoop]),
        "missile": np.tile(beep, 6),
        "shields": np.concatenate([tone(880, 0.13), tone(660, 0.13), tone(440, 0.26)]),
        "hull": np.tile(horn, 2),
        "jump": np.concatenate([tone(900, 0.45, 220, (1, 0.4, 0.2)), silence(0.04), tone(220, 0.16, harmonics=(1, 0.6, 0.3))]),
        "vitals": np.concatenate([short, short, tone(784, 0.3)]),
        # One for all cautions, and a soft one for all feedback.
        "caution": chime(659, 880, 0.5, 0.16),
        "feedback": chime(1047, 1397, 0.3, 0.1),
    }


LOUDNESS = {"caution": -17, "feedback": -21}  # dB, critical tones -14, speech -15


def level(x, db, peak=0.89):
    """To the same loudness (RMS of the parts that sound), peaks rounded off."""
    heard = x[np.abs(x) > 0.02 * np.abs(x).max()]
    x = x * 10 ** (db / 20) / np.sqrt((heard**2).mean())
    return np.tanh(x / peak) * peak


def intercom(x):
    """Band 250 to 6000 Hz with a lift at 2.8 kHz: the voice stands clear of the engine rumble."""
    spectrum, freq = np.fft.rfft(x), np.fft.rfftfreq(len(x), 1 / RATE)
    spectrum *= 1 / np.sqrt(1 + (250 / np.maximum(freq, 1)) ** 6) / np.sqrt(1 + (freq / 6000) ** 8)
    spectrum *= 1 + 0.5 * np.exp(-(((freq - 2800) / 1200) ** 2))
    return np.fft.irfft(spectrum, len(x))


def speak(kokoro, voice, name):
    parts = []
    for phrase in PHRASES[name]:
        audio, _ = kokoro.create(phrase, voice=voice, speed=1.05 if name in URGENT else 0.98, lang="en-gb" if voice[0] == "b" else "en-us")
        loud = np.where(np.abs(audio) > 0.01)[0]
        parts += [audio[max(0, loud[0] - 240) : loud[-1] + 1200], silence(0.12)]
    return level(intercom(np.concatenate(parts[:-1])), -15)


def save(path, x):
    with tempfile.NamedTemporaryFile(suffix=".wav") as wav:
        sf.write(wav.name, x, RATE)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav.name, "-ac", "1", "-b:a", "64k", str(path)], check=True)


def main():
    parser = argparse.ArgumentParser(description="Tones and spoken phrases of the alerts")
    parser.add_argument("voice", nargs="*", help="Kokoro voices, e.g. bf_emma af_heart bm_george am_michael")
    parser.add_argument("--model", default="kokoro-v1.0.onnx")
    parser.add_argument("--voices", default="voices-v1.0.bin")
    parser.add_argument("--out", type=Path, default=Path("out"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for name, x in tones().items():
        save(args.out / f"tone-{name}.mp3", level(x, LOUDNESS.get(name, -14)))
    if args.voice:
        from kokoro_onnx import Kokoro

        kokoro = Kokoro(args.model, args.voices)
        for voice in args.voice:
            for name in PHRASES:
                save(args.out / f"{voice}-{name}.mp3", speak(kokoro, voice, name))


if __name__ == "__main__":
    main()
