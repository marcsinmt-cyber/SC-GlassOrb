<script lang="ts">
  // The editor of one alert rule, on the SETUP page and for the finger. The left half is the
  // workspace (conditions, or a list to choose from), the right half says what happens then.
  // Everything here is a draft until SAVE; the rule keeps running as it was until then.
  import { onDestroy } from 'svelte';
  import { outputsOf, RULES, wordsOf, type AlertLevel, type AlertOutput, type AlertRule } from '../lib/alerts';
  import Chip from '../lib/Chip.svelte';
  import { Hold } from '../lib/hold.svelte';
  import Icon from '../lib/Icon.svelte';
  import {
    fieldOf, FIELDS, GROUPS, holds, isState, MAX_CONDITIONS, MAX_NAME, newCondition, OP_WORD, ruleName, shownValue, speech,
    stepped, TONES, valueOf, type Condition, type FieldGroup, type OwnRule,
  } from '../lib/ownRules';
  import { SUGGESTIONS, suggestion } from '../lib/suggestions';
  import Section from '../lib/Section.svelte';
  import type { PanelState } from '../lib/types';
  import { HOLD_TO_CONFIRM_MS } from './deck';
  import Stepper from './Stepper.svelte';

  /** A built-in rule: its trigger is fixed, its limits and its output can be changed. */
  export interface FixedDraft {
    rule: AlertRule;
    output: AlertOutput;
    limits: Record<string, number>;
  }

  let {
    own = null,
    fixed = null,
    isNew = false,
    panel,
    onsaveown,
    onsavefixed,
    ondelete,
    ontest,
    onclose,
  }: {
    own?: OwnRule | null;
    fixed?: FixedDraft | null;
    isNew?: boolean;
    panel: PanelState;
    onsaveown: (rule: OwnRule) => void;
    onsavefixed: (draft: FixedDraft) => void;
    ondelete: (id: string) => void;
    ontest: (draft: { own: OwnRule } | { fixed: FixedDraft }) => void;
    onclose: () => void;
  } = $props();

  // The editor is opened anew for every rule, so the draft is taken once.
  // svelte-ignore state_referenced_locally
  let draft = $state<OwnRule | null>(own && $state.snapshot(own));
  // svelte-ignore state_referenced_locally
  let set = $state<FixedDraft | null>(fixed && $state.snapshot(fixed));

  let level = $derived<AlertLevel>(draft?.level ?? set?.rule.level ?? 'caution');
  let output = $derived<AlertOutput>(draft?.output ?? set?.output ?? 'off');
  let lines = $derived((draft?.when ?? []).map((condition) => ({ condition, field: fieldOf(condition.field) })));
  let checks = $derived((draft?.when ?? []).map((condition) => holds(condition, panel)));
  let truth = $derived(checks.includes(null) ? 'NO DATA NOW' : checks.length && checks.every(Boolean) ? 'TRUE NOW' : 'NOT TRUE NOW');
  let says = $derived(
    (draft ? [speech(draft)?.text ?? ''] : (set?.rule.says ?? []).map((clips) => wordsOf(level, clips))).map((text) => `"${text}"`).join(' or '),
  );

  /** What the left half shows instead of the conditions. */
  let choosing = $state<{ list: 'field'; index: number } | { list: 'tone' | 'action' | 'name' } | null>(null);
  let group = $state<FieldGroup>('flight');

  const LEVELS: { id: AlertLevel; label: string }[] = [
    { id: 'critical', label: 'CRITICAL' },
    { id: 'caution', label: 'CAUTION' },
    { id: 'feedback', label: 'FEEDBACK' },
  ];
  const ROWS = ['1234567890', 'QWERTYUIOP', 'ASDFGHJKL-', 'ZXCVBNM'];

  function setLevel(next: AlertLevel) {
    if (!draft) return;
    draft.level = next;
    if (!outputsOf(next).includes(draft.output)) draft.output = 'tone';
    if (next === 'feedback') draft.action = null;
  }
  function setOutput(next: AlertOutput) {
    if (draft) draft.output = next;
    else if (set) set.output = next;
  }
  function openFields(index: number) {
    group = (draft?.when[index] && fieldOf(draft.when[index].field)?.group) ?? group;
    choosing = { list: 'field', index };
  }
  function takeField(id: string) {
    const field = fieldOf(id);
    if (!draft || !field || choosing?.list !== 'field') return;
    const { index } = choosing;
    if (draft.when[index]?.field !== id) draft.when[index] = newCondition(field);
    choosing = null;
  }
  function flipOp(condition: Condition) {
    const other = { below: 'above', above: 'below', is: 'isNot', isNot: 'is' } as const;
    condition.op = other[condition.op];
  }
  function nextState(condition: Condition) {
    const field = fieldOf(condition.field);
    if (!field || !isState(field)) return;
    const states = Object.keys(field.values);
    condition.value = states[(states.indexOf(String(condition.value)) + 1) % states.length];
  }
  function step(condition: Condition, steps: number) {
    const field = fieldOf(condition.field);
    if (field && !isState(field)) condition.value = stepped(field, Number(condition.value), steps);
  }
  function stepLimit(limit: NonNullable<AlertRule['limits']>[number], steps: number) {
    if (!set) return;
    const next = Math.round((set.limits[limit.id] ?? limit.start) / limit.step + steps) * limit.step;
    set.limits[limit.id] = Math.max(limit.min, Math.min(limit.max, next));
  }
  /** Seconds in steps that grow with the value: 0, 0.5, 1, 2 … 10, 15 … 60, 90 … */
  function stepSecs(value: number, steps: number, scale: number[]): number {
    const at = scale.findIndex((s) => s >= value);
    return scale[Math.max(0, Math.min(scale.length - 1, (at < 0 ? scale.length - 1 : at) + Math.sign(steps)))];
  }
  const HOLD_SECS = [0, 0.5, 1, 2, 3, 5, 10, 15, 20, 30, 60, 120, 300];
  const AGAIN_SECS = [0, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600];
  const secs = (value: number) => (value >= 120 ? `${value / 60} min` : `${value} s`);

  const letter = (sign: string) => draft && draft.name.length < MAX_NAME && (draft.name = (draft.name + sign).trimStart());

  function save() {
    if (draft) onsaveown($state.snapshot(draft));
    else if (set) onsavefixed($state.snapshot(set));
  }
  const test = () => (draft ? ontest({ own: $state.snapshot(draft) }) : set && ontest({ fixed: $state.snapshot(set) }));
  function reset() {
    if (set) set = { rule: set.rule, output: RULES.find(({ id }) => id === set?.rule.id)!.output, limits: {} };
  }
  const remove = new Hold(HOLD_TO_CONFIRM_MS, () => draft && ondelete(draft.id));
  onDestroy(remove.cancel);
</script>

{#snippet choice(label: string, active: boolean, pick: () => void, sub = '')}
  <button type="button" class={['key cut', { active, mid: !sub }]} aria-pressed={active} onclick={pick}>
    <span class="word">{label}</span>{#if sub}<span class="sub">{sub}</span>{/if}
  </button>
{/snippet}

{#snippet done(note: string)}
  <div class="foot">
    <p class="note">{note}</p>
    <button type="button" class="key cut mid" onclick={() => (choosing = null)}><span class="word">BACK</span></button>
  </div>
{/snippet}

<div class="setup editor">
  <div class="work">
    {#if choosing?.list === 'field' && draft}
      <Section title="CHOOSE A VALUE">
        {#snippet right()}<Chip text="NOW IN THE GAME" tone="dim" />{/snippet}
        <div class="tabs">
          {#each GROUPS as item (item.id)}{@render choice(item.name, group === item.id, () => (group = item.id))}{/each}
        </div>
        <div class="fields">
          {#each FIELDS.filter((field) => field.group === group) as field (field.id)}
            <button type="button" class={['key cut', { active: draft.when[choosing.index]?.field === field.id }]} onclick={() => takeField(field.id)}>
              <span class="word">{field.name}</span><span class="sub num">{shownValue(field, valueOf(field, panel))}</span>
            </button>
          {/each}
        </div>
        {@render done('A dash: the game does not send this value right now.')}
      </Section>
    {:else if choosing?.list === 'tone' && draft}
      <Section title="CHOOSE A TONE">
        <div class="fields three">
          {#each TONES as tone (tone.id)}
            {@render choice(tone.name, draft.tone === tone.id, () => { draft!.tone = tone.id; test(); }, tone.what)}
          {/each}
        </div>
        {@render done('A tap plays it. The tones of COLLISION WARNING, MISSILE and the other built-in warnings stay theirs, so you can tell them apart.')}
      </Section>
    {:else if choosing?.list === 'action' && draft}
      <Section title="SUGGESTED ACTION">
        <div class="fields">
          {#each SUGGESTIONS as item (item.control)}
            <button type="button" class={['key cut wide', { active: draft.action === item.control }]} aria-pressed={draft.action === item.control} onclick={() => { draft!.action = item.control; choosing = null; }}>
              <Icon name={item.icon} size={26} /><span class="word">{item.label}</span>{#if item.hold}<span class="sub">HOLD</span>{/if}
            </button>
          {/each}
          {@render choice('NONE', draft.action === null, () => { draft!.action = null; choosing = null; })}
        </div>
        {@render done('The alert only offers it. It is sent when you tap it, never by the rule.')}
      </Section>
    {:else if choosing?.list === 'name' && draft}
      <Section title="NAME">
        {#snippet right()}<Chip text="{draft!.name.length} OF {MAX_NAME}" tone="dim" />{/snippet}
        <span class={['entry', { empty: !draft.name }]}>{draft.name || ruleName(draft)}</span>
        <div class="letters">
          {#each ROWS as row (row)}
            <div class="row">
              {#each row as sign (sign)}<button type="button" class="key cut mid" onclick={() => letter(sign)}><span class="word">{sign}</span></button>{/each}
              {#if row === ROWS[3]}<button type="button" class="key cut mid del" onclick={() => (draft!.name = draft!.name.slice(0, -1))}><span class="word">DELETE</span></button>{/if}
            </div>
          {/each}
          <div class="row last">
            <button type="button" class="key cut mid" onclick={() => (draft!.name = '')}><span class="word">AUTOMATIC</span></button>
            <button type="button" class="key cut mid space" onclick={() => letter(' ')}><span class="word">SPACE</span></button>
            <button type="button" class="key cut mid" onclick={() => (choosing = null)}><span class="word">BACK</span></button>
          </div>
        </div>
      </Section>
    {:else if draft}
      <Section title={draft.when.length > 1 ? 'WHEN ALL OF THIS IS TRUE' : 'WHEN THIS IS TRUE'}>
        {#snippet right()}<Chip text={truth} tone={truth === 'TRUE NOW' ? 'ok' : truth === 'NO DATA NOW' ? 'warn' : 'dim'} />{/snippet}
        <div class="conditions">
          {#each lines as { condition, field }, index (index)}
            {#if field}
              <div class="condition">
                <button type="button" class="key cut led-right" onclick={() => openFields(index)} aria-label="{field.name}: choose another value">
                  <span class="word">{field.name}</span><span class="sub num">now {shownValue(field, valueOf(field, panel))}</span>
                  <span class={['led', { on: checks[index] === true }]} aria-hidden="true"></span>
                </button>
                <button type="button" class="key cut mid" onclick={() => flipOp(condition)}><span class="word">{OP_WORD[condition.op]}</span></button>
                {#if isState(field)}
                  <button type="button" class="key cut mid" onclick={() => nextState(condition)}><span class="word">{condition.value}</span></button>
                {:else}<Stepper name={field.name} text={shownValue(field, condition.value)} onstep={(n) => step(condition, n)} />{/if}
                <button type="button" class="key cut mid" disabled={draft.when.length === 1} onclick={() => draft!.when.splice(index, 1)} aria-label="Remove this condition"><span class="word">×</span></button>
              </div>
            {/if}
          {/each}
          {#if draft.when.length < MAX_CONDITIONS}
            <button type="button" class="key cut mid" onclick={() => openFields(draft!.when.length)}><span class="word">+ AND ANOTHER CONDITION</span></button>
          {/if}
        </div>
        <div class="cols two">
          <div class="group">
            <span class="label">TRUE FOR AT LEAST</span>
            <Stepper name="True for at least" text={secs(draft.holdSecs)} onstep={(n) => (draft!.holdSecs = stepSecs(draft!.holdSecs, n, HOLD_SECS))} />
          </div>
          <div class="group">
            <span class="label">PAUSE BEFORE THE NEXT TIME</span>
            <Stepper name="Pause before the next time" text={secs(draft.againSecs)} onstep={(n) => (draft!.againSecs = stepSecs(draft!.againSecs, n, AGAIN_SECS))} />
          </div>
        </div>
      </Section>
    {:else if set}
      <Section title="WHEN">
        {#snippet right()}<Chip text="BUILT IN" tone="dim" />{/snippet}
        <p class="when">{set.rule.when}</p>
        {#each set.rule.limits ?? [] as limit (limit.id)}
          <div class="limit">
            <span class="word">{limit.name}</span>
            <Stepper name={limit.name} text="{(set.limits[limit.id] ?? limit.start).toLocaleString('en-US')} {limit.unit}" onstep={(n) => stepLimit(limit, n)} />
            <span class="sub">normally {limit.start} {limit.unit}</span>
          </div>
        {/each}
      </Section>
    {/if}
  </div>

  <Section title="THEN">
    {#if draft}
      <div class="group">
        <span class="label">LEVEL</span>
        <div class="cols levels">
          {#each LEVELS as item (item.id)}{@render choice(item.label, level === item.id, () => setLevel(item.id))}{/each}
        </div>
      </div>
    {/if}
    <div class="group">
      <span class="label">MAKES ITSELF KNOWN BY</span>
      <div class="cols two">
        {#each outputsOf(level) as item (item)}
          {@render choice(item.toUpperCase(), output === item, () => setOutput(item), { voice: 'tone and speech', tone: 'tone only', show: 'no sound', off: 'rule is off' }[item])}
        {/each}
      </div>
    </div>
    {#if draft}
      <div class="group">
      <span class="label">WITH</span>
      <div class="cols two">
        <button type="button" class={['key cut', { open: choosing?.list === 'tone' }]} disabled={output === 'show' || output === 'off'} onclick={() => (choosing = { list: 'tone' })}>
          <span class="word">{TONES.find(({ id }) => id === draft!.tone)?.name}</span><span class="sub">TONE</span>
        </button>
        <button type="button" class={['key cut', { open: choosing?.list === 'action' }]} disabled={level === 'feedback'} onclick={() => (choosing = { list: 'action' })}>
          <span class="word">{suggestion(draft.action)?.label ?? 'NONE'}</span><span class="sub">SUGGESTED ACTION</span>
        </button>
      </div>
      </div>
    {:else if set?.rule.suggests}<p class="note">Suggests {set.rule.suggests}.</p>{/if}
    <p class="note">{output === 'voice' ? `Says ${says}` : 'Says nothing.'}</p>
  </Section>

  <Section title="RULE">
    {#if draft}
      <button type="button" class={['key cut', { open: choosing?.list === 'name' }]} onclick={() => (choosing = { list: 'name' })}>
        <span class="word">{ruleName(draft)}</span><span class="sub">{draft.name ? 'NAME' : 'AUTOMATIC NAME'} · CHANGE</span>
      </button>
    {:else}<h3 class="word">{set?.rule.name}</h3>{/if}
    <button type="button" class="key cut wide" disabled={output === 'off'} onclick={test}><span class="word">TEST</span><span class="sub">shows and plays it once</span></button>
    {#if draft && !isNew}
      <button type="button" class="key cut wide hold" onpointerdown={remove.start} onpointerup={remove.cancel} onpointercancel={remove.cancel} onlostpointercapture={remove.cancel}>
        {#if remove.progress > 0}<span class="fill" aria-hidden="true" style:width="{remove.progress * 100}%"></span>{/if}
        <span class="word">DELETE</span><span class="sub">HOLD {HOLD_TO_CONFIRM_MS / 1000} s</span>
      </button>
    {:else if set}
      <button type="button" class="key cut wide" onclick={reset}><span class="word">RESET</span><span class="sub">as delivered</span></button>
    {/if}
    <p class="note end">A rule only shows and plays. Nothing is sent to the game without your tap.</p>
    <div class="cols two">
      <button type="button" class="key cut mid" onclick={onclose}><span class="word">CANCEL</span></button>
      <button type="button" class="key cut mid active" onclick={save}><span class="word">SAVE</span></button>
    </div>
  </Section>
</div>

<style>
  .editor {
    grid-template-columns: minmax(0, 2fr) minmax(0, 1fr) minmax(0, 1fr);
  }
  .work {
    display: grid;
    min-width: 0;
    min-height: 0;
  }
  .conditions {
    flex: 1;
    display: grid;
    align-content: start;
    gap: 8px;
  }
  .condition {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 124px 272px 64px;
    gap: 8px;
  }
  .limit {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 272px 190px;
    align-items: center;
    gap: 14px;
  }
  .when {
    margin: 0 0 8px;
    font-size: 20px;
    line-height: 1.4;
  }
  h3 {
    margin: 0;
    font-size: 24px;
  }
  .tabs {
    display: grid;
    grid-template-columns: repeat(7, auto);
    gap: 8px;
  }
  .tabs .key {
    padding: 0 10px;
  }
  .tabs .word {
    font-size: 17px;
    letter-spacing: 0.02em;
  }
  .fields {
    flex: 1;
    min-height: 0;
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    align-content: start;
    gap: 8px;
  }
  .fields.three {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
  .fields .key {
    height: 76px;
  }
  .fields .word {
    font-size: 18px;
    letter-spacing: 0.03em;
  }
  .foot {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 214px;
    align-items: center;
    gap: 14px;
  }
  .levels {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
  .levels .key {
    padding: 0 8px;
  }
  .levels .word {
    font-size: 17px;
    letter-spacing: 0.02em;
  }
  .entry {
    font-size: 34px;
    font-weight: 700;
    line-height: 1.1;
  }
  .entry.empty {
    color: var(--dim);
  }
  .letters {
    display: grid;
    gap: 8px;
  }
  .row {
    display: grid;
    grid-template-columns: repeat(10, minmax(0, 1fr));
    gap: 8px;
  }
  .row .del {
    grid-column: span 3;
  }
  .row.last {
    grid-template-columns: 214px minmax(0, 1fr) 214px;
  }
  .end {
    margin-top: auto;
  }
</style>
