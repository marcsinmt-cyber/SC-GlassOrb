<script lang="ts">
  // The player as a hologram scan: skeleton in a see-through body (own render, design/figure/).
  // The picture comes in the colours of the theme (--figure in the theme style sheets). A bright
  // band runs down the figure and the heart beats at the reported heart rate.
  let { bpm, health }: { bpm: number | null; health: string } = $props();
</script>

<div class="scan" role="img" aria-label="Player scan, health {health}">
  <div class="grid"></div>
  <div class="disc"></div>
  <div class="fig"></div>
  <div class="band"><div class="fig bright"></div></div>
  {#if bpm !== null}
    <svg class="pulse" aria-hidden="true" viewBox="0 0 12 12" style:animation-duration="{60 / bpm}s">
      <path d="M6 11S1 7.8 1 4.3A2.6 2.6 0 0 1 6 3a2.6 2.6 0 0 1 5 1.3C11 7.8 6 11 6 11z" />
    </svg>
  {/if}
</div>

<style>
  /* The render is 774 × 1400; the heart sits in the chest, a little to the figure's left. */
  .scan {
    position: relative;
    height: 100%;
    aspect-ratio: 774 / 1400;
  }
  .grid {
    position: absolute;
    inset: 0 -9%;
    background: radial-gradient(circle, var(--figure-dot) 0.8px, transparent 1.3px) 50% 0 / 15px 15px;
    mask-image: radial-gradient(closest-side, #000 35%, transparent);
    opacity: 0.55;
  }
  .disc {
    position: absolute;
    left: 6%;
    right: 6%;
    bottom: -2.5%;
    height: 8%;
    background: radial-gradient(closest-side, var(--figure-dot), transparent);
    opacity: 0.4;
  }
  .fig {
    position: absolute;
    inset: 0;
    background: var(--figure) center / 100% 100% no-repeat;
  }
  /* The band is a window that moves down over a brighter copy, which moves up at the same speed and so
     stays in place. Only transforms change, so the graphics card does it without painting again. */
  .band {
    position: absolute;
    inset: 0 0 auto;
    height: 16%;
    overflow: hidden;
    mask-image: linear-gradient(transparent, #000 45%, #000 55%, transparent);
    animation: down 7s linear infinite;
  }
  .bright {
    inset: 0 0 auto;
    height: 625%;
    filter: brightness(1.5);
    animation: up 7s linear infinite;
  }
  @keyframes down {
    from {
      transform: translateY(-100%);
    }
    60%,
    to {
      transform: translateY(625%);
    }
  }
  @keyframes up {
    from {
      transform: translateY(16%);
    }
    60%,
    to {
      transform: translateY(-100%);
    }
  }
  .pulse {
    position: absolute;
    left: calc(53.4% - 9px);
    top: calc(25% - 9px);
    width: 18px;
    height: 18px;
    fill: var(--warn);
    filter: drop-shadow(0 0 6px var(--warn));
    transform-origin: 50% 50%;
    animation: beat ease-out infinite;
  }
  @keyframes beat {
    0%,
    100% {
      transform: scale(1);
      opacity: 0.85;
    }
    12% {
      transform: scale(1.35);
      opacity: 1;
    }
    30% {
      transform: scale(1);
    }
  }
  @media (prefers-reduced-motion: reduce) {
    .band {
      display: none;
    }
  }
</style>
