import { describe, expect, it } from 'vitest';
import { deviceName, pairProblem } from './hub';

describe('the name a tablet gets', () => {
  it('knows an iPad that calls itself a Mac', () => {
    const mac = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Safari/605.1.15';
    expect(deviceName(mac, 5)).toBe('iPad');
    expect(deviceName(mac, 0)).toBe('Browser');
  });
  it('knows an iPad that asks for the mobile page, an iPhone and Android', () => {
    expect(deviceName('Mozilla/5.0 (iPad; CPU OS 16_7 like Mac OS X)', 5)).toBe('iPad');
    expect(deviceName('Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X)', 5)).toBe('iPhone');
    expect(deviceName('Mozilla/5.0 (Linux; Android 14; SM-X510)', 5)).toBe('Android tablet');
  });
});

describe('why a pairing did not work', () => {
  it('has a sentence for every answer of the PC', () => {
    expect(pairProblem('wrong')).toContain('not the code');
    expect(pairProblem('expired')).toContain('no longer valid');
    expect(pairProblem(undefined)).toContain('Try again');
  });
});
