<script lang="ts">
  // The lower right panel of the Flight page: QUANTUM in NAV, DEFENCE in SCM and
  // stealth (decision U5).
  import Chip from '../lib/Chip.svelte';
  import JumpTrack from '../lib/JumpTrack.svelte';
  import Section from '../lib/Section.svelte';
  import Stat from '../lib/Stat.svelte';
  import { DASH, distance, duration, quantumStatus } from '../lib/format';
  import type { PanelState } from '../lib/types';
  import ControlTile from './ControlTile.svelte';
  import Engage from './Engage.svelte';
  import type { ControlItem, Deck } from './deck';

  let { panel, deck }: { panel: PanelState; deck: Deck } = $props();

  const DEFENCE_CONTROLS: ControlItem[] = [
    { key: 'gimbals', label: 'GIMBALS', icon: 'gimbals' },
    { key: 'pip', label: 'PIP', icon: 'pip', kind: 'press' },
    { key: 'stagger', label: 'STAGGER', icon: 'stagger' },
  ];

  let f = $derived(panel.flight);
  let q = $derived(panel.quantum);
  let qStatus = $derived(quantumStatus(q));
  let jumping = $derived(qStatus.phase === 'aligning' || qStatus.phase === 'travelling');
  let dist = $derived(distance(q.distanceM));
  let eta = $derived(duration(q.etaSeconds));
  let modePanel = $derived(f.masterMode === null ? 'none' : f.masterMode === 'NAV' ? 'quantum' : 'defence');
</script>

{#if modePanel === 'quantum'}
  <Section title="QUANTUM">
    {#snippet right()}<Chip text={qStatus.text} tone={qStatus.tone} />{/snippet}
    <div class="qrow">
      <div class="qinfo">
        <span class={["dest", { empty: !q.destination }]}>{q.destination ?? DASH}</span>
        {#if jumping}
          <!-- During the jump the route needs a line of its own: the labels move beside the readings. -->
          <div class="qline">
            <span class="label">DIST</span>
            <span class={["qval num", { empty: dist.text === DASH }]}>{dist.text}{#if dist.unit}<span class="unit">{dist.unit}</span>{/if}</span>
            <span class="label">ETA</span>
            <span class={["qval num", { empty: eta === DASH }]}>{eta}</span>
          </div>
          <JumpTrack progress={q.progress} label="JUMP PROGRESS" size="s" />
        {:else}
          <div class="qstats">
            <Stat label="DISTANCE" value={dist} size={30} />
            <Stat label="ETA" value={{ text: eta, unit: '' }} size={30} />
          </div>
        {/if}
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

<style>
  .grid3 {
    flex: 1;
    min-width: 0;
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 10px;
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
  .qline {
    display: flex;
    align-items: baseline;
    gap: 10px;
    white-space: nowrap;
  }
  .qval {
    font-size: 28px;
    font-weight: 600;
    line-height: 1;
    margin-right: 14px;
  }
  .qval.empty {
    color: var(--dim);
  }
  .unit {
    font-size: 16px;
    font-weight: 500;
    color: var(--dim);
    margin-left: 5px;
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
