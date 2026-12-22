<script lang="ts">
  // The vitals of the On foot page (board "Layout A · On foot page", Martin's layout of
  // 2026-12-21): health, ECG and heart rate in a row at the top; the pilot figure in the middle with
  // the body's values on its left and the surroundings on its right. Warning levels as in the SDK
  // field catalog (`fields.toml`): health and oxygen at 50 % and 25 %, body temperature below
  // 35.5 / 35 °C and from 38 / 39 °C.
  import Chip from '../lib/Chip.svelte';
  import Ecg from '../lib/Ecg.svelte';
  import Icon from '../lib/Icon.svelte';
  import Section from '../lib/Section.svelte';
  import suitFront from '../lib/assets/suit-front.webp';
  import { DASH, fixed, intoxication, percent, temperature, type Shown } from '../lib/format';
  import type { Player } from '../lib/types';
  import VitalCell from './VitalCell.svelte';

  let { player }: { player: Player } = $props();

  let v = $derived(player.vitals);
  let env = $derived(player.environment);
  const pctShown = (pct: number | null): Shown => (pct === null ? { text: DASH, unit: '' } : { text: String(pct), unit: '%' });
  const low = (pct: number | null): '' | 'warn' | 'crit' => (pct === null ? '' : pct <= 25 ? 'crit' : pct <= 50 ? 'warn' : '');

  let health = $derived(percent(v?.health ?? null));
  let oxygen = $derived(percent(v?.oxygen ?? null));
  let hunger = $derived(percent(v?.hunger ?? null));
  let thirst = $derived(percent(v?.thirst ?? null));
  let bodyTemp = $derived(v?.bodyTemp ?? null);
  let bodyTone = $derived<'' | 'warn' | 'crit'>(
    bodyTemp === null ? '' : bodyTemp <= 35 || bodyTemp >= 39 ? 'crit' : bodyTemp <= 35.5 || bodyTemp >= 38 ? 'warn' : '',
  );
  let intox = $derived(v ? v.intoxication : null);
  let bpm = $derived(v && v.heartRate > 0 ? v.heartRate : null);
  let air = $derived(
    env === null
      ? { text: DASH, tone: 'dim' as const }
      : env.breathable
        ? { text: 'AIR BREATHABLE', tone: 'ok' as const }
        : { text: 'AIR NOT BREATHABLE', tone: 'warn' as const },
  );
</script>

<Section title="VITALS">
  {#snippet right()}<Chip text={air.text} tone={air.tone} />{/snippet}
  <div class="top">
    <div class={["health", low(health)]}>
      <span class="hl">HEALTH</span>
      <span class="hv num">{health ?? DASH}{#if health !== null}<span class="hu">%</span>{/if}</span>
    </div>
    <div class="ecg"><Ecg {bpm} /></div>
    <div class="hr">
      <span class="label hrl"><span class="heart"><Icon name="heart" size={24} /></span>HEART RATE</span>
      <span class="hrv num">{bpm === null ? DASH : Math.round(bpm)}{#if bpm !== null}<span class="hru">bpm</span>{/if}</span>
    </div>
  </div>
  <div class="body">
    <div class="col">
      <VitalCell icon="oxygen" label="OXYGEN" value={pctShown(oxygen)} pct={oxygen} tone={low(oxygen)} />
      <VitalCell icon="hunger" label="HUNGER" value={pctShown(hunger)} pct={hunger} />
      <VitalCell icon="thirst" label="THIRST" value={pctShown(thirst)} pct={thirst} />
      <VitalCell icon="bodyTemp" label="BODY TEMP" value={temperature(bodyTemp, 1)} tone={bodyTone} />
      <VitalCell
        icon="intox"
        label="INTOXICATION"
        value={{ text: intoxication(intox), unit: '' }}
        tone={intox === null ? '' : intox >= 3 ? 'crit' : intox === 2 ? 'warn' : ''}
      />
    </div>
    <div class="figure">
      <div class="suit">
        <img src={suitFront} alt="Player suit, health {health ?? DASH} %" />
        {#if bpm !== null}
          <svg class="pulse" aria-hidden="true" viewBox="0 0 12 12" style:animation-duration="{60 / bpm}s">
            <path d="M6 11S1 7.8 1 4.3A2.6 2.6 0 0 1 6 3a2.6 2.6 0 0 1 5 1.3C11 7.8 6 11 6 11z" />
          </svg>
        {/if}
      </div>
    </div>
    <div class="col">
      <VitalCell icon="extTemp" label="EXT TEMP" value={temperature(env?.externalTemp ?? null)} right />
      <VitalCell icon="gravity" label="GRAVITY" value={fixed(v?.gravity ?? null, 1, 'G')} right />
      <VitalCell icon="pressure" label="PRESSURE" value={fixed(v?.pressure ?? null, 1, 'atm')} right />
      <VitalCell icon="radiation" label="RADIATION" value={fixed(env?.radiation ?? null, 1)} right />
    </div>
  </div>
</Section>

<style>
  .top {
    height: 98px;
    flex: none;
    display: flex;
    align-items: center;
    gap: 16px;
  }
  .health {
    display: flex;
    flex-direction: column;
    gap: 4px;
    flex: none;
    font-size: 30px;
    line-height: 1;
  }
  .hl {
    font-weight: 600;
    color: var(--dim);
  }
  .hv {
    font-weight: 700;
    white-space: nowrap;
  }
  .hu {
    color: var(--dim);
    margin-left: 10px;
  }
  .health.warn .hv {
    color: var(--warn);
  }
  .health.crit .hv {
    color: var(--crit);
  }
  .ecg {
    flex: 1;
    min-width: 0;
    border: 1px solid var(--line);
    background: var(--bg);
    padding: 4px 0;
  }
  .hr {
    display: flex;
    flex-direction: column;
    gap: 4px;
    align-items: flex-end;
    flex: none;
  }
  .hrl {
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .heart {
    display: flex;
    color: var(--warn);
  }
  .hrv {
    font-size: 56px;
    font-weight: 700;
    line-height: 0.85;
  }
  .hru {
    font-size: 18px;
    font-weight: 500;
    color: var(--dim);
    margin-left: 8px;
  }
  .body {
    flex: 1;
    min-height: 0;
    display: flex;
    gap: 8px;
  }
  .col {
    width: 236px;
    flex: none;
    display: flex;
    flex-direction: column;
    justify-content: center;
    gap: 22px;
  }
  .figure {
    flex: 1;
    min-width: 0;
    min-height: 0;
    display: flex;
    align-items: center;
    justify-content: center;
  }
  /* The render is 459 × 888; the heart sits on the small chest display. */
  .suit {
    position: relative;
    height: 100%;
    max-height: 470px;
    aspect-ratio: 459 / 888;
  }
  .suit img {
    display: block;
    width: 100%;
    height: 100%;
  }
  .pulse {
    position: absolute;
    left: calc(59.4% - 9px);
    top: calc(23.6% - 8px);
    width: 18px;
    height: 18px;
    fill: var(--warn);
    transform-origin: 50% 50%;
    animation: beat ease-out infinite;
  }
  @keyframes beat {
    0%,
    100% {
      transform: scale(1);
      opacity: 0.85;
    }
    12% {
      transform: scale(1.35);
      opacity: 1;
    }
    30% {
      transform: scale(1);
    }
  }
</style>
