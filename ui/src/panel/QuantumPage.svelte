<script lang="ts">
  // Quantum page (board "Layout A · Quantum page"): mode and quantum controls on the left, the
  // jump in the centre with the large ENGAGE, a short flight summary in the lower right.
  import Bar from '../lib/Bar.svelte';
  import Chip from '../lib/Chip.svelte';
  import JumpTrack from '../lib/JumpTrack.svelte';
  import Section from '../lib/Section.svelte';
  import Stat from '../lib/Stat.svelte';
  import { DASH, degrees, distance, duration, fuelTone, percent, quantumStatus, whole } from '../lib/format';
  import type { PanelState } from '../lib/types';
  import ControlGrid from './ControlGrid.svelte';
  import Engage from './Engage.svelte';
  import type { ControlItem, Deck } from './deck';

  let { panel, deck }: { panel: PanelState; deck: Deck } = $props();

  const QUANTUM_CONTROLS: ControlItem[] = [
    { key: 'navMode', label: 'NAV MODE', icon: 'navMode' },
    { key: 'scmMode', label: 'SCM MODE', icon: 'scmMode' },
    { key: 'quantumNav', label: 'QUANTUM NAV', icon: 'quantumNav' },
    { key: 'starmap', label: 'STARMAP', icon: 'starmap', kind: 'press' },
    { key: 'gear', label: 'LANDING GEAR', icon: 'gear' },
    { key: 'vtol', label: 'VTOL', icon: 'vtol' },
    { key: 'coupled', label: 'COUPLED', icon: 'coupled' },
    { key: 'gSafe', label: 'G-SAFE', icon: 'gSafe' },
    { key: 'lights', label: 'LIGHTS', icon: 'lights' },
  ];

  let f = $derived(panel.flight);
  let q = $derived(panel.quantum);
  let status = $derived(quantumStatus(q));
  // Calibrating is shown in amber on this page, as on the board: it is what the jump waits for.
  let chipTone = $derived(status.phase === 'calibrating' ? 'warn' : status.tone);
  let spoolPct = $derived(percent(q.spool));
  let calibrationPct = $derived(percent(q.calibration));
  let quantumFuelPct = $derived(percent(f.quantumFuel));
  let hydrogenPct = $derived(percent(f.hydrogen));
  let dist = $derived(distance(q.distanceM));
  let eta = $derived({ text: duration(q.etaSeconds), unit: '' });
  // While the ship aligns and jumps, spool and calibration have done their part: the jump's
  // progress takes their place.
  let jumping = $derived(status.phase === 'aligning' || status.phase === 'travelling');
  // Long readings (more than 100 Gm, more than an hour) get a smaller size, so they never meet.
  const bigSize = (text: string) => (text.length <= 5 ? 96 : 72);
</script>

<div class="zone-left">
  <Section title="QUANTUM CONTROLS">
    <ControlGrid items={QUANTUM_CONTROLS} {deck} />
  </Section>
</div>

<div class="zone-centre">
  <Section title="QUANTUM TRAVEL">
    {#snippet right()}<Chip text={status.text} tone={chipTone} />{/snippet}
    <div class="travel">
      <div class="dest">
        <span class="label">DESTINATION</span>
        <span class={["destname", { empty: !q.destination }]}>{q.destination ?? DASH}</span>
      </div>
      <div class="pair">
        <Stat label="DISTANCE" value={dist} size={bigSize(dist.text)} />
        <Stat label="ETA" value={eta} size={bigSize(eta.text)} />
      </div>
      {#if jumping}
        <JumpTrack progress={q.progress} />
      {:else}
        <div class="pair">
          <Bar label="DRIVE SPOOL" pct={spoolPct} />
          <Bar label="CALIBRATION" pct={calibrationPct} tone={calibrationPct !== null && calibrationPct < 100 ? 'warn' : ''} />
        </div>
      {/if}
      <div class="bottom">
        <div class="fuel">
          <Bar label="QUANTUM FUEL" pct={quantumFuelPct} tone={fuelTone(quantumFuelPct)} />
          <Bar label="HYDROGEN FUEL" pct={hydrogenPct} tone={fuelTone(hydrogenPct)} />
        </div>
        <div class="engagebox"><Engage quantum={q} {deck} size="l" /></div>
      </div>
    </div>
  </Section>
</div>

<div class="zone-third">
  <Section title="FLIGHT">
    {#snippet right()}<Chip text={f.masterMode ?? DASH} tone={f.masterMode ? 'accent' : 'dim'} />{/snippet}
    <div class="summary">
      <Stat label="SPEED" value={whole(f.speed, 'm/s')} size={34} />
      <Stat label="HEADING" value={degrees(f.heading)} size={34} />
      <Stat label="ALTITUDE" value={whole(f.altitude, 'm')} size={34} />
    </div>
  </Section>
</div>

<style>
  .travel {
    flex: 1;
    min-height: 0;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 12px;
  }
  .dest {
    display: flex;
    flex-direction: column;
    gap: 4px;
    min-width: 0;
  }
  .destname {
    font-size: 44px;
    font-weight: 600;
    line-height: 1.05;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .destname.empty {
    color: var(--dim);
  }
  .pair {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 20px;
    align-items: end;
  }
  .bottom {
    height: 130px;
    flex: none;
    display: flex;
    gap: 20px;
    align-items: stretch;
  }
  .fuel {
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }
  .engagebox {
    width: 300px;
    flex: none;
    display: flex;
  }
  .summary {
    flex: 1;
    min-height: 0;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
  }
</style>
