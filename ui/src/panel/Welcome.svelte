<script lang="ts">
  // The first page on a tablet after the QR code was scanned. One tap starts the panel: browsers
  // allow sound and keeping the screen on only after a touch.
  import Mark from '../lib/Mark.svelte';

  let { name, controls, onstart }: { name: string; controls: boolean; onstart: () => void } = $props();
</script>

<div class="welcome">
  <Mark />
  <h1>SC GLASSORB</h1>
  <p class="state"><span class="dot" aria-hidden="true"></span>PAIRED AS {name.toUpperCase()} · {controls ? 'CONTROLS ON' : 'DISPLAY ONLY'}</p>
  <button type="button" class="cut" onclick={onstart}>START</button>
  <div class="tips">
    <div><b>FULL SCREEN</b>Share › Add to Home Screen, then open it from there.</div>
    <div><b>SCREEN STAYS ON</b>Settings › Display &amp; Brightness › Auto-Lock › Never.</div>
  </div>
  <p class="legal">Unofficial fan-made tool. Not endorsed by or affiliated with Cloud Imperium or Roberts Space Industries.</p>
</div>

<style>
  .welcome {
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 22px;
    text-align: center;
  }
  .welcome :global(svg) {
    width: 190px;
    height: 190px;
  }
  h1 {
    margin: 0;
    font-size: 54px;
    letter-spacing: 0.12em;
  }
  .state {
    margin: 0;
    display: flex;
    align-items: center;
    gap: 12px;
    font-size: 24px;
    font-weight: 600;
    letter-spacing: 0.08em;
  }
  .dot {
    width: 14px;
    height: 14px;
    border-radius: 50%;
    background: var(--ok);
  }
  button {
    --c: 14px;
    --bc: var(--acc);
    --bg-fill: var(--acc);
    width: 420px;
    height: 110px;
    margin: 14px 0;
    color: var(--acc-txt);
    font-size: 40px;
    font-weight: 700;
    letter-spacing: 0.12em;
    appearance: none;
  }
  .tips {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 420px));
    gap: 18px;
    font-size: 20px;
    line-height: 1.35;
    color: var(--dim);
  }
  .tips > div {
    border: 1px solid var(--line);
    background: var(--panel);
    padding: 16px 20px;
  }
  .tips b {
    display: block;
    margin-bottom: 4px;
    letter-spacing: 0.1em;
    color: var(--txt);
  }
  .legal {
    margin: 0;
    font-size: 16px;
    color: var(--dim);
  }
</style>
