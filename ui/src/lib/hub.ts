// The panel on a tablet: the connection to the app on the PC over the home network
// (`crates/hub-server`, docs/concept/tablet.md). The state arrives as server-sent events, a tap goes
// out as one request and is never repeated. The tablet's key is a cookie this code never sees.
import { IDLE } from './idle';
import type { AppInfo, ControlId, LinkState, Settings, TapResult } from './types';

/** What the tablet follows from the PC's settings, and the build of the app there. */
type FromPc = Pick<Settings, 'theme' | 'topBar' | 'hyperspace' | 'autoPage' | 'autoPageOff' | 'alertSound' | 'alertVolume' | 'alertVoice'> & Pick<AppInfo, 'version' | 'commit'>;
/** What the tablet decides for itself. */
type Own = Partial<Pick<Settings, 'hyperspace' | 'autoPage' | 'alertSound' | 'alertVolume'>>;

/** What the PC says about this tablet. */
export interface Me {
  name: string;
  controls: boolean;
}

/** `paired`: this tablet has a valid key. The reason is for the player. */
export type Pairing = { paired: true; me: Me } | { paired: false; reason: string };

/** The PC sends something at least every 2 s. */
const SILENCE_MS = 6000;
const RETRY_MS = 1500;
const TAP_TIMEOUT_MS = 4000;
const STORE = 'glassorb.own';

let last: LinkState = IDLE;
let fromPc: FromPc | null = null;
let own: Own = readOwn();
let source: EventSource | null = null;
let heard = 0;
let retry: ReturnType<typeof setTimeout> | undefined;

const stateListeners = new Set<(state: LinkState) => void>();
const settingsListeners = new Set<(settings: Partial<Settings>) => void>();
let onPairing: (pairing: Pairing) => void = () => {};

function readOwn(): Own {
  try {
    return JSON.parse(localStorage.getItem(STORE) ?? '{}') as Own;
  } catch {
    return {};
  }
}

function show(state: LinkState) {
  last = state;
  for (const listener of stateListeners) listener(state);
}
function followSettings() {
  if (fromPc === null) return;
  const { version: _, commit: __, ...panel } = fromPc;
  for (const listener of settingsListeners) listener({ ...panel, ...own });
}

async function post(path: string, body: unknown): Promise<Response> {
  return fetch(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(TAP_TIMEOUT_MS),
  });
}

// ---------------------------------------------------------------- pairing

/** iPads call themselves a Mac; only the touch points tell them apart. */
export function deviceName(agent: string, touchPoints: number): string {
  if (/iPad/.test(agent) || (/Macintosh/.test(agent) && touchPoints > 1)) return 'iPad';
  if (/iPhone/.test(agent)) return 'iPhone';
  return /Android/.test(agent) ? 'Android tablet' : 'Browser';
}

/** Why pairing did not work, for the player. */
export function pairProblem(error: string | undefined): string {
  switch (error) {
    case 'wrong':
      return 'That is not the code on the PC. Try again.';
    case 'expired':
      return 'The code is no longer valid. Take a new one on the PC.';
    default:
      return 'The PC could not pair this tablet. Try again.';
  }
}

/** Pairs with the secret of the QR code or the six digits. Returns the problem, or null when it worked. */
export async function pair(proof: { secret: string } | { code: string }): Promise<string | null> {
  try {
    const answer = await post('/api/pair', { ...proof, name: deviceName(navigator.userAgent, navigator.maxTouchPoints) });
    if (answer.ok) {
      const me = (await answer.json()) as Me;
      onPairing({ paired: true, me });
      connect();
      return null;
    }
    const { error } = (await answer.json().catch(() => ({}))) as { error?: string };
    return pairProblem(error);
  } catch {
    return 'The PC does not answer. Is SC GlassOrb running there, and is this tablet in the same Wi-Fi?';
  }
}

/** Starts the connection: with the secret of the QR code in the address, or with the stored key. */
export async function start(tellPairing: (pairing: Pairing) => void): Promise<void> {
  onPairing = tellPairing;
  // Asleep, the browser stops everything; awake again, the connection may be long gone.
  document.addEventListener('visibilitychange', () => {
    if (!document.hidden && source !== null && performance.now() - heard > SILENCE_MS) connect();
  });
  const secret = location.hash.slice(1);
  if (secret) {
    // Out of the address, so that a page added to the home screen does not keep a used code.
    history.replaceState(null, '', location.pathname);
    const problem = await pair({ secret });
    if (problem === null) return;
    // Scanned again by a tablet that is already paired: its key still works.
    if (!(await check())) onPairing({ paired: false, reason: problem });
    return;
  }
  await check();
}

/** Asks the PC whether this tablet is paired, and connects if so. */
async function check(): Promise<boolean> {
  try {
    const answer = await fetch('/api/me', { signal: AbortSignal.timeout(TAP_TIMEOUT_MS) });
    if (answer.status === 401) {
      onPairing({ paired: false, reason: '' });
      return false;
    }
    if (answer.ok) onPairing({ paired: true, me: (await answer.json()) as Me });
  } catch {
    // No answer: the connection below keeps trying.
  }
  connect();
  return true;
}

// ---------------------------------------------------------------- connection

function connect() {
  clearTimeout(retry);
  source?.close();
  const stream = new EventSource('/api/stream');
  source = stream;
  heard = performance.now();
  const on = (type: string, handle: (data: string) => void) =>
    stream.addEventListener(type, (event) => {
      heard = performance.now();
      handle((event as MessageEvent<string>).data);
    });
  on('ping', () => {});
  on('state', (data) => show(JSON.parse(data) as LinkState));
  on('settings', (data) => {
    const { panel, ...me } = JSON.parse(data) as Me & { panel: FromPc };
    // Another build of the app runs on the PC now, and it brings its own page.
    if (fromPc !== null && fromPc.commit !== panel.commit) return location.reload();
    fromPc = panel;
    onPairing({ paired: true, me });
    followSettings();
  });
  on('removed', () => unpaired('This tablet was removed on the PC.'));
  // The browser's own retry differs between browsers, so every end is handled here.
  stream.onerror = () => again(stream);
  watch(stream);
}

/** A Wi-Fi that drops out reports nothing: silence means the connection is lost. */
function watch(stream: EventSource) {
  const timer = setInterval(() => {
    if (source !== stream) clearInterval(timer);
    else if (performance.now() - heard > SILENCE_MS) again(stream);
  }, 1000);
}

function again(stream: EventSource) {
  if (source !== stream) return;
  stream.close();
  source = null;
  // Nothing old stays on the panel, and nothing can be tapped.
  show({ ...IDLE, situations: [], conn: { ...IDLE.conn, state: 'lost' } });
  clearTimeout(retry);
  // The answer tells whether the PC is away or the pairing has ended.
  retry = setTimeout(() => void check(), RETRY_MS);
}

function unpaired(reason: string) {
  clearTimeout(retry);
  source?.close();
  source = null;
  show(IDLE);
  onPairing({ paired: false, reason });
}

// ---------------------------------------------------------------- for the panel (backend.ts)

export function watchState(onState: (state: LinkState) => void): () => void {
  stateListeners.add(onState);
  onState(last);
  return () => stateListeners.delete(onState);
}

export function watchSettings(onSettings: (settings: Partial<Settings>) => void): () => void {
  settingsListeners.add(onSettings);
  followSettings();
  return () => settingsListeners.delete(onSettings);
}

/** One tap, one request. Without an answer it counts as failed and is not sent again. */
export async function tap(control: ControlId, confirmed: boolean): Promise<TapResult> {
  const answer = await post('/api/tap', { control, confirmed });
  if (answer.status === 401) {
    unpaired('This tablet was removed on the PC.');
    throw new Error('not paired');
  }
  if (!answer.ok) throw new Error(`the PC answered ${answer.status}`);
  return (await answer.json()) as TapResult;
}

/** Closes an alert, here and on the PC. */
export async function dismiss(id: string): Promise<void> {
  await post('/api/dismiss', { id });
}

export function version(): Pick<AppInfo, 'version' | 'commit'> {
  return { version: fromPc?.version ?? null, commit: fromPc?.commit ?? '' };
}

/** Keeps the settings this tablet decides for itself, on this tablet: those that were changed here. */
export function keepOwn(settings: Settings) {
  const before: Partial<Settings> = { ...fromPc, ...own };
  for (const key of ['hyperspace', 'autoPage', 'alertSound', 'alertVolume'] as const) {
    if (settings[key] !== before[key]) own = { ...own, [key]: settings[key] };
  }
  try {
    localStorage.setItem(STORE, JSON.stringify(own));
  } catch {
    // Private browsing: the choice lasts until the page is closed.
  }
  followSettings();
}
