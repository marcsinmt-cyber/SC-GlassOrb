import { describe, expect, it } from 'vitest';
import { DASH, distance, duration, fixed, minutes, percent, quantumStatus, signed, whole } from './format';

describe('numbers', () => {
  it('shows a dash for no data, never zero', () => {
    expect(whole(null).text).toBe(DASH);
    expect(fixed(null, 1).text).toBe(DASH);
    expect(signed(null).text).toBe(DASH);
    expect(distance(null).text).toBe(DASH);
    expect(duration(null)).toBe(DASH);
    expect(percent(null)).toBeNull();
    expect(whole(Number.NaN).text).toBe(DASH);
  });

  it('groups thousands', () => {
    expect(whole(2340.4, 'm')).toEqual({ text: '2,340', unit: 'm' });
    expect(whole(874.9).text).toBe('875');
  });

  it('signs the vertical speed', () => {
    expect(signed(12.2).text).toBe('+12');
    expect(signed(-146).text).toBe('−146');
    expect(signed(0.3).text).toBe('0');
    expect(signed(-0.3).text).toBe('0');
  });

  it('clamps percent', () => {
    expect(percent(0.982)).toBe(98);
    expect(percent(1.2)).toBe(100);
    expect(percent(-0.1)).toBe(0);
  });
});

describe('distance', () => {
  it('uses the units of the HUD', () => {
    expect(distance(1330)).toEqual({ text: '1.3', unit: 'km' });
    expect(distance(3099324.8)).toEqual({ text: '3.10', unit: 'Mm' });
    expect(distance(463e6)).toEqual({ text: '463.00', unit: 'Mm' });
    expect(distance(24.6e9)).toEqual({ text: '24.60', unit: 'Gm' });
    expect(distance(420)).toEqual({ text: '420', unit: 'm' });
  });
});

describe('duration', () => {
  it('rounds up and pads', () => {
    expect(duration(26.18)).toBe('0:27');
    expect(duration(402)).toBe('6:42');
    expect(duration(3725)).toBe('1:02:05');
    expect(duration(-3)).toBe('0:00');
  });
});

describe('quantum status', () => {
  const q = (state: string | null, spool: number, calibration: number) => quantumStatus({ state, spool, calibration });
  it('is ready only when spooled and calibrated', () => {
    expect(q('IDLE', 1, 1)).toEqual({ text: 'CALIBRATED', tone: 'ok', ready: true });
    expect(q('IDLE', 1, 0.31).text).toBe('CALIBRATING 31 %');
    expect(q('IDLE', 0.5, 1).ready).toBe(false);
    expect(q('IDLE', 1, 0).text).toBe('NO TARGET');
    expect(q('TRAVELING', 1, 1).ready).toBe(false);
    expect(q('COOLDOWN', 1, 0).tone).toBe('warn');
    expect(q(null, 0, 0).text).toBe(DASH);
  });
});

describe('minutes', () => {
  it('names short and long recordings', () => {
    expect(minutes(60)).toBe('60 s');
    expect(minutes(1091)).toBe('18 min');
  });
});
