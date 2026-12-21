<script lang="ts">
  // A running ECG trace: three beats, a bright segment runs along them at the reported heart
  // rate. Own drawing. Without a heart rate the trace stands still.
  let { bpm, height = 88 }: { bpm: number | null; height?: number } = $props();

  const BEAT = 'l40 0 6 -6 6 6 12 0 4 8 7 -62 7 70 5 -16 14 0 9 -10 9 10 22 0';
  const D = `M0 60 ${BEAT} ${BEAT} ${BEAT}`;
  const W = 471;
  // One pass of the bright segment covers three beats.
  let seconds = $derived(bpm !== null && bpm > 0 ? (3 * 60) / bpm : null);
</script>

<svg aria-hidden="true" viewBox="0 0 {W} 96" preserveAspectRatio="none" width="100%" {height}>
  <path d="M0 60H{W}" class="base" vector-effect="non-scaling-stroke" />
  <path d={D} class="trace" vector-effect="non-scaling-stroke" />
  {#if seconds !== null}
    <path d={D} pathLength="1000" class="run" style:animation-duration="{seconds}s" vector-effect="non-scaling-stroke" />
  {/if}
</svg>

<style>
  svg {
    display: block;
  }
  path {
    fill: none;
    stroke-linejoin: round;
  }
  .base {
    stroke: var(--line);
    stroke-width: 1;
    stroke-dasharray: 2 6;
  }
  .trace {
    stroke: var(--acc);
    stroke-opacity: 0.28;
    stroke-width: 2;
  }
  .run {
    stroke: var(--acc);
    stroke-width: 3;
    stroke-linecap: round;
    stroke-dasharray: 260 740;
    animation: ecgrun linear infinite;
  }
  @keyframes ecgrun {
    from {
      stroke-dashoffset: 1000;
    }
    to {
      stroke-dashoffset: 0;
    }
  }
</style>
