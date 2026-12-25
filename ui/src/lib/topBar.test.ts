import { describe, expect, it } from 'vitest';
import { shardText, toggled, TOP_ITEMS, topNumbers, topValue } from './topBar';
import type { Perf } from './types';

const PERF: Perf = { serverFps: 28.4, fps: 87.2, pingMs: 24.3, vramMb: 10035, shard: 'EUW 001' };
const NONE: Perf = { serverFps: null, fps: null, pingMs: null, vramMb: null, shard: null };

describe('top bar values', () => {
  it('shows nothing until a value is switched on', () => {
    expect(topNumbers([], PERF)).toEqual([]);
  });

  it('keeps its own order, whatever was switched on first', () => {
    expect(topNumbers(['vram', 'fps', 'shard', 'serverFps'], PERF).map(({ id }) => id)).toEqual(['serverFps', 'fps', 'vram']);
  });

  it('formats each value', () => {
    expect(topValue('serverFps', PERF)).toEqual({ text: '28', unit: '' });
    expect(topValue('ping', PERF)).toEqual({ text: '24', unit: 'ms' });
    expect(topValue('ping', { ...PERF, pingMs: 1240 })).toEqual({ text: '1.2', unit: 's' });
    expect(topValue('vram', PERF)).toEqual({ text: '9.8', unit: 'GB' });
  });

  it('shows a dash for what the game does not send, never zero', () => {
    for (const { id } of TOP_ITEMS) expect(topValue(id, NONE)).toEqual({ text: '—', unit: '' });
  });

  it('shows the whole shard name, and the end of an unusually long one', () => {
    expect(shardText('pub_euw1b_13459838_190')).toBe('pub_euw1b_13459838_190');
    expect(shardText('pub_apse2a_13459838_1190')).toBe('pub_apse2a_13459838_1190');
    expect(shardText('longprefix_pub_euw1b_13459838_190')).toBe('…_pub_euw1b_13459838_190');
    expect(shardText(null)).toBe('—');
  });

  it('switches a value and keeps unknown ones of a newer version', () => {
    const newer = ['fps', 'someday'] as unknown as Parameters<typeof toggled>[0];
    expect(toggled(newer, 'fps')).toEqual(['someday']);
    expect(toggled(newer, 'ping')).toEqual(['fps', 'someday', 'ping']);
  });
});
