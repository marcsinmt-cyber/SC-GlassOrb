// Number formatting for the panel. No value is ever invented: null is the dash.

export const DASH = '—';

export interface Shown {
  text: string;
  unit: string;
}

const NONE: Shown = { text: DASH, unit: '' };

/** A whole number with thousands separators, for example 2,340. */
export function whole(value: number | null, unit = ''): Shown {
  if (value === null || !Number.isFinite(value)) return NONE;
  return { text: Math.round(value).toLocaleString('en-US'), unit };
}

export function fixed(value: number | null, digits: number, unit = ''): Shown {
  if (value === null || !Number.isFinite(value)) return NONE;
  return { text: value.toFixed(digits), unit };
}

/** Vertical speed: a sign for climb and descent, plain 0 around zero. */
export function signed(value: number | null, unit = ''): Shown {
  if (value === null || !Number.isFinite(value)) return NONE;
  const rounded = Math.round(value);
  if (rounded === 0) return { text: '0', unit };
  return { text: (rounded > 0 ? '+' : '−') + Math.abs(rounded).toLocaleString('en-US'), unit };
}

/** A fraction from 0 to 1 as whole percent, or null. */
export function percent(fraction: number | null): number | null {
  if (fraction === null || !Number.isFinite(fraction)) return null;
  return Math.round(Math.min(1, Math.max(0, fraction)) * 100);
}

/** Fuel thresholds as in the SDK field catalog: warning at 50 %, danger at 20 %. */
export function fuelTone(pct: number | null): '' | 'warn' | 'crit' {
  return pct === null ? '' : pct <= 20 ? 'crit' : pct <= 50 ? 'warn' : '';
}

/** Metres in the units of the in-game HUD: m, km, Mm, Gm. */
export function distance(metres: number | null): Shown {
  if (metres === null || !Number.isFinite(metres)) return NONE;
  const m = Math.max(0, metres);
  if (m < 1e3) return { text: m.toFixed(0), unit: 'm' };
  if (m < 1e6) return { text: (m / 1e3).toFixed(1), unit: 'km' };
  if (m < 1e9) return { text: (m / 1e6).toFixed(2), unit: 'Mm' };
  return { text: (m / 1e9).toFixed(2), unit: 'Gm' };
}

/** Seconds as m:ss, rounded up, or h:mm:ss from an hour. */
export function duration(seconds: number | null): string {
  if (seconds === null || !Number.isFinite(seconds)) return DASH;
  const s = Math.max(0, Math.ceil(seconds));
  const two = (n: number) => String(n).padStart(2, '0');
  if (s >= 3600) return `${Math.floor(s / 3600)}:${two(Math.floor((s % 3600) / 60))}:${two(s % 60)}`;
  return `${Math.floor(s / 60)}:${two(s % 60)}`;
}

/** Degrees as the HUD shows a heading, for example 247°. */
export function degrees(value: number | null): Shown {
  if (value === null || !Number.isFinite(value)) return NONE;
  return { text: `${((Math.round(value) % 360) + 360) % 360}°`, unit: '' };
}

/**
 * The location path, outermost first, joined with ›. When it is longer than `max` characters the
 * outer names give way first, because the innermost one says where the player is.
 */
export function placePath(path: string[], max = 44): string {
  if (path.length === 0) return DASH;
  const join = (names: string[]) => names.join(' › ');
  for (let first = 0; first < path.length - 1; first++) {
    const text = join(path.slice(first));
    if (text.length <= max) return first === 0 ? text : `… › ${text}`;
  }
  return path.length > 1 ? `… › ${path[path.length - 1]}` : path[0];
}

export type QuantumTone = 'ok' | 'accent' | 'warn' | 'dim';

export type QuantumPhase =
  | 'none' | 'off' | 'spooling' | 'noTarget' | 'calibrating' | 'ready' | 'aligning' | 'travelling' | 'cooldown';

/** The chip of the quantum panel and whether ENGAGE is ready. */
export function quantumStatus(q: {
  state: string | null;
  spool: number | null;
  calibration: number | null;
}): { text: string; tone: QuantumTone; ready: boolean; phase: QuantumPhase } {
  const spool = q.spool ?? 0;
  const calibration = q.calibration ?? 0;
  if (q.state === null) return { text: DASH, tone: 'dim', ready: false, phase: 'none' };
  if (q.state === 'TRAVELING') return { text: 'TRAVELLING', tone: 'accent', ready: false, phase: 'travelling' };
  if (q.state === 'ALIGNING') return { text: 'ALIGNING', tone: 'accent', ready: false, phase: 'aligning' };
  if (q.state === 'COOLDOWN') return { text: 'COOLDOWN', tone: 'warn', ready: false, phase: 'cooldown' };
  if (q.state === 'OFF') return { text: 'DRIVE OFF', tone: 'dim', ready: false, phase: 'off' };
  if (spool < 1) return { text: `SPOOLING ${percent(spool)} %`, tone: 'dim', ready: false, phase: 'spooling' };
  if (calibration >= 1) return { text: 'CALIBRATED', tone: 'ok', ready: true, phase: 'ready' };
  if (calibration > 0) {
    return { text: `CALIBRATING ${percent(calibration)} %`, tone: 'dim', ready: false, phase: 'calibrating' };
  }
  return { text: 'NO TARGET', tone: 'dim', ready: false, phase: 'noTarget' };
}

/**
 * The line under the large ENGAGE button of the Quantum page. The recording shows the drive
 * calibrating in the IDLE state, often while it still spools, so the calibration is named first.
 */
export function engageHint(q: { state: string | null; spool: number | null; calibration: number | null }): string {
  const { phase } = quantumStatus(q);
  const calibration = percent(q.calibration) ?? 0;
  switch (phase) {
    case 'none':
      return DASH;
    case 'ready':
      return 'Calibrated · ready to engage';
    case 'aligning':
      return 'Aligning to the target';
    case 'travelling':
      return 'In quantum travel';
    case 'cooldown':
      return 'Drive cooling down';
    case 'off':
      return 'Drive is off';
    case 'spooling':
      return calibration > 0
        ? `Waiting for calibration · ${calibration} %`
        : `Waiting for spool · ${percent(q.spool) ?? 0} %`;
    case 'calibrating':
      return `Waiting for calibration · ${calibration} %`;
    case 'noTarget':
      return 'Waiting for calibration · no target';
  }
}

/** Recording length for the settings window, for example "18 min". */
export function minutes(seconds: number): string {
  return seconds < 90 ? `${seconds} s` : `${Math.round(seconds / 60)} min`;
}

/** "Version 0.1.0" (short "v0.1.0") in a release build, "dev build" in any other build (scope R4). */
export function versionLabel(version: string | null | undefined, short = false): string {
  if (!version) return 'dev build';
  return short ? `v${version}` : `Version ${version}`;
}

/**
 * The location as the On foot page lists it. The API names the levels "system, planet, moon, then
 * the local location", outermost first. The recorded flight had the system twice
 * ("Stanton System › Stanton › microTech"); the second one is left out. Moons and local places
 * share the PLACE line, since the data does not say which level an entry is.
 */
export function locationLines(path: string[]): { system: string; body: string; place: string } {
  const names = [...path];
  if (names.length > 1 && names[0] === `${names[1]} System`) names.splice(1, 1);
  return {
    system: names[0] ?? DASH,
    body: names[1] ?? DASH,
    place: names.length > 2 ? names.slice(2).join(' · ') : DASH,
  };
}

/** Intoxication as the game grades it (0 to 3). */
export function intoxication(level: number | null): string {
  if (level === null) return DASH;
  return ['SOBER', 'MILD', 'INTOXICATED', 'OVERDOSED'][level] ?? DASH;
}

/** A temperature in whole degrees with a real minus sign, for example −12. */
export function temperature(celsius: number | null, digits = 0): Shown {
  if (celsius === null || !Number.isFinite(celsius)) return NONE;
  const text = celsius.toFixed(digits);
  return { text: text.startsWith('-') && Number(text) !== 0 ? `−${text.slice(1)}` : text.replace('-', ''), unit: '°C' };
}
