<script lang="ts">
  // Salvage page (board "Layout A · Salvage page"): salvage controls on the left, the flight
  // instruments in the centre, the beam spacing in the lower right. The API has no salvage
  // telemetry, so apart from the salvage mode of the seat the tiles are momentary (TAP).
  import Section from '../lib/Section.svelte';
  import type { PanelState } from '../lib/types';
  import ControlGrid from './ControlGrid.svelte';
  import FlightInstruments from './FlightInstruments.svelte';
  import SmallControls from './SmallControls.svelte';
  import type { ControlItem, Deck } from './deck';

  let { panel, deck }: { panel: PanelState; deck: Deck } = $props();

  const SALVAGE_CONTROLS: ControlItem[] = [
    { key: 'salvageMode', label: 'SALVAGE MODE', icon: 'salvageMode' },
    // The mockup shows FREE / LOCK; the game reports no gimbal state for salvage heads, so: TAP.
    { key: 'salvageGimbal', label: 'GIMBAL', icon: 'salvageGimbal', kind: 'press', state: 'seatPress' },
    { key: 'salvageResetGimbal', label: 'RESET GIMBAL', icon: 'resetGimbal', kind: 'press', state: 'seatPress' },
    { key: 'salvageFocusLeft', label: 'FOCUS LEFT', icon: 'focusLeft', kind: 'press', state: 'seatPress' },
    { key: 'salvageFocusAll', label: 'FOCUS ALL', icon: 'focusAll', kind: 'press', state: 'seatPress' },
    { key: 'salvageFocusRight', label: 'FOCUS RIGHT', icon: 'focusRight', kind: 'press', state: 'seatPress' },
    { key: 'fracture', label: 'FRACTURE', icon: 'fracture', kind: 'press', state: 'seatPress' },
    { key: 'disintegrate', label: 'DISINTE\u00adGRATE', icon: 'disintegrate', kind: 'press', state: 'seatPress' },
    { key: 'salvageModifier', label: 'MODIFIER', icon: 'modifier', kind: 'press', state: 'seatPress' },
  ];
  const BEAM: ControlItem[] = [
    { key: 'spacingDown', label: 'SPACING −', icon: 'spacingDown', kind: 'press', state: 'seatPress' },
    { key: 'spacingUp', label: 'SPACING +', icon: 'spacingUp', kind: 'press', state: 'seatPress' },
    { key: 'spacingAxis', label: 'AXIS', icon: 'spacingAxis', kind: 'press', state: 'seatPress' },
  ];
</script>

<div class="zone-left">
  <Section title="SALVAGE CONTROLS">
    <ControlGrid items={SALVAGE_CONTROLS} {deck} />
  </Section>
</div>

<div class="zone-centre">
  <FlightInstruments {panel} />
</div>

<div class="zone-third">
  <SmallControls title="BEAM" items={BEAM} {deck} />
</div>
