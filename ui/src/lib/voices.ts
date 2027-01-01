// The voices of the alerts (docs/concept/alerts.md). All come from Kokoro-82M (Apache 2.0) and are
// spoken by design/alerts/make_sounds.py; the id is the folder of the voice's files.
import type { AlertLevel } from './alerts';

export interface Voice {
  id: string;
  name: string;
  what: string;
}

export const VOICES: Voice[] = [
  { id: 'nova', name: 'NOVA', what: 'Woman · cool, deep' },
  { id: 'heart', name: 'HEART', what: 'Woman · high, even' },
  { id: 'michael', name: 'MICHAEL', what: 'Man · deep' },
  { id: 'dave', name: 'DAVE', what: 'Ship computer · calm, even' },
  { id: 'mother', name: 'MOTHER', what: 'Ship computer · cool, distant' },
];

/** The chosen voice; the first one for a voice this version does not have. */
export const voiceOf = (id: string | undefined): Voice => VOICES.find((voice) => voice.id === id) ?? VOICES[0];

/** What the keys under the voices play: one call of each level. */
export const SAMPLES: { level: AlertLevel; label: string; tone: string; clips: string[] }[] = [
  { level: 'feedback', label: 'CALM', tone: 'feedback', clips: ['quantumReady'] },
  { level: 'caution', label: 'FIRM', tone: 'caution', clips: ['collisionWarning'] },
  { level: 'critical', label: 'URGENT', tone: 'collision', clips: ['collision', 'collision'] },
];
