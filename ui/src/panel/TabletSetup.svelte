<script lang="ts">
  // SETUP on a tablet: what this tablet decides for itself. Everything about the game and the
  // connection stays on the PC.
  import { fromHomeScreen, setFullScreen } from '../lib/awake';
  import Chip from '../lib/Chip.svelte';
  import type { Me } from '../lib/hub';
  import Mark from '../lib/Mark.svelte';
  import Section from '../lib/Section.svelte';
  import type { LinkState, Settings } from '../lib/types';
  import Stepper from './Stepper.svelte';

  let {
    me,
    link,
    settings,
    version,
    onchange,
  }: {
    me: Me;
    link: LinkState;
    settings: Settings | null;
    version: string;
    onchange: (part: Partial<Settings>) => void;
  } = $props();

  let found = $derived(link.conn.state !== 'lost');
  let volume = $derived(settings?.alertVolume ?? 80);
  let full = $state(document.fullscreenElement !== null);
  const canFill = document.fullscreenEnabled && !fromHomeScreen();
</script>

<svelte:document onfullscreenchange={() => (full = document.fullscreenElement !== null)} />

{#snippet toggle(label: string, sub: string, on: boolean, flip: () => void)}
  <button type="button" class="key cut wide" role="switch" aria-checked={on} onclick={flip}>
    <span class="word">{label}</span>
    <span class="sub">{sub}</span>
    <span class={['onoff', { on }]}>{on ? 'ON' : 'OFF'}</span>
    <span class={['led', { on }]} aria-hidden="true"></span>
  </button>
{/snippet}

<div class="setup">
  <Section title="THIS TABLET">
    {#snippet right()}<Chip text={me.controls ? 'CONTROLS' : 'DISPLAY ONLY'} tone={me.controls ? 'ok' : 'warn'} />{/snippet}
    <dl class="facts">
      <dt>Name</dt><dd>{me.name}</dd>
      <dt>PC</dt><dd class="num">{location.host} · {found ? 'connected' : 'not found'}</dd>
    </dl>
    <p class="note">
      {#if me.controls}One tap sends one action. Nothing is sent without a tap.
      {:else}This tablet shows everything and sends nothing.{/if}
      The PC decides that, and can remove this tablet: SETUP › TABLETS there.
    </p>
    <p class="note">The theme, the values in the top bar and the situations for AUTO follow the PC, as do the passphrase and the simulator.</p>
  </Section>

  <Section title="DISPLAY">
    {#if settings}
      {@render toggle('AUTO PAGE', 'page follows the situation', settings.autoPage, () => onchange({ autoPage: !settings.autoPage }))}
      {@render toggle('HYPERSPACE', 'jump effect', settings.hyperspace, () => onchange({ hyperspace: !settings.hyperspace }))}
    {/if}
    {#if canFill}{@render toggle('FULL SCREEN', '', full, () => setFullScreen(!full))}{/if}
    <p class="note">These count for this tablet only. If the panel stutters during a jump, switch HYPERSPACE off.</p>
  </Section>

  <Section title="ALERTS">
    {#if settings}
      {@render toggle('SOUND', 'tones and voice on this tablet', settings.alertSound ?? false, () => onchange({ alertSound: !settings.alertSound }))}
      <Stepper name="Volume of the alerts" text="{volume} %" onstep={(n) => onchange({ alertVolume: Math.max(10, Math.min(100, volume + n * 10)) })} />
    {/if}
    <p class="note">Normally the PC is heard, and this tablet only while the panel on the PC is hidden. Which alerts there are, the PC decides: SETUP › ALERTS there.</p>
  </Section>

  <Section title="TIPS">
    <dl class="facts tips">
      {#if !fromHomeScreen()}
        <dt>Full screen on an iPad</dt>
        <dd>Share › Add to Home Screen. The key FULL SCREEN also works, but Safari may cover the panel with a warning about typing.</dd>
      {/if}
      <dt>The screen goes dark</dt>
      <dd>On an iPad: Settings › Display &amp; Brightness › Auto-Lock › Never. On Android: the longest screen timeout.</dd>
    </dl>
  </Section>

  <Section title="ABOUT">
    <div class="about">
      <Mark />
      <div><div class="appname">SC GLASSORB</div><div class="note">{version}</div></div>
    </div>
    <p class="note">Unofficial fan-made tool. Not endorsed by or affiliated with Cloud Imperium or Roberts Space Industries.</p>
  </Section>
</div>

<style>
  .setup {
    grid-template-columns: repeat(6, minmax(0, 1fr));
    grid-template-rows: repeat(2, minmax(0, 1fr));
  }
  .setup > :global(*) {
    grid-column: span 2;
  }
  .setup > :global(:nth-child(-n + 2)) {
    grid-column: span 3;
  }
  .setup :global(.note) {
    font-size: 18px;
  }
  .facts {
    margin: 0;
    display: grid;
    grid-template-columns: auto minmax(0, 1fr);
    gap: 6px 18px;
    font-size: 20px;
    line-height: 1.35;
  }
  .facts dt {
    color: var(--dim);
  }
  .facts dd {
    margin: 0;
  }
  .tips {
    display: block;
  }
  .tips dt {
    font-weight: 600;
    color: var(--txt);
  }
  .tips dd {
    margin-bottom: 14px;
    font-size: 18px;
    color: var(--dim);
  }
  .about {
    display: flex;
    align-items: center;
    gap: 14px;
  }
  .appname {
    font-size: 20px;
    font-weight: 700;
    letter-spacing: 0.1em;
  }
</style>
