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
  tap: (control: ControlId) => void;
}

/** One tile of a page. `press`: a momentary button without an on/off state. */
export interface ControlItem {
  key: ControlKey;
  label: string;
  icon: IconName;
  kind?: 'toggle' | 'press';
}

export type PageId = 'flight' | 'quantum' | 'landing';

export const PAGES: { id: PageId; title: string }[] = [
  { id: 'flight', title: 'FLIGHT' },
  { id: 'quantum', title: 'QUANTUM' },
  { id: 'landing', title: 'LANDING' },
];
