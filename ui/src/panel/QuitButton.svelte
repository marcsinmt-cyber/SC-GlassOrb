<script lang="ts">
  // Quits the app (idea I-035). Like JETTISON CARGO it acts only after it was held for the confirm
  // time, so a stray touch in flight does not close the panel. Lifting or sliding off earlier
  // cancels. A word beside the button says so from the first touch on, because a short tap does
  // nothing else (bug B-006). Quitting sends nothing to the game.
  import { onDestroy } from 'svelte';
  import { quitApp } from '../lib/backend';
  import { Hold } from '../lib/hold.svelte';
  import Icon from '../lib/Icon.svelte';
  import { WORD_MS } from '../lib/taps';
  import { HOLD_TO_CONFIRM_MS } from './deck';

  let word = $state('');
  let clearing: ReturnType<typeof setTimeout> | undefined;
  let quitting = false;

  const hold = new Hold(HOLD_TO_CONFIRM_MS, async () => {
    quitting = true;
    word = 'QUITTING…';
    try {
      await quitApp();
    } catch (error) {
      quitting = false;
      word = `QUIT FAILED: ${error}`;
    }
  });
  function start(event: PointerEvent) {
    if (quitting) return;
    clearTimeout(clearing);
    word = `HOLD ${HOLD_TO_CONFIRM_MS / 1000} s TO QUIT`;
    hold.start(event);
  }
  /** Lifted too early: the hint stays for a moment. */
  function release() {
    if (quitting) return;
    hold.cancel();
    clearTimeout(clearing);
    clearing = setTimeout(() => (word = ''), WORD_MS);
  }
  onDestroy(() => {
    hold.cancel();
    clearTimeout(clearing);
  });
</script>

<div class="box">
  {#if word}<span class="word" role="status">{word}</span>{/if}
  <button
    type="button"
    class="quit cut"
    aria-label="Quit SC GlassOrb: hold for {HOLD_TO_CONFIRM_MS / 1000} seconds"
    title="Hold for {HOLD_TO_CONFIRM_MS / 1000} s to quit"
    onpointerdown={start}
    onpointerup={release}
    onpointercancel={release}
    onlostpointercapture={release}
    oncontextmenu={(event) => event.preventDefault()}
  >
    {#if hold.progress > 0}<span class="fill" aria-hidden="true" style:width="{hold.progress * 100}%"></span>{/if}
    <Icon name="power" size={26} />
  </button>
</div>

<style>
  .box {
    position: relative;
    flex: none;
  }
  /* Beside the button, over SETUP, so nothing in the top bar moves and no finger covers it. */
  .word {
    position: absolute;
    right: calc(100% + 8px);
    top: 0;
    z-index: 1;
    height: 48px;
    box-sizing: border-box;
    display: flex;
    align-items: center;
    padding: 0 16px;
    background: var(--crit);
    color: var(--crit-txt);
    font-size: 19px;
    font-weight: 700;
    letter-spacing: 0.06em;
    white-space: nowrap;
    pointer-events: none;
  }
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
