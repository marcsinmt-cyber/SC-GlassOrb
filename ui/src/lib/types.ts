// The state the Rust core sends (crates/hub-core: link.rs and panel.rs). Keep in step with it.

import type { Alert, AlertOutput, AlertSound, Hit } from './alerts';
import type { OwnRule } from './ownRules';

/** `lost`: only on a tablet, the PC does not answer. */
export type ConnState = 'idle' | 'connecting' | 'live' | 'stale' | 'offline' | 'rejected' | 'lost';
export type SourceKind = 'game' | 'demo' | 'replay';

export interface Conn {
  state: ConnState;
  source: SourceKind | null;
  rateHz: number | null;
  silentSecs: number | null;
  detail: string;
}

export interface Control {
  /** The word on the tile. `TAP` means the game reports no state: a tap only sends the action. */
  text: string;
  on: boolean;
  /** false: the game reports the state but says it cannot be switched right now. */
  switchable: boolean;
}

export type ControlKey =
  | 'gear' | 'vtol' | 'lights' | 'coupled' | 'gSafe' | 'esp' | 'speedLimiter' | 'gravityComp'
  | 'proxAssist' | 'power' | 'engines' | 'shields' | 'weapons' | 'gimbals' | 'pip' | 'stagger'
  | 'navMode' | 'scmMode' | 'quantumNav' | 'starmap' | 'atcRequest' | 'loadingArea' | 'dockingRequest'
  | 'doors' | 'doorLock' | 'miningMode' | 'scanMode' | 'salvageMode'
  /** `TAP` while the player controls a vehicle: mining, scanning and salvage actions without data. */
  | 'seatPress'
  /** `TAP` while there is a player character: the personal actions and the emotes. */
  | 'playerPress';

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
  /** Share of the jump's route behind the ship, 0 to 1, while aligning or travelling; null while not known. */
  progress: number | null;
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

/** The player character (On foot page). The game sends it in a seat too. */
export interface Player {
  name: string | null;
  vitals: {
    /** 0 to 1 of the maximum; null without a reading. */
    health: number | null;
    oxygen: number | null;
    /** 1 is not hungry at all (goes down over time). */
    hunger: number | null;
    thirst: number | null;
    /** °C */
    bodyTemp: number | null;
    /** bpm */
    heartRate: number;
    /** G */
    gravity: number;
    /** atm */
    pressure: number;
    /** 0 sober, 1 mildly intoxicated, 2 intoxicated, 3 overdosed. */
    intoxication: number;
  } | null;
  environment: { externalTemp: number; radiation: number; breathable: boolean } | null;
  /** aUEC */
  balance: number | null;
  crimeStat: number | null;
  contract: {
    title: string;
    giver: string | null;
    objective: string | null;
    completed: number;
    total: number;
    endsAtMs: number | null;
  } | null;
}

/** Performance of the game and its server. All null without "Game Telemetry Debug Info". */
export interface Perf {
  serverFps: number | null;
  fps: number | null;
  pingMs: number | null;
  /** Video memory in use, MiB. */
  vramMb: number | null;
  /** The shard's display name, or its id while it has none. */
  shard: string | null;
}

export interface PanelState {
  /** `className` is the game's internal name, for example `RSI_Constellation_Mk5_Centaurus`. */
  ship: { name: string; manufacturer: string; className: string } | null;
  crew: { role: string | null; locomotion: string | null; location: string | null };
  place: Place;
  controls: Record<ControlKey, Control | null>;
  flight: Flight;
  shields: { powered: boolean; level: number | null; faces: number[] };
  /** Overall health of the ship, 0 to 1; null without a ship or a health source (idea I-036). */
  hull: number | null;
  quantum: Quantum;
  defence: { decoy: number | null; noise: number | null };
  lamps: Lamp[];
  player: Player;
  perf: Perf;
}

/** The 34 emotes of the game's action list, as control ids (`emoteWave` sends `emote_wave`). */
export const EMOTES = [
  'agree', 'angry', 'atEase', 'attention', 'blah', 'bored', 'bow', 'burp', 'cheer', 'chicken', 'clap',
  'come', 'cry', 'dance', 'disagree', 'failure', 'flex', 'flirt', 'gasp', 'gloat', 'greet', 'laugh',
  'launch', 'point', 'rude', 'salute', 'sit', 'sleep', 'smell', 'taunt', 'threaten', 'wait', 'wave',
  'whistle',
] as const;
export type Emote = (typeof EMOTES)[number];
export type EmoteId = `emote${Capitalize<Emote>}`;

/** A control that sends an action when tapped (crates/hub-core: actions.rs). */
export type ControlId =
  | Exclude<ControlKey, 'seatPress' | 'playerPress' | 'proxAssist'>
  /** Proximity assist is sent as ON or OFF: the game ignores its toggle (bug B-004). */
  | 'proxOn' | 'proxOff'
  /** Suggested by an alert: set, not toggled, so a late tap cannot switch the wrong way. */
  | 'gearDown' | 'gearUp' | 'shieldsOn' | 'eject'
  | 'quantumEngage'
  | 'laserType' | 'module1' | 'module2' | 'module3' | 'jettison'
  | 'radarPing' | 'focusDown' | 'focusUp'
  | 'salvageGimbal' | 'salvageResetGimbal' | 'salvageFocusLeft' | 'salvageFocusAll' | 'salvageFocusRight'
  | 'fracture' | 'disintegrate' | 'salvageModifier' | 'spacingDown' | 'spacingUp' | 'spacingAxis'
  | 'mobiglas' | 'helmet' | 'flashlight' | 'inventory' | 'visorWipe'
  | EmoteId;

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
  /** What the player is doing, the most important first. Empty while it is not known. */
  situations: Situation[];
  /** What needs the player right now, the worst first. */
  alerts?: Alert[];
  /** What is heard now. A new `seq` is a new sound. */
  sound?: (AlertSound & { seq: number }) | null;
  /** The last hit, for a moment. */
  hit?: Hit | null;
}

/** What the player is doing, named like the page that fits it (`situation.rs`). */
export type Situation = 'flight' | 'quantum' | 'landing' | 'mining' | 'salvage' | 'onfoot';

/** What the settings window edits. Stored by the app as a JSON file; never holds the passphrase. */
export interface Settings {
  source: SourceKind;
  port: number;
  replayPath: string | null;
  replayRepeat: boolean;
  alwaysOnTop: boolean;
  /** The panel is shown on this PC. */
  showPanel: boolean;
  /** Name of the screen the panel uses; null: the screen it was last on. */
  screen: string | null;
  /** "Send actions to the game". Off: the panel only displays. */
  sendActions: boolean;
  /** The panel's theme; auto: by the manufacturer of the ship the player is in. */
  theme: ThemeChoice;
  /** The performance values shown in the top bar. */
  topBar: TopValue[];
  /** The hyperspace effect during a quantum jump. */
  hyperspace: boolean;
  /** The panel changes its page by itself, by what the player is doing. */
  autoPage: boolean;
  /** The situations that do not change the page. */
  autoPageOff: string[];
  /** Alerts and call-outs are heard. */
  alertSound?: boolean;
  /** 10 to 100 %. */
  alertVolume?: number;
  /** The voice of the alerts, see voices.ts. */
  alertVoice?: string;
  /** How a rule makes itself known, where the player changed it. */
  alertOutputs?: Record<string, AlertOutput>;
  /** The limits of the built-in rules, where the player changed them. */
  alertLimits?: Record<string, number>;
  /** The rules the player made. */
  ownAlerts?: OwnRule[];
}

export type TopValue = 'serverFps' | 'fps' | 'ping' | 'vram' | 'shard';

export type ThemeName = 'rsi' | 'anvil' | 'drake' | 'greys' | 'origin';
export type ThemeChoice = 'auto' | ThemeName;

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

/** A tablet that was paired with this PC. */
export interface Tablet {
  id: string;
  name: string;
  connected: boolean;
  /** May send actions; otherwise it only displays. */
  controls: boolean;
}

/** The connection for tablets in the home network, as the PC shows it. */
export interface Tablets {
  on: boolean;
  /** Address and port the tablets open; null while the connection is off or there is no network. */
  address: string | null;
  /** The PC has more addresses in home networks. */
  moreAddresses: boolean;
  /** Why tablets cannot connect although it is on. */
  error: string | null;
  /** The pairing that is open now: the QR code as an SVG path and the code to type instead. */
  offer: { path: string; size: number; code: string; secondsLeft: number } | null;
  devices: Tablet[];
}
