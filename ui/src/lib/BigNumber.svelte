<script lang="ts">
  // A large reading with its label, as the speed of the Flight page. A dash when there is no data.
  import { DASH, type Shown } from './format';

  let { label, value, size = 128 }: { label: string; value: Shown; size?: number } = $props();
  let empty = $derived(value.text === DASH);
</script>

<div class="bignum">
  <span class="label">{label}</span>
  <span class={["value num", { empty }]} style:font-size="{size}px">
    {#if empty}<span class="dash" style:font-size="{size / 2}px">{DASH}</span>{:else}{value.text}{/if}{#if value.unit}<span
        class="unit"
        style:font-size="{Math.floor(size * 0.26)}px">{value.unit}</span
      >{/if}
  </span>
</div>

<style>
  .bignum {
    display: flex;
    flex-direction: column;
    gap: 4px;
    flex: none;
  }
  .value {
    font-weight: 700;
    line-height: 0.82;
    white-space: nowrap;
  }
  .value.empty {
    color: var(--dim);
  }
  .dash {
    vertical-align: 0.28em;
    margin-right: 0.4em;
  }
  .unit {
    font-weight: 500;
    color: var(--dim);
    margin-left: 10px;
  }
</style>
