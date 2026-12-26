<script lang="ts">
  // Pairing by hand: the six digits the PC shows beside its QR code.
  import { pair } from '../lib/hub';
  import Mark from '../lib/Mark.svelte';

  let { reason }: { reason: string } = $props();

  const LENGTH = 6;
  let code = $state('');
  let busy = $state(false);
  let problem = $state('');

  async function key(digit: string) {
    if (busy || code.length === LENGTH) return;
    problem = '';
    code += digit;
    if (code.length < LENGTH) return;
    busy = true;
    problem = (await pair({ code })) ?? '';
    busy = false;
    code = '';
  }
</script>

<div class="pair">
  <div class="how">
    <div class="brand"><Mark size={72} /><h1>SC GLASSORB</h1></div>
    <h2>PAIR THIS TABLET</h2>
    <ol>
      <li>On the PC open <b>SETUP › TABLETS</b>.</li>
      <li>Tap <b>NEW QR CODE</b> if none is shown.</li>
      <li>Type the six digits beside the code here.</li>
    </ol>
    <p class={['state', { problem }]} role="status">{busy ? 'Asking the PC …' : problem || reason || 'This tablet is not paired yet.'}</p>
    <p class="legal">Unofficial fan-made tool. Not endorsed by or affiliated with Cloud Imperium or Roberts Space Industries.</p>
  </div>
  <div class="type">
    <div class="digits num" aria-label="Code: {code.length} of {LENGTH} digits">
      {#each { length: LENGTH }, i (i)}
        <span class={{ next: i === code.length, gap: i === LENGTH / 2 }}>{code[i] ?? ''}</span>
      {/each}
    </div>
    <div class="pad">
      {#each ['1', '2', '3', '4', '5', '6', '7', '8', '9'] as digit (digit)}
        <button type="button" class="cut num" onclick={() => key(digit)}>{digit}</button>
      {/each}
      <span></span>
      <button type="button" class="cut num" onclick={() => key('0')}>0</button>
      <button type="button" class="cut del" onclick={() => (code = code.slice(0, -1))} aria-label="Delete the last digit">DEL</button>
    </div>
  </div>
</div>

<style>
  .pair {
    flex: 1;
    display: grid;
    grid-template-columns: 520px 500px;
    align-items: center;
    justify-content: center;
    gap: 90px;
  }
  .brand {
    display: flex;
    align-items: center;
    gap: 20px;
  }
  h1 {
    margin: 0;
    font-size: 38px;
    letter-spacing: 0.12em;
    white-space: nowrap;
  }
  h2 {
    margin: 44px 0 0;
    font-size: 28px;
    letter-spacing: 0.1em;
  }
  ol {
    margin: 14px 0 26px;
    padding-left: 28px;
    font-size: 23px;
    line-height: 1.7;
    color: var(--dim);
  }
  ol b {
    color: var(--txt);
  }
  .state {
    box-sizing: border-box;
    min-height: 98px;
    margin: 0 0 26px;
    padding: 16px 20px;
    border: 1px solid var(--line);
    background: var(--panel);
    font-size: 22px;
    line-height: 1.4;
  }
  .state.problem {
    border-color: var(--crit);
    color: var(--crit);
  }
  .legal {
    margin: 0;
    font-size: 16px;
    line-height: 1.35;
    color: var(--dim);
  }
  .digits {
    display: grid;
    grid-template-columns: repeat(6, minmax(0, 1fr));
    gap: 10px;
    margin-bottom: 24px;
  }
  .digits span {
    height: 92px;
    display: flex;
    align-items: center;
    justify-content: center;
    border: 1px solid var(--line);
    background: var(--panel);
    font-size: 52px;
    font-weight: 700;
  }
  .digits .gap {
    margin-left: 14px;
  }
  .digits .next {
    border-color: var(--acc);
  }
  .pad {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 12px;
  }
  button {
    height: 104px;
    margin: 0;
    padding: 0;
    color: var(--txt);
    font-size: 40px;
    font-weight: 600;
    appearance: none;
    touch-action: manipulation;
    -webkit-tap-highlight-color: transparent;
  }
  button:active {
    filter: brightness(1.35);
  }
  .del {
    font-size: 26px;
    letter-spacing: 0.08em;
  }
</style>
