<script lang="ts">
  // The touch panel in layout A, designed for 1920 × 720: top bar with the page tabs, the page in
  // three zones, shields and power on the right of every ship page, the lamp row at the bottom.
  // The On foot page fills the right column itself and has no lamp row (Martin, 2026-12-21).
  import { onMount, untrack } from 'svelte';
  import Chip from '../lib/Chip.svelte';
  import Fan from '../lib/Fan.svelte';
  import Lamp from '../lib/Lamp.svelte';
  import Mark from '../lib/Mark.svelte';
  import Section from '../lib/Section.svelte';
  import Bar from '../lib/Bar.svelte';
  import ShieldDiagram from '../lib/ShieldDiagram.svelte';
  import Stat from '../lib/Stat.svelte';
  import type { Alert, HitKind } from '../lib/alerts';
  import { asked, chosen, followed, SETTLE_MS, Touch, wantedPage, type PageState } from '../lib/autoPage';
  import { applySettings, dismissAlert, getInfo, tapControl, watchSettings, watchState, type AlertTest } from '../lib/backend';
  import { DASH, fuelTone, percent, versionLabel } from '../lib/format';
  import { IDLE } from '../lib/idle';
  import type { Me } from '../lib/hub';
  import { modelFor } from '../lib/shipModels';
  import { feedbackFor, FLASH_MS, WORD_MS, type Feedback } from '../lib/taps';
  import * as sounds from '../lib/sounds';
  import { voiceOf } from '../lib/voices';
  import { shardText, topNumbers } from '../lib/topBar';
  import { applyTheme, baseTheme, DEFAULT_THEME, themeFor } from '../lib/theme';
  import type { ControlId, LinkState, Settings, ThemeName, TopValue } from '../lib/types';
  import AlertStrip from './AlertStrip.svelte';
  import ConnChip from './ConnChip.svelte';
  import QuitButton from './QuitButton.svelte';
  import Cables from './Cables.svelte';
  import ControlTile from './ControlTile.svelte';
  import { PAGES, type ControlItem, type Deck } from './deck';
  import FlightPage from './FlightPage.svelte';
  import Hyperspace from './Hyperspace.svelte';
  import LandingPage from './LandingPage.svelte';
  import MiningPage from './MiningPage.svelte';
  import OnFootPage from './OnFootPage.svelte';
  import PerfBlock from './PerfBlock.svelte';
  import QuantumPage from './QuantumPage.svelte';
  import SalvagePage from './SalvagePage.svelte';
  import SetupPage from './SetupPage.svelte';
  import Stage from './Stage.svelte';
  import TabletSetup from './TabletSetup.svelte';

  // The panel on the PC is always 1920 × 720 (24:9). A tablet (`Tablet.svelte`) gets the same parts in
  // another order, see lib/tablet.css; its page is at least 1366 × 940.
  let { me = null }: { me?: Me | null } = $props();
  const tablet = $derived(me !== null);
  let size = $derived(tablet ? { w: 1366, h: 940 } : { w: 1920, h: 720 });

  let link: LinkState = $state(IDLE);
  let scale = $state(1);
  // As stored by the app; null until it has answered.
  let settings = $state<Settings | null>(null);

  // The page changes with the tabs, and by itself with what the player is doing (AUTO). Both only
  // change what the panel shows.
  let pages = $state.raw<PageState>({ page: 'flight', wanted: null, held: false });
  let page = $derived(pages.page);
  let auto = $derived<'on' | 'hold' | 'off'>(!(settings?.autoPage ?? true) ? 'off' : pages.held ? 'hold' : 'on');
  let wanted = $derived(wantedPage(link.situations, settings?.autoPageOff ?? []));
  $effect(() => {
    const now = wanted;
    untrack(() => (pages = asked(pages, now)));
  });

  // The automatic change waits for the finger to leave the panel, and the new tiles take no taps
  // for a moment: otherwise a tap could reach a tile the player did not aim at.
  const touch = new Touch();
  let settling = $state(false);
  let due = $derived(settings !== null && auto === 'on' && pages.wanted !== null && pages.wanted !== page);
  $effect(() => {
    if (!due) return;
    let timer: ReturnType<typeof setTimeout>;
    const change = () => {
      const wait = touch.wait(performance.now());
      if (wait > 0) {
        timer = setTimeout(change, wait);
        return;
      }
      pages = followed(pages);
      settle();
    };
    untrack(change);
    return () => clearTimeout(timer);
  });
  let settled: ReturnType<typeof setTimeout>;
  function settle() {
    clearTimeout(settled);
    settling = true;
    settled = setTimeout(() => (settling = false), SETTLE_MS);
  }

  /** AUTO: off and on again; while a chosen page is held, back to the page of the situation. */
  function tapAuto() {
    if (settings === null) return;
    if (auto === 'on') return setAuto(false);
    pages = followed(pages);
    if (auto === 'off') setAuto(true);
  }
  const setAuto = (autoPage: boolean) => change({ autoPage });
  function change(part: Partial<Settings>) {
    if (settings === null) return;
    settings = { ...settings, ...part };
    applySettings($state.snapshot(settings)).catch((error) => console.error('the settings are not saved:', error));
  }

  // SETUP covers the page until it is tapped again or a page tab is tapped.
  let setup = $state(false);
  // "dev build" until the app answers, and in every build that is not a release.
  let version = $state('dev build');

  let conn = $derived(link.conn);
  let panel = $derived(link.panel);

  // Theme (setup: auto by ship manufacturer, or a fixed one). On auto, the theme of the last ship
  // stays while there is no ship, so stepping out of the seat does not change the look.
  let theme = $state<ThemeName>(DEFAULT_THEME);
  $effect(() => {
    theme = themeFor(settings?.theme ?? 'auto', panel.ship, untrack(() => theme));
    applyTheme(theme);
  });
  let stale = $derived(conn.state === 'stale');

  // The hyperspace effect of a quantum jump: on in the settings, and how visible it is now (0 to 1).
  let hyperspace = $derived(settings?.hyperspace ?? true);
  let jump = $state(0);

  // Performance values in the top bar, as chosen in the settings. With any of them on, the two status
  // chips share one frame, so everything fits beside the tabs: one line each, or both in short form
  // on the first line and the whole shard name on the second. Without a connection
  // there is nothing to show, and the status needs the room (BAD PASSPHRASE).
  let topBar = $derived<TopValue[]>(settings?.topBar ?? []);
  let linked = $derived(conn.state === 'live' || conn.state === 'stale');
  let numbers = $derived(linked ? topNumbers(topBar, panel.perf) : []);
  let shard = $derived(linked && topBar.includes('shard') ? shardText(panel.perf.shard) : null);
  let stacked = $derived(numbers.length > 0 || shard !== null);

  // Tap actions. A tap on a control calls `tap` once, and `tap` asks the app once: this is the
  // only place of the panel that sends. The timers below only clear the feedback from the tile.
  let actions = $derived(link.actions);
  let displayOnly = $derived(actions.status === 'off' || actions.status === 'idle');
  let tappable = $derived(new Set<ControlId>(actions.tappable));
  let feedback: Partial<Record<ControlId, Feedback>> = $state({});
  const clearing = new Map<ControlId, ReturnType<typeof setTimeout>>();
  const actionChip = $derived(
    {
      on: { title: 'TAP ACTIONS', short: 'TAPS', tone: 'ok' },
      idle: { title: 'TAP ACTIONS', short: 'TAPS', tone: 'dim' },
      off: { title: 'DISPLAY ONLY', short: 'TAPS OFF', tone: 'warn' },
      unlisted: { title: 'NO ACTIONS', short: 'NO TAPS', tone: 'warn' },
    }[actions.status],
  );

  async function tap(control: ControlId, confirmed = false) {
    if (settling) return;
    let shown: Feedback | null;
    try {
      shown = feedbackFor(await tapControl(control, confirmed));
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

  let deck: Deck = $derived({ controls: panel.controls, tappable, displayOnly, feedback, tap });

  const POWER_CONTROLS: ControlItem[] = [
    { key: 'power', label: 'POWER', icon: 'power' },
    { key: 'engines', label: 'ENGINES', icon: 'engines' },
    { key: 'shields', label: 'SHIELDS', icon: 'shields' },
    { key: 'weapons', label: 'WEAPONS', icon: 'weapons' },
  ];
  /** How long the TEST key shows an alert. */
  const TEST_MS = 6000;
  const FACES = ['FRONT', 'REAR', 'LEFT', 'RIGHT'];

  let onFoot = $derived(page === 'onfoot' && !setup);

  // The alert that shows is the first; the core sorts them, the worst first (docs/concept/alerts.md).
  let alerts = $derived(link.alerts ?? []);
  // TEST on the SETUP page: the alert shows for a moment, and its action is not sent.
  let tested = $state.raw<Alert | null>(null);
  let shown = $derived(tested ? { alert: tested, more: 0 } : alerts.length > 0 ? { alert: alerts[0], more: alerts.length - 1 } : null);
  let shownDeck = $derived<Deck>(tested ? { ...deck, tap: () => (tested = null) } : deck);
  let testing: ReturnType<typeof setTimeout>;
  function showTest(event: Event) {
    clearTimeout(testing);
    const { alert, sound, voice } = (event as CustomEvent<AlertTest>).detail;
    tested = alert;
    if (sound) void sounds.play(sound, volume, voice);
    testing = setTimeout(() => (tested = null), TEST_MS);
  }
  const dismiss = (id: string) => {
    if (tested) tested = null;
    else dismissAlert(id).catch((error) => console.error('the alert stays open:', error));
  };

  // What is heard: on the PC while its panel shows, on a tablet as its own setting says.
  let heard = $derived((settings?.alertSound ?? false) && (tablet || (settings?.showPanel ?? true)));
  let volume = $derived(settings?.alertVolume ?? 80);
  let voice = $derived(voiceOf(settings?.alertVoice).id);
  let played: number | null = null;
  $effect(() => {
    const sound = link.sound ?? null;
    const on = heard;
    // The settings decide, so a sound waits for them.
    if (settings === null) return;
    untrack(() => {
      if (sound === null || sound.seq === played) return;
      played = sound.seq;
      if (on) void sounds.play(sound, volume, voice);
    });
  });
  $effect(() => {
    if (!heard) sounds.stop();
  });

  // Hits: a short flash of the panel's edge and of what was hit in the ship drawing, and the HIT
  // lamp, all in the colour of the hit. The core sends at most two in a second.
  let hit = $derived(link.hit ?? null);
  let lastHit = $state<HitKind | null>(null);
  let hitLamp = $derived(panel.lamps.some(({ code, level }) => code === 'HIT' && level === 'major'));
  $effect(() => {
    if (hit) lastHit = hit.kind;
    else if (!hitLamp) lastHit = null;
  });
  let shipTop = $derived(
    panel.ship
      ? [panel.ship.manufacturer.toUpperCase(), panel.crew.role].filter(Boolean).join(' · ')
      : (panel.crew.locomotion ?? 'NO SHIP'),
  );
  // Without a ship: the player's handle (On foot mockup), else the place.
  let shipName = $derived(
    panel.ship ? panel.ship.name.toUpperCase() : (panel.player.name ?? panel.crew.location ?? DASH).toUpperCase(),
  );

  // Own greybox top view of the ship in the shield overview, when there is one for this class name.
  let shipModel = $derived(modelFor(panel.ship?.className));
  let shieldPct = $derived(percent(panel.shields.level));
  // The ship's overall health (idea I-036); warning and danger at the same 50 % and 20 % as fuel.
  let hullPct = $derived(percent(panel.hull));
  let faces = $derived(
    FACES.map((name, index) => {
      const pct = panel.shields.powered ? percent(panel.shields.faces[index] ?? null) : null;
      return {
        name,
        value: pct === null ? { text: DASH, unit: '' } : { text: String(pct), unit: '%' },
        tone: (pct === null || pct >= 60 ? '' : pct >= 30 ? 'warn' : pct >= 1 ? 'crit' : 'down') as '' | 'warn' | 'crit' | 'down',
      };
    }),
  );

  onMount(() => {
    window.addEventListener('alert-test', showTest);
    return () => window.removeEventListener('alert-test', showTest);
  });
  onMount(() => {
    let stop = () => {};
    let stopSettings = () => {};
    watchState((state) => (link = state)).then((s) => (stop = s));
    watchSettings((stored) => (settings = stored)).then((s) => (stopSettings = s));
    getInfo().then((info) => (version = versionLabel(info.version, true)), () => {});
    return () => {
      stop();
      stopSettings();
    };
  });
</script>

<!-- No browser menu (Back, Reload, Print …) on the panel: a long touch would open it (bug B-008). -->
<svelte:window
  oncontextmenu={(event) => event.preventDefault()}
  onpointerdowncapture={(event) => (sounds.unlock(), touch.down(event.pointerId, performance.now()))}
  onpointerupcapture={(event) => touch.up(event.pointerId, performance.now())}
  onpointercancelcapture={(event) => touch.up(event.pointerId, performance.now())}
/>

<Stage {...size} stretch={tablet} board={{ tablet, jumping: jump > 0 }} {jump} bind:scale>
  <header>
    <div class="side left">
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
      {#if baseTheme(theme) === 'drake'}<Fan on={panel.controls.power?.on ?? false} />{/if}
      <button type="button" class={['tab cut auto', auto]} role="switch" aria-checked={auto !== 'off'} onclick={tapAuto}>
        <span>AUTO</span><span class="autoword">{auto.toUpperCase()}</span>
      </button>
    </div>
    <nav aria-label="Pages">
      {#each PAGES as item (item.id)}
        <button
          type="button"
          class={["tab cut", { active: page === item.id && !setup, wanted: auto === 'hold' && pages.wanted === item.id }]}
          aria-current={page === item.id && !setup ? 'page' : undefined}
          onclick={() => ((pages = chosen(pages, item.id)), (setup = false))}>{item.title}</button
        >
      {/each}
    </nav>
    <div class="side right">
      <div class={["status", { stacked }]}>
        <div class={["chips", { short: shard !== null }]}>
          <ConnChip {conn} compact={stacked} brief={shard !== null} />
          <div class={["plain-chip", actionChip.tone]} role="status" aria-label={stacked ? actionChip.title : undefined}>
            <span class="dot" aria-hidden="true"></span><span class="title">{shard === null ? actionChip.title : actionChip.short}</span>{#if !stacked}<span class="sub">{version}</span>{/if}
          </div>
        </div>
        {#if shard !== null}<span class={["shard", { stale }]} aria-label="Shard {shard}">{shard}</span>{/if}
      </div>
      {#if numbers.length > 0}<PerfBlock items={numbers} {stale} />{/if}
      <button type="button" class={["tab cut", { active: setup }]} aria-pressed={setup} onclick={() => (setup = !setup)}>SETUP</button>
      {#if !tablet}<QuitButton />{/if}
    </div>
  </header>

  <main class={{ stale: stale && !setup, foot: onFoot, short: onFoot && shown, settling: settling && !setup }}>
    <Hyperspace quantum={panel.quantum} live={conn.state === 'live'} enabled={hyperspace} {theme} {scale} foot={onFoot} centre={tablet ? [939, 350] : [onFoot ? 1016 : 974, 360]} onamount={(amount) => (jump = amount)} />
    {#if setup}
      {#if me}<TabletSetup {me} {link} {settings} {version} onchange={change} />
      {:else}<SetupPage {link} {theme} {auto} {page} />{/if}
    {:else if page === 'quantum'}
      <QuantumPage {panel} {deck} />
    {:else if page === 'landing'}
      <LandingPage {panel} {deck} />
    {:else if page === 'mining'}
      <MiningPage {panel} {deck} />
    {:else if page === 'salvage'}
      <SalvagePage {panel} {deck} />
    {:else if page === 'onfoot'}
      <OnFootPage {panel} {deck} />
    {:else}
      <FlightPage {panel} {deck} />
    {/if}

    {#if !onFoot && !setup}
    <div class="shields">
      <Section title="SHIELDS">
        {#snippet right()}
          {#if panel.ship === null}<Chip text={DASH} tone="dim" />
          {:else if !panel.shields.powered}<Chip text="OFF" tone="dim" />
          {:else}<Chip text={shieldPct === null ? DASH : `${shieldPct} %`} />{/if}
        {/snippet}
        <div class="shieldbody">
          <ShieldDiagram faces={panel.shields.faces} powered={panel.shields.powered} model={shipModel} size={tablet ? 220 : 190} {hit} />
          <div class="faces">
            {#each faces as face (face.name)}
              <Stat label={face.name} value={face.value} size={32} tone={face.tone} />
            {/each}
            <div class="hull"><Bar label="HULL" pct={hullPct} tone={fuelTone(hullPct)} /></div>
          </div>
        </div>
      </Section>
    </div>
    <div class="power">
      <Section>
        <div class="grid4">
          {#each POWER_CONTROLS as item (item.key)}
            <ControlTile {item} {deck} size="s" />
          {/each}
        </div>
      </Section>
    </div>
    {/if}
  </main>

  {#if !onFoot || shown}
    <footer aria-label="Annunciators" class={{ stale, split: shown }}>
      {#each panel.lamps as lamp, i (lamp.code)}
        {#if i === 5 && shown}<AlertStrip {...shown} deck={shownDeck} test={tested !== null} ondismiss={() => dismiss(shown!.alert.id)} />{/if}
        {#if !onFoot}<Lamp {lamp} hit={lamp.code === 'HIT' && lamp.level === 'major' ? lastHit : null} />{/if}
      {/each}
    </footer>
  {/if}
  {#if shown?.alert.level === 'critical'}<div class="glow" aria-hidden="true" style:--glow={shown.alert.hit ? `var(--hit-${shown.alert.hit})` : undefined}></div>{/if}
  {#if hit}{#key hit.seq}<div class="struck" aria-hidden="true" style:--glow="var(--hit-{hit.kind})"></div>{/key}{/if}
  {#if theme === 'greys'}<Cables {scale} page={setup ? 'setup' : page} />{/if}
</Stage>

<style>
  /* ---- top bar
     Three parts: brand and ship on the left, the page tabs in the centre, the chips and SETUP on
     the right. The two sides always have the same width, so the tabs stay centred and do not move
     when a chip changes its text (bug B-005: CONNECTING, OFFLINE, LIVE). */
  header {
    height: 64px;
    flex: none;
    box-sizing: border-box;
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr);
    align-items: center;
    gap: 16px;
    padding: 0 16px;
    background: var(--bar, var(--panel));
    border-bottom: 1px solid var(--line);
  }
  .side {
    display: flex;
    align-items: center;
    gap: 16px;
    min-width: 0;
  }
  .side.right {
    justify-content: flex-end;
    gap: 10px;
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
  /* The ship name takes what is left of the left side and ends in "…". */
  .ship {
    min-width: 0;
    flex: 1 1 0;
  }
  .ship .small {
    overflow: hidden;
    text-overflow: ellipsis;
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
    flex: none;
    display: flex;
    gap: 6px;
  }
  .tab {
    --c: 8px;
    margin: 0;
    font-family: inherit;
    appearance: none;
    touch-action: manipulation;
    -webkit-tap-highlight-color: transparent;
    --bg-fill: transparent;
    height: 48px;
    padding: 0 10px;
    display: flex;
    align-items: center;
    color: var(--txt);
    font-size: 16px;
    font-weight: 600;
    letter-spacing: 0.06em;
    white-space: nowrap;
    flex: none;
  }
  button.tab {
    cursor: pointer;
  }
  button.tab:active {
    filter: brightness(1.35);
  }
  button.tab:focus-visible {
    outline: none;
  }
  .tab.active {
    --bc: var(--acc);
    --bg-fill: var(--acc);
    color: var(--acc-txt);
  }
  /* AUTO stands beside the tabs but belongs to the left side: so the tabs stay centred, and the
     right side keeps its room for the shard and the numbers. */
  .auto {
    flex-direction: column;
    justify-content: center;
    gap: 1px;
    width: 64px;
    padding: 0;
    margin-right: -10px;
    line-height: 1;
  }
  .autoword {
    font-size: 15px;
    font-weight: 700;
  }
  .auto.on {
    --bc: var(--acc);
    color: var(--acc);
  }
  .auto.hold,
  .tab.wanted {
    --bc: var(--warn);
    color: var(--warn);
  }
  .auto.off {
    --bs: dashed;
    color: var(--dim);
  }
  .status {
    min-width: 0;
  }
  .chips {
    display: flex;
    gap: 10px;
    min-width: 0;
  }
  .status.stacked {
    display: flex;
    flex-direction: column;
    justify-content: center;
    height: 48px;
    box-sizing: border-box;
    padding: 0 8px;
    border: 1px solid var(--line);
  }
  .stacked .chips:not(.short) {
    flex-direction: column;
    gap: 0;
  }
  /* 14 px as the other small lines of the top bar (16 px in the themes with a narrow typeface):
     24 characters fit beside four numbers. */
  .shard {
    font-size: 14px;
    font-weight: 600;
    font-stretch: 85%;
    letter-spacing: -0.02em;
    line-height: 21px;
    color: var(--dim);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .stacked :global(.chip),
  .stacked .plain-chip {
    height: 21px;
    padding: 0;
    border: none;
  }
  .stacked :global(.title),
  .stacked :global(.sub) {
    font-size: 16px !important;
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
    flex: none;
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

  /* ---- three zones: the page fills the left, the centre and the lower right */
  main {
    flex: 1;
    min-height: 0;
    display: grid;
    grid-template-columns: 568px minmax(0, 1fr) 540px;
    grid-template-rows: minmax(0, 1fr) 110px 158px;
    gap: 12px;
    padding: 12px 12px 0;
  }
  /* Stale: the last values stay, dimmed, so they are not taken for live data. */
  .stale {
    opacity: 0.5;
  }
  main > :global(.zone-left) {
    grid-column: 1;
    grid-row: 1 / -1;
  }
  main > :global(.zone-centre) {
    grid-column: 2;
    grid-row: 1 / -1;
  }
  /* After an automatic page change: the new page fades in and takes no taps yet. */
  main.settling {
    pointer-events: none;
  }
  main.settling > :global(:is(.zone-left, .zone-centre, .zone-third)) {
    animation: settle 0.4s ease-out;
  }
  @keyframes settle {
    from {
      opacity: 0.15;
    }
  }
  /* On foot: a narrower right column (Martin's resize, 456 px) and no lamp row below. */
  main.foot {
    grid-template-columns: 568px minmax(0, 1fr) 456px;
    padding: 12px;
  }
  /* An alert below the On foot page: its strip brings the lower margin. */
  main.foot.short {
    padding-bottom: 0;
  }
  .shields,
  main > :global(.zone-shields) {
    grid-column: 3;
    grid-row: 1;
  }
  .power,
  main > :global(.zone-power) {
    grid-column: 3;
    grid-row: 2;
  }
  main > :global(.zone-third) {
    grid-column: 3;
    grid-row: 3;
  }
  main > :global(div) {
    display: flex;
    min-width: 0;
    min-height: 0;
  }
  main > :global(div > section) {
    flex: 1;
  }

  .grid4 {
    flex: 1;
    min-height: 0;
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 10px;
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
  .hull {
    grid-column: 1 / -1;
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
    background: var(--bar, none);
  }
  /* An alert is open (decision U4): the lamps move to the edges, five on each side. */
  footer.split > :global(.lamp) {
    flex: 0 0 84px;
    font-size: 19px;
    letter-spacing: 0.02em;
  }
  /* A critical alert is seen from the corner of the eye: the edge of the panel pulses, once a second. */
  .glow,
  .struck {
    --glow: var(--crit);
    position: absolute;
    inset: 0;
    z-index: 5;
    pointer-events: none;
    box-shadow:
      inset 0 0 0 5px var(--glow),
      inset 0 0 70px 6px color-mix(in srgb, var(--glow) 65%, transparent);
    animation: glow 1s ease-in-out infinite;
  }
  /* One hit: one short flash, wider than the pulse of an alert. */
  .struck {
    z-index: 6;
    opacity: 0;
    box-shadow:
      inset 0 0 0 9px var(--glow),
      inset 0 0 130px 14px color-mix(in srgb, var(--glow) 75%, transparent);
    animation: struck 0.38s ease-out;
  }
  @keyframes struck {
    0%,
    25% {
      opacity: 1;
    }
  }
  @keyframes glow {
    50% {
      opacity: 0.25;
    }
  }
</style>
