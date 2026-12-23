<script lang="ts">
  // A tile with two halves, each sending its own action: proximity assist, whose toggle the game
  // ignores while ON and OFF work (bug B-004). The game reports no usable state for it, so the tile
  // shows none: no bar, no lit half. Each half answers like a tile: a short flash when the game
  // took the input, a word in place of its text when it did not.
  import Icon from './Icon.svelte';
  import type { IconName } from './icons';
  import type { Feedback } from './taps';
  import type { Control } from './types';

  interface Half {
    text: string;
    /** A tap would send this half's action right now. */
    tappable: boolean;
    feedback: Feedback | null;
    ontap: () => void;
  }

  let {
    label,
    icon,
    control,
    halves,
    displayOnly = false,
  }: {
    label: string;
    icon?: IconName;
    /** null: the ship does not have it (or there is no ship). */
    control: Control | null;
    halves: Half[];
    displayOnly?: boolean;
  } = $props();

  let look = $derived(control === null ? 'na' : !displayOnly && !halves.some((half) => half.tappable) ? 'locked' : 'off');
</script>

<div class={["tile cut", look]} role="group" aria-label="{label}{control === null ? ': N/A' : ''}">
  <span class="top">
    <span class="name">{label}</span>
    {#if icon}<Icon name={icon} size={32} />{/if}
  </span>
  {#if control === null}
    <span class="state">N/A</span>
  {:else}
    <span class="halves">
      {#each halves as half (half.text)}
        <button
          type="button"
          class={["half cut", { sent: half.feedback?.word === null, refused: !!half.feedback?.word }]}
          disabled={!half.tappable}
          aria-label="{label} {half.text}"
          title={half.feedback?.message}
          onclick={half.ontap}
        >
          {#if half.feedback?.word}<span class="answer" role="status">{half.feedback.word}</span>
          {:else}{half.text}{/if}
        </button>
      {/each}
    </span>
  {/if}
</div>

<style>
  .tile {
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 6px;
    min-width: 0;
    min-height: 0;
    padding: 12px 14px;
    color: var(--dim);
    user-select: none;
  }
  .top {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 6px;
  }
  .name {
    flex: 1;
    min-width: 0;
    font-size: 19px;
    font-weight: 600;
    letter-spacing: 0.06em;
    line-height: 1.1;
    color: var(--txt);
  }
  .state {
    font-size: 30px;
    font-weight: 700;
    line-height: 1;
  }
  .halves {
    display: flex;
    gap: 8px;
  }
  .half {
    --c: 7px;
    flex: 1;
    min-width: 0;
    height: 52px;
    margin: 0;
    padding: 0 6px;
    font: inherit;
    font-size: 26px;
    font-weight: 700;
    letter-spacing: 0.04em;
    color: var(--txt);
    --bg-fill: var(--raised-on);
    appearance: none;
    touch-action: manipulation;
    -webkit-tap-highlight-color: transparent;
    white-space: nowrap;
  }
  .half:enabled {
    cursor: pointer;
  }
  .half:enabled:active {
    filter: brightness(1.35);
  }
  .half:focus-visible {
    outline: none;
  }
  .half:disabled {
    --bs: dashed;
    --bg-fill: transparent;
    color: var(--dim);
  }
  /* The game took the input: a short flash (the ship's state is not reported, so nothing stays lit). */
  .sent {
    animation: sent 0.6s ease-out;
  }
  @keyframes sent {
    from {
      filter: brightness(1.7);
    }
    to {
      filter: none;
    }
  }
  .refused {
    --bc: var(--warn);
  }
  .answer {
    color: var(--warn);
    font-size: 18px;
  }
  .locked,
  .na {
    --bs: dashed;
  }
  .locked .name,
  .na .name {
    color: var(--dim);
  }
</style>
