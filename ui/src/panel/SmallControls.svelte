<script lang="ts">
  // A titled row of three small tiles for the lower right of a page (SCANNING, BEAM).
  import Section from '../lib/Section.svelte';
  import ControlTile from './ControlTile.svelte';
  import type { ControlItem, Deck } from './deck';

  let { title, items, deck }: { title: string; items: ControlItem[]; deck: Deck } = $props();
</script>

<Section {title}>
  <div class="grid3">
    {#each items as item (item.key)}
      <ControlTile {item} {deck} size="s" />
    {/each}
  </div>
</Section>

<style>
  .grid3 {
    flex: 1;
    min-height: 0;
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 10px;
  }
</style>
