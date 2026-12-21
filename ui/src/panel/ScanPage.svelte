<script lang="ts">
  // Scan page (board "Layout A · Scan page"): scan controls on the left, the flight instruments in
  // the centre, QUANTUM or DEFENCE in the lower right as on the Flight page.
  import Section from '../lib/Section.svelte';
  import type { PanelState } from '../lib/types';
  import ControlGrid from './ControlGrid.svelte';
  import FlightInstruments from './FlightInstruments.svelte';
  import ModePanel from './ModePanel.svelte';
  import type { ControlItem, Deck } from './deck';

  let { panel, deck }: { panel: PanelState; deck: Deck } = $props();

  const SCAN_CONTROLS: ControlItem[] = [
    { key: 'scanMode', label: 'SCAN MODE', icon: 'scanMode' },
    { key: 'scan', label: 'SCAN', icon: 'scan', kind: 'press', state: 'seatPress' },
    { key: 'radarPing', label: 'RADAR PING', icon: 'radarPing', kind: 'press', state: 'seatPress' },
    { key: 'focusDown', label: 'FOCUS −', icon: 'focusDown', kind: 'press', state: 'seatPress' },
    { key: 'focusUp', label: 'FOCUS +', icon: 'focusUp', kind: 'press', state: 'seatPress' },
    { key: 'hail', label: 'HAIL TARGET', icon: 'hail', kind: 'press', state: 'seatPress' },
    // A state in a manned turret only; elsewhere the game reports none, so the tile reads TAP.
    { key: 'lightAmp', label: 'LIGHT AMP', icon: 'lightAmp' },
    { key: 'lights', label: 'LIGHTS', icon: 'lights' },
    { key: 'coupled', label: 'COUPLED', icon: 'coupled' },
  ];
</script>

<div class="zone-left">
  <Section title="SCAN CONTROLS">
    <ControlGrid items={SCAN_CONTROLS} {deck} />
  </Section>
</div>

<div class="zone-centre">
  <FlightInstruments {panel} />
</div>

<div class="zone-third">
  <ModePanel {panel} {deck} />
</div>
