<script lang="ts">
  // One control tile. It shows the state the game reports (never an assumed one).
  // In this build the tile only displays; tap actions come with the action gateway.
  import Icon from './Icon.svelte';
  import type { IconName } from './icons';
  import type { Control } from './types';

  let {
    label,
    icon,
    control,
    size = 'm',
    kind = 'toggle',
  }: {
    label: string;
    icon: IconName;
    /** null: the game sends no state for this control. */
    control: Control | null;
    size?: 's' | 'm';
    /** toggle: on/off with indicator bar. press: a momentary button that shows a word. */
    kind?: 'toggle' | 'press';
  } = $props();

  let look = $derived(
    control === null ? 'na' : !control.switchable ? 'locked' : kind === 'toggle' && control.on ? 'on' : 'off',
  );
  let long = $derived(size === 'm' && Math.max(...label.split(' ').map((word) => word.length)) >= 9);
</script>

<div
  class={["tile cut", size, look, { lit: control?.on && kind === 'toggle', long }]}
  role="group"
  aria-label="{label}: {control?.text ?? 'not available'}"
>
  <span class="top">
    <span class="name">{label}</span>
    {#if size === 'm'}<Icon name={icon} size={32} />{/if}
  </span>
  <span class="bottom">
    <span class="state">{control?.text ?? 'N/A'}</span>
    {#if size === 's'}<Icon name={icon} size={24} />{/if}
  </span>
  {#if control !== null && kind === 'toggle'}<span class="led" aria-hidden="true"></span>{/if}
</div>

<style>
  .tile {
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    align-items: stretch;
    gap: 4px;
    min-width: 0;
    min-height: 0;
    color: var(--dim);
  }
  .m {
    padding: 12px 14px;
  }
  .s {
    padding: 8px 12px;
  }
  .top,
  .bottom {
    display: flex;
    justify-content: space-between;
    gap: 6px;
  }
  .top {
    align-items: flex-start;
  }
  .bottom {
    align-items: center;
  }
  .name {
    flex: 1;
    min-width: 0;
    font-weight: 600;
    letter-spacing: 0.06em;
    line-height: 1.1;
    color: var(--txt);
  }
  .m .name {
    font-size: 19px;
  }
  .m.long .name {
    font-size: 16px;
    letter-spacing: 0.02em;
  }
  .s .name {
    font-size: 16px;
  }
  .state {
    font-weight: 700;
    line-height: 1;
    white-space: nowrap;
  }
  .m .state {
    font-size: 30px;
  }
  .s .state {
    font-size: 24px;
  }
  .led {
    height: 6px;
    background: var(--led-off);
  }
  .s .led {
    height: 4px;
  }

  .on {
    --bc: var(--acc);
    --bg-fill: var(--raised-on);
    color: var(--acc);
  }
  .on .state {
    color: #fff;
  }
  .lit .led {
    background: var(--acc);
  }
  /* The game reports the state but it cannot be switched right now. */
  .locked {
    --bs: dashed;
  }
  .locked .name {
    color: var(--dim);
  }
  .locked.lit .state {
    color: var(--txt);
  }
  .na {
    --bs: dashed;
  }
  .na .name {
    color: var(--dim);
  }
</style>
