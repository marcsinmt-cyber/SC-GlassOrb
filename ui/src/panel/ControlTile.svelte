<script lang="ts">
  // A tile bound to one control of the deck.
  import Tile from '../lib/Tile.svelte';
  import { controlState, HOLD_TO_CONFIRM_MS, type ControlItem, type Deck } from './deck';

  let { item, deck, size = 'm' }: { item: ControlItem; deck: Deck; size?: 's' | 'm' } = $props();
</script>

<Tile
  label={item.label}
  icon={item.icon}
  control={controlState(deck, item)}
  {size}
  kind={item.kind ?? 'toggle'}
  holdMs={HOLD_TO_CONFIRM_MS}
  tappable={deck.tappable.has(item.key)}
  displayOnly={deck.displayOnly}
  feedback={deck.feedback[item.key] ?? null}
  ontap={() => deck.tap(item.key)}
  onconfirm={() => deck.tap(item.key, true)}
/>
