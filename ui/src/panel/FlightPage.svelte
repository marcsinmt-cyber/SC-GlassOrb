<script lang="ts">
  // Flight page: flight controls, flight instruments and, in the lower right, QUANTUM in NAV and
  // DEFENCE in SCM (decision U5). The frame around it (top bar, shields, power, lamps) is App.svelte.
  import Bar from '../lib/Bar.svelte';
  import Chip from '../lib/Chip.svelte';
  import HeadingTape from '../lib/HeadingTape.svelte';
  import Section from '../lib/Section.svelte';
  import Stat from '../lib/Stat.svelte';
  import { DASH, distance, duration, fixed, fuelTone, percent, quantumStatus, signed, whole } from '../lib/format';
  import type { PanelState } from '../lib/types';
  import ControlGrid from './ControlGrid.svelte';
  import ControlTile from './ControlTile.svelte';
  import Engage from './Engage.svelte';
  import type { ControlItem, Deck } from './deck';

  let { panel, deck }: { panel: PanelState; deck: Deck } = $props();

  const FLIGHT_CONTROLS: ControlItem[] = [
    { key: 'gear', label: 'LANDING GEAR', icon: 'gear' },
    { key: 'vtol', label: 'VTOL', icon: 'vtol' },
    { key: 'lights', label: 'LIGHTS', icon: 'lights' },
    { key: 'coupled', label: 'COUPLED', icon: 'coupled' },
    { key: 'gSafe', label: 'G-SAFE', icon: 'gSafe' },
    { key: 'esp', label: 'ESP', icon: 'esp' },
    { key: 'speedLimiter', label: 'SPEED LIMITER', icon: 'speedLimiter' },
    { key: 'gravityComp', label: 'GRAVITY COMP', icon: 'gravityComp' },
    { key: 'proxAssist', label: 'PROX ASSIST', icon: 'proxAssist' },
  ];
  const DEFENCE_CONTROLS: ControlItem[] = [
    { key: 'gimbals', label: 'GIMBALS', icon: 'gimbals' },
    { key: 'pip', label: 'PIP', icon: 'pip', kind: 'press' },
    { key: 'stagger', label: 'STAGGER', icon: 'stagger' },
  ];

  let f = $derived(panel.flight);
  let q = $derived(panel.quantum);
  let boostPct = $derived(percent(f.boost?.reserves ?? null));
  let hydrogenPct = $derived(percent(f.hydrogen));
  let quantumFuelPct = $derived(percent(f.quantumFuel));
  // The active master mode is filled; while the ship is still changing into it, only tinted.
  const modeLook = (mode: 'NAV' | 'SCM') => (f.masterMode !== mode ? '' : f.modeReady ? 'active' : 'spooling');
  let qStatus = $derived(quantumStatus(q));
  // In SCM (and stealth) the lower right panel shows DEFENCE, in NAV it shows QUANTUM (decision U5).
  let modePanel = $derived(f.masterMode === null ? 'none' : f.masterMode === 'NAV' ? 'quantum' : 'defence');
</script>

<div class="zone-left">
  <Section title="FLIGHT CONTROLS">
    <ControlGrid items={FLIGHT_CONTROLS} {deck} />
  </Section>
</div>

<div class="zone-centre">
  <Section title="FLIGHT INSTRUMENTS">
    {#snippet right()}<Chip text={f.masterMode ?? DASH} tone={f.masterMode ? 'accent' : 'dim'} />{/snippet}
    <div class="instruments">
      <div class="row1">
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
</div>

<div class="zone-third">
  {#if modePanel === 'quantum'}
    <Section title="QUANTUM">
      {#snippet right()}<Chip text={qStatus.text} tone={qStatus.tone} />{/snippet}
      <div class="qrow">
        <div class="qinfo">
          <span class={["dest", { empty: !q.destination }]}>{q.destination ?? DASH}</span>
          <div class="qstats">
            <Stat label="DISTANCE" value={distance(q.distanceM)} size={30} />
            <Stat label="ETA" value={{ text: duration(q.etaSeconds), unit: '' }} size={30} />
          </div>
        </div>
        <div class="engagebox"><Engage quantum={q} {deck} /></div>
      </div>
    </Section>
  {:else if modePanel === 'defence'}
    <Section title="DEFENCE">
      {#snippet right()}<Chip text={f.masterMode ?? DASH} tone="accent" />{/snippet}
      <div class="drow">
        <div class="counts">
          <div class="count"><span class="label">DECOY</span><span class="cnum num">{panel.defence.decoy ?? DASH}</span></div>
          <div class="count"><span class="label">NOISE</span><span class="cnum num">{panel.defence.noise ?? DASH}</span></div>
        </div>
        <div class="grid3">
          {#each DEFENCE_CONTROLS as item (item.key)}
            <ControlTile {item} {deck} size="s" />
          {/each}
        </div>
      </div>
    </Section>
  {:else}
    <Section><div class="nodata">NO SHIP DATA</div></Section>
  {/if}
</div>

<style>
  .grid3 {
    flex: 1;
    min-width: 0;
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 10px;
  }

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

  /* ---- quantum / defence */
  .qrow {
    display: flex;
    gap: 14px;
    flex: 1;
    min-height: 0;
    align-items: stretch;
  }
  .qinfo {
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }
  .dest {
    font-size: 21px;
    font-weight: 600;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .dest.empty {
    color: var(--dim);
  }
  .qstats {
    display: flex;
    gap: 28px;
  }
  .engagebox {
    width: 160px;
    flex: none;
    display: flex;
  }
  .drow {
    flex: 1;
    min-height: 0;
    display: flex;
    gap: 14px;
    align-items: stretch;
  }
  .counts {
    width: 116px;
    flex: none;
    display: flex;
    flex-direction: column;
    justify-content: space-around;
  }
  .count {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 8px;
  }
  .cnum {
    font-size: 32px;
    font-weight: 600;
    line-height: 1;
  }
  .nodata {
    flex: 1;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 18px;
    font-weight: 600;
    letter-spacing: 0.08em;
    color: var(--dim);
  }
</style>
