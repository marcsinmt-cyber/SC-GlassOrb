<script lang="ts">
  // The touch panel: Flight page in layout A (three zones), designed for 1920 × 720.
  import { onMount } from 'svelte';
  import Bar from '../lib/Bar.svelte';
  import Chip from '../lib/Chip.svelte';
  import HeadingTape from '../lib/HeadingTape.svelte';
  import Icon from '../lib/Icon.svelte';
  import Lamp from '../lib/Lamp.svelte';
  import Mark from '../lib/Mark.svelte';
  import Section from '../lib/Section.svelte';
  import ShieldDiagram from '../lib/ShieldDiagram.svelte';
  import Stat from '../lib/Stat.svelte';
  import Tile from '../lib/Tile.svelte';
  import { IDLE, openSettings, tapControl, watchState } from '../lib/backend';
  import { DASH, distance, duration, fixed, percent, quantumStatus, signed, whole } from '../lib/format';
  import type { IconName } from '../lib/icons';
  import { feedbackFor, FLASH_MS, WORD_MS, type Feedback } from '../lib/taps';
  import type { ControlId, ControlKey, LinkState } from '../lib/types';
  import ConnChip from './ConnChip.svelte';

  const W = 1920;
  const H = 720;

  let link: LinkState = $state(IDLE);
  let scale = $state(1);

  let conn = $derived(link.conn);
  let panel = $derived(link.panel);
  let c = $derived(panel.controls);
  let f = $derived(panel.flight);
  let q = $derived(panel.quantum);
  let stale = $derived(conn.state === 'stale');

  // Tap actions. A tap on a control calls `tap` once, and `tap` asks the app once: this is the
  // only place of the panel that sends. The timers below only clear the feedback from the tile.
  let actions = $derived(link.actions);
  let displayOnly = $derived(actions.status === 'off' || actions.status === 'idle');
  let tappable = $derived(new Set<ControlId>(actions.tappable));
  let feedback: Partial<Record<ControlId, Feedback>> = $state({});
  const clearing = new Map<ControlId, ReturnType<typeof setTimeout>>();
  const actionChip = $derived(
    {
      on: { title: 'TAP ACTIONS', tone: 'ok' },
      idle: { title: 'TAP ACTIONS', tone: 'dim' },
      off: { title: 'DISPLAY ONLY', tone: 'warn' },
      unlisted: { title: 'NO ACTIONS', tone: 'warn' },
    }[actions.status],
  );

  async function tap(control: ControlId) {
    let shown: Feedback | null;
    try {
      shown = feedbackFor(await tapControl(control));
    } catch (error) {
      shown = { word: 'FAILED', message: String(error) };
    }
    if (shown === null) return;
    clearTimeout(clearing.get(control));
    feedback[control] = shown;
    clearing.set(
      control,
      setTimeout(() => delete feedback[control], shown.word === null ? FLASH_MS : WORD_MS),
    );
  }

  const FLIGHT_CONTROLS: { key: ControlKey; label: string; icon: IconName }[] = [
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
  const POWER_CONTROLS: { key: ControlKey; label: string; icon: IconName }[] = [
    { key: 'power', label: 'POWER', icon: 'power' },
    { key: 'engines', label: 'ENGINES', icon: 'engines' },
    { key: 'shields', label: 'SHIELDS', icon: 'shields' },
    { key: 'weapons', label: 'WEAPONS', icon: 'weapons' },
  ];
  const FACES = ['FRONT', 'REAR', 'LEFT', 'RIGHT'];

  let shipTop = $derived(
    panel.ship
      ? [panel.ship.manufacturer.toUpperCase(), panel.crew.role].filter(Boolean).join(' · ')
      : ['NO SHIP', panel.crew.locomotion].filter(Boolean).join(' · '),
  );
  let shipName = $derived(panel.ship ? panel.ship.name.toUpperCase() : (panel.crew.location ?? DASH).toUpperCase());

  let boostPct = $derived(percent(f.boost?.reserves ?? null));
  let hydrogenPct = $derived(percent(f.hydrogen));
  let quantumFuelPct = $derived(percent(f.quantumFuel));
  // Fuel thresholds as in the SDK field catalog: warning at 50 %, danger at 20 %.
  const fuelTone = (pct: number | null) => (pct === null ? '' : pct <= 20 ? 'crit' : pct <= 50 ? 'warn' : '');

  let shieldPct = $derived(percent(panel.shields.level));
  let faces = $derived(
    FACES.map((name, index) => {
      const pct = panel.shields.powered ? percent(panel.shields.faces[index] ?? null) : null;
      return {
        name,
        value: pct === null ? { text: DASH, unit: '' } : { text: String(pct), unit: '%' },
        tone: (pct === null || pct >= 60 ? '' : pct >= 30 ? 'warn' : 'crit') as '' | 'warn' | 'crit',
      };
    }),
  );
  // The active master mode is filled; while the ship is still changing into it, only tinted.
  const modeLook = (mode: 'NAV' | 'SCM') => (f.masterMode !== mode ? '' : f.modeReady ? 'active' : 'spooling');
  let qStatus = $derived(quantumStatus(q));
  let qDistance = $derived(distance(q.distanceM));
  // In SCM (and stealth) the lower right panel shows DEFENCE, in NAV it shows QUANTUM (decision U5).
  let modePanel = $derived(f.masterMode === null ? 'none' : f.masterMode === 'NAV' ? 'quantum' : 'defence');

  function fit() {
    scale = Math.min(window.innerWidth / W, window.innerHeight / H);
  }

  onMount(() => {
    fit();
    let stop = () => {};
    watchState((state) => (link = state)).then((s) => (stop = s));
    return () => stop();
  });
</script>

<svelte:window onresize={fit} />

<div class="stage">
  <div class="root" style:transform="scale({scale})">
    <header>
      <div class="brand">
        <Mark />
        <div class="two">
          <h1>SC GLASSORB</h1>
          <span class="small">UNOFFICIAL FAN TOOL</span>
        </div>
      </div>
      <div class="two ship">
        <span class="small">{shipTop}</span>
        <span class="shipname">{shipName}</span>
      </div>
      <nav aria-label="Pages">
        <span class="tab cut active" aria-current="page">FLIGHT</span>
      </nav>
      <ConnChip {conn} />
      <div class={["plain-chip", actionChip.tone]} role="status">
        <span class="dot" aria-hidden="true"></span><span class="title">{actionChip.title}</span><span class="sub">dev build</span>
      </div>
      <button type="button" class="tab cut" onclick={openSettings}>SETUP</button>
    </header>

    <main class={{ stale }}>
      <div class="left">
        <Section title="FLIGHT CONTROLS">
          <div class="grid9">
            {#each FLIGHT_CONTROLS as item (item.key)}
              <Tile
                label={item.label}
                icon={item.icon}
                control={c[item.key]}
                tappable={tappable.has(item.key)}
                {displayOnly}
                feedback={feedback[item.key] ?? null}
                ontap={() => tap(item.key)}
              />
            {/each}
          </div>
        </Section>
      </div>

      <div class="centre">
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

      <div class="rightcol">
        <div class="shields">
          <Section title="SHIELDS">
            {#snippet right()}
              {#if panel.ship === null}<Chip text={DASH} tone="dim" />
              {:else if !panel.shields.powered}<Chip text="OFF" tone="dim" />
              {:else}<Chip text={shieldPct === null ? DASH : `${shieldPct} %`} />{/if}
            {/snippet}
            <div class="shieldbody">
              <ShieldDiagram faces={panel.shields.faces} powered={panel.shields.powered} />
              <div class="faces">
                {#each faces as face (face.name)}
                  <Stat label={face.name} value={face.value} size={32} tone={face.tone} />
                {/each}
              </div>
            </div>
          </Section>
        </div>
        <div class="power">
          <Section>
            <div class="grid4">
              {#each POWER_CONTROLS as item (item.key)}
                <Tile
                  label={item.label}
                  icon={item.icon}
                  control={c[item.key]}
                  size="s"
                  tappable={tappable.has(item.key)}
                  {displayOnly}
                  feedback={feedback[item.key] ?? null}
                  ontap={() => tap(item.key)}
                />
              {/each}
            </div>
          </Section>
        </div>
        <div class="modepanel">
          {#if modePanel === 'quantum'}
            <Section title="QUANTUM">
              {#snippet right()}<Chip text={qStatus.text} tone={qStatus.tone} />{/snippet}
              <div class="qrow">
                <div class="qinfo">
                  <span class={["dest", { empty: !q.destination }]}>{q.destination ?? DASH}</span>
                  <div class="qstats">
                    <Stat label="DISTANCE" value={qDistance} size={30} />
                    <Stat label="ETA" value={{ text: duration(q.etaSeconds), unit: '' }} size={30} />
                  </div>
                </div>
                <button
                  type="button"
                  class={["engage cut", { ready: qStatus.ready, sent: feedback.quantumEngage?.word === null, refused: !!feedback.quantumEngage?.word }]}
                  disabled={!tappable.has('quantumEngage')}
                  aria-label="Quantum engage: {qStatus.ready ? 'ready' : 'not ready'}"
                  title={feedback.quantumEngage?.message}
                  onclick={() => tap('quantumEngage')}
                >
                  <span class="ename">QUANTUM</span>
                  {#if feedback.quantumEngage?.word}<span class="estate" role="status">{feedback.quantumEngage.word}</span>
                  {:else}<span class="estate">ENGAGE <Icon name="quantum" size={24} /></span>{/if}
                </button>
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
                  <Tile label="GIMBALS" icon="gimbals" control={c.gimbals} size="s" tappable={tappable.has('gimbals')} {displayOnly} feedback={feedback.gimbals ?? null} ontap={() => tap('gimbals')} />
                  <Tile label="PIP" icon="pip" control={c.pip} size="s" kind="press" tappable={tappable.has('pip')} {displayOnly} feedback={feedback.pip ?? null} ontap={() => tap('pip')} />
                  <Tile label="STAGGER" icon="stagger" control={c.stagger} size="s" tappable={tappable.has('stagger')} {displayOnly} feedback={feedback.stagger ?? null} ontap={() => tap('stagger')} />
                </div>
              </div>
            </Section>
          {:else}
            <Section><div class="nodata">NO SHIP DATA</div></Section>
          {/if}
        </div>
      </div>
    </main>

    <footer aria-label="Annunciators" class={{ stale }}>
      {#each panel.lamps as lamp (lamp.code)}
        <Lamp {lamp} />
      {/each}
    </footer>
  </div>
</div>

<style>
  .stage {
    position: fixed;
    inset: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
    background: var(--bg);
    user-select: none;
    -webkit-user-select: none;
    cursor: default;
  }
  .root {
    width: 1920px;
    height: 720px;
    flex: none;
    box-sizing: border-box;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    transform-origin: center;
  }

  /* ---- top bar */
  header {
    height: 64px;
    flex: none;
    box-sizing: border-box;
    display: flex;
    align-items: center;
    gap: 16px;
    padding: 0 16px;
    background: var(--panel);
    border-bottom: 1px solid var(--line);
  }
  .brand {
    display: flex;
    align-items: center;
    gap: 12px;
    flex: none;
  }
  .two {
    display: flex;
    flex-direction: column;
    gap: 2px;
    line-height: 1.1;
    flex: none;
  }
  h1 {
    margin: 0;
    font-size: 20px;
    font-weight: 700;
    letter-spacing: 0.1em;
    white-space: nowrap;
  }
  .small {
    font-size: 14px;
    font-weight: 600;
    letter-spacing: 0.14em;
    color: var(--dim);
    white-space: nowrap;
  }
  .ship {
    max-width: 620px;
    min-width: 0;
    flex: 0 1 auto;
  }
  .shipname {
    font-size: 22px;
    font-weight: 600;
    letter-spacing: 0.04em;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  nav {
    flex: 1;
    display: flex;
    justify-content: center;
    gap: 6px;
    min-width: 0;
  }
  .tab {
    --c: 8px;
    --bg-fill: transparent;
    height: 48px;
    padding: 0 14px;
    display: flex;
    align-items: center;
    color: var(--txt);
    font-size: 17px;
    font-weight: 600;
    letter-spacing: 0.08em;
    white-space: nowrap;
    flex: none;
  }
  button.tab {
    cursor: pointer;
  }
  .tab.active {
    --bc: var(--acc);
    --bg-fill: var(--acc);
    color: var(--acc-txt);
  }
  .plain-chip {
    display: flex;
    align-items: center;
    gap: 8px;
    border: 1px solid var(--line);
    padding: 0 12px;
    height: 48px;
    box-sizing: border-box;
    flex: none;
    white-space: nowrap;
  }
  .plain-chip .dot {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    background: var(--warn);
  }
  .plain-chip.ok .dot {
    background: var(--ok);
  }
  .plain-chip.dim .dot {
    background: var(--led-off);
  }
  .plain-chip .title {
    font-size: 17px;
    font-weight: 700;
    letter-spacing: 0.08em;
  }
  .plain-chip .sub {
    font-size: 16px;
    font-weight: 500;
    color: var(--dim);
  }

  /* ---- three zones */
  main {
    flex: 1;
    min-height: 0;
    display: flex;
    gap: 12px;
    padding: 12px 12px 0;
  }
  /* Stale: the last values stay, dimmed, so they are not taken for live data. */
  .stale {
    opacity: 0.5;
  }
  .left {
    width: 568px;
    flex: none;
    display: flex;
  }
  .centre {
    flex: 1;
    min-width: 0;
    display: flex;
  }
  .left > :global(section),
  .centre > :global(section) {
    flex: 1;
  }
  .rightcol {
    width: 540px;
    flex: none;
    display: flex;
    flex-direction: column;
    gap: 12px;
    min-height: 0;
  }
  .shields {
    flex: 1;
    min-height: 0;
    display: flex;
  }
  .power {
    height: 110px;
    flex: none;
    display: flex;
  }
  .modepanel {
    height: 158px;
    flex: none;
    display: flex;
  }
  .shields > :global(section),
  .power > :global(section),
  .modepanel > :global(section) {
    flex: 1;
  }

  .grid9 {
    flex: 1;
    min-height: 0;
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    grid-template-rows: repeat(3, minmax(0, 1fr));
    gap: 10px;
  }
  .grid4 {
    flex: 1;
    min-height: 0;
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 10px;
  }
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

  /* ---- shields */
  .shieldbody {
    flex: 1;
    min-height: 0;
    display: flex;
    align-items: center;
    gap: 20px;
  }
  .faces {
    flex: 1;
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 14px 12px;
    align-content: center;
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
  .engage {
    --bs: dashed;
    width: 160px;
    flex: none;
    padding: 8px 12px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    color: var(--dim);
    margin: 0;
    font: inherit;
    text-align: left;
    appearance: none;
    touch-action: manipulation;
    user-select: none;
    -webkit-tap-highlight-color: transparent;
  }
  .engage:enabled {
    cursor: pointer;
  }
  .engage:enabled:active {
    filter: brightness(1.35);
  }
  .engage:focus-visible {
    outline: none;
  }
  .engage.sent {
    animation: engage-sent 0.6s ease-out;
  }
  @keyframes engage-sent {
    from {
      filter: brightness(1.7);
    }
    to {
      filter: none;
    }
  }
  .engage.refused {
    --bs: solid;
    --bc: var(--warn);
    --bg-fill: var(--raised);
    color: var(--warn);
  }
  .engage.ready {
    --bs: solid;
    --bc: var(--acc);
    --bg-fill: var(--acc);
    color: var(--acc-txt);
  }
  .ename {
    font-size: 16px;
    font-weight: 600;
    letter-spacing: 0.06em;
  }
  .estate {
    font-size: 24px;
    font-weight: 700;
    line-height: 1;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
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

  /* ---- lamp row */
  footer {
    height: 92px;
    flex: none;
    box-sizing: border-box;
    display: flex;
    gap: 8px;
    padding: 12px;
    align-items: stretch;
  }
</style>
