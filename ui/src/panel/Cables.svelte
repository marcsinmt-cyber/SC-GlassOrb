<script lang="ts">
  // Grey's Market: loose cables hang around between the modules (lib/cables.ts). They lie in front of the
  // frames, take no taps and keep clear of everything one reads or touches.
  // The page's modules say where there is room, so the cables follow every page and every screen.
  import { onMount, untrack } from 'svelte';
  import { wiring, type Box, type Room, type Wiring } from '../lib/cables';

  let { scale, page }: { scale: number; page: string } = $props();

  let svg: SVGSVGElement;
  let size = $state({ w: 0, h: 0 });
  let drawn = $state<Wiring | null>(null);
  /** What the top bar and the lamp row cover: the cables run behind them. */
  let hidden = $state([0, 0]);

  function measure(): Room | null {
    const root = svg.parentElement as HTMLElement;
    const main = root.querySelector('main') as HTMLElement;
    const zero = root.getBoundingClientRect();
    const box = (element: Element): Box => {
      const r = element.getBoundingClientRect();
      return { left: (r.left - zero.left) / scale, top: (r.top - zero.top) / scale, right: (r.right - zero.left) / scale, bottom: (r.bottom - zero.top) / scale };
    };
    size = { w: zero.width / scale, h: zero.height / scale };
    const { top } = box(main);
    const bottom = box(main).bottom;
    const modules = [...main.querySelectorAll('section')].map(box);
    const screen = main.querySelector('.zone-centre > section');
    if (screen) {
      const centre = box(screen);
      const third = modules.filter((m) => m.left > centre.right).sort((a, b) => a.top - b.top);
      return {
        top, bottom, width: size.w, rim: bottom < size.h - 4, sag: 36,
        // On a tablet the shields are below the screen, and their words start further left.
        left: [centre.left - 24, centre.left + (third.length ? 22 : 11)],
        right: third.length ? [centre.right - 24, third[0].left + 11] : null,
        gaps: third.slice(1).map((m) => m.top - 6),
      };
    }
    // The SETUP page: only columns of screens, with less room between them.
    const columns = [...new Set(modules.map((m) => Math.round(m.left)))].sort((a, b) => a - b);
    if (columns.length < 2) return null;
    const last = columns[columns.length - 1];
    return {
      top, bottom, width: size.w, rim: bottom < size.h - 4, sag: 24,
      left: [columns[1] - 23, columns[1] + 11],
      right: columns.length > 2 ? [last - 23, last + 11] : null,
      gaps: modules.filter((m) => Math.round(m.left) === last).slice(1).map((m) => m.top - 6),
    };
  }

  let last = '';
  function draw() {
    const room = measure();
    const key = JSON.stringify([room, size]);
    if (key === last) return;
    last = key;
    hidden = room ? [room.top, size.h - room.bottom] : [0, 0];
    drawn = room && wiring(room);
  }
  $effect(() => {
    void page;
    void scale;
    untrack(draw);
  });
  onMount(() => {
    const root = svg.parentElement as HTMLElement;
    const resized = new ResizeObserver(draw);
    resized.observe(root);
    // Parts of a page open and close by themselves, such as the theme picker over two columns of SETUP.
    let frame = 0;
    const changed = new MutationObserver(() => {
      frame ||= requestAnimationFrame(() => ((frame = 0), draw()));
    });
    changed.observe(root.querySelector('main') as HTMLElement, { childList: true, subtree: true });
    return () => {
      resized.disconnect();
      changed.disconnect();
      cancelAnimationFrame(frame);
    };
  });
</script>

<svg bind:this={svg} class="cables" viewBox="0 0 {size.w} {size.h}" aria-hidden="true" style:clip-path="inset({hidden[0]}px 0 {hidden[1]}px 0)">
  {#if drawn}
    <defs>
      <filter id="cable-shadow" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="2.4" /></filter>
      <linearGradient id="cable-metal" x1="0" x2="1" y1="0" y2="0">
        <stop offset="0" stop-color="#3a3b33" /><stop offset="0.35" stop-color="#b4b4a6" /><stop offset="1" stop-color="#2a2b25" />
      </linearGradient>
    </defs>
    <g class="shadow" filter="url(#cable-shadow)" transform="translate(3 5)">
      {#each drawn.cables as cable, i (i)}<path d={cable.d} stroke-width={cable.w + 1} />{/each}
    </g>
    {#each drawn.cables as cable, i (i)}
      <path d={cable.d} stroke="#0a0a08" stroke-width={cable.w + 1.8} />
      <path d={cable.d} stroke={cable.color} stroke-width={cable.w} />
      {#if cable.hose}<path d={cable.d} stroke="#0a0a08" stroke-width={cable.w} stroke-dasharray="1.6 2.6" opacity="0.6" />{/if}
      <path d={cable.d} stroke="#000" stroke-width={cable.w * 0.36} opacity="0.32" transform="translate({cable.w * 0.26} {cable.w * 0.2})" />
      <path d={cable.d} stroke="#fff" stroke-width={cable.w * 0.22} opacity={cable.hose ? 0.22 : 0.34} transform="translate({-cable.w * 0.2} {-cable.w * 0.18})" />
    {/each}
    {#each drawn.fittings as { kind, x, y, angle, w, color }, i (i)}
      <g transform="translate({x} {y}) rotate({angle})">
        {#if kind === 'bare'}
          <!-- The insulation ends, the copper strands spread. -->
          {#each [-0.62, -0.28, 0.06, 0.36, 0.7] as lean, n (n)}
            <path d="M{lean * w * 0.35} -1Q{lean * w * 0.5} 4 {lean * w * 1.5} {9 + (n % 2) * 3}" stroke="#5a2c10" stroke-width="1.7" />
            <path d="M{lean * w * 0.35} -1Q{lean * w * 0.5} 4 {lean * w * 1.5} {9 + (n % 2) * 3}" stroke="#e29a5c" stroke-width="0.9" />
          {/each}
          <path d="M{-w * 0.62} 0H{w * 0.62}" stroke="#0a0a08" stroke-width="1.4" />
        {:else if kind === 'plug'}
          <rect x="-6.5" y="-2" width="13" height="14" rx="1.500" fill="#d8d2bd" stroke="#0a0a08" />
          <path d="M-6 9.500H6" stroke="#8b8674" stroke-width="1.500" /><path d="M-3 0V8M3 0V8" stroke="#a9a38e" stroke-width="1.200" />
          <path d="M-3 12.500V16M3 12.500V16" stroke="#b4b4a6" stroke-width="2" />
          <rect x={-w * 0.5 - 1} y="-6" width={w + 2} height="5" fill={color} stroke="#0a0a08" />
        {:else if kind === 'socket'}
          <circle r="6.500" fill="url(#cable-metal)" stroke="#0a0a08" /><circle r="3.400" fill="#0a0a08" />
        {:else if kind === 'tie'}
          <rect x={-w / 2} y="-3" width={w} height="6" rx="2" fill="#e8e3d2" stroke="#0a0a08" />
          <path d="M{-w / 2 + 2} 0H{w / 2 - 2}" stroke="#a8a390" stroke-width="1" stroke-dasharray="1 1.500" />
          <rect x={w / 2 - 6} y="-5" width="7" height="10" rx="1.500" fill="#f3efe0" stroke="#0a0a08" />
          <path d="M{w / 2 - 1} 4L{w / 2 + 3} 13" stroke="#e8e3d2" stroke-width="2.200" />
        {:else}
          <path d="M-9 -4V3Q-9 9 0 9T9 3V-4Z" fill="url(#cable-metal)" stroke="#0a0a08" /><circle cy="1" r="2.400" fill="#1b1c17" />
        {/if}
      </g>
    {/each}
  {/if}
</svg>

<style>
  .cables {
    position: absolute;
    inset: 0;
    /* Over the housing of the picture tube (2), under the fan. */
    z-index: 3;
    width: 100%;
    height: 100%;
    pointer-events: none;
    fill: none;
    stroke-linecap: round;
    stroke-linejoin: round;
  }
  .shadow {
    stroke: #000;
    opacity: 0.6;
  }
</style>
