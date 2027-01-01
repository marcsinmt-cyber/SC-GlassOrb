// Alerts and call-outs (docs/concept/alerts.md): what the panel shows and plays when the data says
// that something needs the player. The core decides (it only reads); the panel only shows, plays a
// sound and offers at most one action, which is sent by the player's tap and never by an alert.
import rules from './alertRules.json';
import phrases from './phrases.json';
import type { ControlId } from './types';

/** critical: act now (red, spoken). caution: look (amber, tone). feedback: something worked (heard only). */
export type AlertLevel = 'critical' | 'caution' | 'feedback';

export interface Alert {
  /** One per rule and case, so the same alert keeps its place. */
  id: string;
  level: Exclude<AlertLevel, 'feedback'>;
  title: string;
  /** The values behind it, one short line. */
  detail: string;
  /** The suggested action (suggestions.ts), or null: the game offers none for it. */
  action: ControlId | null;
  /** An alert about hits has their colour. */
  hit?: HitKind | null;
}

/**
 * What a hit reached: the shields (blue), a ship whose shields are down (yellow) or the hull (red).
 * Hits show in these three colours only, the same in every theme (Martin, 2026-12-28).
 */
export type HitKind = 'shield' | 'down' | 'hull';

/** One hit, for a short flash. */
export interface Hit {
  /** Another number: another hit. */
  seq: number;
  kind: HitKind;
  /** The shield face that took it, in the game's order. */
  face: number | null;
}

/** What is heard: a tone, then the clips one after the other. */
export interface AlertSound {
  tone: string;
  clips: string[];
  /** Sets how it is spoken, see `filesOf` in sounds.ts. */
  level: AlertLevel;
}

/** How a rule makes itself known. `show`: on the panel only. */
export type AlertOutput = 'voice' | 'tone' | 'show' | 'off';

export interface AlertRule {
  id: string;
  level: AlertLevel;
  name: string;
  /** When it speaks up, one line on the SETUP page. */
  what: string;
  /** The same in full, in the editor. */
  when: string;
  output: AlertOutput;
  /** What is said with the output VOICE, one entry per case: the clips in their order (phrases.json). */
  says: string[][];
  /** The action it can suggest, in words. */
  suggests?: string;
  /** What the player can adjust. The id is the key in the settings (`alertLimits`). */
  limits?: AlertLimit[];
}

export interface AlertLimit {
  id: string;
  name: string;
  unit: string;
  step: number;
  min: number;
  max: number;
  start: number;
}

/** The built-in rules, in the order of their weight. The core reads the same file. */
export const RULES = rules as AlertRule[];

/** The words of some clips: "Missile! Missile! Countermeasures!" */
export function wordsOf(level: AlertLevel, clips: string[]): string {
  const words: Record<string, string> = { critical: phrases.urgent, caution: phrases.firm, feedback: phrases.calm }[level];
  return clips.map((clip) => words[clip]).join(' ');
}

/** What a rule can do. Feedback is only heard: the panel shows the new state anyway. */
export const outputsOf = (level: AlertLevel): AlertOutput[] => (level === 'feedback' ? ['voice', 'tone', 'off'] : ['voice', 'tone', 'show', 'off']);

/** What a tap on a rule's output key switches to. */
export function nextOutput(level: AlertLevel, now: AlertOutput): AlertOutput {
  const steps = outputsOf(level);
  return steps[(steps.indexOf(now) + 1) % steps.length];
}
