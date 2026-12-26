import { describe, expect, it } from 'vitest';
import { JumpSpeed } from './jumpSpeed';

/** A jump of 20 s over 24 Gm that starts slowly, is fast in the middle and brakes, at 10 frames per second. */
const distance = (t: number) => {
  const x = t / 20;
  return 24e9 * (1 - x * x * (3 - 2 * x));
};
function pace(until: number, from = 0): number {
  const speed = new JumpSpeed();
  let value = 0;
  for (let i = from * 10; i <= until * 10; i++) value = speed.observe(100 + i / 10, distance(i / 10), 20 - i / 10);
  return value;
}

describe('pace of a quantum jump', () => {
  it('is slow at the start, full in the middle and slow again at the end', () => {
    expect(pace(1)).toBeLessThan(0.3);
    expect(pace(10)).toBeGreaterThan(0.95);
    expect(pace(19)).toBeLessThan(0.35);
  });

  it('also works when the app joins during the jump', () => {
    expect(pace(10, 8)).toBeGreaterThan(0.95);
  });

  it('keeps the pace when the game clears the distance early, and starts anew for the next jump', () => {
    const speed = new JumpSpeed();
    speed.observe(0, 10e9, 10);
    const before = speed.observe(1, 9e9, 9);
    expect(before).toBe(1);
    expect(speed.observe(1.1, null, null)).toBe(1);
    speed.reset();
    expect(speed.observe(50, 5e9, 60)).toBe(0);
  });

  it('never divides by zero: a ship that does not move is slow', () => {
    const speed = new JumpSpeed();
    speed.observe(0, 0, 0);
    expect(speed.observe(1, 0, 0)).toBe(0);
  });
});
