<script lang="ts">
  import type { Snippet } from 'svelte';

  let { title = '', right, children }: { title?: string; right?: Snippet; children: Snippet } = $props();
</script>

<section>
  {#if title}
    <div class="head">
      <h2>{title}</h2>
      <span class="rule" aria-hidden="true"></span>
      {@render right?.()}
    </div>
  {/if}
  {@render children()}
</section>

<style>
  section {
    /* --section: dark glass during the hyperspace effect */
    background: var(--section, var(--panel));
    border: 1px solid var(--line);
    padding: 14px;
    box-sizing: border-box;
    display: flex;
    flex-direction: column;
    gap: 10px;
    min-width: 0;
    min-height: 0;
  }
  .head {
    display: flex;
    align-items: center;
    gap: 10px;
    flex: none;
    min-height: 24px;
  }
  h2 {
    margin: 0;
    font-size: 17px;
    font-weight: 700;
    letter-spacing: 0.1em;
    color: var(--acc-txt);
    background: var(--acc);
    padding: 2px 10px;
    white-space: nowrap;
  }
  .rule {
    flex: 1;
    height: 2px;
    background: var(--line);
  }
</style>
