import { describe, expect, it } from 'vitest';
import { feedbackFor } from './taps';
import type { Outcome, TapResult } from './types';

const result = (outcome: Outcome): TapResult => ({ control: 'gear', outcome, requested: true, message: 'm' });

describe('feedbackFor', () => {
  it('shows only a flash when the game took the input', () => {
    expect(feedbackFor(result('sent'))).toEqual({ word: null, message: 'm' });
  });

  it('names why a tap did nothing', () => {
    expect(feedbackFor(result('blocked'))?.word).toBe('BLOCKED');
    expect(feedbackFor(result('tooFast'))?.word).toBe('TOO FAST');
    expect(feedbackFor(result('notNow'))?.word).toBe('NOT NOW');
    expect(feedbackFor(result('unavailable'))?.word).toBe('N/A');
    expect(feedbackFor(result('failed'))?.word).toBe('FAILED');
    expect(feedbackFor(result('off'))?.word).toBe('NOT SENT');
  });

  it('shows nothing for a tap that was ignored', () => {
    expect(feedbackFor(result('busy'))).toBeNull();
  });
});
