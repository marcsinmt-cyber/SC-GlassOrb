<script lang="ts">
  // The flight instruments in the centre of the Flight page, shared with the Mining and
  // Salvage pages (boards "Layout A · …": the same instruments on every ship page).
  import Bar from '../lib/Bar.svelte';
  import Chip from '../lib/Chip.svelte';
  import HeadingTape from '../lib/HeadingTape.svelte';
  import Section from '../lib/Section.svelte';
  import Stat from '../lib/Stat.svelte';
  import { DASH, fixed, fuelTone, percent, signed, whole } from '../lib/format';
  import type { PanelState } from '../lib/types';

  let { panel }: { panel: PanelState } = $props();

  let f = $derived(panel.flight);
  let boostPct = $derived(percent(f.boost?.reserves ?? null));
  let hydrogenPct = $derived(percent(f.hydrogen));
  let quantumFuelPct = $derived(percent(f.quantumFuel));
  // Four digits need more room than the row has at full size (bug B-007).
  let fast = $derived(f.speed !== null && Math.round(f.speed) >= 1000);
  // The active master mode is filled; while the ship is still changing into it, only tinted.
  const modeLook = (mode: 'NAV' | 'SCM') => (f.masterMode !== mode ? '' : f.modeReady ? 'active' : 'spooling');
</script>

<Section title="FLIGHT INSTRUMENTS">
  {#snippet right()}<Chip text={f.masterMode ?? DASH} tone={f.masterMode ? 'accent' : 'dim'} />{/snippet}
  <div class="instruments">
    <div class={["row1", { fast }]}>
      <div class="speed">
        <span class="label">SPEED</span>
        <span class={["big num", { empty: f.speed === null }]}>
          {#if f.speed === null}<span class="bigdash">{DASH}</span>{:else}{Math.round(f.speed)}{/if}<span class="bigunit">m/s</span>
        </span>
      </div>
      <div class="mode">
        <span class="label">MASTER MODE</span>
        <div class="seg">
          <span class={["cut", modeLook('NAV')]}>NAV</span>
          <span class={["cut", modeLook('SCM')]}>SCM</span>
        </div>
      </div>
      <div class="gv">
        <Stat label="G-FORCE" value={fixed(f.gForce, 1, 'G')} size={36} />
        <Stat label="VERT SPEED" value={signed(f.verticalSpeed, 'm/s')} size={36} />
      </div>
    </div>
    <div class="hdg">
      <span class="label">HEADING</span>
      <HeadingTape heading={f.heading} />
    </div>
    <div class="row3">
      <Stat label="ALTITUDE" value={whole(f.altitude, 'm')} />
      <Stat label="RADAR ALT" value={whole(f.radarAltitude, 'm')} />
      <Stat label="ATMOSPHERE" value={fixed(f.atmosphere, 2, 'kg/m³')} />
      <Bar label="BOOST" pct={boostPct} tone={f.boost?.critical ? 'crit' : ''} />
    </div>
    <div class="row4">
      <Bar label="HYDROGEN FUEL" pct={hydrogenPct} tone={fuelTone(hydrogenPct)} />
      <Bar label="QUANTUM FUEL" pct={quantumFuelPct} tone={fuelTone(quantumFuelPct)} />
    </div>
  </div>
</Section>

<style>
  /* ---- instruments */
  .instruments {
    flex: 1;
    min-height: 0;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 12px;
  }
  .row1 {
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    gap: 24px;
  }
  .speed {
    display: flex;
    flex-direction: column;
    gap: 4px;
    flex: none;
  }
  .big {
    font-size: 128px;
    font-weight: 700;
    line-height: 0.82;
    white-space: nowrap;
  }
  .big.empty {
    color: var(--dim);
  }
  .bigdash {
    font-size: 64px;
    vertical-align: 18px;
    margin-right: 24px;
  }
  .bigunit {
    font-size: 33px;
    font-weight: 500;
    color: var(--dim);
    margin-left: 10px;
  }
  /* From 1,000 m/s on: smaller, so G-FORCE and VERT SPEED stay inside the panel. */
  .fast {
    gap: 16px;
  }
  .fast .big {
    font-size: 92px;
  }
  .fast .bigunit {
    font-size: 26px;
  }
  .mode {
    display: flex;
    flex-direction: column;
    gap: 6px;
    flex: none;
  }
  .seg {
    display: flex;
    gap: 8px;
  }
  .seg span {
    width: 130px;
    height: 76px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 30px;
    font-weight: 700;
    letter-spacing: 0.06em;
    color: var(--dim);
  }
  .fast .seg span {
    width: 116px;
  }
  .seg .active {
    --bc: var(--acc);
    --bg-fill: var(--acc);
    color: var(--acc-txt);
  }
  /* Still changing into this mode: outlined, not filled. */
  .seg .spooling {
    --bg-fill: var(--raised-on);
    color: var(--acc);
  }
  .gv {
    display: flex;
    flex-direction: column;
    gap: 16px;
    flex: none;
    min-width: 150px;
  }
  .hdg {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .row3 {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 20px;
    align-items: end;
  }
  .row4 {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 20px;
  }
</style>
