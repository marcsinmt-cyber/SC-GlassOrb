<script lang="ts">
  // A tile bound to one control of the deck.
  import Tile from '../lib/Tile.svelte';
  import type { ControlItem, Deck } from './deck';

  let { item, deck, size = 'm' }: { item: ControlItem; deck: Deck; size?: 's' | 'm' } = $props();
</script>

<Tile
  label={item.label}
  icon={item.icon}
  control={deck.controls[item.key]}
  {size}
  kind={item.kind ?? 'toggle'}
  tappable={deck.tappable.has(item.key)}
  displayOnly={deck.displayOnly}
  feedback={deck.feedback[item.key] ?? null}
  ontap={() => deck.tap(item.key)}
/>
