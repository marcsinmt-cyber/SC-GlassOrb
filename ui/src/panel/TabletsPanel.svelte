<script lang="ts">
  // SETUP › TABLETS: switches the connection for the home network on, shows the QR code that pairs
  // one tablet, and lists the paired ones. Preview: the keys do nothing until the hub's part exists.
  import Chip from '../lib/Chip.svelte';
  import QrCode from '../lib/QrCode.svelte';
  import Section from '../lib/Section.svelte';
  import type { Tablets } from '../lib/types';

  let { tablets, onclose }: { tablets: Tablets; onclose: () => void } = $props();

  let offer = $derived(tablets.offer);
  let code = $derived(offer ? `${offer.code.slice(0, 3)} ${offer.code.slice(3)}` : '');
  const clock = (seconds: number) => `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;
</script>

<Section title="TABLETS">
  {#snippet right()}<Chip text={tablets.address ?? 'OFF'} tone={tablets.on ? 'ok' : 'dim'} />{/snippet}
  <div class="body">
    <div class="pair">
      {#if offer}
        <div class="qr"><QrCode path={offer.path} size={offer.size} label="QR code to pair a tablet" /></div>
        <div class="time"><span class="label">VALID FOR</span><span class="num big">{clock(offer.secondsLeft)}</span></div>
      {/if}
    </div>
    <div class="side">
      <button type="button" class="key cut" role="switch" aria-checked={tablets.on}>
        <span class="text"><span class="word">TABLET CONNECTION</span><span class="sub">home network only, no internet</span></span>
        <span class={['onoff', { on: tablets.on }]}>{tablets.on ? 'ON' : 'OFF'}</span>
        <span class={['led', { on: tablets.on }]} aria-hidden="true"></span>
      </button>
      <ol class="steps">
        <li>Tablet in the same Wi-Fi as this PC.</li>
        <li>Point its camera at the code and open the link.</li>
        <li>No camera? Open <b class="num">{tablets.address}</b> and type <b class="num">{code}</b></li>
      </ol>
      <div class="devices">
        <span class="label">PAIRED</span>
        {#each tablets.devices as device (device.id)}
          <div class="device">
            <span class={['dot', { on: device.connected }]} aria-hidden="true"></span>
            <span class="text">
              <span class="word">{device.name}</span>
              <span class="sub">{device.connected ? 'connected' : 'not connected'}</span>
            </span>
            <button type="button" class={['key cut small', { active: device.controls }]} role="switch" aria-checked={device.controls}>
              <span class="word">{device.controls ? 'CONTROLS' : 'DISPLAY ONLY'}</span>
            </button>
            <button type="button" class="key cut small hold"><span class="word">REMOVE</span><span class="sub">HOLD 2 s</span></button>
          </div>
        {/each}
      </div>
    </div>
  </div>
  <div class="foot">
    <p class="note">The passphrase stays on this PC. Every tablet has its own key, REMOVE ends it at once.</p>
    <button type="button" class="key cut done" onclick={onclose}><span class="word">DONE</span></button>
  </div>
</Section>

<style>
  .body {
    flex: 1;
    min-height: 0;
    display: grid;
    grid-template-columns: 330px minmax(0, 1fr);
    gap: 20px;
  }
  .pair {
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .time {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
  }
  .big {
    font-size: 30px;
    font-weight: 700;
    line-height: 1;
  }
  .side {
    display: flex;
    flex-direction: column;
    gap: 14px;
    min-width: 0;
  }
  .steps {
    margin: 0;
    padding-left: 22px;
    font-size: 18px;
    line-height: 1.5;
  }
  .steps b {
    color: var(--acc);
    white-space: nowrap;
  }
  .devices {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .device {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .dot {
    flex: none;
    width: 12px;
    height: 12px;
    border-radius: 50%;
    background: var(--led-off);
  }
  .dot.on {
    background: var(--ok);
  }
  .text {
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }
  .key {
    --c: 8px;
    height: 64px;
    margin: 0;
    padding: 0 14px;
    display: flex;
    align-items: center;
    gap: 12px;
    color: var(--txt);
    text-align: left;
    appearance: none;
    touch-action: manipulation;
    -webkit-tap-highlight-color: transparent;
  }
  .small {
    width: 158px;
    flex: none;
    flex-direction: column;
    justify-content: center;
    gap: 2px;
  }
  .active {
    --bc: var(--acc);
    --bg-fill: var(--raised-on);
  }
  .hold {
    --bc: var(--crit);
    width: 124px;
  }
  .hold .sub {
    color: var(--crit);
  }
  .word {
    font-size: 19px;
    font-weight: 600;
    letter-spacing: 0.06em;
    white-space: nowrap;
  }
  .small .word {
    font-size: 17px;
    letter-spacing: 0.03em;
  }
  .sub {
    font-size: 16px;
    font-weight: 500;
    color: var(--dim);
    white-space: nowrap;
  }
  .onoff {
    font-size: 22px;
    font-weight: 700;
    color: var(--dim);
  }
  .onoff.on {
    color: var(--acc);
  }
  .led {
    width: 8px;
    height: 36px;
    background: var(--led-off);
  }
  .led.on {
    background: var(--acc);
  }
  .foot {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 214px;
    align-items: center;
    gap: 14px;
  }
  .done {
    justify-content: center;
  }
  .note {
    margin: 0;
    font-size: 16px;
    line-height: 1.3;
    color: var(--dim);
  }
</style>
