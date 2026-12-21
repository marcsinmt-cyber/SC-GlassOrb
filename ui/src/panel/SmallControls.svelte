<script lang="ts">
  // A titled row of small tiles for the lower right of a page (SCANNING, BEAM); the tiles share
  // the width.
  import Section from '../lib/Section.svelte';
  import ControlTile from './ControlTile.svelte';
  import type { ControlItem, Deck } from './deck';

  let { title, items, deck }: { title: string; items: ControlItem[]; deck: Deck } = $props();
</script>

<Section {title}>
  <div class="row" style:--n={items.length}>
    {#each items as item (item.key)}
      <ControlTile {item} {deck} size="s" />
    {/each}
  </div>
</Section>

<style>
  .row {
    flex: 1;
    min-height: 0;
    display: grid;
    grid-template-columns: repeat(var(--n), minmax(0, 1fr));
    gap: 10px;
  }
</style>
