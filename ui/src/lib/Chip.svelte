<script lang="ts">
  let { text, tone = 'txt' }: { text: string; tone?: 'txt' | 'accent' | 'ok' | 'warn' | 'dim' } = $props();
</script>

<span class="chip {tone}">{text}</span>

<style>
  .chip {
    font-size: 16px;
    font-weight: 700;
    letter-spacing: 0.08em;
    border: 1px solid currentColor;
    padding: 1px 8px;
    white-space: nowrap;
    color: var(--txt);
  }
  .accent {
    color: var(--acc);
  }
  .ok {
    color: var(--ok);
  }
  .warn {
    color: var(--warn);
  }
  .dim {
    color: var(--dim);
  }
</style>
