<script lang="ts">
  import type { HitKind } from './alerts';
  import type { Lamp } from './types';

  let { lamp, hit = null }: { lamp: Lamp; /** The HIT lamp takes the colour of the hits. */ hit?: HitKind | null } = $props();
  const WORDS = { nominal: 'nominal', off: 'off', minor: 'minor warning', major: 'major warning', none: 'no data' };
</script>

<div class={["lamp cut", lamp.level, { flashing: lamp.flashing }]} role="status" aria-label="{lamp.code}: {WORDS[lamp.level]}" style:--crit={hit ? `var(--hit-${hit})` : undefined} style:--crit-txt={hit ? 'var(--hit-txt)' : undefined}>
  {lamp.code}
</div>

<style>
  .lamp {
    --c: 8px;
    --bc: var(--dim);
    --bg-fill: transparent;
    flex: 1;
    min-width: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 23px;
    font-weight: 700;
    letter-spacing: 0.06em;
    color: var(--txt);
  }
  .off,
  .none {
    --bs: dashed;
  }
  .none {
    --bc: var(--line);
    color: var(--dim);
  }
  .minor {
    --bc: var(--warn);
    --bg-fill: var(--warn);
    color: var(--warn-txt);
  }
  .major {
    --bc: var(--crit);
    --bg-fill: var(--crit);
    color: var(--crit-txt);
  }
  /* Flashing as the game reports it. Colour is not the only signal: the lamp also blinks. */
  .flashing {
    animation: blink 0.8s steps(1) infinite;
  }
  @keyframes blink {
    50% {
      --bg-fill: transparent;
      color: var(--txt);
    }
  }
</style>
