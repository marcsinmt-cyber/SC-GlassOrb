<script lang="ts">
  import { DASH } from './format';

  let { label, pct, tone = '' }: { label: string; pct: number | null; tone?: '' | 'warn' | 'crit' } = $props();
</script>

<div class="bar" role="meter" aria-label={label} aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct ?? undefined}>
  <div class="head">
    <span class="label">{label}</span>
    <span class={["pct num", { empty: pct === null }]}>{pct === null ? DASH : `${pct} %`}</span>
  </div>
  <div class="track"><div class="fill {tone}" style:width="{pct ?? 0}%"></div></div>
</div>

<style>
  .bar {
    display: flex;
    flex-direction: column;
    gap: 6px;
    min-width: 0;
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
    height: 14px;
    background: var(--raised);
    border: 1px solid var(--line);
    overflow: hidden;
  }
  .fill {
    height: 100%;
    background: var(--acc);
  }
  .warn {
    background: var(--warn);
  }
  .crit {
    background: var(--crit);
  }
</style>
