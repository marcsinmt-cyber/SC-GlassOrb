<script lang="ts">
  // The little desk fan of a Drake cockpit (Martin: "Drake Markenzeichen"), clamped into the top bar
  // between the ship name and the tabs. It runs while the ship has power. Own drawing.
  // The colours of the picture are fixed: it is a thing, not a reading.
  let { on }: { on: boolean } = $props();
  const BLADES = [0, 120, 240];
</script>

<svg class={["fan", { on }]} viewBox="0 0 80 80" width="80" height="80" aria-hidden="true">
  <defs>
    <linearGradient id="fan-blade" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#fbf8ec" /><stop offset="0.45" stop-color="#aeada0" /><stop offset="1" stop-color="#56574e" />
    </linearGradient>
    <radialGradient id="fan-hub" cx="0.38" cy="0.32" r="0.8">
      <stop offset="0" stop-color="#e9e6d8" /><stop offset="0.45" stop-color="#77786d" /><stop offset="1" stop-color="#1c1d19" />
    </radialGradient>
  </defs>
  <circle cx="40" cy="41.5" r="38.5" fill="#000" opacity="0.4" />
  <circle cx="40" cy="40" r="37" fill="#0b0b09" />
  <circle cx="40" cy="40" r="36" fill="none" stroke="#c79a35" stroke-width="3.500" />
  <circle cx="40" cy="40" r="33.500" fill="#171813" />
  <g class="blades">
    {#each BLADES as angle (angle)}
      <path
        d="M37 37C26 30 20 16 31 9.500c9-5 20 1 20 11 0 8-5 13-8 17z"
        fill="url(#fan-blade)" stroke="#0e0f0c" stroke-width="1" transform="rotate({angle} 40 40)"
      />
    {/each}
  </g>
  <circle cx="40" cy="40" r="8" fill="url(#fan-hub)" stroke="#0e0f0c" stroke-width="1.500" />
</svg>

<style>
  .fan {
    display: block;
    flex: none;
  }
  .blades {
    transform-origin: 40px 40px;
  }
  .on .blades {
    animation: spin 1.1s linear infinite;
  }
  @keyframes spin {
    to {
      transform: rotate(360deg);
    }
  }
  @media (prefers-reduced-motion: reduce) {
    .on .blades {
      animation: none;
    }
  }
</style>
