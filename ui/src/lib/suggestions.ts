// The actions a player's rule can suggest. They set a state or start something; a toggle stands
// here only where a tap at the wrong time does no harm. Countermeasures, weapons and missiles
// are not in the game's action list.
import type { IconName } from './icons';
import type { ControlId } from './types';

export interface Suggestion {
  control: ControlId;
  label: string;
  icon: IconName;
  /** Cannot be taken back: only sent after the key was held. */
  hold?: boolean;
}

export const SUGGESTIONS: Suggestion[] = [
  { control: 'gearDown', label: 'GEAR DOWN', icon: 'gear' },
  { control: 'gearUp', label: 'GEAR UP', icon: 'gear' },
  { control: 'scmMode', label: 'SCM MODE', icon: 'scmMode' },
  { control: 'navMode', label: 'NAV MODE', icon: 'navMode' },
  { control: 'shieldsOn', label: 'SHIELDS ON', icon: 'shields' },
  { control: 'proxOn', label: 'PROX ON', icon: 'proxAssist' },
  { control: 'proxOff', label: 'PROX OFF', icon: 'proxAssist' },
  { control: 'quantumNav', label: 'QUANTUM NAV', icon: 'quantumNav' },
  { control: 'lights', label: 'LIGHTS', icon: 'lights' },
  { control: 'radarPing', label: 'RADAR PING', icon: 'radarPing' },
  { control: 'atcRequest', label: 'ATC REQUEST', icon: 'atcRequest' },
  { control: 'starmap', label: 'STARMAP', icon: 'starmap' },
  { control: 'mobiglas', label: 'MOBIGLAS', icon: 'mobiglas' },
  { control: 'flashlight', label: 'FLASHLIGHT', icon: 'flashlight' },
  { control: 'visorWipe', label: 'VISOR WIPE', icon: 'visorWipe' },
  { control: 'eject', label: 'EJECT', icon: 'eject', hold: true },
];

export const suggestion = (control: ControlId | null): Suggestion | undefined => SUGGESTIONS.find((item) => item.control === control);
