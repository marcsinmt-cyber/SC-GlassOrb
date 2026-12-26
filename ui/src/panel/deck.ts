// What a page needs to draw its controls and pass a tap on. The panel (App.svelte) owns it:
// `tap` there is the only place of the panel that sends.

import type { IconName } from '../lib/icons';
import type { Feedback } from '../lib/taps';
import type { Control, ControlId, ControlKey, Situation } from '../lib/types';

export interface Deck {
  controls: Record<ControlKey, Control | null>;
  /** The controls a tap would send for right now. */
  tappable: Set<ControlId>;
  /** The whole panel only displays (actions off or no connection). */
  displayOnly: boolean;
  feedback: Partial<Record<ControlId, Feedback>>;
  /** `confirmed`: the player held a `hold` tile until its confirm time was up. */
  tap: (control: ControlId, confirmed?: boolean) => void;
}

/**
 * One tile of a page.
 * - `press`: a momentary button without an on/off state.
 * - `hold`: an action that cannot be taken back; it is sent only after the tile was held for
 *   `HOLD_TO_CONFIRM_MS`.
 */
export interface ControlItem {
  /** The control a tap sends. */
  key: ControlId;
  label: string;
  icon: IconName;
  kind?: 'toggle' | 'press' | 'hold';
  /** Where the tile's state comes from, when the control has no state of its own. */
  state?: ControlKey;
  /** A tile with two halves, each sending its own action (proximity assist: ON and OFF). */
  split?: { key: ControlId; text: string }[];
}

/** How long a `hold` tile must be held before its action is sent. */
export const HOLD_TO_CONFIRM_MS = 2000;

/** The state shown on a tile. */
export function controlState(deck: Deck, item: ControlItem): Control | null {
  const key = item.state ?? (item.key as ControlKey);
  return deck.controls[key] ?? null;
}

/** The word the core sends when the game reports no state and a tap only sends the action. */
export const TAP = 'TAP';

/**
 * How the tile shows its control: a toggle whose game reports no state (VTOL on the RSI Galaxy,
 * the door lock) is drawn as a press tile, without an on/off bar.
 */
export function tileKind(item: ControlItem, control: Control | null): 'toggle' | 'press' | 'hold' {
  const kind = item.kind ?? 'toggle';
  return kind === 'toggle' && control?.text === TAP ? 'press' : kind;
}

/** Every page fits one situation and carries its name. */
export type PageId = Situation;

export const PAGES: { id: PageId; title: string }[] = [
  { id: 'flight', title: 'FLIGHT' },
  { id: 'quantum', title: 'QUANTUM' },
  { id: 'landing', title: 'LANDING' },
  { id: 'mining', title: 'MINING' },
  { id: 'salvage', title: 'SALVAGE' },
  { id: 'onfoot', title: 'ON FOOT' },
];
