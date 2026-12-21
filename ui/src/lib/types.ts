// The state the Rust core sends (crates/hub-core: link.rs and panel.rs). Keep in step with it.

export type ConnState = 'idle' | 'connecting' | 'live' | 'stale' | 'offline' | 'rejected';
export type SourceKind = 'game' | 'demo' | 'replay';

export interface Conn {
  state: ConnState;
  source: SourceKind | null;
  rateHz: number | null;
  silentSecs: number | null;
  detail: string;
}

export interface Control {
  text: string;
  on: boolean;
  /** false: the game reports the state but says it cannot be switched right now. */
  switchable: boolean;
}

export type ControlKey =
  | 'gear' | 'vtol' | 'lights' | 'coupled' | 'gSafe' | 'esp' | 'speedLimiter' | 'gravityComp'
  | 'proxAssist' | 'power' | 'engines' | 'shields' | 'weapons' | 'gimbals' | 'pip' | 'stagger'
  | 'navMode' | 'scmMode' | 'quantumNav' | 'starmap' | 'atcRequest' | 'loadingArea' | 'dockingRequest'
  | 'doors' | 'doorLock';

export interface Flight {
  speed: number | null;
  masterMode: 'NAV' | 'SCM' | 'STEALTH' | null;
  modeReady: boolean;
  gForce: number | null;
  verticalSpeed: number | null;
  heading: number | null;
  altitude: number | null;
  radarAltitude: number | null;
  atmosphere: number | null;
  boost: { reserves: number; engaged: boolean; critical: boolean } | null;
  hydrogen: number | null;
  quantumFuel: number | null;
  landed: boolean | null;
}

export interface Quantum {
  state: 'OFF' | 'IDLE' | 'ALIGNING' | 'TRAVELING' | 'COOLDOWN' | null;
  spool: number | null;
  calibration: number | null;
  destination: string | null;
  etaSeconds: number | null;
  distanceM: number | null;
}

export type LampLevel = 'nominal' | 'off' | 'minor' | 'major' | 'none';

export interface Lamp {
  code: string;
  level: LampLevel;
  flashing: boolean;
}

/** Where the player is (Landing page). */
export interface Place {
  /** Outermost first, for example ["Stanton System", "Stanton", "microTech"]. Empty: unknown. */
  path: string[];
  jurisdiction: string | null;
  /** null: the game sends no location. */
  armistice: boolean | null;
}

export interface PanelState {
  /** `className` is the game's internal name, for example `RSI_Constellation_Mk5_Centaurus`. */
  ship: { name: string; manufacturer: string; className: string } | null;
  crew: { role: string | null; locomotion: string | null; location: string | null };
  place: Place;
  controls: Record<ControlKey, Control | null>;
  flight: Flight;
  shields: { powered: boolean; level: number | null; faces: number[] };
  quantum: Quantum;
  defence: { decoy: number | null; noise: number | null };
  lamps: Lamp[];
}

/** A control that sends an action when tapped (crates/hub-core: actions.rs). */
export type ControlId = ControlKey | 'quantumEngage';

export interface ActionsView {
  /** on: taps are sent. off: switched off in the settings. unlisted: the game offers no actions. idle: no connection. */
  status: 'on' | 'off' | 'unlisted' | 'idle';
  /** The controls a tap would send for right now. */
  tappable: ControlId[];
}

export type Outcome = 'sent' | 'blocked' | 'tooFast' | 'notNow' | 'unavailable' | 'failed' | 'off' | 'busy';

/** The answer to one tap. */
export interface TapResult {
  control: ControlId;
  outcome: Outcome;
  requested: boolean;
  message: string;
}

export interface LinkState {
  conn: Conn;
  panel: PanelState;
  actions: ActionsView;
}

/** What the settings window edits. Stored by the app as a JSON file; never holds the passphrase. */
export interface Settings {
  source: SourceKind;
  port: number;
  replayPath: string | null;
  replayRepeat: boolean;
  alwaysOnTop: boolean;
  /** Name of the screen the panel uses; null: the screen it was last on. */
  screen: string | null;
  /** "Send actions to the game". Off: the panel only displays. */
  sendActions: boolean;
}

export interface ReplayInfo {
  frames: number;
  seconds: number;
  ship: string | null;
}

export interface AppInfo {
  /** The version number ("0.1.0") in a release build; null in a development build. */
  version: string | null;
  commit: string;
  buildDate: string;
  sdk: string;
  hasPassphrase: boolean;
  panelVisible: boolean;
  screens: { name: string; label: string }[];
  replay: ReplayInfo | null;
  replayError: string | null;
}
