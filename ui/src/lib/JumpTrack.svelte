<script lang="ts">
  // The progress of a quantum jump as a route: the start on the left, the destination ring on
  // the right and the ship marker on its way between them. `progress` is 0 to 1, `null` while it
  // is not known (the app joined the jump after it began). The small size is the route alone,
  // for the QUANTUM panel of the Flight page.
  import { DASH, percent } from './format';

  let {
    progress,
    label = 'JUMP PROGRESS',
    size = 'l',
  }: { progress: number | null; label?: string; size?: 'l' | 's' } = $props();

  let pct = $derived(percent(progress));
  let arrived = $derived(pct === 100);
</script>

<div
  class={["jump", size]}
  role="meter"
  aria-label={label}
  aria-valuemin={0}
  aria-valuemax={100}
  aria-valuenow={pct ?? undefined}
>
  {#if size === 'l'}
    <div class="head">
      <span class="label">{label}</span>
      <span class={["pct num", { empty: pct === null }]}>{pct === null ? DASH : `${pct} %`}</span>
    </div>
  {/if}
  <div class="track">
    <div class="route">
      <div class="rest"></div>
      {#each [25, 50, 75] as tick (tick)}
        <div class="tick" style:left="{tick}%"></div>
      {/each}
      {#if pct !== null}
        <div class="done" style:width="{pct}%"></div>
      {/if}
      <div class="start"></div>
      <div class={["goal", { arrived }]}></div>
      {#if pct !== null && !arrived}
        <svg class="ship" style:left="{pct}%" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M21 12L4 19l4-7-4-7z" />
        </svg>
      {/if}
    </div>
  </div>
</div>

<style>
  .jump {
    --start: 12px;
    --ship: 40px;
    --goal: 28px;
    --line-w: 6px;
    display: flex;
    flex-direction: column;
    gap: 6px;
    min-width: 0;
  }
  .jump.s {
    --ship: 22px;
    --goal: 16px;
    --line-w: 4px;
    --start: 8px;
  }
  .head {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
  }
  .pct {
    font-size: 24px;
    font-weight: 600;
    line-height: 1;
  }
  .empty {
    color: var(--dim);
  }
  .track {
    height: var(--ship);
    position: relative;
  }
  /* The route runs from the ship's place at the start to the centre of the destination ring,
     so the ship never sticks out of the panel. */
  .route {
    position: absolute;
    top: 50%;
    left: calc(var(--ship) / 2);
    right: calc(var(--goal) / 2);
  }
  .rest {
    position: absolute;
    left: 0;
    right: 0;
    top: -1px;
    border-top: 2px dashed var(--line);
  }
  .tick {
    position: absolute;
    top: -7px;
    width: 2px;
    height: 14px;
    margin-left: -1px;
    background: var(--line);
  }
  .s .tick {
    top: -5px;
    height: 10px;
  }
  .done {
    position: absolute;
    left: 0;
    top: calc(var(--line-w) / -2);
    height: var(--line-w);
    background: var(--acc);
    transition: width 0.3s linear;
  }
  .start {
    position: absolute;
    left: calc(var(--start) / -2);
    top: calc(var(--start) / -2);
    width: var(--start);
    height: var(--start);
    background: var(--acc);
    transform: rotate(45deg);
  }
  .goal {
    position: absolute;
    right: calc(var(--goal) / -2);
    top: calc(var(--goal) / -2);
    width: var(--goal);
    height: var(--goal);
    box-sizing: border-box;
    border: 3px solid var(--acc);
    border-radius: 50%;
    background: var(--panel);
  }
  .goal.arrived {
    background: var(--acc);
  }
  .ship {
    position: absolute;
    top: calc(var(--ship) / -2);
    width: var(--ship);
    height: var(--ship);
    margin-left: calc(var(--ship) / -2);
    fill: var(--acc);
    stroke: var(--bg);
    stroke-width: 1.5;
    stroke-linejoin: round;
    transition: left 0.3s linear;
  }
</style>
