<script lang="ts">
  // One value of the vitals panel with its symbol, optionally a bar for a level in percent.
  // `right`: mirrored, the symbol on the right (the column right of the figure).
  import Icon from '../lib/Icon.svelte';
  import type { IconName } from '../lib/icons';
  import { DASH, type Shown } from '../lib/format';

  let {
    icon,
    label,
    value,
    pct = undefined,
    tone = '',
    right = false,
  }: {
    icon: IconName;
    label: string;
    value: Shown;
    /** Draw a bar; null: no reading. */
    pct?: number | null;
    tone?: '' | 'warn' | 'crit';
    right?: boolean;
  } = $props();
</script>

<div class={["cell", tone, { right }]}>
  <span class="sym"><Icon name={icon} size={32} /></span>
  <div class="text">
    <span class="name">{label}</span>
    <span class={["value num", { empty: value.text === DASH }]}>{value.text}{#if value.unit && value.text !== DASH}<span class="unit">{value.unit}</span>{/if}</span>
    {#if pct !== undefined}<div class="bar"><div class="fill" style:width="{pct ?? 0}%"></div></div>{/if}
  </div>
</div>

<style>
  .cell {
    display: flex;
    gap: 10px;
    align-items: flex-start;
    min-width: 0;
  }
  .right {
    flex-direction: row-reverse;
  }
  .sym {
    color: var(--acc);
    display: flex;
    flex: none;
  }
  .text {
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: 3px;
  }
  .right .text {
    align-items: flex-end;
  }
  .name {
    font-size: 16px;
    font-weight: 600;
    letter-spacing: 0.04em;
    color: var(--dim);
    white-space: nowrap;
  }
  .value {
    font-size: 26px;
    font-weight: 600;
    line-height: 1;
    white-space: nowrap;
    color: var(--txt);
  }
  .value.empty {
    color: var(--dim);
  }
  .unit {
    font-size: 16px;
    font-weight: 500;
    color: var(--dim);
    margin-left: 4px;
  }
  .bar {
    align-self: stretch;
    height: 8px;
    margin-top: 6px;
    background: var(--raised);
    border: 1px solid var(--line);
    overflow: hidden;
  }
  .fill {
    height: 100%;
    background: var(--acc);
  }
  .warn .sym,
  .warn .value {
    color: var(--warn);
  }
  .warn .fill {
    background: var(--warn);
  }
  .crit .sym,
  .crit .value {
    color: var(--crit);
  }
  .crit .fill {
    background: var(--crit);
  }
</style>
