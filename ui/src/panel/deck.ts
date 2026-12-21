// What a page needs to draw its controls and pass a tap on. The panel (App.svelte) owns it:
// `tap` there is the only place of the panel that sends.

import type { IconName } from '../lib/icons';
import type { Feedback } from '../lib/taps';
import type { Control, ControlId, ControlKey } from '../lib/types';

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
}

/** How long a `hold` tile must be held before its action is sent. */
export const HOLD_TO_CONFIRM_MS = 2000;

/** The state shown on a tile. */
export function controlState(deck: Deck, item: ControlItem): Control | null {
  const key = item.state ?? (item.key as ControlKey);
  return deck.controls[key] ?? null;
}

export type PageId = 'flight' | 'quantum' | 'landing' | 'mining' | 'salvage' | 'scan' | 'onfoot';

export const PAGES: { id: PageId; title: string }[] = [
  { id: 'flight', title: 'FLIGHT' },
  { id: 'quantum', title: 'QUANTUM' },
  { id: 'landing', title: 'LANDING' },
  { id: 'mining', title: 'MINING' },
  { id: 'salvage', title: 'SALVAGE' },
  { id: 'scan', title: 'SCAN' },
  { id: 'onfoot', title: 'ON FOOT' },
];
