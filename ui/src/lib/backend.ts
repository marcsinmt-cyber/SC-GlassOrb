// The bridge to the Rust side. Inside the app it uses Tauri commands and events. In a plain
// browser (development and screenshots) it shows a fixture: `?fixture=<name>` loads
// `ui/fixtures/<name>.json` (development server only); without it the panel shows the idle state.

import type { AppInfo, ControlId, LinkState, Outcome, Settings, Tablets, TapResult } from './types';

const inTauri = '__TAURI_INTERNALS__' in window;

async function invoke<T>(command: string, args?: Record<string, unknown>): Promise<T> {
  const api = await import('@tauri-apps/api/core');
  return api.invoke<T>(command, args);
}

const EMPTY_LAMPS = ['PWR', 'WPN', 'THR', 'SHLD', 'COOL', 'QDRV', 'RADR', 'PROX', 'HIT', 'MISL'].map((code) => ({
  code,
  level: 'none' as const,
  flashing: false,
}));

/** The state before anything is known: no connection, no data. */
export const IDLE: LinkState = {
  conn: { state: 'idle', source: null, rateHz: null, silentSecs: null, detail: '' },
  panel: {
    ship: null,
    crew: { role: null, locomotion: null, location: null },
    place: { path: [], jurisdiction: null, armistice: null },
    controls: {
      gear: null, vtol: null, lights: null, coupled: null, gSafe: null, esp: null, speedLimiter: null,
      gravityComp: null, proxAssist: null, power: null, engines: null, shields: null, weapons: null,
      gimbals: null, pip: null, stagger: null, navMode: null, scmMode: null, quantumNav: null,
      starmap: null, atcRequest: null, loadingArea: null, dockingRequest: null, doors: null, doorLock: null,
      miningMode: null, scanMode: null, salvageMode: null, seatPress: null, playerPress: null,
    },
    flight: {
      speed: null, masterMode: null, modeReady: false, gForce: null, verticalSpeed: null, heading: null,
      altitude: null, radarAltitude: null, atmosphere: null, boost: null, hydrogen: null, quantumFuel: null,
      landed: null,
    },
    shields: { powered: false, level: null, faces: [] },
    hull: null,
    quantum: { state: null, spool: null, calibration: null, destination: null, etaSeconds: null, distanceM: null, progress: null },
    defence: { decoy: null, noise: null },
    lamps: EMPTY_LAMPS,
    player: { name: null, vitals: null, environment: null, balance: null, crimeStat: null, contract: null },
    perf: { serverFps: null, fps: null, pingMs: null, vramMb: null, shard: null },
  },
  actions: { status: 'idle', tappable: [] },
  situations: [],
};

// Development only: sample states under `ui/fixtures` (and, never committed, `ui/fixtures/private`).
const FIXTURES = import.meta.env.DEV ? import.meta.glob('../../fixtures/**/*.json') : {};

async function fixture<T>(fallback: T, key: string): Promise<T> {
  const name = new URLSearchParams(location.search).get('fixture');
  const load = name ? FIXTURES[`../../fixtures/${name}.json`] : undefined;
  if (!load) return fallback;
  const data = (await load()) as { default: Record<string, unknown> };
  return (data.default[key] ?? fallback) as T;
}

/** Calls `onState` with the current state and then with every change. Returns a stop function. */
export async function watchState(onState: (state: LinkState) => void): Promise<() => void> {
  if (!inTauri) {
    onState(await fixture(IDLE, 'state'));
    return () => {};
  }
  const { listen } = await import('@tauri-apps/api/event');
  const stop = await listen<LinkState>('link-state', (event) => onState(event.payload));
  onState(await invoke<LinkState>('get_state'));
  return stop;
}

/**
 * A tap on a control: asks the app to send its action, once. Call this only from a tap handler.
 * `confirmed`: the player held the tile until its confirm time was up (actions that cannot be
 * taken back; the app sends those only then).
 * In a plain browser nothing is sent; the fixture can name an answer per control (`taps`).
 */
export async function tapControl(control: ControlId, confirmed = false): Promise<TapResult> {
  if (inTauri) return invoke<TapResult>('tap_control', { control, confirmed });
  const taps = await fixture<Partial<Record<ControlId, Outcome>>>({}, 'taps');
  return { control, outcome: taps[control] ?? 'sent', requested: false, message: 'browser preview, nothing sent' };
}

export const DEFAULT_SETTINGS: Settings = {
  source: 'demo',
  port: 2942,
  replayPath: null,
  replayRepeat: true,
  alwaysOnTop: true,
  screen: null,
  sendActions: true,
  theme: 'auto',
  topBar: [],
  hyperspace: true,
  autoPage: true,
  autoPageOff: [],
};

const BROWSER_INFO: AppInfo = {
  version: null,
  commit: 'browser',
  buildDate: '',
  sdk: '',
  hasPassphrase: false,
  panelVisible: true,
  screens: [],
  replay: null,
  replayError: null,
};

/**
 * Calls `onSettings` with the settings and again whenever they, the stored passphrase or the
 * recording change, in whichever window. The caller reads `getInfo` again if it shows those.
 */
export async function watchSettings(onSettings: (settings: Settings) => void): Promise<() => void> {
  if (!inTauri) {
    onSettings({ ...DEFAULT_SETTINGS, ...(await fixture<Partial<Settings>>({}, 'settings')) });
    return () => {};
  }
  const { listen } = await import('@tauri-apps/api/event');
  const stop = await listen<Settings>('settings', (event) => onSettings(event.payload));
  onSettings(await invoke<Settings>('get_settings'));
  return stop;
}

export async function getInfo(): Promise<AppInfo> {
  return inTauri ? invoke<AppInfo>('get_info') : fixture(BROWSER_INFO, 'info');
}

/** Saves the settings and applies them (data source, screen, always on top). */
export async function applySettings(settings: Settings): Promise<void> {
  if (inTauri) await invoke('apply_settings', { settings });
}

/** Connects again with the current settings. */
export async function reconnect(): Promise<void> {
  if (inTauri) await invoke('reconnect');
}

/** Takes the passphrase from the clipboard into the Windows Credential Manager. */
export async function pastePassphrase(): Promise<void> {
  if (inTauri) await invoke('paste_passphrase');
}

export async function setPassphrase(passphrase: string): Promise<void> {
  if (inTauri) await invoke('set_passphrase', { passphrase });
}

export async function clearPassphrase(): Promise<void> {
  if (inTauri) await invoke('clear_passphrase');
}

/** Opens the file dialog for a recording. Returns the chosen path or null. */
export async function pickRecording(): Promise<string | null> {
  if (!inTauri) return null;
  const { open } = await import('@tauri-apps/plugin-dialog');
  const picked = await open({
    multiple: false,
    directory: false,
    title: 'Choose a recorded flight',
    filters: [{ name: 'Telemetry recording', extensions: ['sctcap'] }],
  });
  return typeof picked === 'string' ? picked : null;
}

export async function setPanelVisible(visible: boolean): Promise<void> {
  if (inTauri) await invoke('set_panel_visible', { visible });
}

/** Opens the settings window (SETUP page of the panel). */
export async function openSettings(): Promise<void> {
  if (inTauri) await invoke('open_settings');
}

/** Ends the app (panel, settings window and tray icon). */
export async function quitApp(): Promise<void> {
  if (inTauri) await invoke('quit');
}

const NO_TABLETS: Tablets = { on: false, address: null, offer: null, devices: [] };

/** The tablet connection. Preview only: the hub's part is not built yet. */
export async function getTablets(): Promise<Tablets> {
  return inTauri ? NO_TABLETS : fixture(NO_TABLETS, 'tablets');
}
