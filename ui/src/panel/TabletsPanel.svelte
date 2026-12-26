<script lang="ts">
  // SETUP › TABLETS: switches the connection for the home network on, shows the QR code that pairs
  // one tablet, and lists the paired ones. The code is open only while this page shows it.
  import { onDestroy, onMount } from 'svelte';
  import Chip from '../lib/Chip.svelte';
  import { Hold } from '../lib/hold.svelte';
  import QrCode from '../lib/QrCode.svelte';
  import Section from '../lib/Section.svelte';
  import { clock, spaced, type TabletsModel } from '../lib/tablets.svelte';
  import { HOLD_TO_CONFIRM_MS } from './deck';

  let { tablets, onclose }: { tablets: TabletsModel; onclose: () => void } = $props();

  let view = $derived(tablets.view);
  let offer = $derived(view?.offer ?? null);
  let problem = $derived(tablets.problem || view?.error);

  // A tablet that is removed has to be paired again, so it takes a hold like the other final actions.
  let removing = $state<string | null>(null);
  const hold = new Hold(HOLD_TO_CONFIRM_MS, () => removing !== null && void tablets.remove(removing));
  onMount(() => {
    if (view?.on && !view.offer) void tablets.newCode();
  });
  onDestroy(() => {
    hold.cancel();
    void tablets.endCode();
  });
</script>

{#if view}
<Section title="TABLETS">
  {#snippet right()}<Chip text={!view.on ? 'OFF' : (view.address ?? 'NO NETWORK')} tone={!view.on ? 'dim' : view.address ? 'ok' : 'warn'} />{/snippet}
  <div class="body">
    <div class="pair">
      {#if offer}
        <div class="qr"><QrCode path={offer.path} size={offer.size} label="QR code to pair a tablet" /></div>
        <div class="time"><span class="label">ONE TABLET, VALID FOR</span><span class="num big">{clock(offer.secondsLeft)}</span></div>
      {:else}
        <button type="button" class="key cut mid empty" disabled={!view.on || !view.address} onclick={tablets.newCode}>
          <span class="word">{view.on ? 'NEW QR CODE' : 'QR CODE'}</span><span class="sub">{view.on ? 'adds a tablet' : 'connection is off'}</span>
        </button>
      {/if}
    </div>
    <div class="side">
      <button type="button" class="key cut wide" role="switch" aria-checked={view.on} onclick={() => tablets.setOn(!view.on)}>
        <span class="text"><span class="word">TABLET CONNECTION</span><span class="sub">home network only, no internet</span></span>
        <span class={['onoff', { on: view.on }]}>{view.on ? 'ON' : 'OFF'}</span>
        <span class={['led', { on: view.on }]} aria-hidden="true"></span>
      </button>
      {#if problem}<p class="note crit" role="alert">{problem}</p>
      {:else if offer}
        <ol class="steps">
          <li>Tablet in the same Wi-Fi as this PC.</li>
          <li>Point its camera at the code and open the link.</li>
          <li>No camera? Open <b class="num">{view.address}</b> and type <b class="num">{spaced(offer.code)}</b></li>
        </ol>
      {:else if !view.on}
        <p class="note">Shows this panel on an iPad or Android tablet. Windows may ask once whether SC GlassOrb may use the network: allow it, before the flight, because the question takes the focus from the game.</p>
      {/if}
      {#if view.devices.length > 0}
        <span class="label">PAIRED</span>
        <div class="devices">
          {#each view.devices as device (device.id)}
            <div class="device">
              <span class={['dot', { on: device.connected }]} aria-hidden="true"></span>
              <span class="text">
                <span class="word">{device.name}</span>
                <span class="sub">{device.connected ? 'connected' : 'not connected'}</span>
              </span>
              <button type="button" class={['key cut small', { on: device.controls }]} role="switch" aria-checked={device.controls} aria-label="{device.name} may send actions" onclick={() => tablets.setControls(device.id, !device.controls)}>
                <span class="word">{device.controls ? 'CONTROLS' : 'DISPLAY ONLY'}</span>
              </button>
              <button
                type="button"
                class="key cut small hold"
                onpointerdown={(event) => ((removing = device.id), hold.start(event))}
                onpointerup={hold.cancel}
                onpointercancel={hold.cancel}
                onlostpointercapture={hold.cancel}
              >
                {#if hold.progress > 0 && removing === device.id}<span class="fill" aria-hidden="true" style:width="{hold.progress * 100}%"></span>{/if}
                <span class="word">REMOVE</span><span class="sub">HOLD {HOLD_TO_CONFIRM_MS / 1000} s</span>
              </button>
            </div>
          {/each}
        </div>
      {/if}
    </div>
  </div>
  <div class="foot">
    {#if view.moreAddresses && view.on}
      <button type="button" class="key cut mid done" onclick={tablets.nextAddress}><span class="word">OTHER ADDRESS</span></button>
    {/if}
    <p class="note">{view.on ? 'The tablet does not find this PC? Allow SC GlassOrb in Windows Security › Firewall › Allow an app.' : 'The passphrase stays on this PC. Every tablet has its own key, REMOVE ends it at once.'}</p>
    <button type="button" class="key cut mid done" onclick={onclose}><span class="word">DONE</span></button>
  </div>
</Section>
{/if}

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
    min-height: 0;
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
  /* More than three tablets scroll with the finger. */
  .devices {
    flex: 1;
    min-height: 0;
    display: flex;
    flex-direction: column;
    gap: 8px;
    overflow-y: auto;
    touch-action: pan-y;
    scrollbar-width: none;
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
  .small {
    width: 158px;
    flex: none;
  }
  .small.on {
    --bc: var(--acc);
    --bg-fill: var(--raised-on);
  }
  .small.hold {
    width: 124px;
  }
  .small .word {
    font-size: 17px;
    letter-spacing: 0.03em;
  }
  .foot {
    display: flex;
    align-items: center;
    gap: 14px;
  }
  .foot .note {
    flex: 1;
  }
  .done {
    width: 200px;
    flex: none;
  }
  .empty {
    height: 330px;
  }
</style>
