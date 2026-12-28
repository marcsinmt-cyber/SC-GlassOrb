<script lang="ts">
  // One arc per shield face around a top view of the ship, nose up. Face order of the game: front,
  // back, left, right. The ship is its own greybox model when there is one (look C: flat shape, edge
  // lines and an outline, coloured with the theme), otherwise the generic ship shape.
  import type { Hit } from './alerts';
  import type { ShipModel } from './shipModels';

  let {
    faces,
    powered,
    model = null,
    size = 190,
    hit = null,
  }: { faces: number[]; powered: boolean; model?: ShipModel | null; size?: number; /** Flashes once per hit. */ hit?: Hit | null } = $props();

  const uid = $props.id();
  const R = 84;
  // The model's masks span this square; the ship's farthest point lands on its edge circle (radius
  // 74), inside the arcs (inner edge at 78).
  const SHIP = { x: 26, y: 26, w: 148 };
  const LAYOUT: Record<number, { centers: number[]; half: number }> = {
    4: { centers: [-90, 90, 180, 0], half: 36 },
    2: { centers: [-90, 90], half: 80 },
    1: { centers: [0], half: 179.9 },
  };
  const LAYERS = [
    { kind: 'fill', color: 'var(--raised)' },
    { kind: 'lines', color: 'var(--line)' },
    { kind: 'outline', color: 'var(--dim)' },
  ] as const;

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

  // A hit on the shields lights the face that took it, one with the shields down the whole ring, and
  // one on the hull the ship itself.
  let struck = $derived(!hit || hit.kind === 'hull' ? [] : hit.kind === 'shield' && hit.face !== null && hit.face < layout.centers.length ? [hit.face] : layout.centers.map((_, i) => i));

  function tone(fraction: number): string {
    const pct = fraction * 100;
    // A face that is down is yellow, as the hits on it: red is for the hull.
    return pct >= 60 ? 'var(--acc)' : pct >= 30 ? 'var(--warn)' : pct >= 0.5 ? 'var(--crit)' : 'var(--hit-down)';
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
  {#if model}
    <defs>
      {#each LAYERS as layer (layer.kind)}
        <mask id="{uid}-{layer.kind}" maskUnits="userSpaceOnUse" x={SHIP.x} y={SHIP.y} width={SHIP.w} height={SHIP.w}>
          <image href={model[layer.kind]} x={SHIP.x} y={SHIP.y} width={SHIP.w} height={SHIP.w} />
        </mask>
      {/each}
    </defs>
    {#each LAYERS as layer (layer.kind)}
      <rect x={SHIP.x} y={SHIP.y} width={SHIP.w} height={SHIP.w} fill={layer.color} mask="url(#{uid}-{layer.kind})" />
    {/each}
  {:else}
    <polygon points="100,42 116,84 124,136 112,158 88,158 76,136 84,84" fill="var(--raised)" stroke="var(--dim)" stroke-width="2" />
    <line x1="92" y1="84" x2="108" y2="84" stroke="var(--dim)" stroke-width="2" />
  {/if}
  {#if hit}
    {#key hit.seq}
      <g class="hit" style:--hit="var(--hit-{hit.kind})">
        {#each struck as index (index)}
          <path d={arc(layout.centers[index], layout.half)} fill="none" stroke="var(--hit)" stroke-width="18" stroke-dasharray={hit.kind === 'down' ? '10 8' : undefined} />
        {/each}
        {#if hit.kind === 'hull'}
          {#if model}<rect x={SHIP.x} y={SHIP.y} width={SHIP.w} height={SHIP.w} fill="var(--hit)" mask="url(#{uid}-fill)" />
          {:else}<polygon points="100,42 116,84 124,136 112,158 88,158 76,136 84,84" fill="var(--hit)" />{/if}
        {/if}
      </g>
    {/key}
  {/if}
</svg>

<style>
  svg {
    flex: none;
    display: block;
  }
  .hit {
    opacity: 0;
    animation: hit 0.7s ease-out;
  }
  @keyframes hit {
    0%,
    30% {
      opacity: 1;
    }
  }
</style>
