<script lang="ts">
  // One control tile. It shows the state the game reports (never an assumed one).
  // A tap calls `ontap` once; the tile itself sends nothing. What became of the tap comes back
  // as `feedback`: a short flash when the game took the input, a word when it did not.
  // A `hold` tile (an action that cannot be taken back) ignores taps: it calls `onconfirm` once,
  // after the finger stayed on it for `holdMs`. Lifting or sliding off earlier cancels.
  import { onDestroy } from 'svelte';
  import Icon from './Icon.svelte';
  import type { IconName } from './icons';
  import type { Feedback } from './taps';
  import type { Control } from './types';

  let {
    label,
    icon,
    control,
    size = 'm',
    kind = 'toggle',
    tappable = false,
    displayOnly = false,
    feedback = null,
    holdMs = 2000,
    ontap,
    onconfirm,
  }: {
    label: string;
    icon?: IconName;
    /** null: the game sends no state for this control. */
    control: Control | null;
    size?: 's' | 'm';
    /** toggle: on/off with indicator bar. press: a momentary button that shows a word.
     *  hold: hold to confirm. */
    kind?: 'toggle' | 'press' | 'hold';
    /** A tap would send the action right now. */
    tappable?: boolean;
    /** The whole panel only displays (actions off or no connection): no tile looks locked for it. */
    displayOnly?: boolean;
    feedback?: Feedback | null;
    holdMs?: number;
    ontap?: () => void;
    onconfirm?: () => void;
  } = $props();

  // Hold to confirm: 0 to 1 while the finger is on the tile.
  let progress = $state(0);
  let holding: { start: number; frame: number } | null = null;

  function step(now: number) {
    if (holding === null) return;
    progress = Math.min(1, (now - holding.start) / holdMs);
    if (progress >= 1) {
      holding = null;
      progress = 0;
      onconfirm?.();
    } else {
      holding.frame = requestAnimationFrame(step);
    }
  }
  function startHold(event: PointerEvent) {
    if (kind !== 'hold' || !tappable || holding !== null) return;
    (event.currentTarget as HTMLElement).setPointerCapture?.(event.pointerId);
    holding = { start: performance.now(), frame: requestAnimationFrame(step) };
  }
  function cancelHold() {
    if (holding !== null) cancelAnimationFrame(holding.frame);
    holding = null;
    progress = 0;
  }
  onDestroy(cancelHold);

  let look = $derived(
    control === null
      ? 'na'
      : !control.switchable || (!tappable && !displayOnly)
        ? 'locked'
        : kind === 'toggle' && control.on
          ? 'on'
          : 'off',
  );
  let refused = $derived(feedback !== null && feedback.word !== null);
  // A hold tile says how long to hold, as long as the game reports the action.
  let stateText = $derived(control === null ? 'N/A' : kind === 'hold' ? `HOLD ${holdMs / 1000} s` : control.text);
  let long = $derived(size === 'm' && Math.max(...label.split(' ').map((word) => word.length)) >= 9);
  // A long state word (UNLOCKED, RETRACTING) gets a smaller size, so it stays inside the tile.
  let longState = $derived(size === 'm' && (control?.text.length ?? 0) > 7);
</script>

<button
  type="button"
  class={["tile cut", size, look, { lit: control?.on && kind === 'toggle', long, longState, sent: feedback?.word === null, refused, hold: kind === 'hold' && control !== null }]}
  disabled={!tappable}
  aria-label="{label}: {stateText}"
  title={feedback?.message}
  onclick={kind === 'hold' ? undefined : ontap}
  onpointerdown={startHold}
  onpointerup={cancelHold}
  onpointercancel={cancelHold}
  onlostpointercapture={cancelHold}
  oncontextmenu={(event) => kind === 'hold' && event.preventDefault()}
>
  {#if progress > 0}<span class="fill" aria-hidden="true" style:width="{progress * 100}%"></span>{/if}
  <span class="top">
    <span class="name">{label}</span>
    {#if size === 'm' && icon}<Icon name={icon} size={32} />{/if}
  </span>
  <span class="bottom">
    {#if feedback?.word}<span class="state answer" role="status">{feedback.word}</span>
    {:else}<span class="state">{stateText}</span>{/if}
    {#if size === 's' && !refused && icon}<Icon name={icon} size={24} />{/if}
  </span>
  {#if control !== null && kind === 'toggle'}<span class="led" aria-hidden="true"></span>{/if}
</button>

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
    margin: 0;
    font: inherit;
    text-align: left;
    appearance: none;
    touch-action: manipulation;
    user-select: none;
    -webkit-tap-highlight-color: transparent;
  }
  .tile:enabled {
    cursor: pointer;
  }
  .tile {
    position: relative;
  }
  .top,
  .bottom,
  .led {
    position: relative;
  }
  /* Hold to confirm: red border and word (mockup), a bar fills while the finger stays on it. */
  .tile.hold {
    --bc: var(--crit);
  }
  .tile.hold .state {
    color: var(--crit);
  }
  .fill {
    position: absolute;
    left: 0;
    top: 0;
    bottom: 0;
    background: var(--crit);
    opacity: 0.28;
    pointer-events: none;
  }
  .tile:enabled:active {
    filter: brightness(1.35);
  }
  .tile:focus-visible {
    outline: none;
  }
  /* The game took the input: a short flash. The state word changes when the game reports it. */
  .sent {
    animation: sent 0.6s ease-out;
  }
  @keyframes sent {
    from {
      filter: brightness(1.7);
    }
    to {
      filter: none;
    }
  }
  /* The game did not take the input: the reason stands in place of the state for a moment. */
  .tile.refused {
    --bc: var(--warn);
  }
  .tile.refused .answer {
    color: var(--warn);
  }
  .tile.s .answer {
    font-size: 21px;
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
  .m.longState .state {
    font-size: 24px;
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
