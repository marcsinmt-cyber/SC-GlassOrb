// Alerts and call-outs (docs/concept/alerts.md): what the panel shows and plays when the data says
// that something needs the player. The core decides (it only reads); the panel only shows, plays a
// sound and offers at most one action, which is sent by the player's tap and never by an alert.
import type { IconName } from './icons';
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

/** How a rule makes itself known. `show`: on the panel only. */
export type AlertOutput = 'voice' | 'tone' | 'show' | 'off';

export interface AlertRule {
  id: string;
  level: AlertLevel;
  name: string;
  /** When it speaks up, one line on the SETUP page. */
  what: string;
  output: AlertOutput;
}

export const RULES: AlertRule[] = [
  { id: 'pullUp', level: 'critical', name: 'PULL UP', what: 'Too fast towards the ground', output: 'voice' },
  { id: 'missile', level: 'critical', name: 'MISSILE', what: 'A missile is on its way (MISL lamp)', output: 'voice' },
  { id: 'shields', level: 'critical', name: 'SHIELDS', what: 'Below 25 %, or off while you take hits', output: 'voice' },
  { id: 'hull', level: 'critical', name: 'HULL', what: 'Ship health below 20 %', output: 'voice' },
  { id: 'jump', level: 'critical', name: 'JUMP INTERRUPTED', what: 'The quantum jump ended early', output: 'voice' },
  { id: 'vitals', level: 'critical', name: 'VITALS', what: 'Health or blood oxygen below 25 %', output: 'voice' },
  { id: 'sinkRate', level: 'caution', name: 'SINK RATE', what: 'Early stage of PULL UP', output: 'tone' },
  { id: 'proximity', level: 'caution', name: 'PROXIMITY', what: 'PROX lamp red in fast flight', output: 'tone' },
  { id: 'gear', level: 'caution', name: 'LANDING GEAR', what: 'Up close to the ground, down in fast flight', output: 'tone' },
  { id: 'fire', level: 'caution', name: 'UNDER FIRE', what: 'First hit of a fight, hull damage', output: 'tone' },
  { id: 'system', level: 'caution', name: 'SYSTEM FAULT', what: 'PWR, THR, COOL or WPN lamp red', output: 'tone' },
  { id: 'fuel', level: 'caution', name: 'LOW FUEL', what: 'Hydrogen or quantum fuel below 20 %', output: 'tone' },
  { id: 'gearDone', level: 'feedback', name: 'GEAR', what: 'Landing gear is down, or up', output: 'voice' },
  { id: 'jumpReady', level: 'feedback', name: 'QUANTUM READY', what: 'Drive calibrated, ENGAGE is possible', output: 'voice' },
  { id: 'arrival', level: 'feedback', name: 'ARRIVAL', what: 'The quantum jump is over', output: 'tone' },
  { id: 'shieldsUp', level: 'feedback', name: 'SHIELDS UP', what: 'Shields are back at 100 %', output: 'tone' },
  { id: 'zone', level: 'feedback', name: 'ARMISTICE ZONE', what: 'You enter or leave one', output: 'tone' },
  { id: 'crime', level: 'feedback', name: 'CRIMESTAT', what: 'Your CrimeStat changed', output: 'tone' },
];

/** What a tap on a rule's output key switches to. */
export function nextOutput(rule: AlertRule, now: AlertOutput): AlertOutput {
  // Feedback is only heard: the panel shows the new state anyway.
  const steps: AlertOutput[] = rule.level === 'feedback' ? ['voice', 'tone', 'off'] : ['voice', 'tone', 'show', 'off'];
  return steps[(steps.indexOf(now) + 1) % steps.length];
}
