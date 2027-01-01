"""Makes the sounds of the alerts (docs/concept/alerts.md): tones and spoken phrases, one mp3 each.

The tones are synthesised (tones.py). The phrases are spoken by Kokoro-82M (model and voices: Apache
2.0), through kokoro-onnx (MIT). Critical phrases then get an urgent delivery: higher and livelier
pitch, more presence, pressed and louder, in the manner of a jet's voice warnings. It is no copy of
any real speaker. The app ships only the finished files, so it needs none of these tools.

    pip install kokoro-onnx soundfile numpy praat-parselmouth      # and ffmpeg on the PATH
    # kokoro-v1.0.onnx and voices-v1.0.bin: from the releases of github.com/thewh1teagle/kokoro-onnx
    python make_sounds.py --out ../../ui/src/sounds                # all, or --voice nova

Files: `tone-<name>`, and in a folder per voice `calm-<phrase>` (feedback), `firm-<phrase>` (cautions)
and `urgent-<phrase>` (critical). A phrase is one call; what is said twice
is played twice.
"""

import argparse
import json
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf

import computers
from tones import RATE, tones

UI = Path(__file__).parents[2] / "ui/src/lib"
# What the built-in rules say, by delivery: `urgent` critical alerts, `firm` cautions, `calm` feedback.
PHRASES = json.loads((UI / "phrases.json").read_text("utf-8"))
# What a rule of the player can say comes from the catalogue of values the editor uses.
CATALOGUE = json.loads((UI / "ruleFields.json").read_text("utf-8"))

# The voices the player can choose (voices.ts), as Kokoro names them, and the two ship's computers.
VOICES = {"nova": "af_nova", "heart": "af_heart", "michael": "am_michael", "dave": computers.DAVE, "mother": computers.MOTHER}

# How sharp a delivery is: pitch, how lively it is, length, presence (dB), pressure. `firm` is the
# step between calm and urgent.
DELIVERY = {
    "firm": {"pitch": 1.07, "lively": 1.2, "length": 0.97, "presence": 3.8, "drive": 0.8, "ratio": 2.4},
    "strong": {"pitch": 1.14, "lively": 1.35, "length": 0.95, "presence": 5.0, "drive": 1.3, "ratio": 3.5},
    "sharp": {"pitch": 1.24, "lively": 1.6, "length": 0.9, "presence": 7.5, "drive": 1.8, "ratio": 5.0},
}
# A man's voice lies lower: his pitch limits and the low cut move by this factor, and because he has
# further to go to sound excited, his pitch rises more.
MAN, MAN_RISE = 0.6, 2.0
# Loudness in dB (RMS of the parts that sound). Each step is clearly louder than the one before.
TONE_DB = {"caution": -16.5, "feedback": -21, "own1": -14, "own2": -14, "own3": -14, "own4": -14}
CRITICAL_TONE_DB, URGENT_DB, FIRM_DB, CALM_DB = -11.5, -9.5, -12.5, -16


def own_phrases():
    """`<value>-low`, `<value>-high` and `<value>-<STATE>`, as `speech` in ownRules.ts names them."""
    out = {}
    for field in CATALOGUE:
        if "values" in field:
            out |= {f"{field['id']}-{state.replace(' ', '')}": text for state, text in field["values"].items()}
            if len(field["values"]) > 2:
                out[f"{field['id']}-changed"] = f"{field['name'].capitalize()} changed."
        else:
            out |= {f"{field['id']}-low": field["low"], f"{field['id']}-high": field["high"]}
    return out


def level(x, db):
    heard = x[np.abs(x) > 0.03 * np.abs(x).max()]
    x = x * 10 ** (db / 20) / np.sqrt((heard**2).mean())
    return np.tanh(x / 0.94) * 0.94


def equalise(x, low, high, presence):
    spectrum, freq = np.fft.rfft(x), np.maximum(np.fft.rfftfreq(len(x), 1 / RATE), 1)
    gain = 1 / np.sqrt(1 + (low / freq) ** 6) / np.sqrt(1 + (freq / high) ** 10)
    gain *= 10 ** (presence / 20 * np.exp(-(np.log2(freq / 2900) ** 2)))
    gain *= 10 ** (-2.5 / 20 * np.exp(-((np.log2(freq / 420) / 0.7) ** 2)))
    return np.fft.irfft(spectrum * gain, len(x))


def compress(x, ratio, attack=0.003, release=0.06):
    fall = np.exp(-1 / (release * RATE))
    envelope, now = np.zeros(len(x)), 0.0
    for i, value in enumerate(np.abs(x)):
        now = value if value > now * fall else now * fall
        envelope[i] = now
    smooth = max(1, int(attack * RATE))
    envelope = np.maximum(envelope, np.convolve(envelope, np.ones(smooth) / smooth, "same"))
    threshold = envelope.max() * 10 ** (-24 / 20)
    x = x * np.where(envelope > threshold, (np.maximum(envelope, 1e-9) / threshold) ** (1 / ratio - 1), 1)
    return x / np.abs(x).max()


def raise_pitch(x, pitch, lively, length, scale=1.0):
    """Higher and with wider swings, by overlap-add, which keeps the consonants clean."""
    import parselmouth
    from parselmouth.praat import call

    sound = parselmouth.Sound(x.astype(np.float64), RATE)
    manipulation = call(sound, "To Manipulation", 0.01, 100 * scale, 500 * scale)
    tier = call(manipulation, "Extract pitch tier")
    count = call(tier, "Get number of points")
    if count:
        times = [call(tier, "Get time from index", i + 1) for i in range(count)]
        freq = np.array([call(tier, "Get value at index", i + 1) for i in range(count)])
        centre = np.exp(np.log(freq).mean())
        call(tier, "Remove points between", 0, sound.duration)
        for at, value in zip(times, centre * pitch * (freq / centre) ** lively):
            call(tier, "Add point", at, float(np.clip(value, 150 * scale, 480 * scale)))
        call([tier, manipulation], "Replace pitch tier")
    duration = call("Create DurationTier", "length", 0, sound.duration)
    call(duration, "Add point", 0, length)
    call([duration, manipulation], "Replace duration tier")
    return call(manipulation, "Get resynthesis (overlap-add)").values[0]


def urgent(x, delivery, man=False, db=URGENT_DB):
    how, scale = DELIVERY[delivery], MAN if man else 1.0
    pitch = how["pitch"] ** (MAN_RISE if man else 1)
    x = equalise(raise_pitch(x, pitch, how["lively"], how["length"], scale), 240 * scale, 7200, how["presence"])
    x = np.tanh(compress(x, how["ratio"]) * how["drive"]) / np.tanh(how["drive"])
    return level(x, db)


def firm(x, man=False):
    return urgent(x, "firm", man, FIRM_DB)


def calm(x, man=False):
    return level(equalise(x, 220 * (MAN if man else 1), 7200, 2.5), CALM_DB)


class Speaker:
    """One voice. `end`: how many samples are kept after the last loud one."""

    def __init__(self, model, voices, voice, language=None, man=None):
        from kokoro_onnx import Kokoro

        self.kokoro, self.voice = Kokoro(model, voices), voice
        self.man = voice[1] == "m" if man is None else man
        self.language = language or ("en-gb" if voice[0] == "b" else "en-us")

    def say(self, text, speed, end=700):
        audio, _ = self.kokoro.create(text, voice=self.voice, speed=speed, lang=self.language)
        loud = np.where(np.abs(audio) > 0.012)[0]
        return audio[max(0, loud[0] - 160) : loud[-1] + end]

    def deliver(self, step, text):
        if step == "calm":
            return calm(self.say(text, 0.98), self.man)
        loud = text.rstrip(".!") + "!"
        if step == "firm":
            return firm(self.say(loud, 1.0), self.man)
        return urgent(self.say(loud, 0.93), "strong", self.man)


class Computer(Speaker):
    """A mix of voices with a delivery of its own (computers.py)."""

    def __init__(self, model, voices, how):
        super().__init__(model, voices, None, how["language"], how["man"])
        self.how = how
        self.voice = sum(part * self.kokoro.get_voice_style(name) for name, part in how["mix"].items())

    def deliver(self, step, text):
        speed, pitch, lively, length, ratio, drive, presence = self.how[step]
        text = text.rstrip(".!") + ("!" if step == "urgent" else ".")
        x = raise_pitch(self.say(text, speed, 700 if self.man else 500), pitch, lively, length, MAN if self.man else 1.0)
        if self.man:
            x = computers.close(x, computers.SOFT[step])
            x = x / np.abs(x).max() if presence is None else equalise(x, 85, 7200, presence)
        else:
            x = equalise(x, 260, 5200, presence)
        x = np.tanh(compress(x, ratio) * drive) / np.tanh(drive)
        if not self.man:
            x = computers.corridor(x, computers.CORRIDOR[step])
        return level(x, {"calm": CALM_DB, "firm": FIRM_DB, "urgent": URGENT_DB}[step])


def save(path, x):
    with tempfile.NamedTemporaryFile(suffix=".wav") as wav:
        sf.write(wav.name, x, RATE)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav.name, "-ac", "1", "-b:a", "48k", str(path)], check=True)


def main():
    parser = argparse.ArgumentParser(description="Tones and spoken phrases of the alerts")
    parser.add_argument("--voice", choices=VOICES, action="append", help="only this voice, can be given more than once")
    parser.add_argument("--model", default="kokoro-v1.0.onnx")
    parser.add_argument("--voices", default="voices-v1.0.bin")
    parser.add_argument("--out", type=Path, default=Path("out"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for name, x in tones().items():
        save(args.out / f"tone-{name}.mp3", level(x, TONE_DB.get(name, CRITICAL_TONE_DB)))
    # What a rule of the player says can come in every delivery.
    own = own_phrases()
    for voice in args.voice or VOICES:
        folder = args.out / voice
        folder.mkdir(exist_ok=True)
        speaker = (Speaker if isinstance(VOICES[voice], str) else Computer)(args.model, args.voices, VOICES[voice])
        with ThreadPoolExecutor() as pool:
            jobs = [
                pool.submit(save, folder / f"{step}-{name}.mp3", speaker.deliver(step, text))
                for step in ("calm", "firm", "urgent")
                for name, text in (PHRASES[step] | own).items()
            ]
            for job in jobs:
                job.result()


if __name__ == "__main__":
    main()
