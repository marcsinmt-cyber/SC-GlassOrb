// The bridge to the Rust side. Inside the app it uses Tauri commands and events. On a tablet the
// page comes from the app over the home network, and `hub.ts` talks to it. With the development
// server (screenshots) it shows a fixture: `?fixture=<name>` loads `ui/fixtures/<name>.json`;
// without it the panel shows the idle state. `?tablet` shows the panel of a tablet there,
// `?tablet=start` and `?tablet=pair` the pages before it.

import * as hub from './hub';
import type { Alert, AlertSound } from './alerts';
import { IDLE } from './idle';
import type { AppInfo, ControlId, LinkState, Outcome, Settings, Tablets, TapResult } from './types';

const inTauri = '__TAURI_INTERNALS__' in window;
const viaHub = !inTauri && import.meta.env.PROD;

/** The panel runs on a tablet, not on the PC. */
export const onTablet = viaHub || (!inTauri && new URLSearchParams(location.search).has('tablet'));

/**
 * Connects a tablet with the PC. `onPairing` hears whether it is paired, now and whenever that
 * changes. Returns whether the panel waits for the START key first.
 */
export function startTablet(onPairing: (pairing: hub.Pairing) => void): boolean {
  if (viaHub) {
    void hub.start(onPairing);
    return true;
  }
  const page = new URLSearchParams(location.search).get('tablet');
  onPairing(page === 'pair' ? { paired: false, reason: '' } : { paired: true, me: { name: 'iPad', controls: true } });
  return page === 'start';
}

async function invoke<T>(command: string, args?: Record<string, unknown>): Promise<T> {
  const api = await import('@tauri-apps/api/core');
  return api.invoke<T>(command, args);
}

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
  if (viaHub) return hub.watchState(onState);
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
  if (viaHub) return hub.tap(control, confirmed);
  const taps = await fixture<Partial<Record<ControlId, Outcome>>>({}, 'taps');
  return { control, outcome: taps[control] ?? 'sent', requested: false, message: 'browser preview, nothing sent' };
}

/** Closes an alert on every panel until its cause was gone once. */
export async function dismissAlert(id: string): Promise<void> {
  if (inTauri) await invoke('dismiss_alert', { id });
  if (viaHub) await hub.dismiss(id);
}

export const DEFAULT_SETTINGS: Settings = {
  source: 'demo',
  port: 2942,
  replayPath: null,
  replayRepeat: true,
  alwaysOnTop: true,
  showPanel: true,
  screen: null,
  sendActions: true,
  theme: 'auto',
  topBar: [],
  hyperspace: true,
  autoPage: true,
  autoPageOff: [],
  alertSound: true,
  alertVolume: 80,
  alertVoice: 'nova',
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
  if (viaHub) return hub.watchSettings((part) => onSettings({ ...DEFAULT_SETTINGS, ...part }));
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
  if (viaHub) return { ...BROWSER_INFO, ...hub.version() };
  return inTauri ? invoke<AppInfo>('get_info') : fixture(BROWSER_INFO, 'info');
}

/**
 * Saves the settings and applies them (data source, screen, always on top). A tablet keeps its own
 * choice of the few settings it can change; the PC's stay as they are.
 */
export async function applySettings(settings: Settings): Promise<void> {
  if (viaHub) hub.keepOwn(settings);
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

/** A rule as it would show and sound, for the TEST key. */
export interface AlertTest {
  alert: Alert | null;
  sound: AlertSound | null;
  /** Just chosen on the SETUP page: the panel may hear of it a moment later. */
  voice: string;
}

/** Shows and plays a rule once (SETUP page). Nothing is sent: the panel keeps the test to itself. */
export function testAlert(test: AlertTest): void {
  window.dispatchEvent(new CustomEvent<AlertTest>('alert-test', { detail: test }));
}

/** Ends the app (panel, settings window and tray icon). */
export async function quitApp(): Promise<void> {
  if (inTauri) await invoke('quit');
}

export const NO_TABLETS: Tablets = { on: false, address: null, moreAddresses: false, error: null, offer: null, devices: [] };

/** The tablet connection as the PC shows it. */
export async function getTablets(): Promise<Tablets> {
  return inTauri ? invoke<Tablets>('get_tablets') : fixture(NO_TABLETS, 'tablets');
}

export async function setTabletsOn(on: boolean): Promise<void> {
  if (inTauri) await invoke('set_tablets_on', { on });
}

/** Opens a pairing for one tablet: a new QR code. */
export async function offerTablet(): Promise<void> {
  if (inTauri) await invoke('offer_tablet');
}

export async function closeTabletOffer(): Promise<void> {
  if (inTauri) await invoke('close_tablet_offer');
}

/** Shows the next address of this PC in the QR code (several network cards). */
export async function nextTabletAddress(): Promise<void> {
  if (inTauri) await invoke('next_tablet_address');
}

export async function setTabletControls(id: string, controls: boolean): Promise<void> {
  if (inTauri) await invoke('set_tablet_controls', { id, controls });
}

export async function removeTablet(id: string): Promise<void> {
  if (inTauri) await invoke('remove_tablet', { id });
}
