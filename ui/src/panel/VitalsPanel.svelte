<script lang="ts">
  // The vitals of the On foot page: the player as a hologram scan over the full height (Martin,
  // 2026-12-25), on its left health and the body's values, on its right heart rate, ECG and the
  // surroundings. Warning levels as in the SDK field catalog (`fields.toml`): health and oxygen at
  // 50 % and 25 %, body temperature below 35.5 / 35 °C and from 38 / 39 °C.
  import Chip from '../lib/Chip.svelte';
  import Ecg from '../lib/Ecg.svelte';
  import Icon from '../lib/Icon.svelte';
  import Section from '../lib/Section.svelte';
  import { DASH, fixed, intoxication, percent, temperature, type Shown } from '../lib/format';
  import type { Player } from '../lib/types';
  import BodyScan from './BodyScan.svelte';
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
  <div class="body">
    <div class="col">
      <div class={['health', low(health)]}>
        <span class="hl">HEALTH</span>
        <span class="hv num">{health ?? DASH}{#if health !== null}<span class="hu">%</span>{/if}</span>
      </div>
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
      <BodyScan {bpm} health="{health ?? DASH} %" />
    </div>
    <div class="col">
      <div class="hr">
        <span class="label hrl"><span class="heart"><Icon name="heart" size={24} /></span>HEART RATE</span>
        <span class="hrv num">{bpm === null ? DASH : Math.round(bpm)}{#if bpm !== null}<span class="hru">bpm</span>{/if}</span>
      </div>
      <div class="ecg"><Ecg {bpm} height={64} /></div>
      <VitalCell icon="extTemp" label="EXT TEMP" value={temperature(env?.externalTemp ?? null)} right />
      <VitalCell icon="gravity" label="GRAVITY" value={fixed(v?.gravity ?? null, 1, 'G')} right />
      <VitalCell icon="pressure" label="PRESSURE" value={fixed(v?.pressure ?? null, 1, 'atm')} right />
      <VitalCell icon="radiation" label="RADIATION" value={fixed(env?.radiation ?? null, 1)} right />
    </div>
  </div>
</Section>

<style>
  .health {
    display: flex;
    justify-content: space-between;
    margin-bottom: 6px;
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
    border: 1px solid var(--line);
    background: var(--bg);
    padding: 4px 0;
  }
  .hr {
    display: flex;
    flex-direction: column;
    gap: 4px;
    align-items: flex-end;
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
    justify-content: space-between;
    gap: 8px;
    padding: 8px 0 4px;
    box-sizing: border-box;
  }
  .figure {
    flex: 1;
    min-width: 0;
    min-height: 0;
    display: flex;
    align-items: center;
    justify-content: center;
  }
</style>
