<script lang="ts">
  // On foot page (boards "Layout A · On foot page" and "… · emote picker", Martin's decisions of
  // 2026-12-21): personal controls on the left (EMOTES swaps them for the emote picker until one is
  // chosen), the vitals in the centre, and on the right, in place of shields and power, the
  // location list, credits and the tracked contract. No lamp row (App.svelte).
  import Chip from '../lib/Chip.svelte';
  import Section from '../lib/Section.svelte';
  import Stat from '../lib/Stat.svelte';
  import Tile from '../lib/Tile.svelte';
  import { DASH, locationLines, whole } from '../lib/format';
  import type { Control, Emote, EmoteId, PanelState } from '../lib/types';
  import ControlGrid from './ControlGrid.svelte';
  import type { ControlItem, Deck } from './deck';
  import VitalsPanel from './VitalsPanel.svelte';

  let { panel, deck }: { panel: PanelState; deck: Deck } = $props();

  const PERSONAL_CONTROLS: ControlItem[] = [
    { key: 'mobiglas', label: 'MOBIGLAS', icon: 'mobiglas', kind: 'press', state: 'playerPress' },
    { key: 'helmet', label: 'HELMET', icon: 'helmet', kind: 'press', state: 'playerPress' },
    { key: 'flashlight', label: 'FLASHLIGHT', icon: 'flashlight', kind: 'press', state: 'playerPress' },
    { key: 'starmap', label: 'STARMAP', icon: 'starmap', kind: 'press' },
    { key: 'inventory', label: 'INVENTORY', icon: 'inventory', kind: 'press', state: 'playerPress' },
    { key: 'visorWipe', label: 'VISOR WIPE', icon: 'visorWipe', kind: 'press', state: 'playerPress' },
  ];

  // No PUSH TO TALK: the game does not offer the voice actions to the API (B-002); Martin chose to
  // drop the tile (2026-12-21). LAST EMOTE takes two cells instead.

  // All 34 emotes of the game's action list, most used first, 9 per page (mockup).
  const EMOTE_PAGES: Emote[][] = [
    ['wave', 'salute', 'cheer', 'agree', 'disagree', 'clap', 'point', 'bow', 'greet'],
    ['come', 'wait', 'attention', 'atEase', 'laugh', 'dance', 'sit', 'whistle', 'flex'],
    ['angry', 'blah', 'bored', 'burp', 'chicken', 'cry', 'failure', 'flirt', 'gasp'],
    ['gloat', 'launch', 'rude', 'sleep', 'smell', 'taunt', 'threaten'],
  ];
  const emoteId = (emote: Emote) => `emote${emote[0].toUpperCase()}${emote.slice(1)}` as EmoteId;
  const emoteName = (emote: Emote) => (emote === 'atEase' ? 'AT EASE' : emote.toUpperCase());

  // The last emote is kept on this device, so LAST EMOTE repeats it after a restart too.
  const STORE = 'glassorb.lastEmote';
  const ALL: Emote[] = EMOTE_PAGES.flat();
  const stored = typeof localStorage === 'undefined' ? null : localStorage.getItem(STORE);
  let lastEmote: Emote = $state(ALL.includes(stored as Emote) ? (stored as Emote) : 'wave');
  let picking = $state(false);
  let emotePage = $state(0);

  function sendEmote(emote: Emote) {
    deck.tap(emoteId(emote));
    lastEmote = emote;
    localStorage.setItem(STORE, emote);
    picking = false;
  }
  function turn(by: number) {
    emotePage = (emotePage + by + EMOTE_PAGES.length) % EMOTE_PAGES.length;
  }

  let player = $derived(panel.player);
  // A tile that shows a word of the panel's own while the game reports a player character.
  const word = (text: string): Control | null => (panel.controls.playerPress ? { text, on: false, switchable: true } : null);
  // Opening the picker and turning its pages only changes what the panel shows.
  const OPEN: Control = { text: 'OPEN', on: false, switchable: true };
  const pageWord = (page: number): Control => ({ text: `${page + 1} / ${EMOTE_PAGES.length}`, on: false, switchable: true });
  const BACK: Control = { text: 'BACK', on: false, switchable: true };

  let where = $derived(locationLines(panel.place.path));
  let zone = $derived(
    panel.place.armistice === null
      ? { text: DASH, tone: 'dim' as const }
      : panel.place.armistice
        ? { text: 'ARMISTICE ZONE', tone: 'ok' as const }
        : { text: 'NO ARMISTICE', tone: 'dim' as const },
  );
  let contract = $derived(player.contract);
</script>

<div class="zone-left">
  {#if picking}
    <Section title="EMOTES">
      {#snippet right()}<Chip text="PAGE {emotePage + 1} / {EMOTE_PAGES.length}" tone="accent" />{/snippet}
      <div class="picker">
        <div class="grid9">
          {#each EMOTE_PAGES[emotePage] as emote (emote)}
            <Tile
              label={emoteName(emote)}
              icon="emote"
              control={panel.controls.playerPress}
              kind="press"
              tappable={deck.tappable.has(emoteId(emote))}
              displayOnly={deck.displayOnly}
              feedback={deck.feedback[emoteId(emote)] ?? null}
              ontap={() => sendEmote(emote)}
            />
          {/each}
        </div>
        <div class="nav">
          <Tile label="◀ PAGE" control={pageWord((emotePage + EMOTE_PAGES.length - 1) % EMOTE_PAGES.length)} kind="press" size="s" tappable ontap={() => turn(-1)} />
          <Tile label="CLOSE" control={BACK} kind="press" size="s" tappable ontap={() => (picking = false)} />
          <Tile label="PAGE ▶" control={pageWord((emotePage + 1) % EMOTE_PAGES.length)} kind="press" size="s" tappable ontap={() => turn(1)} />
        </div>
      </div>
    </Section>
  {:else}
    <Section title="PERSONAL CONTROLS">
      <div class="grid9">
        <ControlGrid items={PERSONAL_CONTROLS} {deck} />
        <div class="wide">
          <Tile
            label="LAST EMOTE"
            icon="emote"
            control={word(emoteName(lastEmote))}
            kind="press"
            tappable={deck.tappable.has(emoteId(lastEmote))}
            displayOnly={deck.displayOnly}
            feedback={deck.feedback[emoteId(lastEmote)] ?? null}
            ontap={() => deck.tap(emoteId(lastEmote))}
          />
        </div>
        <Tile label="EMOTES" icon="emotes" control={OPEN} kind="press" tappable ontap={() => ((emotePage = 0), (picking = true))} />
      </div>
    </Section>
  {/if}
</div>

<div class="zone-centre">
  <VitalsPanel {player} />
</div>

<div class="zone-shields">
  <Section title="LOCATION">
    {#snippet right()}<Chip text={zone.text} tone={zone.tone} />{/snippet}
    <div class="lines">
      {#each [['SYSTEM', where.system], ['BODY', where.body], ['PLACE', where.place], ['JURISDICTION', panel.place.jurisdiction ?? DASH]] as [label, value] (label)}
        <div class="line">
          <span class="label">{label}</span>
          <span class={["lv", { empty: value === DASH }]}>{value}</span>
        </div>
      {/each}
    </div>
  </Section>
</div>

<div class="zone-power">
  <Section>
    <div class="wallet">
      <Stat label="BALANCE" value={whole(player.balance, 'aUEC')} size={32} />
      <Stat label="CRIMESTAT" value={whole(player.crimeStat)} size={32} tone={player.crimeStat ? 'warn' : ''} />
    </div>
  </Section>
</div>

<div class="zone-third">
  <Section title="TRACKED CONTRACT">
    {#snippet right()}
      {#if contract && contract.total > 0}<Chip text="{contract.completed} / {contract.total}" tone="accent" />{/if}
    {/snippet}
    <div class="lines contract">
      <div class="line">
        <span class="label">TITLE</span>
        <span class={["lv", { empty: !contract }]}>{contract?.title || DASH}</span>
      </div>
      {#if contract?.objective}
        <div class="line">
          <span class="label">OBJECTIVE</span>
          <span class="lv small">{contract.objective}</span>
        </div>
      {/if}
    </div>
  </Section>
</div>

<style>
  /* ControlGrid brings its own 3 × 3 grid; here it fills the first six cells of this one. */
  .grid9 {
    flex: 1;
    min-height: 0;
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    grid-template-rows: repeat(3, minmax(0, 1fr));
    gap: 10px;
  }
  .grid9 > :global(.grid9) {
    display: contents;
  }
  .wide {
    grid-column: span 2;
    display: grid;
    min-width: 0;
    min-height: 0;
  }
  .picker {
    flex: 1;
    min-height: 0;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .nav {
    height: 96px;
    flex: none;
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 10px;
  }
  .lines {
    flex: 1;
    min-height: 0;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .contract {
    justify-content: center;
    gap: 4px;
  }
  .line {
    display: flex;
    flex-direction: column;
    min-width: 0;
  }
  .lv {
    font-size: 22px;
    font-weight: 600;
    line-height: 1.15;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .lv.small {
    font-size: 18px;
    color: var(--dim);
  }
  .lv.empty {
    color: var(--dim);
  }
  .wallet {
    flex: 1;
    min-height: 0;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
  }
</style>
