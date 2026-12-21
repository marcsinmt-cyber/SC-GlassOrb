import { describe, expect, it } from 'vitest';
import {
  DASH, degrees, distance, duration, engageHint, fixed, intoxication, locationLines, minutes, percent, placePath,
  quantumStatus, signed, temperature, versionLabel, whole,
} from './format';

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
    expect(q('IDLE', 1, 1)).toEqual({ text: 'CALIBRATED', tone: 'ok', ready: true, phase: 'ready' });
    expect(q('IDLE', 1, 0.31).text).toBe('CALIBRATING 31 %');
    expect(q('IDLE', 0.5, 1).ready).toBe(false);
    expect(q('IDLE', 1, 0).text).toBe('NO TARGET');
    expect(q('TRAVELING', 1, 1).ready).toBe(false);
    expect(q('COOLDOWN', 1, 0).tone).toBe('warn');
    expect(q(null, 0, 0).text).toBe(DASH);
  });
});

describe('engage hint', () => {
  const hint = (state: string | null, spool: number, calibration: number) => engageHint({ state, spool, calibration });
  it('says what ENGAGE waits for', () => {
    expect(hint('IDLE', 1, 0.62)).toBe('Waiting for calibration · 62 %');
    // Recording: calibration starts while the drive still spools.
    expect(hint('IDLE', 0.4, 0.3)).toBe('Waiting for calibration · 30 %');
    expect(hint('IDLE', 0.4, 0)).toBe('Waiting for spool · 40 %');
    expect(hint('IDLE', 1, 0)).toBe('Waiting for calibration · no target');
    expect(hint('IDLE', 1, 1)).toBe('Calibrated · ready to engage');
    expect(hint('TRAVELING', 1, 1)).toBe('In quantum travel');
    expect(hint(null, 0, 0)).toBe(DASH);
  });
});

describe('heading in degrees', () => {
  it('wraps at 360 and shows a dash for no data', () => {
    expect(degrees(247.4).text).toBe('247°');
    expect(degrees(359.7).text).toBe('0°');
    expect(degrees(null).text).toBe(DASH);
  });
});

describe('place path', () => {
  it('keeps the innermost name when the path is long', () => {
    expect(placePath([])).toBe(DASH);
    expect(placePath(['Stanton System', 'Stanton', 'microTech'])).toBe('Stanton System › Stanton › microTech');
    expect(placePath(['Stanton System', 'Stanton', 'Mining Base #AL5-XPD'])).toBe('… › Stanton › Mining Base #AL5-XPD');
    expect(placePath(['A very long system name', 'An even longer name of a station somewhere'], 20)).toBe(
      '… › An even longer name of a station somewhere',
    );
    expect(placePath(['Stanton System'])).toBe('Stanton System');
  });
});

describe('minutes', () => {
  it('names short and long recordings', () => {
    expect(minutes(60)).toBe('60 s');
    expect(minutes(1091)).toBe('18 min');
  });
});

describe('versionLabel', () => {
  it('shows a version only in a release build', () => {
    expect(versionLabel('0.1.0')).toBe('Version 0.1.0');
    expect(versionLabel('0.1.0', true)).toBe('v0.1.0');
    expect(versionLabel(null)).toBe('dev build');
    expect(versionLabel(undefined, true)).toBe('dev build');
  });
});

describe('locationLines', () => {
  it('lists system, body and the places below', () => {
    expect(locationLines(['Stanton', 'Crusader', 'Orison', 'Providence Platform'])).toEqual({
      system: 'Stanton',
      body: 'Crusader',
      place: 'Orison · Providence Platform',
    });
  });
  it('leaves out the system named twice, as in the recording', () => {
    expect(locationLines(['Stanton System', 'Stanton', 'microTech'])).toEqual({
      system: 'Stanton System',
      body: 'microTech',
      place: DASH,
    });
  });
  it('shows dashes while the location is unknown', () => {
    expect(locationLines([])).toEqual({ system: DASH, body: DASH, place: DASH });
  });
});

describe('vitals', () => {
  it('names the intoxication levels', () => {
    expect([0, 1, 2, 3, 7, null].map(intoxication)).toEqual(['SOBER', 'MILD', 'INTOXICATED', 'OVERDOSED', DASH, DASH]);
  });
  it('writes temperatures with a real minus sign and no minus zero', () => {
    expect(temperature(-12.3)).toEqual({ text: '−12', unit: '°C' });
    expect(temperature(-0.2)).toEqual({ text: '0', unit: '°C' });
    expect(temperature(37, 1)).toEqual({ text: '37.0', unit: '°C' });
    expect(temperature(null)).toEqual({ text: DASH, unit: '' });
  });
});
