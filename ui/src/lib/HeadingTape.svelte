<script lang="ts">
  import { DASH } from './format';

  let { heading }: { heading: number | null } = $props();

  const W = 760;
  const H = 68;
  const PX = 9; // pixels per degree
  const CX = W / 2;

  let hdg = $derived(heading === null ? null : ((heading % 360) + 360) % 360);
  let ticks = $derived.by(() => {
    if (hdg === null) return [];
    const out: { x: number; major: boolean; text: string | null }[] = [];
    const first = Math.ceil((hdg - 45) / 5) * 5;
    for (let d = first; d <= hdg + 45; d += 5) {
      const x = CX + (d - hdg) * PX;
      const major = d % 10 === 0;
      const show = major && Math.abs(d - hdg) > 9 && Math.abs(x - CX) <= 341;
      out.push({ x, major, text: show ? String(((d % 360) + 360) % 360).padStart(3, '0') : null });
    }
    return out;
  });
</script>

{#if hdg === null}
  <div class="empty" role="img" aria-label="Heading: no data">{DASH}</div>
{:else}
  <svg role="img" aria-label="Heading {Math.round(hdg)} degrees" viewBox="0 0 {W} {H}" width="100%" height={H} preserveAspectRatio="xMidYMid slice">
    {#each ticks as tick}
      <line x1={tick.x} y1={H} x2={tick.x} y2={H - (tick.major ? 18 : 10)} stroke="var(--dim)" stroke-width="2" />
      {#if tick.text}<text x={tick.x} y="30" text-anchor="middle" font-size="21" font-weight="600" fill="var(--dim)">{tick.text}</text>{/if}
    {/each}
    <rect x={CX - 54} y="1" width="108" height="44" fill="var(--bg)" stroke="var(--acc)" stroke-width="2" />
    <text x={CX} y="34" text-anchor="middle" font-size="30" font-weight="700" fill="var(--txt)">{Math.round(hdg) % 360}°</text>
    <polygon points="{CX - 9},45 {CX + 9},45 {CX},57" fill="var(--acc)" />
  </svg>
{/if}

<style>
  svg,
  .empty {
    display: block;
    border-bottom: 2px solid var(--line);
    font-variant-numeric: tabular-nums;
  }
  .empty {
    height: 68px;
    box-sizing: border-box;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 30px;
    font-weight: 700;
    color: var(--dim);
  }
</style>
