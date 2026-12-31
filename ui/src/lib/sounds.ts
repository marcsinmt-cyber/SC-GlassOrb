// Plays the alerts: a tone, then the spoken clips. The core decides what is heard and when
// (crates/hub-core: alerts.rs); here is only the playing. The files come from
// design/alerts/make_sounds.py.
import type { AlertLevel, AlertSound } from './alerts';

/** How each level is spoken: feedback calm, a caution firm, a critical alert urgent and loud. */
const DELIVERY: Record<AlertLevel, string> = { feedback: 'calm', caution: 'firm', critical: 'urgent' };

/** Pauses in seconds: between the tone and the first word, and between two calls. */
const AFTER_TONE = 0.04;
const BETWEEN_CLIPS = 0.14;
/** An urgent call cuts off what plays, without a click. */
const FADE = 0.02;

/** The files of a sound, in the order they play, spoken by one of the VOICES. */
export function filesOf({ tone, clips, level }: AlertSound, voice: string): string[] {
  return [`tone-${tone}`, ...clips.map((clip) => `${voice}/${DELIVERY[level]}-${clip}`)];
}

/** When each part starts, in seconds from the first, and the length of all. */
export function schedule(lengths: number[]): { starts: number[]; length: number } {
  let at = 0;
  const starts = lengths.map((length, i) => {
    const start = at;
    at += length + (i === lengths.length - 1 ? 0 : i === 0 ? AFTER_TONE : BETWEEN_CLIPS);
    return start;
  });
  return { starts, length: at };
}

let context: AudioContext | null = null;
let now: { gain: GainNode; ends: number } | null = null;
let latest = 0;
const loaded = new Map<string, Promise<AudioBuffer | null>>();
const list = () => import('./soundFiles');

/** Lets the browser play. A tablet allows it only from a tap; the app on the PC always. */
export function unlock(): void {
  if (context === null) void list().catch(() => {});
  context ??= new AudioContext({ latencyHint: 'interactive' });
  if (context.state !== 'running') void context.resume().catch(() => {});
}

function load(context: AudioContext, name: string): Promise<AudioBuffer | null> {
  let file = loaded.get(name);
  if (file === undefined) {
    file = list()
      .then(({ urlOf }) => urlOf(name) ?? Promise.reject(new Error('no such file')))
      .then((url) => fetch(url))
      .then((answer) => (answer.ok ? answer.arrayBuffer() : Promise.reject(new Error(`${answer.status}`))))
      .then((bytes) => context.decodeAudioData(bytes))
      .catch((error) => {
        console.error(`the sound ${name} does not play:`, error);
        loaded.delete(name);
        return null;
      });
    loaded.set(name, file);
  }
  return file;
}

/** Plays a sound. A critical one interrupts, any other waits for the end of the one before. `volume`: 0 to 100 %. */
export async function play(sound: AlertSound, volume: number, voice: string): Promise<void> {
  unlock();
  const player = context;
  // Still locked: a warning that sounds only after the next tap, much later, would be wrong.
  if (player === null || (player.state !== 'running' && !(await running(player)))) return;
  const turn = (latest += 1);
  const parts = (await Promise.all(filesOf(sound, voice).map((name) => load(player, name)))).filter((part) => part !== null);
  // Another sound came while this one was loading.
  if (turn !== latest || parts.length === 0) return;

  let start = player.currentTime;
  if (now !== null && now.ends > start) {
    if (sound.level === 'critical') stop();
    else start = now.ends + BETWEEN_CLIPS;
  }
  const gain = player.createGain();
  gain.gain.value = Math.max(0, Math.min(1, volume / 100));
  gain.connect(player.destination);
  const { starts, length } = schedule(parts.map(({ duration }) => duration));
  parts.forEach((buffer, i) => {
    const source = player.createBufferSource();
    source.buffer = buffer;
    source.connect(gain);
    source.start(start + starts[i]);
  });
  now = { gain, ends: start + length };
}

/** Silence at once. */
export function stop(): void {
  if (now === null || context === null) return;
  const { gain } = now;
  gain.gain.setTargetAtTime(0, context.currentTime, FADE / 3);
  setTimeout(() => gain.disconnect(), FADE * 5000);
  now = null;
}

/** Waits a moment for the browser to start the sound output. */
function running(player: AudioContext): Promise<boolean> {
  return new Promise((done) => {
    const heard = () => player.state === 'running' && finish(true);
    const finish = (yes: boolean) => {
      clearTimeout(timer);
      player.removeEventListener('statechange', heard);
      done(yes);
    };
    const timer = setTimeout(() => finish(false), 500);
    player.addEventListener('statechange', heard);
  });
}
