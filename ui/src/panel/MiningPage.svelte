<script lang="ts">
  // Mining page (board "Layout A · Mining page"): mining controls on the left, the flight
  // instruments in the centre, scan focus in the lower right (no SCAN tile: Martin, PR 12 review,
  // the game scans on a held left mouse button). The API has no mining telemetry, so
  // apart from the mining and scan modes of the seat the tiles are momentary (TAP).
  import Section from '../lib/Section.svelte';
  import type { PanelState } from '../lib/types';
  import ControlGrid from './ControlGrid.svelte';
  import FlightInstruments from './FlightInstruments.svelte';
  import SmallControls from './SmallControls.svelte';
  import type { ControlItem, Deck } from './deck';

  let { panel, deck }: { panel: PanelState; deck: Deck } = $props();

  const MINING_CONTROLS: ControlItem[] = [
    { key: 'miningMode', label: 'MINING MODE', icon: 'miningMode' },
    { key: 'laserType', label: 'LASER TYPE', icon: 'laserType', kind: 'press', state: 'seatPress' },
    { key: 'jettison', label: 'JETTISON CARGO', icon: 'jettison', kind: 'hold', state: 'seatPress' },
    { key: 'module1', label: 'MODULE 1', icon: 'module', kind: 'press', state: 'seatPress' },
    { key: 'module2', label: 'MODULE 2', icon: 'module', kind: 'press', state: 'seatPress' },
    { key: 'module3', label: 'MODULE 3', icon: 'module', kind: 'press', state: 'seatPress' },
    { key: 'scanMode', label: 'SCAN MODE', icon: 'scanMode' },
    { key: 'radarPing', label: 'RADAR PING', icon: 'radarPing', kind: 'press', state: 'seatPress' },
    { key: 'lights', label: 'LIGHTS', icon: 'lights' },
  ];
  const SCANNING: ControlItem[] = [
    { key: 'focusDown', label: 'FOCUS −', icon: 'focusDown', kind: 'press', state: 'seatPress' },
    { key: 'focusUp', label: 'FOCUS +', icon: 'focusUp', kind: 'press', state: 'seatPress' },
  ];
</script>

<div class="zone-left">
  <Section title="MINING CONTROLS">
    <ControlGrid items={MINING_CONTROLS} {deck} />
  </Section>
</div>

<div class="zone-centre">
  <FlightInstruments {panel} />
</div>

<div class="zone-third">
  <SmallControls title="SCANNING" items={SCANNING} {deck} />
</div>
