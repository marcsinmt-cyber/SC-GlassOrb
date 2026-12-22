<script lang="ts">
  // The nine controls on the left of every page, three by three.
  import ControlTile from './ControlTile.svelte';
  import type { ControlItem, Deck } from './deck';

  let { items, deck }: { items: ControlItem[]; deck: Deck } = $props();
</script>

<div class="grid9">
  {#each items as item (item.key)}
    <ControlTile {item} {deck} />
  {/each}
</div>

<style>
  .grid9 {
    flex: 1;
    min-height: 0;
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    grid-template-rows: repeat(3, minmax(0, 1fr));
    gap: 10px;
  }
</style>
