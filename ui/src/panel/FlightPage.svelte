<script lang="ts">
  // Flight page: flight controls, flight instruments and, in the lower right, QUANTUM in NAV and
  // DEFENCE in SCM (decision U5). The frame around it (top bar, shields, power, lamps) is App.svelte.
  import Section from '../lib/Section.svelte';
  import type { PanelState } from '../lib/types';
  import ControlGrid from './ControlGrid.svelte';
  import FlightInstruments from './FlightInstruments.svelte';
  import ModePanel from './ModePanel.svelte';
  import type { ControlItem, Deck } from './deck';

  let { panel, deck }: { panel: PanelState; deck: Deck } = $props();

  const FLIGHT_CONTROLS: ControlItem[] = [
    { key: 'gear', label: 'LANDING GEAR', icon: 'gear' },
    { key: 'vtol', label: 'VTOL', icon: 'vtol' },
    { key: 'lights', label: 'LIGHTS', icon: 'lights' },
    { key: 'coupled', label: 'COUPLED', icon: 'coupled' },
    { key: 'gSafe', label: 'G-SAFE', icon: 'gSafe' },
    { key: 'esp', label: 'ESP', icon: 'esp' },
    { key: 'speedLimiter', label: 'SPEED LIMITER', icon: 'speedLimiter' },
    { key: 'gravityComp', label: 'GRAVITY COMP', icon: 'gravityComp' },
    {
      key: 'proxOn',
      state: 'proxAssist',
      label: 'PROX ASSIST',
      icon: 'proxAssist',
      split: [
        { key: 'proxOn', text: 'ON' },
        { key: 'proxOff', text: 'OFF' },
      ],
    },
  ];
</script>

<div class="zone-left">
  <Section title="FLIGHT CONTROLS">
    <ControlGrid items={FLIGHT_CONTROLS} {deck} />
  </Section>
</div>

<div class="zone-centre">
  <FlightInstruments {panel} />
</div>

<div class="zone-third">
  <ModePanel {panel} {deck} />
</div>
