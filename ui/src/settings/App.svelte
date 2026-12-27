<script lang="ts">
  // The settings window: an ordinary window for mouse and keyboard, because the panel never takes
  // the keyboard. The SETUP page of the panel edits the same settings. Every change applies at once.
  import { onMount } from 'svelte';
  import privacyFile from '../../../PRIVACY.md?raw';
  import { SITUATIONS } from '../lib/autoPage';
  import { IDLE } from '../lib/idle';
  import Mark from '../lib/Mark.svelte';
  import QrCode from '../lib/QrCode.svelte';
  import {
    DEFAULT_SETTINGS, NO_TABLETS, applySettings, clearPassphrase, getInfo, pastePassphrase,
    pickRecording, quitApp, reconnect, setPanelVisible, setPassphrase, watchSettings, watchState,
  } from '../lib/backend';
  import { minutes, versionLabel } from '../lib/format';
  import { modelFor } from '../lib/shipModels';
  import { clock, spaced, TabletsModel } from '../lib/tablets.svelte';
  import { toggled, TOP_ITEMS } from '../lib/topBar';
  import { shipTheme, themeLabel, THEMES } from '../lib/theme';
  import type { AppInfo, Conn, LinkState, Settings } from '../lib/types';

  const CONTACT = 'marcsin.mt@gmail.com';
  // Shown as plain text, so without the marks of the headings.
  const privacy = privacyFile.replace(/^#+ /gm, '');

  let settings: Settings = $state({ ...DEFAULT_SETTINGS });
  let info: AppInfo | null = $state(null);
  let link: LinkState = $state(IDLE);
  let error = $state('');
  let typed = $state('');
  let shown: 'privacy' | 'licences' | null = $state(null);
  let licences = $state('');
  const tablets = new TabletsModel();
  let { on, address, moreAddresses, error: blocked, offer, devices } = $derived(tablets.view ?? NO_TABLETS);

  let conn = $derived(link.conn);
  let simulator = $derived(settings.source !== 'game');
  // The class name the game sends for the current ship, so names of the ship models can be checked.
  let ship = $derived(link.panel.ship);
  let shipModel = $derived(modelFor(ship?.className));

  function connText(c: Conn): { text: string; tone: string } {
    switch (c.state) {
      case 'live':
        return {
          text: c.source === 'game' ? `Connected to the game, ${Math.round(c.rateHz ?? 0)} frames per second.` : 'The simulator is running.',
          tone: 'ok',
        };
      case 'stale':
        return { text: `Connected, but no data for ${c.silentSecs ?? 0} s.`, tone: 'warn' };
      case 'offline':
        return { text: c.detail || 'No connection. Trying again.', tone: 'crit' };
      case 'rejected':
        return { text: c.detail, tone: 'crit' };
      case 'connecting':
        return { text: c.detail || 'Connecting…', tone: 'dim' };
      default:
        return { text: 'Not connected.', tone: 'dim' };
    }
  }
  let status = $derived(connText(conn));

  async function refresh() {
    info = await getInfo();
  }

  async function run(action: () => Promise<void>) {
    error = '';
    try {
      await action();
    } catch (e) {
      error = String(e);
    }
    await refresh();
  }

  /** Opens or closes a text under About. The licences are a long file, so it is read on demand. */
  async function show(what: 'privacy' | 'licences') {
    shown = shown === what ? null : what;
    if (shown !== 'licences' || licences) return;
    // The build writes the file (scripts/licenses.mjs); the dev server may not have it.
    const answer = await fetch('/licenses.txt');
    const type = answer.headers.get('content-type') ?? '';
    licences = answer.ok && !type.includes('html') ? await answer.text() : 'This build has no licence file.';
  }

  /** Saves and applies the settings as they are now. */
  const apply = () => run(() => applySettings($state.snapshot(settings)));

  async function browse() {
    const path = await pickRecording();
    if (path === null) return;
    settings.replayPath = path;
    settings.source = 'replay';
    await apply();
  }

  async function savePassphrase() {
    const passphrase = typed;
    typed = '';
    await run(async () => {
      await setPassphrase(passphrase);
      if (settings.source === 'game') await reconnect();
    });
  }

  const paste = () =>
    run(async () => {
      await pastePassphrase();
      if (settings.source === 'game') await reconnect();
    });

  onMount(() => {
    const stopTablets = tablets.watch();
    let stop = () => {};
    let stopSettings = () => {};
    watchSettings((s) => {
      settings = s;
      void refresh();
    }).then((s) => (stopSettings = s));
    watchState((state) => (link = state)).then((s) => (stop = s));
    return () => {
      stop();
      stopSettings();
      stopTablets();
    };
  });
</script>

<main>
  <div class="col">
    <section>
      <div class="head">
        <h2>DATA SOURCE</h2><span class="rule"></span>
        <span class="chip {simulator ? 'accent' : status.tone}">{simulator ? 'SIMULATOR' : conn.state === 'live' ? 'LIVE' : conn.state.toUpperCase()}</span>
      </div>
      <label class="choice">
        <input type="radio" name="source" checked={settings.source === 'game'} onchange={() => { settings.source = 'game'; apply(); }} />
        <span class="main">Star Citizen on this PC</span><span class="sub">game setting “Local Only”</span>
      </label>
      <label class="choice">
        <input type="radio" name="source" checked={simulator} onchange={() => { settings.source = settings.replayPath ? 'replay' : 'demo'; apply(); }} />
        <span class="main">Simulator</span><span class="sub">no game needed</span>
      </label>
      <div class="row">
        <label class="field port">
          <span class="lab">PORT</span>
          <input type="number" min="1" max="65535" bind:value={settings.port} onchange={apply} />
        </label>
        <label class="field grow">
          <span class="lab">PASSPHRASE</span>
          <input
            type="password"
            autocomplete="off"
            placeholder={info?.hasPassphrase ? '•••••••••••••••• (stored)' : 'not set'}
            bind:value={typed}
            onkeydown={(e) => e.key === 'Enter' && typed && savePassphrase()}
          />
        </label>
        {#if typed}
          <button type="button" onclick={savePassphrase}>SAVE</button>
        {:else}
          <button type="button" onclick={paste} title="Take the passphrase from the clipboard">PASTE</button>
        {/if}
        {#if info?.hasPassphrase && !typed}
          <button type="button" onclick={() => run(clearPassphrase)} title="Remove the stored passphrase">FORGET</button>
        {/if}
      </div>
      <p class="note">
        Copy the passphrase in the game under Options › Comms, FOIP, VR &amp; Head Tracking. It is kept in the
        Windows Credential Manager, never in a file.
      </p>
      <div class="row">
        <button type="button" onclick={() => run(reconnect)}>TEST CONNECTION</button>
        <span class="status {status.tone}" role="status">{status.text}</span>
      </div>
      {#if ship}
        <p class="note">
          Ship class: <span class="mono">{ship.className || '–'}</span> · shield picture:
          {shipModel ? 'own ship model' : 'generic shape (no model for this ship)'} · manufacturer:
          {ship.manufacturer || '–'} · theme on automatic: {themeLabel(shipTheme(ship))}
        </p>
      {/if}
    </section>

    {#if tablets.view}
      <section>
        <div class="head">
          <h2>TABLETS</h2><span class="rule"></span>
          <span class="chip {!on ? 'dim' : address ? 'ok' : 'warn'}">{!on ? 'OFF' : (address ?? 'NO NETWORK')}</span>
        </div>
        <div class="row">
          <label class="choice">
            <input type="checkbox" checked={on} onchange={(e) => tablets.setOn(e.currentTarget.checked)} />
            <span class="main">Allow iPads and Android tablets</span><span class="sub">home network only</span>
          </label>
        </div>
        {#if on && offer}
          <div class="pairing">
            <div class="qr"><QrCode path={offer.path} size={offer.size} label="QR code to pair a tablet" /></div>
            <div class="how">
              <p class="note">
                Scan the code with the camera of the tablet and open the link. The tablet must be in the same
                network as this PC. No camera? Open <span class="mono">{address}</span> in its browser and type
                <span class="mono">{spaced(offer.code)}</span>.
              </p>
              <span class="sub">Valid for {clock(offer.secondsLeft)}, for one tablet</span>
              {#if moreAddresses}<button type="button" onclick={tablets.nextAddress} title="This PC has several network addresses">OTHER ADDRESS</button>{/if}
            </div>
          </div>
        {:else if on && address}
          <div class="row"><button type="button" onclick={tablets.newCode}>ADD A TABLET</button></div>
        {/if}
        {#if tablets.problem || blocked}<p class="note crit">{tablets.problem || blocked}</p>
        {:else if on}
          <p class="note">
            If Windows asks, allow SC GlassOrb in private networks. If a tablet does not find this PC, allow it under
            Windows Security › Firewall › Allow an app.
          </p>
        {/if}
        {#each devices as device (device.id)}
          <div class="row device">
            <span class={['dot', { on: device.connected }]} aria-hidden="true"></span>
            <span class="main">{device.name}</span><span class="sub grow">{device.connected ? 'connected' : 'not connected'}</span>
            <label class="choice" title="Off: the tablet only displays">
              <input type="checkbox" checked={device.controls} onchange={(e) => tablets.setControls(device.id, e.currentTarget.checked)} />
              <span class="main">Controls</span>
            </label>
            <button type="button" onclick={() => tablets.remove(device.id)}>REMOVE</button>
          </div>
        {/each}
      </section>
    {/if}

    <section>
      <div class="head"><h2>SIMULATOR</h2><span class="rule"></span></div>
      <label class="choice">
        <input type="radio" name="sim" checked={settings.source === 'replay' || (settings.source === 'game' && !!settings.replayPath)} disabled={!settings.replayPath} onchange={() => { settings.source = 'replay'; apply(); }} />
        <span class="main">Recorded flight</span><span class="sub">.sctcap file</span>
      </label>
      <div class="row">
        <input class="grow path" type="text" readonly value={settings.replayPath ?? ''} placeholder="No recording chosen" />
        <button type="button" onclick={browse}>BROWSE…</button>
      </div>
      {#if info?.replayError}
        <p class="note crit">{info.replayError}</p>
      {:else if info?.replay}
        <p class="note">
          {info.replay.ship ?? 'No ship'} · {minutes(info.replay.seconds)} · {info.replay.frames.toLocaleString('en-US')} frames
        </p>
      {/if}
      <label class="choice">
        <input type="radio" name="sim" checked={settings.source === 'demo' || (settings.source === 'game' && !settings.replayPath)} onchange={() => { settings.source = 'demo'; apply(); }} />
        <span class="main">Built-in demo flight</span><span class="sub">invented data, six ships in turn</span>
      </label>
      <div class="row">
        <label class="choice">
          <input type="checkbox" bind:checked={settings.replayRepeat} onchange={apply} />
          <span class="main">Repeat the recording at its end</span>
        </label>
        <span class="grow"></span>
        <button type="button" disabled={!simulator} onclick={() => run(reconnect)}>RESTART</button>
      </div>
    </section>
  </div>

  <div class="col">
    <section>
      <div class="head"><h2>PANEL DISPLAY</h2><span class="rule"></span></div>
      <label class="field">
        <span class="lab">SCREEN</span>
        <select bind:value={settings.screen} onchange={apply}>
          <option value={null}>Automatic (a 1920 × 720 screen if there is one)</option>
          {#each info?.screens ?? [] as screen (screen.name)}
            <option value={screen.name}>{screen.label}</option>
          {/each}
        </select>
      </label>
      <label class="field">
        <span class="lab">THEME</span>
        <select bind:value={settings.theme} onchange={apply}>
          <option value="auto">Automatic by ship manufacturer</option>
          {#each THEMES as theme (theme.id)}
            <option value={theme.id}>{theme.label}</option>
          {/each}
        </select>
      </label>
      <label class="choice">
        <input type="checkbox" bind:checked={settings.alwaysOnTop} onchange={apply} />
        <span class="main">Always on top</span>
      </label>
      <label class="choice">
        <input type="checkbox" bind:checked={settings.hyperspace} onchange={apply} />
        <span class="main">Hyperspace effect during a quantum jump</span>
      </label>
      <label class="choice">
        <input type="checkbox" checked disabled />
        <span class="main dimmed">Taps leave the focus in the game</span><span class="sub">always on</span>
      </label>
      <label class="choice">
        <input type="checkbox" bind:checked={settings.autoPage} onchange={apply} />
        <span class="main">Change the page automatically</span><span class="sub">AUTO on the panel</span>
      </label>
      <div class="field">
        <span class="lab">AUTO PAGE</span>
        <div class="row values">
          {#each SITUATIONS as item (item.id)}
            <label class="choice" title={item.what}>
              <input type="checkbox" disabled={!settings.autoPage} checked={!settings.autoPageOff.includes(item.id)} onchange={() => { settings.autoPageOff = toggled(settings.autoPageOff, item.id); apply(); }} />
              <span class="main">{item.name}</span>
            </label>
          {/each}
        </div>
      </div>
      <div class="field">
        <span class="lab">TOP BAR VALUES</span>
        <div class="row values">
          {#each TOP_ITEMS as item (item.id)}
            <label class="choice" title={item.what}>
              <input type="checkbox" checked={settings.topBar.includes(item.id)} onchange={() => { settings.topBar = toggled(settings.topBar, item.id); apply(); }} />
              <span class="main">{item.name}</span>
            </label>
          {/each}
        </div>
      </div>
      <label class="choice">
        <input type="checkbox" checked={settings.showPanel} onchange={(e) => run(() => setPanelVisible(e.currentTarget.checked))} />
        <span class="main">Show the panel on this PC</span><span class="sub">off: tablets only</span>
      </label>
    </section>

    <section>
      <div class="head">
        <h2>ACTIONS</h2><span class="rule"></span>
        {#if !settings.sendActions}<span class="chip warn">DISPLAY ONLY</span>
        {:else if link.actions.status === 'unlisted'}<span class="chip warn">OFF IN THE GAME</span>
        {:else}<span class="chip ok">TAP ACTIONS ON</span>{/if}
      </div>
      <label class="choice">
        <input type="checkbox" bind:checked={settings.sendActions} onchange={apply} />
        <span class="main">Send actions to the game</span>
      </label>
      {#if settings.sendActions && link.actions.status === 'unlisted'}
        <p class="note">The game offers no actions. Switch on "Game Telemetry Actions" in the game options.</p>
      {:else}
        <p class="note">
          One tap on a control of the panel sends one action. Nothing is sent without a tap. The tile shows the
          state the game reports{simulator ? '; the simulator takes taps, but its data does not react to them' : ''}.
        </p>
      {/if}
    </section>

    <section>
      <div class="head"><h2>ABOUT</h2><span class="rule"></span></div>
      <div class="about">
        <Mark />
        <div>
          <div class="appname">SC GLASSORB</div>
          <div class="sub">
            {[versionLabel(info?.version), info?.commit, info?.buildDate, info?.sdk ? `SDK ${info.sdk}` : ''].filter(Boolean).join(' · ')}
          </div>
        </div>
      </div>
      <p class="note">
        Unofficial fan-made tool. Not endorsed by or affiliated with Cloud Imperium or Roberts Space Industries.
        Support and privacy: <span class="mono">{CONTACT}</span>
      </p>
      <div class="row">
        <button type="button" onclick={() => show('privacy')}>{shown === 'privacy' ? 'HIDE' : 'PRIVACY'}</button>
        <button type="button" onclick={() => run(() => show('licences'))}>{shown === 'licences' ? 'HIDE' : 'LICENCES'}</button>
        <span class="grow"></span>
        <button type="button" onclick={quitApp} title="Closes the panel and ends the app">QUIT SC GLASSORB</button>
      </div>
      {#if shown}<pre class="text">{shown === 'privacy' ? privacy : licences}</pre>{/if}
    </section>
  </div>

  {#if error}<p class="error" role="alert">{error}</p>{/if}
</main>

<style>
  main {
    display: grid;
    grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr);
    gap: 12px;
    padding: 12px;
    align-items: start;
    font-size: 15px;
  }
  .col {
    display: flex;
    flex-direction: column;
    gap: 12px;
    min-width: 0;
  }
  section {
    background: var(--panel);
    border: 1px solid var(--line);
    padding: 12px;
    display: flex;
    flex-direction: column;
    gap: 10px;
    min-width: 0;
  }
  .head {
    display: flex;
    align-items: center;
    gap: 8px;
  }
  h2 {
    margin: 0;
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 0.1em;
    color: var(--acc-txt);
    background: var(--acc);
    padding: 1px 8px;
  }
  .rule {
    flex: 1;
    height: 1px;
    background: var(--line);
  }
  .chip {
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 0.08em;
    border: 1px solid currentColor;
    padding: 0 6px;
    white-space: nowrap;
    color: var(--dim);
  }
  .row {
    display: flex;
    align-items: flex-end;
    gap: 8px;
    min-width: 0;
  }
  .values {
    flex-wrap: wrap;
  }
  .grow {
    flex: 1;
    min-width: 0;
  }
  .choice {
    display: flex;
    align-items: center;
    gap: 8px;
    white-space: nowrap;
    align-self: flex-start;
  }
  .main {
    font-weight: 600;
  }
  .dimmed {
    color: var(--dim);
  }
  .sub {
    font-size: 13px;
    color: var(--dim);
  }
  .field {
    display: flex;
    flex-direction: column;
    gap: 4px;
    min-width: 0;
  }
  .port {
    width: 90px;
    flex: none;
  }
  .lab {
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.1em;
    color: var(--dim);
  }
  input[type='text'],
  input[type='password'],
  input[type='number'],
  select {
    height: 36px;
    box-sizing: border-box;
    padding: 0 10px;
    background: var(--bg);
    border: 1px solid var(--line);
    color: var(--txt);
    font: inherit;
    min-width: 0;
    width: 100%;
  }
  .path {
    width: auto;
    text-overflow: ellipsis;
  }
  input:focus-visible,
  select:focus-visible,
  button:focus-visible {
    outline: 2px solid var(--acc);
    outline-offset: 1px;
  }
  input[type='radio'],
  input[type='checkbox'] {
    accent-color: var(--acc);
    width: 16px;
    height: 16px;
    margin: 0;
  }
  button {
    height: 36px;
    padding: 0 14px;
    background: transparent;
    color: var(--txt);
    border: 1px solid var(--line);
    font-size: 14px;
    font-weight: 700;
    letter-spacing: 0.06em;
    white-space: nowrap;
    flex: none;
    cursor: pointer;
  }
  button:hover:not(:disabled) {
    border-color: var(--acc);
  }
  button:disabled {
    color: var(--line);
    cursor: default;
  }
  .mono {
    font-family: ui-monospace, Consolas, monospace;
    color: var(--txt);
  }
  .note {
    margin: 0;
    font-size: 13px;
    line-height: 1.35;
    color: var(--dim);
  }
  .status {
    font-size: 14px;
    align-self: center;
    color: var(--dim);
  }
  .ok {
    color: var(--ok);
  }
  .accent {
    color: var(--acc);
  }
  .warn {
    color: var(--warn);
  }
  .crit {
    color: var(--crit);
  }
  .about {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .appname {
    font-size: 16px;
    font-weight: 700;
    letter-spacing: 0.08em;
  }
  .text {
    margin: 0;
    max-height: 180px;
    overflow: auto;
    white-space: pre-wrap;
    font: inherit;
    font-size: 13px;
    color: var(--dim);
    border: 1px solid var(--line);
    padding: 8px;
  }
  .error {
    grid-column: 1 / -1;
    margin: 0;
    padding: 8px 12px;
    border: 1px solid var(--crit);
    color: var(--crit);
    font-size: 14px;
  }
  .pairing {
    display: flex;
    gap: 12px;
  }
  .qr {
    width: 168px;
    flex: none;
  }
  .how {
    display: flex;
    flex-direction: column;
    gap: 10px;
    align-items: flex-start;
  }
  .device {
    align-items: center;
  }
  .device .choice {
    align-self: center;
  }
  .dot {
    flex: none;
    width: 10px;
    height: 10px;
    border-radius: 50%;
    background: var(--led-off);
  }
  .dot.on {
    background: var(--ok);
  }
</style>
