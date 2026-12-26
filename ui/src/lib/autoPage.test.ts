import { describe, expect, it } from 'vitest';
import { AFTER_TOUCH_MS, asked, chosen, followed, SITUATIONS, Touch, wantedPage, type PageState } from './autoPage';

const START: PageState = { page: 'flight', wanted: null, held: false };

describe('the wanted page', () => {
  it('is the first situation that is not switched off', () => {
    expect(wantedPage(['landing', 'quantum', 'flight'], [])).toBe('landing');
    expect(wantedPage(['landing', 'quantum', 'flight'], ['landing'])).toBe('quantum');
    expect(wantedPage(['landing', 'quantum', 'flight'], ['landing', 'quantum'])).toBe('flight');
  });

  it('is none without data and when the only situation is switched off', () => {
    expect(wantedPage([], [])).toBeNull();
    expect(wantedPage(['onfoot'], ['onfoot'])).toBeNull();
  });

  it('ignores a name of a newer version', () => {
    expect(wantedPage(['flight'], ['refuelling'])).toBe('flight');
  });

  it('has a switch for every page but FLIGHT', () => {
    expect(SITUATIONS.map(({ id }) => id).sort()).toEqual(['landing', 'mining', 'onfoot', 'quantum', 'salvage']);
  });
});

describe('a page the player chose', () => {
  const landing = followed(asked(START, 'landing'));

  it('stays until the situation changes', () => {
    let state = chosen(landing, 'mining');
    expect(state).toEqual({ page: 'mining', wanted: 'landing', held: true });
    state = asked(state, 'landing');
    expect(state.held).toBe(true);
    state = asked(state, 'flight');
    expect(state).toEqual({ page: 'mining', wanted: 'flight', held: false });
    expect(followed(state).page).toBe('flight');
  });

  it('is not held when it is the wanted one', () => {
    expect(chosen(chosen(landing, 'mining'), 'landing').held).toBe(false);
    expect(asked(chosen(landing, 'flight'), 'flight')).toEqual({ page: 'flight', wanted: 'flight', held: false });
  });

  it('stays while nothing is known, and the hold with it', () => {
    const state = chosen(landing, 'mining');
    expect(asked(state, null)).toBe(state);
    expect(chosen(START, 'mining').held).toBe(false);
  });

  it('gives way to a tap on AUTO', () => {
    expect(followed(chosen(landing, 'mining'))).toEqual({ page: 'landing', wanted: 'landing', held: false });
    expect(followed(START).page).toBe('flight');
  });
});

describe('the finger on the panel', () => {
  it('holds the change back, and a while after it', () => {
    const touch = new Touch();
    expect(touch.wait(0)).toBe(0);
    touch.down(1, 1000);
    touch.down(2, 1100);
    touch.up(1, 1200);
    expect(touch.wait(3000)).toBeGreaterThan(0);
    touch.up(2, 3000);
    expect(touch.wait(3000)).toBe(AFTER_TOUCH_MS);
    expect(touch.wait(3000 + AFTER_TOUCH_MS)).toBe(0);
  });

  it('does not block for ever when its end is never reported', () => {
    const touch = new Touch();
    touch.down(1, 1000);
    expect(touch.wait(4000)).toBeGreaterThan(0);
    expect(touch.wait(6000)).toBe(0);
  });
});
