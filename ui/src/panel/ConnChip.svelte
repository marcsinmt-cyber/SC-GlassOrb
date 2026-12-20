<script lang="ts">
  import type { Conn } from '../lib/types';

  let { conn }: { conn: Conn } = $props();

  let view = $derived.by(() => {
    const rate = conn.rateHz === null ? '' : `${Math.round(conn.rateHz)} Hz`;
    const simulator = conn.source === 'replay' ? 'recorded flight' : conn.source === 'demo' ? 'demo flight' : null;
    switch (conn.state) {
      case 'live':
        // Simulator data must never be mistaken for the game: own word, own colour.
        return simulator
          ? { dot: 'accent', title: 'SIMULATOR', sub: [simulator, rate].filter(Boolean).join(' · ') }
          : { dot: 'ok', title: 'LIVE', sub: rate };
      case 'stale':
        return { dot: 'warn', title: 'STALE', sub: `${conn.silentSecs ?? 0} s` };
      case 'offline':
        return { dot: 'crit', title: 'OFFLINE', sub: 'retrying' };
      case 'rejected':
        return { dot: 'crit', title: 'PASSPHRASE REJECTED', sub: '' };
      case 'connecting':
        return simulator
          ? { dot: 'accent', title: 'SIMULATOR', sub: `${simulator} · starting` }
          : { dot: 'dim', title: 'CONNECTING', sub: '' };
      default:
        return { dot: 'dim', title: 'NOT CONNECTED', sub: 'open setup' };
    }
  });
</script>

<div class="chip" role="status" aria-label="Connection: {view.title} {view.sub}">
  <span class="dot {view.dot}" aria-hidden="true"></span>
  <span class="title">{view.title}</span>
  {#if view.sub}<span class="sub num">{view.sub}</span>{/if}
</div>

<style>
  .chip {
    display: flex;
    align-items: center;
    gap: 8px;
    border: 1px solid var(--line);
    padding: 0 12px;
    height: 48px;
    box-sizing: border-box;
    flex: none;
    white-space: nowrap;
  }
  .dot {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    background: var(--dim);
  }
  .dot.ok {
    background: var(--ok);
  }
  .dot.accent {
    background: var(--acc);
  }
  .dot.warn {
    background: var(--warn);
  }
  .dot.crit {
    background: var(--crit);
  }
  .title {
    font-size: 17px;
    font-weight: 700;
    letter-spacing: 0.08em;
  }
  .sub {
    font-size: 16px;
    font-weight: 500;
    color: var(--dim);
  }
</style>
