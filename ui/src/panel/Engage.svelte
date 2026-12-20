<script lang="ts">
  // The quantum ENGAGE button: small in the QUANTUM panel of the Flight page, large on the
  // Quantum page with a line that says what it waits for. Filled once the drive is ready. A tap
  // is passed to the deck once; whether the game jumps shows in the data.
  import Icon from '../lib/Icon.svelte';
  import { engageHint, quantumStatus } from '../lib/format';
  import type { Quantum } from '../lib/types';
  import type { Deck } from './deck';

  let { quantum, deck, size = 's' }: { quantum: Quantum; deck: Deck; size?: 's' | 'l' } = $props();

  let status = $derived(quantumStatus(quantum));
  let feedback = $derived(deck.feedback.quantumEngage ?? null);
</script>

<button
  type="button"
  class={["engage cut", size, { ready: status.ready, sent: feedback?.word === null, refused: !!feedback?.word }]}
  disabled={!deck.tappable.has('quantumEngage')}
  aria-label="Quantum engage: {status.ready ? 'ready' : 'not ready'}"
  title={feedback?.message}
  onclick={() => deck.tap('quantumEngage')}
>
  {#if size === 'l'}
    <span class="top"><span class="ename">QUANTUM DRIVE</span><Icon name="quantum" size={40} /></span>
    {#if feedback?.word}<span class="estate" role="status">{feedback.word}</span>
    {:else}<span class="estate">ENGAGE</span>{/if}
    <span class="hint">{engageHint(quantum)}</span>
  {:else}
    <span class="ename">QUANTUM</span>
    {#if feedback?.word}<span class="estate" role="status">{feedback.word}</span>
    {:else}<span class="estate">ENGAGE <Icon name="quantum" size={24} /></span>{/if}
  {/if}
</button>

<style>
  .engage {
    --bs: dashed;
    width: 100%;
    height: 100%;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    color: var(--dim);
    margin: 0;
    font: inherit;
    text-align: left;
    appearance: none;
    touch-action: manipulation;
    user-select: none;
    -webkit-tap-highlight-color: transparent;
  }
  .s {
    padding: 8px 12px;
  }
  .l {
    padding: 12px 16px;
    gap: 4px;
  }
  .engage:enabled {
    cursor: pointer;
  }
  .engage:enabled:active {
    filter: brightness(1.35);
  }
  .engage:focus-visible {
    outline: none;
  }
  .engage.sent {
    animation: engage-sent 0.6s ease-out;
  }
  @keyframes engage-sent {
    from {
      filter: brightness(1.7);
    }
    to {
      filter: none;
    }
  }
  .engage.refused {
    --bs: solid;
    --bc: var(--warn);
    --bg-fill: var(--raised);
    color: var(--warn);
  }
  .engage.ready {
    --bs: solid;
    --bc: var(--acc);
    --bg-fill: var(--acc);
    color: var(--acc-txt);
  }
  .top {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 6px;
  }
  .ename {
    font-size: 16px;
    font-weight: 600;
    letter-spacing: 0.06em;
  }
  .l .ename {
    font-size: 21px;
    color: var(--txt);
  }
  .l.ready .ename {
    color: var(--acc-txt);
  }
  .estate {
    font-size: 24px;
    font-weight: 700;
    line-height: 1;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
  }
  .l .estate {
    font-size: 34px;
  }
  .hint {
    font-size: 16px;
    font-weight: 600;
    line-height: 1.15;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
</style>
