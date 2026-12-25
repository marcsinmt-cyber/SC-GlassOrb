<script lang="ts">
  // The performance numbers in the top bar, small label over the value. Every cell has a fixed
  // width, so nothing moves when a value gains a digit.
  import type { Shown } from '../lib/format';
  import type { TopValue } from '../lib/types';

  let { items, stale }: { items: { id: TopValue; label: string; value: Shown }[]; stale: boolean } = $props();
</script>

<div class={['perf', { stale }]} role="group" aria-label="Performance">
  {#each items as item (item.id)}
    <div class="cell {item.id}">
      <span class="small">{item.label}</span>
      <span class="value num">{item.value.text}{#if item.value.unit}<span class="unit">{item.value.unit}</span>{/if}</span>
    </div>
  {/each}
</div>

<style>
  .perf {
    flex: none;
    display: flex;
    gap: 10px;
    height: 48px;
    box-sizing: border-box;
    padding: 0 8px;
    align-items: center;
    border: 1px solid var(--line);
    white-space: nowrap;
  }
  .stale .value {
    opacity: 0.5;
  }
  .cell {
    display: flex;
    flex-direction: column;
    gap: 2px;
    line-height: 1.05;
  }
  .small {
    font-size: 14px;
    font-weight: 600;
    letter-spacing: 0.02em;
    color: var(--dim);
  }
  .value {
    font-size: 20px;
    font-weight: 700;
  }
  .unit {
    margin-left: 3px;
    font-size: 14px;
    font-weight: 500;
    color: var(--dim);
  }
  /* Room for 144, 253 ms and 16.0 GB. */
  .fps {
    min-width: 38px;
  }
  .ping {
    min-width: 60px;
  }
  .vram {
    min-width: 64px;
  }
</style>
