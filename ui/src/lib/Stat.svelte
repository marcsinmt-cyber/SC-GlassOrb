<script lang="ts">
  import type { Shown } from './format';
  import { DASH } from './format';

  let { label, value, size = 40, tone = '' }: { label: string; value: Shown; size?: number; tone?: '' | 'warn' | 'crit' | 'down' } = $props();
  let empty = $derived(value.text === DASH);
</script>

<div class="stat">
  <span class="label">{label}</span>
  <span class={["value num", tone, { empty }]} style:font-size="{size}px">
    {#if empty && size >= 64}<span class="bigdash">{DASH}</span>{:else}{value.text}{/if}{#if value.unit && !empty}<span class="unit" style:font-size="{Math.max(16, Math.floor(size * 0.45))}px">{value.unit}</span>{/if}
  </span>
</div>

<style>
  .stat {
    display: flex;
    flex-direction: column;
    gap: 4px;
    min-width: 0;
  }
  .value {
    font-weight: 600;
    line-height: 1;
    white-space: nowrap;
    color: var(--txt);
  }
  .unit {
    font-weight: 500;
    color: var(--dim);
    margin-left: 6px;
  }
  .empty {
    color: var(--dim);
  }
  /* A full-size dash in a large reading looks like a bar; half size keeps the line height. */
  .bigdash {
    font-size: 0.5em;
    vertical-align: 0.3em;
  }
  .warn {
    color: var(--warn);
  }
  .crit {
    color: var(--crit);
  }
  /* A shield that is down: yellow, as the hits on it. Red is for the hull. */
  .down {
    color: var(--hit-down);
  }
</style>
