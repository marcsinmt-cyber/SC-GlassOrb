# Technical Concept – Touch Cockpit for the Star Citizen Telemetry API

| | |
|---|---|
| **Phase** | 1 – Technical concept (tools, software stack, architecture) |
| **Status** | **Version 1.0 – decided.** Martin chose D1–D4 and approved P1–P7 on 2026-12-19 (all as recommended). |
| **Date** | 2026-12-19 |
| **Basis** | [research/telemetry-api-stardeck.md](../research/telemetry-api-stardeck.md), official SDK repo `cig-oss/starcitizen-sdk` (README, `docs/telemetry-service.md`, `docs/rust-crates.md`, `SCHEMAS.md`, `LICENSE`, read 2026-12-19) |
| **Working title** | none yet – the app needs its own name (licence §3), to be chosen in Phase 2 |

No app code is written in this phase.

---

## 1. Goal and scope

A free, unofficial companion app that shows live ship and player data and offers cockpit controls on touch devices while flying:

- a touchscreen connected to the gaming PC (e.g. a 24:9 bar display, typically 1920×720),
- an Apple iPad,
- an Android tablet.

The gaming PC runs Windows (win64). The UI follows the look of the ship manufacturers (own artwork "in the style of"), and the app raises configurable alerts in critical situations.

### What the API allows, and what it does not

| Area | Possible in 5.0 | Not possible in 5.0 |
|---|---|---|
| Read | Flight instruments, IFCS flags, power on/off states, shields per face, 10 annunciators, quantum travel, weapons presets, vitals, location, contract, events; about 20 frames per second | Radar contacts and targets, cargo, ammo counts, component temperatures, power distribution values, analog control positions |
| Write | About 192 discrete actions (press, or hold up to 10 s), taken from the live `ListTriggerableActions` list | Analog axes (throttle, stick), firing and other combat actions, power triangle |
| Rules | Free tool, own branding, player starts each action | Actions triggered by telemetry, timers or loops; fees or ads; CIG artwork or logos |

The cockpit UI is therefore built from **indicators, toggles and momentary buttons**, not from sliders or sticks.

---

## 2. Decisions

Martin decides. Each item has a recommendation. D1–D4 are decided as recommended, so the sections below describe the chosen design; the alternatives stay in the document for the record.

### Main decisions (asked as decision cards in the thread)

| ID | Decision | Options | Recommendation | Status |
|---|---|---|---|---|
| D1 | Architecture: how do touch devices reach the game? | (a) Hub app on the PC serves one web UI to all devices · (b) Native app per device connects directly to the game | (a) Hub + web UI | **decided 2026-12-19: (a) Hub + web UI** |
| D2 | Core technology of the PC app | (a) Rust + Tauri 2 · (b) C# / .NET · (c) Electron / Node.js | (a) Rust + Tauri 2 | **decided 2026-12-19: (a) Rust + Tauri 2** |
| D3 | "Automatic reactions" under licence §4 | (a) Alerts plus a suggested action that the player confirms with one tap · (b) Alerts only | (a) Alert + one-tap | **decided 2026-12-19: (a) Alert + one-tap** |
| D4 | Protection of the tablet connection in the home network | (a) Pairing code + device token over HTTP, HTTPS later as an option · (b) HTTPS with a local certificate from the start | (a) | **decided 2026-12-19: (a) pairing over HTTP, HTTPS later** |

### Defaults for smaller choices (approved by Martin on 2026-12-19)

| ID | Topic | Proposal | Alternatives |
|---|---|---|---|
| P1 | UI framework | Svelte 5 + TypeScript + Vite | React (bigger ecosystem, heavier), SolidJS, plain TypeScript as in CIG's viewer |
| P2 | Source hosting | Private GitHub repository now; decide about publishing the source before the first public release | Public from the start |
| P3 | Installer | NSIS per-user installer built by Tauri, WebView2 bootstrapper included | MSI |
| P4 | Code signing | Start unsigned (Windows SmartScreen warns on first start); revisit before a public release | Buy a signing certificate (yearly cost, allowed by the licence as long as the app stays free) |
| P5 | Updates | Manual download for the first versions; in-app updater from GitHub Releases later | Updater from the start |
| P6 | Version scheme | SemVer `0.x.y` until the first public release, `CHANGELOG.md` in "Keep a Changelog" form, a "What's new" overview only with the updates after the first release (Martin, 2026-12-22), release only after Martin's approval | – |
| P7 | One tap = one action | No sequences or macros in the first versions (see 6.2) | None. Sequences are not pursued further (Martin, 2026-12-21; idea I-002 rejected) |

---

## 3. Architecture (recommended: hub + web UI)

### 3.1 Overview

```
 GAMING PC (Windows, win64)
 ┌──────────────────────────────────────────────────────────────────────┐
 │  Star Citizen client                                                 │
 │   GameTelemetryService  gRPC 127.0.0.1:2942  ("Local Only" stays on) │
 │        ▲  frames ~20 Hz            ▲ TriggerGameAction               │
 │        │  Bearer passphrase        │ (only from the action gateway)  │
 │  ┌─────┴──────────────────────────┴────────────────────────────┐    │
 │  │ HUB (one native process, Rust)                              │    │
 │  │  Telemetry client ─► State store ─► Alert engine            │    │
 │  │  (official SDK)      (last values,   (display, sound,       │    │
 │  │                       situation,      suggestion – no       │    │
 │  │                       theme)          access to actions)    │    │
 │  │  Action gateway ◄── only requests that come from a touch    │    │
 │  │  Device server: HTTP, event stream, pairing, device tokens │    │
 │  │  Config store · capture/replay · local log                  │    │
 │  └───────┬─────────────────────────────────────┬───────────────┘    │
 │          │ localhost                           │ home network       │
 │  ┌───────┴──────────────┐                      │ (off by default)   │
 │  │ Touch panel window(s)│                      │                    │
 │  │ on the 24:9 screen   │                      │                    │
 │  │ + settings window    │                      │                    │
 │  └──────────────────────┘                      │                    │
 └────────────────────────────────────────────────┼────────────────────┘
                                                   │
                            ┌──────────────────────┴───────────────────┐
                            │ iPad (Safari)      Android tablet (Chrome)│
                            │ same web UI, added to the home screen     │
                            └───────────────────────────────────────────┘
```

One UI codebase runs in three places: in the hub's own windows on the PC touchscreen, in Safari on the iPad and in Chrome on Android.

### 3.2 Components of the hub

| Component | Task |
|---|---|
| **Telemetry client** | Uses the official crates `sc-telemetry-client` (connect, passphrase, stream, reconnect) and `sc-field-catalog` (labels, units, warning limits – same values as CIG's viewer and StarDeck). Pinned to the SDK tag of the game version (`sc-5.0.x`). |
| **Adapter layer** | Translates SDK frames into our own "cockpit state" model. A schema change in a patch then touches one module, not the UI. |
| **State store** | Keeps the last value of every field (sub-frames are only present while they apply, some data is sent only on change). Derives the situation (pilot, gunner, on foot, mining, salvage, scanning, quantum travel), the ship manufacturer for the theme, and connection health: connected / stale (no frame for some seconds) / offline / passphrase rejected. |
| **Alert engine** | Evaluates the player's rules against the state (thresholds, annunciators, events). Output is limited to display changes, sound, vibration and a suggested action button. It has **no code path** to the action gateway. |
| **Action gateway** | The only place that calls `TriggerGameAction`. Accepts a request only if it carries a touch origin from a paired UI session. Checks the action against the live action list, respects the 200 ms rule per action and the 10 s hold limit, returns the game's status (`OK`, `RATE_LIMITED`, `FILTERED`, `MAP_INACTIVE` …) to the UI. Writes each action with time and device to a local log. |
| **Device server** | HTTP server for the UI files, one event stream per device for the state, and one request per action (built 2026-12-26 without the WebSocket planned here first, reasons in `tablet.md`). Off by default; the player turns it on, chooses the network interface and pairs devices (section 5). |
| **Config store** | Layouts, profiles, alert rules and paired devices as files under `%APPDATA%`. The game passphrase goes into the Windows Credential Manager, never into a clear-text file or log. |
| **Capture / replay** | Records sessions to capture files and replays them through the SDK mock server (section 8). |

### 3.3 Data flows

**Read (display):** game frame → adapter → state store → changed values only → WebSocket → UI. Expected delay from game to glass: under 100 ms (50 ms frame interval + network + one render frame).

**Write (control):** finger on a control → UI sends `trigger(action, hold)` with its session → action gateway → gRPC → status back to the UI. The UI then shows the **real** state from telemetry (e.g. gear down), not an assumed one. Dangerous actions (self destruct, eject, emergency exit) need a hold-to-confirm gesture in the UI.

**Alert:** state change → rule matches → devices show the warning, play a sound and, if configured, show a large suggested-action button. Nothing is sent to the game until the player taps it.

### 3.4 The touchscreen on the gaming PC

Known problem: a tap on a second screen is a mouse click for Windows and takes the focus away from the game. A commercial tool of the same kind (GameGlass Hub v8, "Overlay") solved this with a window that does not take focus, so the approach is proven. Our panel window uses the same Windows mechanism (non-activating window). This is the first thing to verify in a small technical test before UI work depends on it. Fallback: drive that screen from a small separate device through the network path.

**Result of technical test 1 (passed, 2026-12-22):** the approach works. With Star Citizen in flight and real touch on the 1920×720 touchscreen, a Tauri 2 window with `focusable(false)` (Windows style `WS_EX_NOACTIVATE`) left the focus with the game: 42 of 43 taps, holds of about 3 seconds and two fingers at once. A held key kept working in the game, and mouse control worked at once afterwards (Martin's observation). An ordinary window took the focus on every tap. The fallback through the network path is not needed for this.

Rules for the panel window that follow from the test:

- Create the window non-activating from the first moment and never switch the style while it runs. The only taps that lost the focus were the first tap after such a switch.
- The app must not make the panel the active window itself (no `set_focus`, no show-and-activate).
- Safety net (Martin's decision, 2026-12-22): the panel also carries the two extra measures of the test's hardened mode, in `apps/desktop/src/focus_guard.rs`. It answers "do not activate" to `WM_POINTERACTIVATE` and `WM_MOUSEACTIVATE`, and if it becomes the active window anyway it hands the focus back to the last real window. In the test these measures never had to act; they are there for other PCs and for later Windows or WebView2 versions.
- Judge focus by the window Windows reports as active at that moment (`GetForegroundWindow`), not by focus events: Alt+Tab ends with an event for the task switcher window.
- With a mouse the game cannot be reached from the panel in flight (the game locks the pointer), so focus behaviour can only be tested with touch.

Details, numbers and the test tool: [test plan T1](../tests/T1-touch-focus.md), `spikes/touch-focus/`.

### 3.5 Why not connect devices directly (option D1 b)

| | (a) Hub + web UI | (b) Native apps, direct connection |
|---|---|---|
| Game setting | "Local Only" – port closed to the network | "External" – port open on all interfaces, unencrypted |
| Passphrase | Stays on the PC | Typed into every device, readable on the network |
| Codebases | One UI for PC, iPad, Android | Up to three apps (or Tauri mobile), plus the PC app |
| Installation on tablets | Open a link or scan a QR code | App Store / Play Store or sideloading; Apple developer account needed |
| Central alert rules and layouts | Yes, in the hub | Each device on its own |
| Patch day | Update one app | Update every app, store review on iOS |
| Extra process on the PC | Yes (small) | None for tablets |

Native shells for tablets can still be added later on top of (a) if browser limits (section 5.4) become annoying.

---

## 4. Tools and software stack (recommended: Rust + Tauri 2)

| Layer | Choice | Reason |
|---|---|---|
| Hub language | Rust (1.90 or later) | The official SDK exists only for Rust. Reconnect logic, passphrase handling, field catalog and the mock server come for free. |
| gRPC | `tonic` / `prost` 0.14 via the SDK crates, `tokio` runtime | Same versions as the SDK workspace. Needs `protoc` at build time. |
| Desktop shell | Tauri 2 (2.12 line) with WebView2 | CIG's own Telemetry Viewer uses it. Small installer and low memory use next to a demanding game. WebView2 is part of Windows 10/11. |
| Device server | `axum` (HTTP + WebSocket) inside the hub process | Same async runtime as the gRPC client, no second process. |
| UI | TypeScript + Svelte 5 + Vite (P1) | Small runtime, fine-grained updates suit 20 Hz data, runs well on older tablets. |
| Instruments | SVG for gauges and panels, Canvas only where 20 Hz redraws need it | Sharp at any resolution, themeable by CSS variables. |
| Themes | One theme package per manufacturer: colour tokens, fonts with free licences, own SVG shapes | The `manufacturer` field switches the theme per ship. No CIG or manufacturer logos, no extracted assets. |
| Config format | JSON files with a schema version | Human-readable, easy to back up and share. |
| Secrets | Windows Credential Manager | Licence §5 and SDK guidance: no clear-text passphrase. |
| Build / CI | GitHub Actions on `windows-latest`: tests, then win64 installer (NSIS) | Reproducible builds; the mock server makes tests possible without the game. |
| Package managers | `cargo`, `pnpm` | Standard for the two halves. |

### Alternatives for D2

| | (a) Rust + Tauri 2 | (b) C# / .NET | (c) Electron / Node.js |
|---|---|---|---|
| Official SDK usable | Yes | No – own client from the `.proto` files | No – own client from the `.proto` files |
| Reconnect, field catalog, mock/replay | Included | Must be rebuilt and kept in step with every patch | Must be rebuilt and kept in step with every patch |
| Footprint | About 10–15 MB installer, low RAM | Medium | 150 MB or more, highest RAM use |
| Languages in the project | Rust + TypeScript | C# + TypeScript | TypeScript only |
| Fits best if | the goal is the least patch-day work | Martin wants to work in the code himself and knows C# | one language matters more than size |

### Proposed repository layout (for later, no code yet)

```
crates/hub-core      state store, alert engine, action gateway (no UI dependency, fully testable)
crates/hub-server    HTTP + WebSocket device server, pairing
apps/desktop         Tauri shell: windows, tray, settings
ui/                  Svelte app, shared by PC windows and tablets
themes/              manufacturer-style theme packages (own artwork)
tests/captures/      replay files (private – they contain player data)
docs/                concept, CHANGELOG.md, IDEAS.md, BUGS.md
```

---

## 5. Tablets: connection and security

### 5.1 Principles

- The game stays on **Local Only**. Only the hub talks to the game; the passphrase never leaves the PC.
- The device server is **off by default**. The player turns it on and sees which address it listens on.
- Home network only. No cloud service, no relay, no account.

### 5.2 Pairing (recommended, D4 a)

1. In the hub the player chooses "Add device". The hub shows a QR code and a short code, valid for two minutes.
2. The tablet opens the link. The hub issues a long random token for this device and stores only its hash.
3. Each device has a name and a permission: **display only** or **display and controls**.
4. The hub lists paired and connected devices; one tap revokes a device.

The WebSocket accepts only a valid token, checks the page origin and limits failed attempts. The installer or first activation adds a Windows Firewall rule for private networks only.

### 5.3 Encryption (D4)

| | (a) HTTP in the home network, HTTPS optional later | (b) HTTPS from the start |
|---|---|---|
| Setup on a tablet | Scan QR code, done | Additionally install and trust a certificate on each tablet (several steps on iPadOS) |
| Someone else in the same network | Could read telemetry and, with effort, copy a device token | Cannot read or copy |
| Screen stays awake automatically | No – the browser's wake-lock function needs HTTPS; the player sets the tablet's auto-lock to "never" | Yes |
| Comparison with CIG's own "External" mode | Safer: passphrase stays on the PC, access per device, revocable | Safer still |

### 5.4 Browser limits on tablets

- **Full screen:** "Add to Home Screen" starts the UI without browser bars on iPadOS and Android.
- **Screen wake lock:** only over HTTPS (see 5.3).
- **Vibration:** available on Android, not in Safari on iPadOS. Alerts on the iPad are visual and audible.
- **Sound:** browsers allow sound only after the first touch; the UI asks for one tap when it starts.

### 5.5 Licence §5 and tablets

§5 says: keep telemetry "on the player's device and connected local peripherals". CIG's comm-link speaks of "apps and devices on your desk" and the game itself offers the "External" network mode. A tablet in the player's own home network that the player paired on purpose fits this reading, but CIG has not said so explicitly. Recommended: build it LAN-only and opt-in as described, and **Martin asks CIG for a short clarification** (Spectrum or RSI Support), because a message to CIG has to come from him.

---

## 6. Licence compliance by design

### 6.1 Overview

| Licence rule | How the concept meets it |
|---|---|
| §2 Free, no ads, no sponsorship | No paid features, no ads. Donations only if Martin wants them later, with the conditions of §2. |
| §3 Own name and branding, "unofficial" | Own app name and icon. A fixed notice in the installer, the About screen, the tablet UI and the README: unofficial, independent, neither endorsed nor supported by RSI or Cloud Imperium Games. |
| §3 No game artwork or logos | Themes are own drawings inspired by the in-game look. Manufacturer names appear only as plain text. No StarDeck icons. |
| §4 Player controls each action | Only the action gateway can send; it accepts touch-originated requests only. The alert engine cannot send. Automated tests prove both (section 8). |
| §4 No automation, timers, loops, macros | One tap sends one action. No sequences, no repeat timers (P7). |
| §4 Information before installation | Installer and README explain what the tool does, its limits and its data use, and name a support and privacy contact (Martin provides it; developer must be 18+). |
| §5 Data stays local | No cloud, no analytics, no data to third parties. Data lives on the PC and on paired devices in the home network. Capture files are recorded only on request and stay local. |
| §5 Security | Passphrase in the Credential Manager, device tokens hashed, devices revocable, no secrets in the repository. |
| §6 Interfaces may change | SDK pinned per game version, adapter layer, replay tests, fast patch-day routine (section 9). |
| SDK licence | The licence text and notices of the SDK ship with every copy of the app. |

### 6.2 "Automatic reactions" (D3)

The original goal asks for configurable automatic reactions. The licence forbids one specific thing: a gameplay action sent because of telemetry. Everything else stays possible.

| Reaction to a telemetry condition | Allowed |
|---|---|
| Highlight, flash, colour change, warning banner | Yes |
| Switch the page automatically (e.g. to the damage page, or by situation like StarDeck profiles) | Yes – a display update |
| Sound, spoken warning, vibration | Yes |
| Show a large button with the fitting action ("suggested action") that the player taps | Yes – the player starts the action |
| Send the action without a tap | **No** |
| One tap that sends several actions in a row | Unclear ("prohibited macros") – left out until CIG clarifies |

Recommended (D3 a): alert rules with the reactions above plus an optional suggested action. The player keeps the last word with one tap.

---

## 7. UI-related technical foundations (input for Phase 2)

- **Layouts** for three shapes: 24:9 bar (1920×720), iPad 4:3, Android 16:10. One layout engine, per-device layout choice.
- **Pages by situation:** flight, quantum travel, landing, mining, salvage, scanning, on foot; automatic switching can be turned off.
- **Controls** bind to an action name from the live list. If the game no longer lists an action, the control shows "not available" instead of failing silently.
- **Honest states:** every tile shows no-data (`—`), stale and offline clearly; a control shows the game's answer (blocked by menu, rate limited).
- **Themes** per manufacturer, selected by the `manufacturer` field, with a manual override.

The graphical concept itself (mockups, style per manufacturer) is Phase 2.

---

## 8. Testing

| Level | Tool | What is tested |
|---|---|---|
| Unit | `cargo test` | State store (last values, missing sub-frames), situation and theme detection, alert rules, gateway rules (rate limit, hold limit, unknown action) |
| Licence guards | `cargo test` + SDK mock `counters()` | A tap produces exactly one `TriggerGameAction`. A matching alert rule produces none. |
| Integration | `sc-telemetry-mock` (`MockServer`) | Connect, wrong passphrase, regenerate, reconnect; failure simulation built into the mock: `end_stream`, `abort`, `hang`, `freeze`, `corrupt_frames`, `fail_list_actions`, `fail_trigger` |
| Replay | Mock server with `replay_file(...)` | Recorded real sessions (take-off, quantum travel, landing, damage, death, mining; one ship per manufacturer) run through the whole hub |
| UI components | Vitest | Instruments and controls with fixed state |
| End-to-end | Playwright against the hub in simulator mode | Complete flows at 1920×720, iPad and Android sizes, in Chromium and WebKit |
| Real game | Martin, with a checklist per version | Final acceptance against the live game before each release |

**Simulator mode:** the hub can start against the mock server instead of the game. Mockup reviews, UI work and all automated tests then need no running game. This matters because CIG switched telemetry off in PTU builds, so testing ahead of a patch against the real game may not be possible.

**Captures:** the hub gets a "record session" function for development. Capture files contain player name, balance and location, so they stay out of any public repository.

### Result of technical test 2 (2026-12-20)

Reading telemetry and sending actions with the SDK crates inside a Tauri 2 app works against the mock server and against the live game. Details: [test plan T2](../tests/T2-telemetry-link.md), section 6. What the hub design takes from it:

- The SDK hands on only the newest frame; frames that arrive at once are skipped. Right for a display, so the hub reads state, not a frame history.
- The game sends about 19 frames per second. `header.sequence` advances by 3 or 4 per frame and cannot count frames. After a quantum jump the stream pauses for up to 2 s. "Stale" is judged by the time since the last frame, with a limit above 2 s.
- An action is answered within about 10 ms and shows in the data within about 0.1 s. Controls show the state from the data.
- Actions work while the game is not the active window.
- `OK` means the game accepted the action, not that something changed. `MAP_INACTIVE` and the other refusals are shown on the control and never retried.
- Outside the pilot seat there is no ship data at all; every page needs a "no ship" state.
- The first real recording (18 minutes, RSI Constellation, quantum travel, landing, combat) is in the project files under `captures/` and replays through the mock server.

### What the recorded flight showed (app skeleton, 2026-12-20)

Read from the 20,979 frames of that recording while building the Flight page. `crates/hub-core/src/panel.rs` applies these rules and `tests/core.rs` guards them.

- `Availability.enabled` does not mean "installed". It changes in flight: "coupled" is not enabled during quantum travel and mode changes, the speed limiter was never enabled. The panel reads ON/OFF from `active` and shows a control as "not switchable now" (dashed) when `enabled` is false.
- `radar_altitude` is the largest float value when there is no ground below; `altitude` is absent away from a planet. Both then show a dash.
- `heading` is 0 or stays at its last value away from a planet. This is an inference from the recording and still to verify in the game. The panel shows a heading only while an altitude is present.
- In NAV mode the shields read 0 with the generators off. The panel shows "OFF", not an empty shield.
- The quantum `destination` is present only while aligning or travelling, `eta_seconds` and `remaining_distance_m` only while travelling.
- "Stale" is raised after 5 s without a frame, so the pause after a quantum jump does not raise it.
- Simulator: a recording that repeats ends its stream and the SDK reconnects within about 1 s; the panel keeps the last frame meanwhile.

### First run of the development build in the game (Martin, 2026-12-20)

Build from `main` after pull request 5, on Martin's gaming PC with the live game.

- The app works with the game: the Flight page shows the live data.
- The panel was moved to the right screen with the "Panel display" setting.
- Clicking the panel: nothing unusual noticed. The build has no tap areas yet, so the focus behaviour of a tap is judged with the controls (step 4) and the touch test run B.
- Away from a planet the panel shows no heading, and Martin finds that sensible. The rule (heading only while an altitude is present) stays. What value the game itself sends there was not looked at in this run.

### Tap actions in the game (Martin, 2026-12-20)

Build from `main` after pull request 7 (tap actions on the Flight page), on Martin's gaming PC with the live game.

- "Works so far": the controls of the Flight page switch in the game and the tiles follow.
- SPEED LIMITER switches on and off correctly with a tap, and it limits the maximum speed that is set with Ctrl + mouse wheel. In the recorded flight the game reported this setting as not enabled (`Availability.enabled` false, drawn dashed). So a tap on such a tile is worth sending, and the gateway keeps sending it. Whether the tile was dashed in this run, and what `enabled` really means for the speed limiter, was not looked at.
- Focus: no loss noticed, but this run cannot judge it. With the mouse Martin has to switch to the panel with Alt+Tab before he can click, because the game holds the mouse. Whether a tap leaves the focus in the game stays open for the touchscreen (technical test 1, run B).

### Quantum and Landing pages in the game (Martin, 2026-12-20)

Build of pull request 9 (Quantum and Landing pages, page tabs), on Martin's gaming PC with the live game.

- Everything works except DOOR LOCK: the tabs, the new controls (NAV MODE, SCM MODE, QUANTUM NAV, STARMAP, ATC, loading area, docking request, DOORS) and the displays of both pages.
- DOOR LOCK does not work (RSI Constellation Mk V): either the game took the tap and nothing changed, or the doors locked and the tile did not follow. Recorded as bug B-001 in `docs/backlog/BUGS.md`, to be looked at later.

---

## 9. Versions, releases and patch days

- Version number in the app, the installer and the UI footer; `CHANGELOG.md` for every version, and a short "What's new" with the updates after the first release.
- **No version is built without Martin's approval.**
- Each release states the game version and SDK tag it was tested with. If the hub cannot verify the game version, it shows a clear compatibility notice rather than wrong data.
- **Patch-day routine:** new SDK tag appears → update the pin → compare the schemas → run replay and integration tests → fix the adapter layer → Martin checks against the live game → release.

---

## 10. Risks

| Risk | Effect | Answer |
|---|---|---|
| Schema changes with a patch | Wrong or missing values | Pinning, adapter layer, replay tests, compatibility notice |
| CIG removes or limits actions (licence: abused parts may be removed) | Controls stop working | Controls bound to the live list, "not available" state |
| Touch on the PC screen takes focus from the game | Game loses input | Non-activating window. Verified in technical test 1 on 2026-12-22 (section 3.4); re-check after larger Tauri, WebView2 or Windows updates |
| §5 reading for tablets is stricter than assumed | Tablet path questioned | LAN-only and opt-in by design; clarification from CIG |
| Browser limits on iPadOS (wake lock, vibration) | Comfort loss | Auto-lock setting, optional HTTPS, native shell later |
| No test access before a patch goes live | Late fixes | Simulator, capture library, quick routine |
| Unsigned installer | SmartScreen warning | Documented in the README, the release text and the installer; decided for 0.1.0 (Martin, 2026-12-27) |

---

## 11. Next steps after the decisions

1. Record Martin's decisions here and set the status to "approved".
2. **Phase 2:** graphical UI concept with mockups (layouts for 24:9, iPad, Android; first manufacturer style).
3. Three small technical tests before feature work: SDK connection with mock in CI; non-activating touch window next to the running game (passed on 2026-12-22, section 3.4); tablet over the home network (delay, wake behaviour).
4. Scope proposal for the first version `0.1.0`, for Martin's approval. Done on 2026-12-19: see [scope of version 0.1.0](../releases/v0.1.0-scope.md).

### First target device (Martin, 2026-12-19)

Martin starts with a 12.3-inch touchscreen with 1920×720 pixels connected to the gaming PC: either the ASUS ROG Strix XG129C (IPS, 10-point touch, 75 Hz, USB-C or HDMI) or a comparable portable 1920×720 touch monitor. Consequences:

- The 24:9 layout at 1920×720 is the first layout to design in Phase 2.
- The non-activating touch window (3.4) is the most important technical test, because this screen hangs on the gaming PC itself.
- iPad and Android follow later; the device server for the home network does not have to be part of the first version.

### Input still needed from Martin

- Hardware for tablets, once they come into play: iPad model and Android tablet.
- Whether he wants to work in the code himself, and in which languages (affects D2).
- A support and privacy contact for the app, and later the app name.
- A clarification request to CIG on §5 (tablets). The question on player-started sequences (§4) is dropped: sequences are not pursued further (Martin, 2026-12-21).

---

## Sources

- Project research: `research/telemetry-api-stardeck.md`
- SDK repository: https://github.com/cig-oss/starcitizen-sdk (`README.md`, `docs/telemetry-service.md`, `docs/rust-crates.md`, `SCHEMAS.md`, `SDK_VERSION.md`, `LICENSE`, `Cargo.toml`)
- Tauri 2.12 release notes: https://v2.tauri.app/release/tauri/v2.12.0/
- Screen Wake Lock API (secure context): https://developer.mozilla.org/docs/Web/API/Screen_Wake_Lock_API
- Focus problem with touchscreens and the non-activating overlay approach: https://support.gameglass.gg/en/articles/15580809-gameglass-overlay-in-hub
