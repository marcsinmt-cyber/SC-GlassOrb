<script lang="ts">
  // The page a tablet opens: pairing, one tap on START, then the panel.
  import { onMount } from 'svelte';
  import { setFullScreen, keepAwake } from '../lib/awake';
  import { startTablet } from '../lib/backend';
  import type { Pairing } from '../lib/hub';
  import { unlock } from '../lib/sounds';
  import App from './App.svelte';
  import PairPage from './PairPage.svelte';
  import Stage from './Stage.svelte';
  import StartPage from './StartPage.svelte';

  let pairing = $state<Pairing | null>(null);
  let waiting = $state(true);

  /** Browsers keep the screen on, fill it and play sounds only after a tap. */
  function start() {
    waiting = false;
    keepAwake();
    unlock();
    // Not on iPads: Safari takes quick taps in full screen for typing and covers the page with a warning.
    if (/Android/.test(navigator.userAgent)) setFullScreen(true);
  }

  onMount(() => {
    waiting = startTablet((now) => (pairing = now));
  });
</script>

<!-- Safari shows a key as pressed (:active) only on a page that listens for touches. -->
<svelte:document ontouchstart={() => {}} oncontextmenu={(event) => event.preventDefault()} />

{#if pairing?.paired && !waiting}
  <App me={pairing.me} />
{:else}
  <Stage w={1366} h={940} stretch>
    {#if pairing === null}<p class="look">LOOKING FOR THE PC …</p>
    {:else if pairing.paired}<StartPage me={pairing.me} onstart={start} />
    {:else}<PairPage reason={pairing.reason} />{/if}
  </Stage>
{/if}
<div class="turn"><span>TURN THE TABLET</span>The panel needs the wide side.</div>

<style>
  .look {
    margin: auto;
    font-size: 28px;
    font-weight: 600;
    letter-spacing: 0.1em;
    color: var(--dim);
  }
  .turn {
    display: none;
  }
  @media (orientation: portrait) {
    .turn {
      position: fixed;
      inset: 0;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 12px;
      background: var(--bg);
      font-size: 20px;
      color: var(--dim);
    }
    .turn span {
      font-size: 32px;
      font-weight: 700;
      letter-spacing: 0.1em;
      color: var(--txt);
    }
  }
</style>
