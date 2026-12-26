<script lang="ts">
  import type { Conn } from '../lib/types';

  // `compact`: the chip is a line in the frame beside the performance values. `brief`: it shares
  // that line and leaves out the frame rate.
  let { conn, compact = false, brief = false }: { conn: Conn; compact?: boolean; brief?: boolean } = $props();

  let view = $derived.by(() => {
    const rate = brief || conn.rateHz === null ? '' : `${Math.round(conn.rateHz)} Hz`;
    const simulator = conn.source === 'replay' ? 'recorded flight' : conn.source === 'demo' ? 'demo flight' : null;
    switch (conn.state) {
      case 'live':
        // Simulator data must never be mistaken for the game: own word, own colour.
        return simulator
          ? { dot: 'accent', title: compact ? 'SIM' : 'SIMULATOR', sub: brief ? '' : [simulator, rate].filter(Boolean).join(' · ') }
          : { dot: 'ok', title: 'LIVE', sub: rate };
      case 'stale':
        return { dot: 'warn', title: 'STALE', sub: `${conn.silentSecs ?? 0} s` };
      case 'offline':
        return { dot: 'crit', title: 'OFFLINE', sub: 'retrying' };
      case 'lost':
        // On a tablet: the app on the PC is away, whatever the game does.
        return { dot: 'crit', title: 'PC NOT FOUND', sub: 'retrying' };
      case 'rejected':
        return { dot: 'crit', title: 'BAD PASSPHRASE', sub: '' };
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
    /* The chip may give up width in the top bar: the detail then ends in "…" (bug B-005). */
    flex: 0 1 auto;
    min-width: 0;
    white-space: nowrap;
  }
  .dot {
    flex: none;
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
    flex: none;
    font-size: 17px;
    font-weight: 700;
    letter-spacing: 0.08em;
  }
  .sub {
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    font-size: 16px;
    font-weight: 500;
    color: var(--dim);
  }
</style>
