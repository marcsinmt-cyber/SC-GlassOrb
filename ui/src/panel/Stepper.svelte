<script lang="ts">
  // A value between two keys. Holding a key repeats it.
  import { onDestroy } from 'svelte';
  import { repeating } from '../lib/repeat';

  let { name, text, onstep }: { name: string; text: string; onstep: (steps: number) => void } = $props();

  const down = repeating((times) => onstep(-times));
  const up = repeating((times) => onstep(times));
  onDestroy(() => {
    down.stop();
    up.stop();
  });
</script>

{#snippet end(word: string, label: string, key: typeof up)}
  <button
    type="button"
    class="key cut mid"
    aria-label="{name}: {label}"
    onpointerdown={key.start}
    onpointerup={key.stop}
    onpointercancel={key.stop}
    onlostpointercapture={key.stop}><span class="word">{word}</span></button
  >
{/snippet}

<div class="stepper">
  {@render end('–', 'less', down)}
  <span class="value num" aria-live="polite">{text}</span>
  {@render end('+', 'more', up)}
</div>

<style>
  .stepper {
    display: grid;
    grid-template-columns: 64px minmax(0, 1fr) 64px;
    align-items: center;
    text-align: center;
  }
  .value {
    font-size: 22px;
    font-weight: 700;
    white-space: nowrap;
  }
</style>
