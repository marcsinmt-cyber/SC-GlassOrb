// The voices of the alerts (docs/concept/alerts.md). All come from Kokoro-82M (Apache 2.0) and are
// spoken by design/alerts/make_sounds.py; the id is the folder of the voice's files.
import type { AlertLevel } from './alerts';

export interface Voice {
  id: string;
  name: string;
  what: string;
}

export const VOICES: Voice[] = [
  { id: 'nova', name: 'NOVA', what: 'Woman, US · cool, deep' },
  { id: 'bella', name: 'BELLA', what: 'Woman, US · intense' },
  { id: 'sarah', name: 'SARAH', what: 'Woman, US · bright' },
  { id: 'heart', name: 'HEART', what: 'Woman, US · high, even' },
  { id: 'emma', name: 'EMMA', what: 'Woman, British' },
  { id: 'michael', name: 'MICHAEL', what: 'Man, US · deep' },
  { id: 'george', name: 'GEORGE', what: 'Man, British' },
];

/** What the keys under the voices play: one call of each level. */
export const SAMPLES: { level: AlertLevel; label: string; tone: string; clips: string[] }[] = [
  { level: 'feedback', label: 'CALM', tone: 'feedback', clips: ['quantumReady'] },
  { level: 'caution', label: 'FIRM', tone: 'caution', clips: ['collisionWarning'] },
  { level: 'critical', label: 'URGENT', tone: 'collision', clips: ['collision', 'collision'] },
];
