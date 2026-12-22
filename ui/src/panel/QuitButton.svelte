<script lang="ts">
  // Quits the app (idea I-035). Like JETTISON CARGO it acts only after it was held for the confirm
  // time, so a stray touch in flight does not close the panel. Lifting or sliding off earlier
  // cancels. Quitting sends nothing to the game.
  import { onDestroy } from 'svelte';
  import { quitApp } from '../lib/backend';
  import Icon from '../lib/Icon.svelte';
  import { HOLD_TO_CONFIRM_MS } from './deck';

  let progress = $state(0);
  let holding: { start: number; frame: number } | null = null;

  function step(now: number) {
    if (holding === null) return;
    progress = Math.min(1, (now - holding.start) / HOLD_TO_CONFIRM_MS);
    if (progress >= 1) {
      holding = null;
      void quitApp();
    } else {
      holding.frame = requestAnimationFrame(step);
    }
  }
  function start(event: PointerEvent) {
    if (holding !== null) return;
    (event.currentTarget as HTMLElement).setPointerCapture?.(event.pointerId);
    holding = { start: performance.now(), frame: requestAnimationFrame(step) };
  }
  function cancel() {
    if (holding !== null) cancelAnimationFrame(holding.frame);
    holding = null;
    progress = 0;
  }
  onDestroy(cancel);
</script>

<button
  type="button"
  class="quit cut"
  aria-label="Quit SC GlassOrb: hold for {HOLD_TO_CONFIRM_MS / 1000} seconds"
  title="Hold for {HOLD_TO_CONFIRM_MS / 1000} s to quit"
  onpointerdown={start}
  onpointerup={cancel}
  onpointercancel={cancel}
  onlostpointercapture={cancel}
  oncontextmenu={(event) => event.preventDefault()}
>
  {#if progress > 0}<span class="fill" aria-hidden="true" style:width="{progress * 100}%"></span>{/if}
  <Icon name="power" size={26} />
</button>

<style>
  .quit {
    --c: 8px;
    --bc: var(--crit);
    --bg-fill: transparent;
    position: relative;
    flex: none;
    height: 48px;
    margin: 0;
    padding: 0 11px;
    display: flex;
    align-items: center;
    color: var(--crit);
    font: inherit;
    appearance: none;
    cursor: pointer;
    touch-action: none;
    user-select: none;
    -webkit-tap-highlight-color: transparent;
  }
  .quit:focus-visible {
    outline: none;
  }
  .fill {
    position: absolute;
    left: 0;
    top: 0;
    bottom: 0;
    background: var(--crit);
    opacity: 0.35;
    pointer-events: none;
  }
  .quit :global(svg) {
    position: relative;
  }
</style>
