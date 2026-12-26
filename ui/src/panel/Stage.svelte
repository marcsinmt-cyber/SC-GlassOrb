<script lang="ts">
  // The page's drawing board: laid out for a fixed size and scaled to the window or the screen.
  // `stretch`: the size is the least, the board takes the shape of the screen, so nothing stays black.
  import { onMount, type Snippet } from 'svelte';
  import type { ClassValue } from 'svelte/elements';

  let {
    w,
    h,
    stretch = false,
    scale = $bindable(1),
    board = '',
    jump = 0,
    children,
  }: {
    w: number;
    h: number;
    stretch?: boolean;
    scale?: number;
    board?: ClassValue;
    /** See lib/hyperspace.css. */
    jump?: number;
    children: Snippet;
  } = $props();

  let stage: HTMLDivElement;
  let size = $state({ w: 0, h: 0 });

  function fit() {
    const { clientWidth, clientHeight } = stage;
    scale = Math.min(clientWidth / w, clientHeight / h);
    size = stretch ? { w: clientWidth / scale, h: clientHeight / scale } : { w, h };
  }
  onMount(fit);
</script>

<svelte:window onresize={fit} />

<div class={['stage', { stretch }]} bind:this={stage}>
  <div class={['root', board]} style:width="{size.w}px" style:height="{size.h}px" style:transform="scale({scale})" style:--jump={jump}>
    {@render children()}
  </div>
</div>

<style>
  .stage {
    position: fixed;
    /* A tablet's own bars (clock, home line) stay free. Always 0 on the PC. */
    inset: env(safe-area-inset-top) env(safe-area-inset-right) env(safe-area-inset-bottom) env(safe-area-inset-left);
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
    background: var(--bg);
    user-select: none;
    -webkit-user-select: none;
    cursor: default;
  }
  /* A tablet's browser must not zoom, scroll or open its own menus under the fingers. */
  .stretch {
    touch-action: none;
    overscroll-behavior: none;
    -webkit-touch-callout: none;
    -webkit-text-size-adjust: 100%;
  }
  .root {
    flex: none;
    box-sizing: border-box;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    transform-origin: center;
  }
</style>
