// The automatic page change (idea I-005, docs/concept/auto-page.md): which page fits what the
// player is doing, and what a tap on a tab means for it. It only changes what the panel shows.
// The core names the situations and waits until they are settled (`situation.rs`).
import type { Situation } from './types';

/** The situations the settings can switch off, in the order of the SETUP page. FLIGHT is what is left. */
export const SITUATIONS: { id: Situation; name: string; what: string }[] = [
  { id: 'onfoot', name: 'ON FOOT', what: 'You are not in a ship seat' },
  { id: 'quantum', name: 'QUANTUM', what: 'Calibration starts, until the jump is over' },
  { id: 'mining', name: 'MINING', what: 'Mining mode is on' },
  { id: 'salvage', name: 'SALVAGE', what: 'Salvage mode is on' },
  { id: 'landing', name: 'LANDING', what: 'Landing gear is down, also on the ground' },
];

/** The page for the first situation that is not switched off; null: the page stays. */
export function wantedPage(situations: Situation[], off: string[]): Situation | null {
  return situations.find((situation) => !off.includes(situation)) ?? null;
}

/** The page on the panel and the one the situation asks for. */
export interface PageState {
  page: Situation;
  wanted: Situation | null;
  /** The player chose another page than the wanted one. It stays until the situation changes. */
  held: boolean;
}

/** The situation asks for `wanted`. A new one ends the hold (decision A2, Martin, 2026-12-26). */
export function asked(state: PageState, wanted: Situation | null): PageState {
  // Nothing to ask for (no data, or a situation that is switched off): everything stays.
  if (wanted === null || wanted === state.wanted) return state;
  return { ...state, wanted, held: false };
}

/** The player tapped a page tab. */
export function chosen(state: PageState, page: Situation): PageState {
  return { ...state, page, held: state.wanted !== null && state.wanted !== page };
}

/** To the wanted page: the automatic change, or a tap on AUTO. */
export function followed(state: PageState): PageState {
  return { ...state, page: state.wanted ?? state.page, held: false };
}

/** No page change this long after the last touch, so no tile changes under the finger. */
export const AFTER_TOUCH_MS = 1500;
/** After an automatic change the new tiles take no taps for this long. */
export const SETTLE_MS = 400;
/** A finger whose end was never reported does not block the change for ever. No hold takes longer. */
const LOST_FINGER_MS = 5000;
const CHECK_MS = 100;

/** Knows whether a finger is on the panel or just was. */
export class Touch {
  #down = new Map<number, number>();
  #last = -Infinity;

  down(finger: number, now: number) {
    this.#down.set(finger, now);
  }

  up(finger: number, now: number) {
    this.#down.delete(finger);
    this.#last = now;
  }

  /** How long to wait before the page may change; 0: now. */
  wait(now: number): number {
    for (const [finger, since] of this.#down) {
      if (now - since < LOST_FINGER_MS) return CHECK_MS;
      this.#down.delete(finger);
    }
    return Math.max(0, this.#last + AFTER_TOUCH_MS - now);
  }
}
