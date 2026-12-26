import type { LinkState } from './types';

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
