<script lang="ts">
  // The hyperspace effect behind the whole panel while the ship aligns and jumps (idea I-043, Martin,
  // 2026-12-26). It draws only from the start of a jump until its light has faded after the arrival;
  // the rest of the time there is no canvas and nothing runs. hyperspace.css turns the panels to glass.
  import { onDestroy } from 'svelte';
  import { JumpSpeed } from '../lib/jumpSpeed';
  import { jumpColors } from '../lib/theme';
  import { Tunnel, type Phase } from '../lib/tunnel';
  import type { Quantum, ThemeName } from '../lib/types';

  let {
    quantum,
    live,
    enabled,
    theme,
    scale,
    foot,
    onamount,
  }: {
    quantum: Quantum;
    /** The values are fresh. Without a connection the jump may be over, so the effect ends. */
    live: boolean;
    enabled: boolean;
    theme: ThemeName;
    /** Size of the panel on the screen, 1 = 1920 × 720. */
    scale: number;
    foot: boolean;
    /** How visible the effect is, 0 to 1. */
    onamount: (amount: number) => void;
  } = $props();

  /** The vanishing point: the centre of the centre zone. */
  const CENTRE_Y = 360;
  const centreX = $derived(foot ? 1016 : 974);
  /** A panel at 60 frames per second is enough on a screen with 144 and more. */
  const MIN_FRAME_S = 0.012;

  let phase = $derived<Phase>(
    !live ? 'off' : quantum.state === 'TRAVELING' ? 'travelling' : quantum.state === 'ALIGNING' ? 'aligning' : 'off',
  );
  let shown = $state(false);
  let failed = false;
  const pace = new JumpSpeed();
  let speed = 0;

  $effect(() => {
    if (!enabled) shown = false;
    else if (phase !== 'off' && !failed) shown = true;
  });
  $effect(() => {
    if (phase === 'travelling') speed = pace.observe(performance.now() / 1000, quantum.distanceM, quantum.etaSeconds);
    else pace.reset();
  });
  $effect(() => {
    if (!shown) onamount(0);
  });
  onDestroy(() => onamount(0));

  function run(canvas: HTMLCanvasElement) {
    let tunnel: Tunnel;
    try {
      tunnel = new Tunnel(canvas);
    } catch (error) {
      // No WebGL2 or a graphics driver that refuses: the panel works without the effect.
      console.warn('hyperspace effect off:', error);
      failed = true;
      shown = false;
      return;
    }
    let last: number | null = null;
    let request = requestAnimationFrame(frame);

    function frame(now: number) {
      request = requestAnimationFrame(frame);
      const dt = last === null ? 0 : (now - last) / 1000;
      if (last !== null && dt < MIN_FRAME_S) return;
      last = now;
      // The theme decides where the canvas lies (all of the panel, or the picture tube).
      const { clientWidth: w, clientHeight: h, offsetLeft, offsetTop } = canvas;
      const px = Math.min(1.5, scale * devicePixelRatio);
      const [width, height] = [Math.round(w * px), Math.round(h * px)];
      if (canvas.width !== width || canvas.height !== height) Object.assign(canvas, { width, height });
      tunnel.scale = px;
      tunnel.centre = [(centreX - offsetLeft) * px, (CENTRE_Y - offsetTop) * px];
      tunnel.unit = h * 0.6 * px;
      tunnel.setColors(jumpColors(theme));
      tunnel.step(Math.min(dt, 0.1), { phase, speed, progress: quantum.progress ?? 0.5 });
      tunnel.draw();
      // In steps of 2 %, so the panels are not drawn anew in every frame of the jump.
      onamount(Math.round(tunnel.amount * 50) / 50);
      if (tunnel.over) shown = false;
    }
    return () => {
      cancelAnimationFrame(request);
      tunnel.dispose();
    };
  }
</script>

{#if shown}
  <canvas {@attach run} class={{ foot }} aria-hidden="true"></canvas>
{/if}

<style>
  /* Behind the zones, on the ground of the whole panel. */
  canvas {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    z-index: -1;
    pointer-events: none;
  }
</style>
