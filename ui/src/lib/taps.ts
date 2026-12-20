// What the panel shows on a control after a tap.

import type { Outcome, TapResult } from './types';

export interface Feedback {
  /** The word shown in place of the state, or null when the game took the input (a flash only). */
  word: string | null;
  message: string;
}

const WORDS: Record<Outcome, string | null> = {
  sent: null,
  blocked: 'BLOCKED',
  tooFast: 'TOO FAST',
  notNow: 'NOT NOW',
  unavailable: 'N/A',
  failed: 'FAILED',
  off: 'NOT SENT',
  busy: null,
};

/** How long the feedback stays on the control, in milliseconds. */
export const FLASH_MS = 600;
export const WORD_MS = 1600;

/** The feedback for an answer, or null when there is nothing to show (a tap that was ignored). */
export function feedbackFor(result: TapResult): Feedback | null {
  if (result.outcome === 'busy') return null;
  return { word: WORDS[result.outcome], message: result.message };
}
