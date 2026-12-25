// The performance values of the top bar (Martin, 2026-12-25): server FPS, FPS, ping, video memory
// and the shard. Each one is switched on by itself in the settings; all are off by default.
// The game sends them only with "Game Telemetry Debug Info" on, and refreshes them once a second.
import { DASH, fixed, whole, type Shown } from './format';
import type { Perf, TopValue } from './types';

export interface TopItem {
  id: TopValue;
  /** Above the value in the top bar. */
  label: string;
  /** On the SETUP page and in the settings window. */
  name: string;
  /** What it is, on the SETUP page. */
  what: string;
}

/** In the order of the top bar. The shard is not a number: it stands below the connection state. */
export const TOP_ITEMS: TopItem[] = [
  { id: 'serverFps', label: 'SRV FPS', name: 'SERVER FPS', what: 'Frames per second of the game server' },
  { id: 'fps', label: 'FPS', name: 'FPS', what: 'Frames per second on your PC' },
  { id: 'ping', label: 'PING', name: 'PING', what: 'Time to the game server and back' },
  { id: 'vram', label: 'VRAM', name: 'VRAM', what: 'Video memory in use' },
  { id: 'shard', label: 'SHARD', name: 'SHARD', what: 'Shown below the connection state' },
];

/** One value as shown. A value the game does not send is a dash. */
export function topValue(id: TopValue, perf: Perf): Shown {
  switch (id) {
    case 'serverFps':
      return whole(perf.serverFps);
    case 'fps':
      return whole(perf.fps);
    case 'ping':
      return perf.pingMs !== null && perf.pingMs >= 999.5 ? fixed(perf.pingMs / 1000, 1, 's') : whole(perf.pingMs, 'ms');
    case 'vram':
      // The game sends MiB.
      return fixed(perf.vramMb === null ? null : perf.vramMb / 1024, 1, 'GB');
    case 'shard':
      return { text: perf.shard ?? DASH, unit: '' };
  }
}

/**
 * The shard for the top bar. The game sends names like `pub_euw1b_13459838_190` (Martin's test,
 * 2026-12-25), which fit whole. Of a longer one the end is shown, because shards differ there.
 */
export function shardText(shard: string | null): string {
  if (shard === null) return DASH;
  return shard.length <= 24 ? shard : `…${shard.slice(-23)}`;
}

/** The numbers the settings ask for, in the order of the top bar. */
export function topNumbers(chosen: TopValue[], perf: Perf): { id: TopValue; label: string; value: Shown }[] {
  return TOP_ITEMS.filter(({ id }) => id !== 'shard' && chosen.includes(id)).map(({ id, label }) => ({
    id,
    label,
    value: topValue(id, perf),
  }));
}

/** Switches one value on or off. Ids of a newer version stay in the list. */
export function toggled(chosen: TopValue[], id: TopValue): TopValue[] {
  return chosen.includes(id) ? chosen.filter((other) => other !== id) : [...chosen, id];
}
