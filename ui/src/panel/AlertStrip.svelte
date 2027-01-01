<script lang="ts">
  // The alert between the two lamp groups (decision U4): only there while something is wrong.
  // Its action goes the same way as a tap on a tile; the alert itself sends nothing.
  import { onDestroy } from 'svelte';
  import type { Alert } from '../lib/alerts';
  import { Hold } from '../lib/hold.svelte';
  import Icon from '../lib/Icon.svelte';
  import { suggestion } from '../lib/suggestions';
  import { HOLD_TO_CONFIRM_MS, type Deck } from './deck';

  let {
    alert,
    more,
    deck,
    test = false,
    ondismiss,
  }: { alert: Alert; more: number; deck: Deck; /** Shown by the TEST key: the action sends nothing. */ test?: boolean; ondismiss: () => void } = $props();

  let action = $derived(suggestion(alert.action));
  let feedback = $derived(action ? deck.feedback[action.control] : undefined);
  /** The ship is about to be lost: no time to hold a key. EJECT blinks and goes at the first tap. */
  let now = $derived(alert.id === 'hull' && action?.control === 'eject');
  const hold = new Hold(HOLD_TO_CONFIRM_MS, () => action && deck.tap(action.control, true));
  onDestroy(hold.cancel);

  // The strip can change under the finger, from SHIELDS ON to EJECT for example. So EJECT takes only
  // a tap that began on it, and not in the first moment after it appeared.
  const ARMED_MS = 400;
  let since = 0;
  let began = false;
  $effect(() => {
    if (now) since = performance.now();
    began = false;
  });
  const press = () => (began = performance.now() - since > ARMED_MS);
  function eject() {
    if (began && action) deck.tap(action.control, true);
    began = false;
  }
</script>

<div class={['alert', alert.level, { [`hit-${alert.hit}`]: alert.hit }]} role="alert">
  <div class="body cut">
  <svg class="sign" viewBox="0 0 24 24" width="44" height="44" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M12 3.5l9.5 17h-19zM12 10v5M12 17.6v.2" />
  </svg>
  <div class="what">
    <span class="title" style:--letters={alert.title.length} style:--badges="{(more > 0 ? 56 : 0) + (test ? 78 : 0)}px">{alert.title}{#if more > 0}<span class="more num">+{more}</span>{/if}{#if test}<span class="more">TEST</span>{/if}</span>
    <span class="detail num">{alert.detail}</span>
  </div>
  </div>
  {#if action}
    <button
      type="button"
      class={['act cut', { hold: action.hold, now, sent: feedback?.word === null }]}
      disabled={!test && !deck.tappable.has(action.control)}
      title={feedback?.message}
      onclick={now ? eject : action.hold ? undefined : () => deck.tap(action.control)}
      onpointerdown={now ? press : action.hold ? hold.start : undefined}
      onpointerup={hold.cancel}
      onpointercancel={hold.cancel}
      onlostpointercapture={hold.cancel}
    >
      {#if hold.progress > 0}<span class="fill" aria-hidden="true" style:width="{hold.progress * 100}%"></span>{/if}
      <Icon name={action.icon} size={30} />
      <span class="words">
        <span class="hint">{now ? 'TAP NOW' : action.hold ? `HOLD ${HOLD_TO_CONFIRM_MS / 1000} s` : 'SUGGESTED ACTION'}</span>
        <span class="label2">{feedback?.word ?? action.label}</span>
      </span>
    </button>
  {/if}
  <button type="button" class={['dismiss cut', { apart: now }]} onclick={ondismiss}>DISMISS</button>
</div>

<style>
  .alert {
    flex: 1;
    min-width: 0;
    display: flex;
    gap: 8px;
    animation: open 0.15s ease-out;
    --tone: var(--warn);
    --tone-txt: var(--crit-txt);
  }
  .critical {
    --tone: var(--crit);
  }
  /* About hits: in the colour of the hits. */
  .hit-shield {
    --tone: var(--hit-shield);
  }
  .hit-down {
    --tone: var(--hit-down);
    --tone-txt: var(--hit-txt);
  }
  .hit-hull {
    --tone: var(--hit-hull);
  }
  .body {
    --c: 8px;
    --bc: var(--tone);
    --bg-fill: color-mix(in srgb, var(--tone) 14%, var(--panel));
    flex: 1;
    min-width: 0;
    display: flex;
    align-items: center;
    gap: 14px;
    padding: 0 16px;
    color: var(--txt);
  }
  .critical .body {
    --bg-fill: var(--tone);
    color: var(--tone-txt);
  }
  @keyframes open {
    from {
      opacity: 0;
      transform: scaleX(0.9);
    }
  }
  .sign {
    flex: none;
  }
  .caution .sign,
  .caution .title {
    color: var(--tone);
  }
  .what {
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: 4px;
    container-type: inline-size;
  }
  /* On a tablet the strip is short: the title shrinks as far as it must, so that nothing is cut off. */
  .title {
    --fits: calc((100cqw - var(--badges)) / var(--letters) / 0.67);
    display: flex;
    align-items: center;
    gap: 12px;
    font-size: min(29px, var(--fits));
    font-weight: 800;
    letter-spacing: 0.06em;
    line-height: 1;
    white-space: nowrap;
  }
  .critical .title {
    font-size: min(34px, var(--fits));
  }
  .more {
    font-size: 18px;
    font-weight: 700;
    letter-spacing: 0;
    padding: 2px 7px;
    border: 1px solid currentColor;
  }
  .detail {
    font-size: 18px;
    font-weight: 600;
    line-height: 1.1;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  button {
    --c: 8px;
    position: relative;
    height: 100%;
    flex: none;
    margin: 0;
    display: flex;
    align-items: center;
    gap: 12px;
    color: var(--txt);
    text-align: left;
    appearance: none;
    cursor: pointer;
    touch-action: manipulation;
    -webkit-tap-highlight-color: transparent;
  }
  button:enabled:active {
    filter: brightness(1.35);
  }
  button:focus-visible {
    outline: none;
  }
  .act {
    --bc: var(--acc);
    --bg-fill: var(--acc);
    min-width: 250px;
    padding: 0 18px;
    color: var(--acc-txt);
  }
  .act:disabled {
    --bs: dashed;
    --bg-fill: var(--raised);
    color: var(--dim);
    cursor: default;
  }
  /* Cannot be taken back: looks like the hold tiles of the pages. */
  .act.hold {
    --bc: var(--crit);
    --bg-fill: var(--panel);
    color: var(--crit);
  }
  .act.hold > :global(svg) {
    position: relative;
  }
  /* White on dark and back: the strip beside it is red already. Blinks about 1.4 times a second: clearly seen, and far from the three flashes that can harm. */
  .act.now:enabled {
    animation: blink 0.7s linear infinite;
  }
  @keyframes blink {
    0%,
    49.9% {
      --bg-fill: var(--txt);
      --bc: var(--txt);
      color: #a30f05;
    }
    50%,
    100% {
      --bg-fill: var(--panel);
      --bc: var(--txt);
      color: var(--txt);
    }
  }
  @media (prefers-reduced-motion: reduce) {
    .act.now:enabled {
      --bg-fill: var(--txt);
      --bc: var(--txt);
      color: #a30f05;
      animation: none;
    }
  }
  /* Not beside a key that goes at the first tap. */
  .apart {
    margin-left: 24px;
  }
  .words {
    position: relative;
    display: flex;
    flex-direction: column;
    gap: 3px;
    white-space: nowrap;
  }
  .hint {
    font-size: 16px;
    font-weight: 600;
    letter-spacing: 0.04em;
    line-height: 1;
  }
  .label2 {
    font-size: 25px;
    font-weight: 700;
    letter-spacing: 0.05em;
    line-height: 1;
  }
  .fill {
    position: absolute;
    inset: 0 auto 0 0;
    background: var(--crit);
    opacity: 0.55;
  }
  .sent {
    animation: sent 0.6s ease-out;
  }
  @keyframes sent {
    from {
      filter: brightness(1.7);
    }
  }
  .dismiss {
    --bg-fill: var(--panel);
    padding: 0 16px;
    font-size: 18px;
    font-weight: 600;
    letter-spacing: 0.06em;
  }
</style>
