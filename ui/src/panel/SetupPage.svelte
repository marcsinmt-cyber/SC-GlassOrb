<script lang="ts">
  // The settings on the panel, for the finger: no field here needs a keyboard, because the panel
  // never takes the focus from the game. The settings window stays for typing (passphrase) and
  // for the time the panel is hidden; both edit the same settings. Every change applies at once.
  import { onDestroy, onMount } from 'svelte';
  import { nextOutput, RULES, type AlertLevel, type AlertOutput, type AlertRule } from '../lib/alerts';
  import { SITUATIONS } from '../lib/autoPage';
  import {
    DEFAULT_SETTINGS, applySettings, clearPassphrase, getInfo, openSettings, pastePassphrase, pickRecording,
    reconnect, testAlert, watchSettings,
  } from '../lib/backend';
  import Chip from '../lib/Chip.svelte';
  import { minutes, versionLabel } from '../lib/format';
  import { Hold } from '../lib/hold.svelte';
  import Icon from '../lib/Icon.svelte';
  import Mark from '../lib/Mark.svelte';
  import { alertOf, conditionText, MAX_RULES, newCondition, newRule, ruleName, speech, TEMPLATES, fieldOf, type OwnRule } from '../lib/ownRules';
  import { SAMPLES, voiceOf, VOICES } from '../lib/voices';
  import Section from '../lib/Section.svelte';
  import { modelFor } from '../lib/shipModels';
  import { toggled, TOP_ITEMS, topValue } from '../lib/topBar';
  import { TabletsModel } from '../lib/tablets.svelte';
  import { shipTheme, themeLabel, THEMES } from '../lib/theme';
  import type { AppInfo, LinkState, Settings, ThemeName } from '../lib/types';
  import { HOLD_TO_CONFIRM_MS, PAGES, type PageId } from './deck';
  import RuleEditor, { type FixedDraft } from './RuleEditor.svelte';
  import TabletsPanel from './TabletsPanel.svelte';

  let {
    link,
    theme,
    auto,
    page,
  }: {
    link: LinkState;
    theme: ThemeName;
    /** The AUTO key of the top bar. */
    auto: 'on' | 'hold' | 'off';
    /** The page under the SETUP page. */
    page: PageId;
  } = $props();

  let settings: Settings = $state({ ...DEFAULT_SETTINGS });
  let info = $state<AppInfo | null>(null);
  const tablets = new TabletsModel();
  let error = $state('');
  /** The digits typed on the number pad; null: the pad is closed. */
  let pad = $state<string | null>(null);

  /** The theme picker takes the left half of the page (Martin, 2026-12-24); so do the other lists. */
  let picking = $state<'theme' | 'screen' | 'topBar' | 'autoPage' | 'tablets' | 'alerts' | null>(null);

  let conn = $derived(link.conn);
  /** What the game sends about the ship: the theme and the ship model depend on it. */
  let ship = $derived(link.panel.ship);
  let topKeys = $derived(
    TOP_ITEMS.map((item) => ({ item, on: settings.topBar.includes(item.id), now: topValue(item.id, link.panel.perf) })),
  );
  let autoKeys = $derived(SITUATIONS.map((item) => ({ item, on: !settings.autoPageOff.includes(item.id) })));
  let autoCount = $derived(autoKeys.filter(({ on }) => on).length);
  // Alerts: one list per level, six rules each, so nothing scrolls, and one for the player's own.
  const LISTS: { id: AlertLevel | 'own' | 'voice'; label: string }[] = [
    { id: 'critical', label: 'CRITICAL' },
    { id: 'caution', label: 'CAUTION' },
    { id: 'feedback', label: 'FEEDBACK' },
    { id: 'own', label: 'OWN' },
    { id: 'voice', label: 'VOICE' },
  ];
  let list = $state<AlertLevel | 'own' | 'voice'>('critical');
  let own = $derived(settings.ownAlerts ?? []);
  let rules = $derived(RULES.map((rule) => ({ rule, output: settings.alertOutputs?.[rule.id] ?? rule.output })));
  let ruleCount = $derived([...rules, ...own].filter(({ output }) => output !== 'off').length);
  /** The templates cover the list of the player's rules. */
  let templates = $state(false);
  /** The rule in the editor, which takes the whole page. */
  let editing = $state.raw<{ own: OwnRule; isNew: boolean } | { fixed: FixedDraft } | null>(null);
  const setOwn = (rule: OwnRule) =>
    change({ ownAlerts: own.some(({ id }) => id === rule.id) ? own.map((other) => (other.id === rule.id ? rule : other)) : [...own, rule] });
  const limitsOf = (rule: AlertRule) =>
    Object.fromEntries((rule.limits ?? []).flatMap(({ id }) => (settings.alertLimits?.[id] === undefined ? [] : [[id, settings.alertLimits[id]]])));

  function saveOwn(rule: OwnRule) {
    editing = null;
    templates = false;
    void setOwn(rule);
  }
  function saveFixed({ rule, output, limits }: FixedDraft) {
    editing = null;
    // Only what differs is stored, so a better default of a later version reaches the player.
    const others = { ...settings.alertLimits };
    for (const { id, start } of rule.limits ?? []) {
      delete others[id];
      if (limits[id] !== undefined && limits[id] !== start) others[id] = limits[id];
    }
    void change({ alertOutputs: { ...settings.alertOutputs, [rule.id]: output }, alertLimits: others });
  }
  /** The TEST keys: shows and plays a rule once. Nothing is sent. */
  function test(draft: { own: OwnRule } | { fixed: FixedDraft }) {
    const { level, output } = 'own' in draft ? draft.own : { level: draft.fixed.rule.level, output: draft.fixed.output };
    const heard = output === 'voice' || output === 'tone';
    const urgent = level === 'critical';
    if ('own' in draft) {
      const clip = output === 'voice' ? speech(draft.own)?.clip : undefined;
      testAlert({
        alert: alertOf(draft.own, link.panel),
        sound: heard ? { tone: draft.own.tone, clips: clip === undefined ? [] : urgent ? [clip, clip] : [clip], level } : null,
        voice: voice.id,
      });
    } else {
      const { rule } = draft.fixed;
      testAlert({
        alert: level === 'feedback' ? null : { id: rule.id, level, title: rule.name, detail: rule.what, action: null },
        sound: heard ? { tone: urgent ? rule.id : level, clips: output === 'voice' ? rule.says[0] : [], level } : null,
        voice: voice.id,
      });
    }
  }
  let voice = $derived(voiceOf(settings.alertVoice));
  /** One call of a level in the chosen voice. */
  function sample(level: AlertLevel) {
    const { tone, clips } = SAMPLES.find((item) => item.level === level)!;
    testAlert({ alert: null, sound: { tone, clips, level }, voice: voice.id });
  }
  /** A tap on a voice takes it and lets it speak. */
  async function takeVoice(id: string) {
    await change({ alertVoice: id });
    sample('critical');
  }
  let sound = $derived(settings.alertSound ?? true);
  let volume = $derived(settings.alertVolume ?? 80);
  const setOutput = (id: string, output: AlertOutput) => change({ alertOutputs: { ...settings.alertOutputs, [id]: output } });
  const setVolume = (percent: number) => change({ alertVolume: Math.max(10, Math.min(100, percent)) });
  let topCount = $derived(topKeys.filter(({ on }) => on).length);
  /** Connected to the game, and it sends none of the values: its debug info is off. */
  let noPerf = $derived(conn.state === 'live' && conn.source === 'game' && Object.values(link.panel.perf).every((v) => v === null));
  let simulator = $derived(settings.source !== 'game');
  let recording = $derived(settings.replayPath?.split(/[\\/]/).pop() ?? null);
  let screens = $derived(
    (info?.screens ?? []).map(({ name, label }) => {
      const [title, size = ''] = label.split(' · ');
      return { name, title: title.toUpperCase(), size };
    }),
  );
  /** The chosen screen; it can be unplugged. */
  let screenTitle = $derived(screens.find(({ name }) => name === settings.screen)?.title ?? 'not connected');
  let padPort = $derived(pad === null ? null : Number(pad));
  let padValid = $derived(padPort !== null && padPort >= 1 && padPort <= 65535);

  let status = $derived.by((): { text: string; tone: string } => {
    switch (conn.state) {
      case 'live':
        return {
          text: conn.source === 'game' ? `Connected, ${Math.round(conn.rateHz ?? 0)} frames per second` : 'The simulator is running',
          tone: 'ok',
        };
      case 'stale':
        return { text: `Connected, but no data for ${conn.silentSecs ?? 0} s`, tone: 'warn' };
      case 'offline':
        return { text: conn.detail || 'No connection, trying again', tone: 'crit' };
      case 'rejected':
        return { text: conn.detail, tone: 'crit' };
      case 'connecting':
        return { text: conn.detail || 'Connecting…', tone: 'dim' };
      default:
        return { text: 'Not connected', tone: 'dim' };
    }
  });

  async function run(action: () => Promise<void>) {
    error = '';
    try {
      await action();
    } catch (e) {
      error = String(e);
    }
    info = await getInfo();
  }

  /** Changes some settings, saves and applies them. */
  function change(part: Partial<Settings>) {
    settings = { ...settings, ...part };
    return run(() => applySettings($state.snapshot(settings)));
  }

  async function browse() {
    const path = await pickRecording();
    if (path !== null) await change({ replayPath: path, source: 'replay' });
  }

  const paste = () =>
    run(async () => {
      await pastePassphrase();
      if (settings.source === 'game') await reconnect();
    });

  // The stored passphrase is gone after this, so it takes a hold like the other final actions.
  const forget = new Hold(HOLD_TO_CONFIRM_MS, () => void run(clearPassphrase));
  onDestroy(forget.cancel);

  function key(digit: string) {
    if (pad !== null && pad.length < 5) pad = (pad + digit).replace(/^0+/, '');
  }
  function savePort() {
    if (!padValid || padPort === null) return;
    const port = padPort; // closing the pad clears padPort
    pad = null;
    void change({ port });
  }

  onMount(() => {
    let stop = () => {};
    const stopTablets = tablets.watch();
    watchSettings((s) => {
      settings = s;
      getInfo().then((i) => (info = i));
    }).then((s) => (stop = s));
    return () => {
      stop();
      stopTablets();
    };
  });
</script>

{#snippet choice(label: string, active: boolean, pick: () => void, disabled = false, sub = '')}
  <button type="button" class={['key cut', { active }]} aria-pressed={active} {disabled} onclick={pick}>
    <span class="word">{label}</span>{#if sub}<span class="sub">{sub}</span>{/if}
  </button>
{/snippet}

{#snippet toggle(label: string, on: boolean, flip: () => void)}
  <button type="button" class="key cut wide" role="switch" aria-checked={on} onclick={flip}>
    <span class="word">{label}</span>
    <span class={['onoff', { on }]}>{on ? 'ON' : 'OFF'}</span>
    <span class={['led', { on }]} aria-hidden="true"></span>
  </button>
{/snippet}

{#snippet row(name: string, what: string, level: AlertLevel, output: AlertOutput, edit: () => void, set: (next: AlertOutput) => void, play: () => void)}
  <div class="rule">
    <button type="button" class="key cut wide" onclick={edit} aria-label="{name}: edit">
      <span class="word name">{name}</span><span class="sub what">{what}</span><span class="onoff" aria-hidden="true">›</span>
    </button>
    <button type="button" class="key cut wide" onclick={() => set(nextOutput(level, output))} aria-label="{name}: {output}, change">
      <span class={['onoff', { on: output !== 'off' }]}>{output.toUpperCase()}</span>
      <span class={['led', { on: output !== 'off' }]} aria-hidden="true"></span>
    </button>
    <button type="button" class="key cut mid play" disabled={output === 'off'} onclick={play} aria-label="Test {name}"><Icon name="play" size={26} /></button>
  </div>
{/snippet}

{#if editing}
  <RuleEditor
    {...editing}
    panel={link.panel}
    onsaveown={saveOwn}
    onsavefixed={saveFixed}
    ondelete={(id) => { editing = null; void change({ ownAlerts: own.filter((rule) => rule.id !== id) }); }}
    ontest={test}
    onclose={() => (editing = null)}
  />
{:else}
<div class="setup">
  {#if picking === 'theme'}
  <div class="picker">
    <Section title="THEME">
      {#snippet right()}<Chip text={settings.theme === 'auto' ? `AUTO · ${themeLabel(theme)}` : `MANUAL · ${themeLabel(theme)}`} />{/snippet}
      <div class="themes">
        {#each THEMES as item (item.id)}
          <button type="button" class={['key cut', { active: settings.theme === item.id }]} aria-pressed={settings.theme === item.id} onclick={() => change({ theme: item.id })}>
            <span class="word">{item.label}</span>
            <span class="swatches" aria-hidden="true">{#each item.colors as color, i (i)}<span style:background={color}></span>{/each}</span>
          </button>
        {/each}
      </div>
      <div class="pickfoot">
        <p class="note">A tap applies the theme at once. AUTO follows the manufacturer of the ship you are in.</p>
        <button type="button" class="key cut mid" onclick={() => (picking = null)}><span class="word">DONE</span></button>
      </div>
    </Section>
  </div>
  {:else if picking === 'screen'}
  <div class="picker">
    <Section title="SCREEN">
      {#snippet right()}<Chip text={settings.screen === null ? 'AUTO' : `MANUAL · ${screenTitle}`} />{/snippet}
      <div class="themes">
        {#each screens as screen (screen.name)}
          {@render choice(screen.title, settings.screen === screen.name, () => change({ screen: screen.name }), false, screen.size)}
        {/each}
      </div>
      <div class="pickfoot">
        <p class="note">A tap moves the panel to that screen at once. AUTO takes a screen with 1920 × 720, or else one that is not the main screen.</p>
        <button type="button" class="key cut mid" onclick={() => (picking = null)}><span class="word">DONE</span></button>
      </div>
    </Section>
  </div>
  {:else if picking === 'topBar'}
  <div class="picker">
    <Section title="TOP BAR VALUES">
      {#snippet right()}
        {#if noPerf}<Chip text="NOT SENT BY THE GAME" tone="warn" />
        {:else}<Chip text={`${topCount} OF ${TOP_ITEMS.length} ON`} tone={topCount ? undefined : 'dim'} />{/if}
      {/snippet}
      <div class="values">
        {#each topKeys as { item, on, now } (item.id)}
          <button type="button" class="key cut wide" role="switch" aria-checked={on} onclick={() => change({ topBar: toggled(settings.topBar, item.id) })}>
            <span class="word name">{item.name}</span>
            <span class="sub what">{item.what}</span>
            <span class="now num">{now.text}{#if now.unit}<span class="sub">&nbsp;{now.unit}</span>{/if}</span>
            <span class={['onoff', { on }]}>{on ? 'ON' : 'OFF'}</span>
            <span class={['led', { on }]} aria-hidden="true"></span>
          </button>
        {/each}
      </div>
      <div class="pickfoot">
        <p class="note">The game sends them only with "Game Telemetry Debug Info" set to Yes (Options › Comms, FOIP, VR &amp; Head Tracking).</p>
        <button type="button" class="key cut mid" onclick={() => (picking = null)}><span class="word">DONE</span></button>
      </div>
    </Section>
  </div>
  {:else if picking === 'tablets'}
  <div class="picker">
    <TabletsPanel {tablets} onclose={() => (picking = null)} />
  </div>
  {:else if picking === 'alerts'}
  <div class="picker">
    <Section title={list === 'own' && templates ? 'START FROM A TEMPLATE' : list === 'voice' ? 'VOICE OF THE ALERTS' : 'ALERTS'}>
      {#snippet right()}<Chip text={sound && list === 'voice' ? `${voice.name} · ${volume} %` : sound ? `${ruleCount} OF ${RULES.length + own.length} ON` : 'SOUND OFF'} tone={sound ? undefined : 'warn'} />{/snippet}
      {#if list === 'voice'}
        <div class="voices">
          {#each VOICES as item (item.id)}{@render choice(item.name, voice.id === item.id, () => takeVoice(item.id), false, item.what)}{/each}
          <div class="volume">
            <button type="button" class="key cut mid" onclick={() => setVolume(volume - 10)} aria-label="Quieter"><span class="word">–</span></button>
            <span><span class="sub">Volume&ensp;</span><span class="now num">{volume}<span class="sub">&nbsp;%</span></span></span>
            <button type="button" class="key cut mid" onclick={() => setVolume(volume + 10)} aria-label="Louder"><span class="word">+</span></button>
          </div>
        </div>
        <div class="samples">
          {#each SAMPLES as item (item.level)}
            <button type="button" class="key cut wide" onclick={() => sample(item.level)} aria-label="Hear {voice.name}: {item.label}">
              <Icon name="play" size={26} /><span class="word">{item.label}</span><span class="sub">{item.level}</span>
            </button>
          {/each}
        </div>
      {:else if list === 'own' && (templates || own.length === 0)}
        <div class="values rules">
          {#each TEMPLATES as template (template.part.name)}
            <button type="button" class="key cut wide" onclick={() => (editing = { own: newRule(template.when, own, template.part), isNew: true })}>
              <span class="word name">{template.part.name}</span><span class="sub what">{template.what}</span><span class="onoff on">+</span>
            </button>
          {/each}
        </div>
      {:else}
        <div class="values rules scroll">
          {#if list === 'own'}
            {#each own as rule (rule.id)}
              {@render row(ruleName(rule), rule.when.map(conditionText).join(' · '), rule.level, rule.output, () => (editing = { own: rule, isNew: false }),
                (output) => setOwn({ ...rule, output }), () => test({ own: rule }))}
            {/each}
          {:else}
            {#each rules.filter(({ rule }) => rule.level === list) as { rule, output } (rule.id)}
              {@render row(rule.name, rule.what, rule.level, output, () => (editing = { fixed: { rule, output, limits: limitsOf(rule) } }), (next) => setOutput(rule.id, next), () => test({ fixed: { rule, output, limits: {} } }))}
            {/each}
          {/if}
        </div>
      {/if}
      {#if list === 'own'}
        <div class="cols two">
          <button type="button" class="key cut mid" disabled={own.length >= MAX_RULES} onclick={() => (editing = { own: newRule([newCondition(fieldOf('hydrogen')!)], own), isNew: true })}><span class="word">+ NEW RULE</span></button>
          <button type="button" class={['key cut mid', { active: templates && own.length > 0 }]} disabled={own.length === 0 || own.length >= MAX_RULES} onclick={() => (templates = !templates)}><span class="word">TEMPLATES</span></button>
        </div>
      {/if}
      <div class="rulefoot">
        {#each LISTS as item (item.id)}{@render choice(item.label, list === item.id, () => { list = item.id; templates = false; })}{/each}
        <button type="button" class="key cut mid" onclick={() => (picking = null)}><span class="word">DONE</span></button>
      </div>
    </Section>
  </div>
  {:else if picking === 'autoPage'}
  <div class="picker">
    <Section title="AUTO PAGE">
      {#snippet right()}
        {#if auto === 'off'}<Chip text="OFF" tone="dim" />
        {:else}<Chip text={`${auto.toUpperCase()} · NOW ${PAGES.find(({ id }) => id === page)?.title}`} tone={auto === 'hold' ? 'warn' : undefined} />{/if}
      {/snippet}
      <div class="values">
        {#each autoKeys as { item, on } (item.id)}
          <button type="button" class="key cut wide" role="switch" aria-checked={on} onclick={() => change({ autoPageOff: toggled(settings.autoPageOff, item.id) })}>
            <span class="word name">{item.name}</span>
            <span class="sub what">{item.what}</span>
            <span class={['onoff', { on }]}>{on ? 'ON' : 'OFF'}</span>
            <span class={['led', { on }]} aria-hidden="true"></span>
          </button>
        {/each}
      </div>
      <div class="pickfoot">
        <p class="note">
          Otherwise a ship shows FLIGHT. A page you tap yourself stays until the situation changes. AUTO beside the
          page tabs switches it all on and off. Nothing is sent to the game.
        </p>
        <button type="button" class="key cut mid" onclick={() => (picking = null)}><span class="word">DONE</span></button>
      </div>
    </Section>
  </div>
  {:else}
  <Section title="CONNECTION">
    {#snippet right()}
      {#if simulator}<Chip text="SIMULATOR" tone="accent" />
      {:else}<Chip text={conn.state.toUpperCase()} tone={conn.state === 'live' ? 'ok' : 'warn'} />{/if}
    {/snippet}
    {#if pad === null}
      <div class="group">
        <span class="label">DATA SOURCE</span>
        <div class="cols two">
          {@render choice('STAR CITIZEN', !simulator, () => change({ source: 'game' }))}
          {@render choice('SIMULATOR', simulator, () => change({ source: settings.replayPath ? 'replay' : 'demo' }))}
        </div>
      </div>
      <div class="group">
        <span class="label">PASSPHRASE · {info?.hasPassphrase ? 'STORED' : 'NOT SET'}</span>
        <div class="cols two">
          <button type="button" class="key cut" onclick={paste}><span class="word">PASTE</span></button>
          <button
            type="button"
            class="key cut hold"
            disabled={!info?.hasPassphrase}
            onpointerdown={forget.start}
            onpointerup={forget.cancel}
            onpointercancel={forget.cancel}
            onlostpointercapture={forget.cancel}
          >
            {#if forget.progress > 0}<span class="fill" aria-hidden="true" style:width="{forget.progress * 100}%"></span>{/if}
            <span class="word">FORGET</span><span class="sub">HOLD {HOLD_TO_CONFIRM_MS / 1000} s</span>
          </button>
        </div>
      </div>
      <div class="group">
        <span class="label">GAME PORT</span>
        <div class="cols two">
          <button type="button" class="key cut" onclick={() => (pad = '')} aria-label="Game port {settings.port}: change">
            <span class="word num">{settings.port}</span><span class="sub">CHANGE</span>
          </button>
          <button type="button" class="key cut" onclick={() => run(reconnect)}><span class="word">TEST</span></button>
        </div>
      </div>
      <p class="status {error ? 'crit' : status.tone}" role="status">{error || status.text}</p>
      {#if !info?.hasPassphrase}
        <p class="note">Copy the passphrase in the game: Options › Comms, FOIP, VR &amp; Head Tracking. Then tap PASTE.</p>
      {/if}
      <div class="group">
        <span class="label">SHIP DATA</span>
        {#if ship}
          <dl class="facts">
            <dt>Class</dt><dd>{ship.className || '–'}</dd>
            <dt>Maker</dt><dd>{ship.manufacturer || '–'}</dd>
            <dt>Shows</dt><dd>{modelFor(ship.className) ? 'own ship model' : 'generic shape'} · {themeLabel(shipTheme(ship))} on AUTO</dd>
          </dl>
        {:else}<p class="note">Appears when you sit in the pilot seat.</p>{/if}
      </div>
    {:else}
      <div class="padhead">
        <span class="label">GAME PORT</span>
        <span class={['entry num', { empty: pad === '' }]}>{pad === '' ? settings.port : pad}</span>
      </div>
      <div class="pad">
        {#each ['1', '2', '3', '4', '5', '6', '7', '8', '9'] as digit (digit)}
          <button type="button" class="key cut mid" onclick={() => key(digit)}><span class="word num">{digit}</span></button>
        {/each}
        <button type="button" class="key cut mid" onclick={() => (pad = pad?.slice(0, -1) ?? '')} aria-label="Delete the last digit"><span class="word">DEL</span></button>
        <button type="button" class="key cut mid" onclick={() => key('0')}><span class="word num">0</span></button>
        <button type="button" class="key cut mid" onclick={() => (pad = String(DEFAULT_SETTINGS.port))}><span class="word">DEFAULT</span></button>
      </div>
      <div class="cols two">
        <button type="button" class="key cut mid" onclick={() => (pad = null)}><span class="word">CANCEL</span></button>
        <button type="button" class={['key cut mid', { active: padValid }]} disabled={!padValid} onclick={savePort}><span class="word">SAVE</span></button>
      </div>
    {/if}
  </Section>

  <Section title="SIMULATOR">
    {#snippet right()}<Chip text={simulator ? 'ON' : 'OFF'} tone={simulator ? 'accent' : 'dim'} />{/snippet}
    <div class="group">
      <span class="label">FLIGHT</span>
      <div class="cols two">
        {@render choice('DEMO', settings.source === 'demo', () => change({ source: 'demo' }), false, '6 ships in turn')}
        {@render choice('RECORDING', settings.source === 'replay', () => change({ source: 'replay' }), !settings.replayPath, '.sctcap')}
      </div>
    </div>
    <div class="group">
      <span class="label">RECORDING</span>
      <button type="button" class="key cut wide" onclick={browse}>
        <span class="word file">{recording ?? 'No recording chosen'}</span><span class="sub">CHOOSE</span>
      </button>
      {#if info?.replayError}<p class="note crit">{info.replayError}</p>
      {:else if info?.replay}
        <p class="note">{info.replay.ship ?? 'No ship'} · {minutes(info.replay.seconds)} · {info.replay.frames.toLocaleString('en-US')} frames</p>
      {/if}
    </div>
    <div class="group">
      <span class="label">PLAYBACK</span>
      {@render toggle('REPEAT AT THE END', settings.replayRepeat, () => change({ replayRepeat: !settings.replayRepeat }))}
      <button type="button" class="key cut wide" disabled={!simulator} onclick={() => run(reconnect)}><span class="word">RESTART</span></button>
    </div>
    <p class="note">CHOOSE opens the Windows file dialog. It takes the focus from the game until it is closed.</p>
  </Section>
  {/if}

  <Section title="PANEL DISPLAY">
    <div class="group">
      <span class="label">THEME</span>
      <div class="cols two">
        {@render choice('AUTO', settings.theme === 'auto', () => { picking = null; change({ theme: 'auto' }); }, false, settings.theme === 'auto' ? `now ${themeLabel(theme)}` : 'by ship')}
        <button type="button" class={['key cut', { active: settings.theme !== 'auto', open: picking === 'theme' }]} aria-expanded={picking === 'theme'} onclick={() => (picking = picking === 'theme' ? null : 'theme')}>
          <span class="word">MANUAL</span><span class="sub">{settings.theme === 'auto' ? 'choose a theme' : themeLabel(settings.theme)}</span>
        </button>
      </div>
    </div>
    <div class="group">
      <span class="label">SCREEN</span>
      <div class="cols two">
        {@render choice('AUTO', settings.screen === null, () => { if (picking === 'screen') picking = null; change({ screen: null }); }, false, '1920 × 720 first')}
        <button type="button" class={['key cut', { active: settings.screen !== null, open: picking === 'screen' }]} aria-expanded={picking === 'screen'} onclick={() => (picking = picking === 'screen' ? null : 'screen')}>
          <span class="word">MANUAL</span><span class="sub">{settings.screen === null ? 'choose a screen' : screenTitle}</span>
        </button>
      </div>
    </div>
    <div class="group">
      <span class="label">WINDOW AND EFFECTS</span>
      <div class="cols two">
        <button type="button" class="key cut led-right" role="switch" aria-checked={settings.alwaysOnTop} aria-label="Always on top" onclick={() => change({ alwaysOnTop: !settings.alwaysOnTop })}>
          <span class="word">ON TOP</span><span class="sub">always {settings.alwaysOnTop ? 'ON' : 'OFF'}</span>
          <span class={['led', { on: settings.alwaysOnTop }]} aria-hidden="true"></span>
        </button>
        <button type="button" class={['key cut', { open: picking === 'autoPage' }]} aria-expanded={picking === 'autoPage'} onclick={() => (picking = picking === 'autoPage' ? null : 'autoPage')}>
          <span class="word">AUTO PAGE</span><span class="sub">{auto === 'off' ? 'OFF' : `${autoCount} OF ${SITUATIONS.length} ON`}</span>
        </button>
        <button type="button" class={['key cut', { open: picking === 'topBar' }]} aria-expanded={picking === 'topBar'} onclick={() => (picking = picking === 'topBar' ? null : 'topBar')}>
          <span class="word">TOP BAR VALUES</span><span class="sub">{topCount ? `${topCount} ON` : 'FPS, ping …'}</span>
        </button>
        <button type="button" class="key cut led-right" role="switch" aria-checked={settings.hyperspace} aria-label="Hyperspace effect during a quantum jump" onclick={() => change({ hyperspace: !settings.hyperspace })}>
          <span class="word">HYPERSPACE</span><span class="sub">jump effect {settings.hyperspace ? 'ON' : 'OFF'}</span>
          <span class={['led', { on: settings.hyperspace }]} aria-hidden="true"></span>
        </button>
      </div>
    </div>
    <div class="group">
      <span class="label">ALERTS</span>
      <div class="cols two">
        <button type="button" class={['key cut', { open: picking === 'alerts' }]} aria-expanded={picking === 'alerts'} onclick={() => (picking = picking === 'alerts' ? null : 'alerts')}>
          <span class="word">ALERTS</span><span class="sub">{ruleCount} OF {RULES.length + own.length} ON</span>
        </button>
        <button type="button" class="key cut led-right" role="switch" aria-checked={sound} aria-label="Sound of the alerts" onclick={() => change({ alertSound: !sound })}>
          <span class="word">SOUND</span><span class="sub">{sound ? `ON · ${volume} %` : 'OFF'}</span>
          <span class={['led', { on: sound }]} aria-hidden="true"></span>
        </button>
      </div>
    </div>
  </Section>

  <div class="stack">
    <Section title="ACTIONS">
      {#snippet right()}
        {#if !settings.sendActions}<Chip text="DISPLAY ONLY" tone="warn" />
        {:else if link.actions.status === 'unlisted'}<Chip text="OFF IN THE GAME" tone="warn" />{/if}
      {/snippet}
      {@render toggle('SEND ACTIONS TO THE GAME', settings.sendActions, () => change({ sendActions: !settings.sendActions }))}
      <p class="note">
        {#if settings.sendActions && link.actions.status === 'unlisted'}
          The game offers no actions. Switch on "Game Telemetry Actions" in the game options.
        {:else}One tap sends one action. Nothing is sent without a tap.{/if}
      </p>
    </Section>
    <Section title="TABLETS">
      {#snippet right()}<Chip text={!tablets.view?.on ? 'OFF' : `${tablets.online} CONNECTED`} tone={tablets.online ? 'ok' : 'dim'} />{/snippet}
      <button type="button" class={['key cut wide', { open: picking === 'tablets' }]} aria-expanded={picking === 'tablets'} onclick={() => (picking = picking === 'tablets' ? null : 'tablets')}>
        <span class="word">IPAD, ANDROID</span><span class="sub">QR CODE</span>
      </button>
    </Section>
    <Section title="ABOUT">
      <div class="about">
        <Mark />
        <div>
          <div class="appname">SC GLASSORB</div>
          <div class="note">{[versionLabel(info?.version), info?.commit].filter(Boolean).join(' · ')}</div>
          <div class="note">{[info?.buildDate, info?.sdk ? `SDK ${info.sdk}` : ''].filter(Boolean).join(' · ')}</div>
        </div>
      </div>
      <p class="note">Unofficial fan-made tool. Not endorsed by or affiliated with Cloud Imperium or Roberts Space Industries.</p>
      <button type="button" class="key cut wide" onclick={openSettings}><span class="word">SETTINGS WINDOW</span><span class="sub">ON THE PC, KEYBOARD</span></button>
    </Section>
  </div>
</div>
{/if}

<style>
  .setup {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
  .stack {
    display: grid;
    grid-template-rows: auto auto minmax(0, 1fr);
    gap: 12px;
    min-width: 0;
    min-height: 0;
  }
  .picker {
    grid-column: span 2;
    display: grid;
    min-width: 0;
    min-height: 0;
  }
  /* Five rows of four fill the height; more themes scroll with the finger. */
  .themes {
    flex: 1;
    min-height: 0;
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    grid-auto-rows: calc((100% - 4 * 8px) / 5);
    gap: 8px;
    overflow-y: auto;
    touch-action: pan-y;
    scrollbar-width: none;
  }
  .themes .key {
    height: auto;
    gap: 8px;
  }
  .values {
    flex: 1;
    min-height: 0;
    display: grid;
    gap: 8px;
    align-content: start;
  }
  .values .key .name {
    flex: 0 0 150px;
  }
  .values .what {
    flex: 1;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .now {
    font-size: 22px;
    font-weight: 700;
  }
  .values .onoff {
    width: 48px;
    text-align: right;
  }
  .rule {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 124px 72px;
    gap: 8px;
  }
  .scroll {
    overflow-y: auto;
    touch-action: pan-y;
    scrollbar-width: none;
  }
  .rules .key {
    height: 62px;
  }
  .rules .key .name {
    flex: 0 0 225px;
  }
  .rules .onoff {
    width: auto;
  }
  .play {
    padding: 0;
  }
  .rulefoot {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr)) 104px;
    gap: 8px;
  }
  .voices {
    flex: 1;
    min-height: 0;
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    grid-template-rows: repeat(2, minmax(0, 1fr)) 64px;
    gap: 8px;
  }
  .voices .key {
    height: 100%;
  }
  .samples {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 8px;
  }
  .samples .key {
    justify-content: center;
    gap: 12px;
  }
  .rulefoot > .key {
    padding: 0 8px;
    align-items: center;
  }
  .rulefoot > .key .word {
    font-size: 18px;
    letter-spacing: 0.03em;
  }
  .volume {
    display: grid;
    grid-template-columns: 124px minmax(0, 1fr) 124px;
    align-items: center;
    text-align: center;
  }
  .voices > .volume {
    grid-column: 1 / -1;
  }
  .swatches {
    display: flex;
    gap: 4px;
  }
  .swatches span {
    width: 34px;
    height: 10px;
  }
  .active .swatches span {
    box-shadow: 0 0 0 1px var(--acc-txt);
  }
  .pickfoot {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 214px;
    align-items: center;
    gap: 14px;
  }
  .file {
    letter-spacing: 0;
    font-size: 17px;
  }
  .status {
    margin: 0;
    font-size: 16px;
    line-height: 1.3;
    color: var(--dim);
  }
  .facts {
    margin: 0;
    display: grid;
    grid-template-columns: auto minmax(0, 1fr);
    gap: 0 14px;
    font-size: 16px;
    line-height: 1.3;
  }
  .facts dt {
    color: var(--dim);
  }
  .facts dd {
    margin: 0;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .status {
    font-weight: 600;
  }
  .status.ok {
    color: var(--ok);
  }
  .status.warn {
    color: var(--warn);
  }
  .status.crit {
    color: var(--crit);
  }
  .about {
    display: flex;
    align-items: center;
    gap: 14px;
  }
  .appname {
    font-size: 20px;
    font-weight: 700;
    letter-spacing: 0.1em;
  }
  .padhead {
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
  .entry {
    font-size: 34px;
    font-weight: 700;
    line-height: 1;
  }
  .entry.empty {
    color: var(--dim);
  }
  .pad {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 8px;
  }
</style>
