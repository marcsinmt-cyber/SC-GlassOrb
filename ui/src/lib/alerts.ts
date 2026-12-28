// Alerts and call-outs (docs/concept/alerts.md): what the panel shows and plays when the data says
// that something needs the player. The core decides (it only reads); the panel only shows, plays a
// sound and offers at most one action, which is sent by the player's tap and never by an alert.
import type { IconName } from './icons';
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
  /** The suggested action, or null: the game offers none for it. */
  action: { control: ControlId; label: string; icon: IconName; hold?: boolean } | null;
}

/** The alert that shows: the first the player has not dismissed. The core sorts them, the worst first. */
export function shownAlert(alerts: Alert[], dismissed: ReadonlySet<string>): { alert: Alert; more: number } | null {
  const open = alerts.filter((alert) => !dismissed.has(alert.id));
  return open.length ? { alert: open[0], more: open.length - 1 } : null;
}

/** What is heard: a tone, then the clips one after the other. */
export interface AlertSound {
  tone: string;
  clips: string[];
  /** The urgent delivery of a critical alert. */
  urgent: boolean;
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

const share = (id: string, name: string, start: number): AlertLimit => ({ id, name, unit: '%', step: 5, min: 5, max: 95, start });

export const RULES: AlertRule[] = [
  {
    id: 'pullUp', level: 'critical', name: 'PULL UP', what: 'Too fast towards the ground', output: 'voice', says: [['pullUp', 'pullUp']],
    when: 'You sink and hit the ground in less than this time, or stopping above it needs hard braking.',
    limits: [{ id: 'pullUp', name: 'GROUND IN LESS THAN', unit: 's', step: 0.5, min: 1, max: 5, start: 2.5 }],
  },
  {
    id: 'missile', level: 'critical', name: 'MISSILE', what: 'A missile is on its way (MISL lamp)', output: 'voice', says: [['missile', 'missile', 'countermeasures']],
    when: 'The MISL lamp is red. The game takes no countermeasures from an app, so there is no key for them.',
  },
  {
    id: 'shields', level: 'critical', name: 'SHIELDS', what: 'Too low, or off while you take hits', output: 'voice', says: [['shieldLow', 'shieldLow'], ['shieldsDown', 'shieldsDown']],
    when: 'In SCM mode the shields fall below this level after they were full, or you take hits while they are off.',
    suggests: 'SCM MODE or SHIELDS ON, whichever brings them back', limits: [share('shields', 'SHIELDS BELOW', 25)],
  },
  {
    id: 'hull', level: 'critical', name: 'HULL', what: 'The ship is about to be lost', output: 'voice', says: [['hullCritical', 'eject', 'eject']],
    when: 'The health of the ship falls below this level.', suggests: 'EJECT, held for 2 s', limits: [share('hull', 'HULL BELOW', 20)],
  },
  {
    id: 'jump', level: 'critical', name: 'JUMP INTERRUPTED', what: 'The quantum jump ended early', output: 'voice', says: [['jumpInterrupted', 'jumpInterrupted']],
    when: 'The quantum jump ends well before the arrival, for example by an interdiction.', suggests: 'SCM MODE, so the shields load',
  },
  {
    id: 'vitals', level: 'critical', name: 'VITALS', what: 'Health or blood oxygen is low', output: 'voice', says: [['healthCritical', 'healthCritical'], ['oxygenLow', 'oxygenLow']],
    when: 'Your health or your blood oxygen falls below this level.', limits: [share('vitals', 'BELOW', 25)],
  },
  {
    id: 'sinkRate', level: 'caution', name: 'SINK RATE', what: 'Early stage of PULL UP', output: 'tone', says: [['sinkRate']],
    when: 'You sink fast with the gear up and reach the ground in less than this time.',
    limits: [{ id: 'sinkRate', name: 'GROUND IN LESS THAN', unit: 's', step: 0.5, min: 3, max: 12, start: 6 }],
  },
  {
    id: 'proximity', level: 'caution', name: 'PROXIMITY', what: 'PROX lamp red in fast flight', output: 'tone', says: [['obstacle']],
    when: 'The PROX lamp is red while you fly faster than this. Quiet with the gear down and during a fight.',
    suggests: 'PROX ASSIST ON', limits: [{ id: 'proximity', name: 'FASTER THAN', unit: 'm/s', step: 10, min: 10, max: 500, start: 50 }],
  },
  {
    id: 'gear', level: 'caution', name: 'LANDING GEAR', what: 'Up close to the ground, down in fast flight', output: 'tone', says: [['landingGear']],
    when: 'You hover low with the gear up, or fly fast with the gear down.', suggests: 'GEAR DOWN or GEAR UP',
    limits: [
      { id: 'gearHeight', name: 'STILL UP BELOW', unit: 'm', step: 5, min: 10, max: 200, start: 60 },
      { id: 'gearSpeed', name: 'STILL DOWN ABOVE', unit: 'm/s', step: 10, min: 40, max: 500, start: 120 },
    ],
  },
  {
    id: 'fire', level: 'caution', name: 'UNDER FIRE', what: 'First hit of a fight, hull damage', output: 'tone', says: [['underFire'], ['hullDamage']],
    when: 'The first hit of a fight, and every time the hull takes damage. A fight is over after this time without a hit.',
    limits: [{ id: 'fire', name: 'FIGHT IS OVER AFTER', unit: 's', step: 10, min: 10, max: 300, start: 60 }],
  },
  {
    id: 'system', level: 'caution', name: 'SYSTEM FAULT', what: 'PWR, THR, COOL or WPN lamp red', output: 'tone', says: [['systemFault']],
    when: 'The PWR, THR, COOL or WPN lamp stays red for 2 s. Not during a quantum jump, where THR is always red.',
  },
  {
    id: 'fuel', level: 'caution', name: 'LOW FUEL', what: 'Hydrogen or quantum fuel is low', output: 'tone', says: [['hydrogenLow'], ['quantumFuelLow']],
    when: 'Hydrogen or quantum fuel falls below this level while the engines are on.', limits: [share('fuel', 'FUEL BELOW', 20)],
  },
  { id: 'gearDone', level: 'feedback', name: 'GEAR', what: 'Landing gear is down, or up', output: 'voice', says: [['gearDown'], ['gearUp']], when: 'The landing gear has reached its end position.' },
  { id: 'jumpReady', level: 'feedback', name: 'QUANTUM READY', what: 'Drive calibrated, ENGAGE is possible', output: 'voice', says: [['quantumReady']], when: 'The quantum drive is calibrated to your target.' },
  { id: 'arrival', level: 'feedback', name: 'ARRIVAL', what: 'The quantum jump is over', output: 'tone', says: [['arrival']], when: 'The quantum jump is over.' },
  { id: 'shieldsUp', level: 'feedback', name: 'SHIELDS UP', what: 'Shields are back at 100 %', output: 'tone', says: [['shieldsUp']], when: 'The shields are full again after they were below half.' },
  { id: 'zone', level: 'feedback', name: 'ARMISTICE ZONE', what: 'You enter or leave one', output: 'tone', says: [['zoneIn'], ['zoneOut']], when: 'You enter or leave an armistice zone.' },
  { id: 'crime', level: 'feedback', name: 'CRIMESTAT', what: 'Your CrimeStat changed', output: 'tone', says: [['crimeStat']], when: 'Your CrimeStat in this jurisdiction changed.' },
];

/** The words of some clips: "Pull up! Pull up!" */
export function wordsOf(level: AlertLevel, clips: string[]): string {
  const words: Record<string, string> = level === 'critical' ? phrases.urgent : phrases.calm;
  return clips.map((clip) => words[clip]).join(' ');
}

/** What a rule can do. Feedback is only heard: the panel shows the new state anyway. */
export const outputsOf = (level: AlertLevel): AlertOutput[] => (level === 'feedback' ? ['voice', 'tone', 'off'] : ['voice', 'tone', 'show', 'off']);

/** What a tap on a rule's output key switches to. */
export function nextOutput(level: AlertLevel, now: AlertOutput): AlertOutput {
  const steps = outputsOf(level);
  return steps[(steps.indexOf(now) + 1) % steps.length];
}
