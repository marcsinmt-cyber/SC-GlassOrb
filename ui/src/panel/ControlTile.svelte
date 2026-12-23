<script lang="ts">
  // A tile bound to one control of the deck, or to two (a split tile).
  import SplitTile from '../lib/SplitTile.svelte';
  import Tile from '../lib/Tile.svelte';
  import { controlState, HOLD_TO_CONFIRM_MS, tileKind, type ControlItem, type Deck } from './deck';

  let { item, deck, size = 'm' }: { item: ControlItem; deck: Deck; size?: 's' | 'm' } = $props();

  let control = $derived(controlState(deck, item));
</script>

{#if item.split}
  <SplitTile
    label={item.label}
    icon={item.icon}
    {control}
    halves={item.split.map((half) => ({
      text: half.text,
      tappable: deck.tappable.has(half.key),
      feedback: deck.feedback[half.key] ?? null,
      ontap: () => deck.tap(half.key),
    }))}
    displayOnly={deck.displayOnly}
  />
{:else}
  <Tile
    label={item.label}
    icon={item.icon}
    {control}
    {size}
    kind={tileKind(item, control)}
    holdMs={HOLD_TO_CONFIRM_MS}
    tappable={deck.tappable.has(item.key)}
    displayOnly={deck.displayOnly}
    feedback={deck.feedback[item.key] ?? null}
    ontap={() => deck.tap(item.key)}
    onconfirm={() => deck.tap(item.key, true)}
  />
{/if}
