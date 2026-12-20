<script lang="ts">
  // Own generic ship shape with one arc per shield face. Face order of the game: front, back, left, right.
  let { faces, powered, size = 190 }: { faces: number[]; powered: boolean; size?: number } = $props();

  const R = 84;
  const LAYOUT: Record<number, { centers: number[]; half: number }> = {
    4: { centers: [-90, 90, 180, 0], half: 36 },
    2: { centers: [-90, 90], half: 80 },
    1: { centers: [0], half: 179.9 },
  };

  function arc(center: number, half: number): string {
    const a0 = ((center - half) * Math.PI) / 180;
    const a1 = ((center + half) * Math.PI) / 180;
    const p = (a: number) => `${(100 + R * Math.cos(a)).toFixed(1)} ${(100 + R * Math.sin(a)).toFixed(1)}`;
    return `M${p(a0)} A${R} ${R} 0 ${half * 2 > 180 ? 1 : 0} 1 ${p(a1)}`;
  }

  // Without data or with the generators off, the four positions are drawn as dotted outlines.
  let shown = $derived(powered && LAYOUT[faces.length] ? faces : [0, 0, 0, 0]);
  let layout = $derived(LAYOUT[shown.length]);
  let live = $derived(powered && !!LAYOUT[faces.length]);

  function tone(fraction: number): string {
    const pct = fraction * 100;
    return pct >= 60 ? 'var(--acc)' : pct >= 30 ? 'var(--warn)' : 'var(--crit)';
  }
</script>

<svg role="img" aria-label="Shield faces, top view" viewBox="0 0 200 200" width={size} height={size}>
  {#each shown as face, index}
    <path
      d={arc(layout.centers[index], layout.half)}
      fill="none"
      stroke={live ? tone(face) : 'var(--line)'}
      stroke-width="12"
      stroke-dasharray={live ? undefined : '4 6'}
    />
  {/each}
  <polygon points="100,42 116,84 124,136 112,158 88,158 76,136 84,84" fill="var(--raised)" stroke="var(--dim)" stroke-width="2" />
  <line x1="92" y1="84" x2="108" y2="84" stroke="var(--dim)" stroke-width="2" />
</svg>

<style>
  svg {
    flex: none;
    display: block;
  }
</style>
