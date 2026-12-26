<script lang="ts">
  // The first page on a paired tablet. One tap starts the panel: browsers keep the screen on only
  // after a touch.
  import { fromHomeScreen } from '../lib/awake';
  import type { Me } from '../lib/hub';
  import Mark from '../lib/Mark.svelte';

  let { me, onstart }: { me: Me; onstart: () => void } = $props();
</script>

<div class="welcome">
  <Mark />
  <h1>SC GLASSORB</h1>
  <p class="state"><span class="dot" aria-hidden="true"></span>PAIRED AS {me.name.toUpperCase()} · {me.controls ? 'CONTROLS ON' : 'DISPLAY ONLY'}</p>
  <button type="button" class="cut" onclick={onstart}>START</button>
  <div class="tips">
    {#if !fromHomeScreen()}
      <div><b>IPAD: FULL SCREEN</b>Share › Add to Home Screen, then open it from there. It may ask for a code once more.</div>
    {/if}
    <div><b>SCREEN GOES DARK?</b>On the iPad: Settings › Display &amp; Brightness › Auto-Lock › Never.</div>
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
    touch-action: manipulation;
    -webkit-tap-highlight-color: transparent;
  }
  button:active {
    filter: brightness(1.2);
  }
  .tips {
    display: flex;
    justify-content: center;
    gap: 18px;
    font-size: 20px;
    line-height: 1.35;
    color: var(--dim);
  }
  .tips > div {
    box-sizing: border-box;
    width: 440px;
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
