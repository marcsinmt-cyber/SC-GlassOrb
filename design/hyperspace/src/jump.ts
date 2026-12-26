// A quantum jump for the preview, made up but shaped like the recorded one: 26 s from the calibrated
// drive to the arrival. The distance hardly moves at first, then falls fast (recording of 2026-12-20).
import demo from '../../../ui/fixtures/demo-nav.json';
import type { LinkState } from '../../../ui/src/lib/types';
import type { Phase } from './tunnel';

export const LENGTH = 27;
const ALIGN = 2.5;
const START = 6;
const END = 22;
const TOTAL_M = 24.1e9;

export const SHIPS = {
  rsi: { name: 'Constellation Andromeda', manufacturer: 'Roberts Space Industries', className: 'RSI_Constellation_Andromeda' },
  anvil: { name: 'F7C Hornet Mk II', manufacturer: 'Anvil Aerospace', className: 'ANVL_Hornet_F7C_Mk2' },
  drake: { name: 'Cutlass Black', manufacturer: 'Drake Interplanetary', className: 'DRAK_Cutlass_Black' },
};
export type ShipId = keyof typeof SHIPS;

const smooth = (x: number) => x * x * x * (x * (x * 6 - 15) + 10);

export interface Moment {
  phase: Phase;
  speed: number;
  progress: number;
  state: LinkState;
}

export function moment(t: number, ship: ShipId): Moment {
  const x = Math.min(1, Math.max(0, (t - START) / (END - START)));
  const progress = smooth(x);
  const speed = 16 * x * x * (1 - x) * (1 - x);
  const phase: Phase = t < ALIGN ? 'off' : t < START ? 'aligning' : t < END ? 'travelling' : 'off';
  const state = structuredClone(demo.state) as unknown as LinkState;
  const panel = state.panel;
  panel.ship = SHIPS[ship];
  panel.flight.speed = phase === 'aligning' ? 12 : t < ALIGN ? 310 : phase === 'off' ? 180 : 310;
  panel.flight.heading = 214;
  panel.flight.quantumFuel = 0.82 - 0.09 * progress;
  panel.shields = { powered: true, level: 1, faces: [1, 1, 1, 1] };
  panel.controls.shields = { text: 'ON', on: true, switchable: true };
  for (const lamp of panel.lamps) if (lamp.code === 'THR' || lamp.code === 'SHLD') lamp.level = 'nominal';
  panel.quantum = {
    state: phase === 'aligning' ? 'ALIGNING' : phase === 'travelling' ? 'TRAVELING' : t < ALIGN ? 'IDLE' : 'COOLDOWN',
    spool: phase === 'off' && t >= END ? 0 : 1,
    calibration: phase === 'off' && t >= END ? 0 : 1,
    destination: phase === 'off' ? null : 'Demo Station Alpha',
    etaSeconds: phase === 'travelling' ? END - t : null,
    distanceM: phase === 'travelling' ? TOTAL_M * (1 - progress) : null,
    progress: phase === 'off' ? null : progress,
  };
  return { phase, speed, progress, state };
}
