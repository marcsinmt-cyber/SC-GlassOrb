<script lang="ts">
  // Landing page (board "Layout A · Landing page"): landing controls on the left, the approach in
  // the centre with radar altitude and vertical speed large, the location in the lower right.
  import Bar from '../lib/Bar.svelte';
  import BigNumber from '../lib/BigNumber.svelte';
  import Chip from '../lib/Chip.svelte';
  import HeadingTape from '../lib/HeadingTape.svelte';
  import Section from '../lib/Section.svelte';
  import Stat from '../lib/Stat.svelte';
  import { DASH, fixed, fuelTone, percent, placePath, signed, whole } from '../lib/format';
  import type { PanelState } from '../lib/types';
  import ControlGrid from './ControlGrid.svelte';
  import type { ControlItem, Deck } from './deck';

  let { panel, deck }: { panel: PanelState; deck: Deck } = $props();

  const LANDING_CONTROLS: ControlItem[] = [
    { key: 'gear', label: 'LANDING GEAR', icon: 'gear' },
    { key: 'vtol', label: 'VTOL', icon: 'vtol' },
    { key: 'lights', label: 'LIGHTS', icon: 'lights' },
    { key: 'atcRequest', label: 'ATC REQUEST', icon: 'atcRequest', kind: 'press' },
    { key: 'loadingArea', label: 'LOADING AREA', icon: 'loadingArea', kind: 'press' },
    { key: 'dockingRequest', label: 'DOCKING REQ', icon: 'dockingRequest', kind: 'press' },
    {
      key: 'proxOn',
      state: 'proxAssist',
      label: 'PROX ASSIST',
      icon: 'proxAssist',
      split: [
        { key: 'proxOn', text: 'ON' },
        { key: 'proxOff', text: 'OFF' },
      ],
    },
    { key: 'doors', label: 'DOORS', icon: 'doors' },
    { key: 'doorLock', label: 'DOOR LOCK', icon: 'doorLock' },
  ];

  let f = $derived(panel.flight);
  let gear = $derived(panel.controls.gear);
  let gearChip = $derived(
    gear === null
      ? { text: DASH, tone: 'dim' as const }
      : { text: `GEAR ${gear.text}`, tone: gear.text === 'DOWN' ? ('ok' as const) : gear.on ? ('accent' as const) : ('dim' as const) },
  );
  let radarAlt = $derived(whole(f.radarAltitude, 'm'));
  let vertSpeed = $derived(signed(f.verticalSpeed, 'm/s'));
  // Long readings get a smaller size, so that the row never runs out of the panel.
  let radarSize = $derived(radarAlt.text.length <= 3 ? 128 : radarAlt.text.length <= 5 ? 96 : 80);
  let vertSize = $derived(vertSpeed.text.length <= 3 ? 96 : vertSpeed.text.length <= 4 ? 80 : 64);
  let touchdown = $derived(f.landed === null ? DASH : f.landed ? 'LANDED' : 'AIRBORNE');
  let boostPct = $derived(percent(f.boost?.reserves ?? null));
  let hydrogenPct = $derived(percent(f.hydrogen));
  let quantumFuelPct = $derived(percent(f.quantumFuel));

  let place = $derived(panel.place);
  let zone = $derived(
    place.armistice === null
      ? { text: DASH, tone: 'dim' as const }
      : place.armistice
        ? { text: 'ARMISTICE ZONE', tone: 'ok' as const }
        : { text: 'NO ARMISTICE', tone: 'dim' as const },
  );
</script>

<div class="zone-left">
  <Section title="LANDING CONTROLS">
    <ControlGrid items={LANDING_CONTROLS} {deck} />
  </Section>
</div>

<div class="zone-centre">
  <Section title="APPROACH">
    {#snippet right()}<Chip text={gearChip.text} tone={gearChip.tone} />{/snippet}
    <div class="approach">
      <div class="row1">
        <BigNumber label="RADAR ALT" value={radarAlt} size={radarSize} />
        <BigNumber label="VERT SPEED" value={vertSpeed} size={vertSize} />
        <div class="side">
          <Stat label="SPEED" value={whole(f.speed, 'm/s')} size={36} />
          <Stat label="TOUCHDOWN" value={{ text: touchdown, unit: '' }} size={30} />
        </div>
      </div>
      <div class="hdg">
        <span class="label">HEADING</span>
        <HeadingTape heading={f.heading} />
      </div>
      <div class="row3">
        <Stat label="ALTITUDE" value={whole(f.altitude, 'm')} />
        <Stat label="ATMOSPHERE" value={fixed(f.atmosphere, 2, '')} />
        <Stat label="G-FORCE" value={fixed(f.gForce, 1, 'G')} />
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
  <Section title="LOCATION">
    {#snippet right()}<Chip text={zone.text} tone={zone.tone} />{/snippet}
    <div class="lines">
      <div class="line">
        <span class="label">PLACE</span>
        <span class={["value", { empty: place.path.length === 0 }]} title={place.path.join(' › ')}>{placePath(place.path)}</span>
      </div>
      <div class="line">
        <span class="label">JURISDICTION</span>
        <span class={["value", { empty: !place.jurisdiction }]}>{place.jurisdiction ?? DASH}</span>
      </div>
    </div>
  </Section>
</div>

<style>
  .approach {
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
  .side {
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
  .lines {
    flex: 1;
    min-height: 0;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }
  .line {
    display: flex;
    flex-direction: column;
    gap: 2px;
    min-width: 0;
  }
  .value {
    font-size: 22px;
    font-weight: 600;
    line-height: 1.15;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .value.empty {
    color: var(--dim);
  }
</style>
