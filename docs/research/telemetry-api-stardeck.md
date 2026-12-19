# Star Citizen Telemetry API & StarDeck – Research Context

Collected 2026-12-19 as input for Phase 1 (technical concept). Facts only, no architecture decisions.

**Status of sources:** The comm-link article ("Introducing Telemetry & StarDeck", RSI comm-link #21500, posted 2026-12-18) was provided as pasted text by Martin on 2026-12-19 (the page itself is JS-rendered and not readable from here). Its statements are summarised in section 0. The technical detail in sections 1–8 comes from the official developer portal, the official GitHub repositories (`cig-oss`) and the RSI knowledge base, which the article links to; section 10 from Spectrum threads.

## 0. The comm-link article – CIG's own framing

- **Two parts:** *Telemetry* = "a way for the game to share what's happening in your session with the apps and devices on your desk, and to take simple commands back from them". *StarDeck* = free Stream Deck plugin built with Elgato and Corsair, as showcase.
- **Intended uses named by CIG ("Built for makers"):** "custom cockpit instruments, **external MFDs**, force feedback setups, and even entirely custom hardware. We expect some of the best uses will be ones we haven't imagined yet." → an external touch cockpit / MFD app is an explicitly intended use case.
- **Both directions:** "External applications and hardware can trigger in-game actions directly, all without changing your existing keybinds."
- **Summary given in the article:** live game state (player vitals, ship systems and instruments, weapons, turrets, game events) streamed 20 times per second; trigger the same actions a player triggers with a key, "Combat actions are excluded"; local gRPC server on the PC, several apps can connect at once; Telemetry Viewer as open-source sample app.
- **Wording to note:** "apps and devices **on your desk**" and "Runs on your PC" – consistent with the licence's "player's device and connected local peripherals" (see section 6 and open point 2 in section 9).
- **StarDeck devices:** Stream Deck XL, + XL, +, MK.2, Neo, Mini and Corsair Galleon. Profiles switch automatically between flight, on-foot, mining, salvage and scanning.
- **FAQ (answers added 2026-12-19):**
  - *Live gameplay telemetry* "makes real-time information from Star Citizen available to external applications" (speed, fuel, shields, quantum travel progress, mission information). "Through our official Star Citizen SDK, community developers can use this data to create their own tools, applications, hardware integrations, and more."
  - StarDeck is free and open source; supports Stream Deck XL, + XL, +, MK.2, Neo, Mini and the Corsair Galleon keyboard; features vary by device.
  - Keybinds: "StarDeck communicates directly with Star Citizen, independently of your existing game inputs. There's no need to map or remap your controls."
  - Profiles are customisable; the plugin is open source "for those who want to take things even further".
  - Help: RSI Knowledge Base article (see Sources).
  - The FAQ says nothing about usage rules, automation, remote/mobile devices or the licence; those are only defined in the Developer Terms (section 6).
- Nothing in the article contradicts sections 1–8. It contains no roadmap statements (no word on future fields, analog input, Squadron 42 or mobile devices).

## 1. What was released

| Item | What it is |
|---|---|
| **Telemetry service** (`GameTelemetryService`) | A local gRPC server inside the Star Citizen game client (from Alpha 5.0). Streams game state and accepts game actions. Off by default. |
| **Star Citizen SDK** (5.0.x, crates 0.2.0) | Proto schemas, Rust client crates, a mock server, a field catalog and the **Telemetry Viewer** (Windows desktop app, Tauri 2 + Rust + TypeScript). Source-available. |
| **StarDeck** (v0.1.0) | Official Elgato Stream Deck plugin by CIG (Rust, native win64). Reference implementation of read + write. Also supports Corsair Galleon. |

## 2. Transport, connection and security

- **Protocol:** gRPC (HTTP/2, Protocol Buffers), package `sc.game.telemetry.v1`.
- **Address:** `127.0.0.1:2942` by default (`grpc.client.server.port`, 1024–65535).
- **Multiple clients** can connect at the same time.
- **Network access:** option *Local Services Access* (`grpc.client.server.external`):
  - `0` **Local Only** (default) → binds `127.0.0.1`.
  - `1` **External** → binds `0.0.0.0`, reachable from the LAN.
  - CIG warning: **no encryption**. On External, any device on the network path can read the passphrase and telemetry, and send actions if actions are enabled. "Use only on a network that you trust."
- **Auth:** every call sends gRPC metadata `authorization: Bearer <passphrase>` ("Bearer " case-sensitive). Passphrase is shown/copied in game (*Options > Comms, FOIP, VR & Head Tracking*), up to 128 printable ASCII chars, auto-generated if empty, can be regenerated (open streams then close with `UNAUTHENTICATED`).
- **Error codes:** `UNAUTHENTICATED` (wrong/missing passphrase), `RESOURCE_EXHAUSTED` (burst of wrong passphrases → all calls blocked up to 1 s), `UNAVAILABLE` (no passphrase yet).

### Game settings / console variables (user.cfg)

| Option | CVar | Default |
|---|---|---|
| Game Telemetry | `server.game.telemetry.enabled` | 0 |
| Game Telemetry Passphrase | `server.game.telemetry.passphrase` | empty |
| Game Telemetry Actions (write access) | `server.game.telemetry.trigger.actions.enabled` | 0 |
| Game Telemetry Debug Info | `server.game.telemetry.debug.displayinfo` | 0 |
| Local Services Access | `grpc.client.server.external` | 0 (Local Only) |
| – | `server.game.telemetry.stream.interval.ms` | 50 (≈20 Hz) |
| – | `grpc.client.server.port` | 2942 |

## 3. API surface (3 RPCs)

| RPC | Type | Purpose |
|---|---|---|
| `TelemetryStream` | server streaming | Frames at ≈20 Hz. Request is empty (no channel selection, no rate parameter). |
| `ListTriggerableActions` | unary | Returns actions the client may trigger: `action_name`, `category`, `holdable`. |
| `TriggerGameAction` | unary | Press an action, or hold it with `hold_ms` (max 10 s, holdable actions only). |

`TriggerGameActionStatus`: `OK`, `UNKNOWN_ACTION`, `MAP_INACTIVE`, `RATE_LIMITED` (same action again within **200 ms**, or a hold still active), `FAILED`, `HOLD_NOT_ALLOWED`, `FILTERED` (blocked by cutscene, menu, pilot incapacitated).

Actions run **through the player's current key bindings**; a key does not need to be assigned.

## 4. Telemetry data (read)

A frame = `FrameHeader` (sequence, game time) + optional sub-frames that are present only while they apply. Rarely-changing data (e.g. contract details) is sent only on change; clients must cache last values.

| Sub-frame | Present | Content |
|---|---|---|
| `game` | always | Game state (front end / loading / in game), menu open, game mode; optional debug: FPS, frame/thread/GPU times, VRAM, ping, packet loss, bandwidth, server FPS, shard id/name |
| `vehicle` | while controlling a vehicle | Name, class, **manufacturer**, type (spaceship/ground/gravlev/boat), lights, doors (open/locked), health, master mode (NAV/SCM/Stealth + spooled), quantum travel (state, spool, calibration, destination, ETA, distance) |
| ↳ flight instruments | | speed, hydrogen fuel, quantum fuel, G-meter, boost (engaged/output/reserves/critical), altitude, radar altitude, vertical speed, atmospheric density, heading |
| ↳ flight state/settings | | landed, gear / VTOL / transformation deployment state; IFCS flags: coupled, ESP, gravity comp, G-safe, cruise, speed limiter, proximity assist (+landing), stability, core, wind comp, command behaviour, advanced HUD, course prediction, light amplification |
| ↳ power | | on/off for powerplants, engines, weapons, coolers, life support, gravity generators, sensors, shield generators, shield emitters |
| ↳ shields | | overall level + per-face values |
| ↳ annunciators | | 10 warning lamps: PWR, WPN, THR, SHLD, COOL, QDRV, RADR, PROX, HIT, MISL – each nominal/off/minor flashing/minor on/major flashing/major on |
| `weapons` | while weapon controls available | Preset index/name, per weapon: name, powered, ready to fire, in preset; countermeasures (decoy/noise + amount); PIP/gimbal settings |
| `turret` | in a manned turret | light amplification only |
| `actor` | while player character exists | Vitals (health, oxygen, hunger, thirst, body temp, heart rate, gravity, pressure, intoxication), environment (ext. temp, radiation, breathable), locomotion (on foot/EVA/seated), crew role (pilot/gunner/crew), seat, operator mode (flight, combat, turret, missile, scanning, mining, QT nav, refuel, salvage), location hierarchy, jurisdiction, armistice zone, UEC balance, CrimeStat, player name, tracked contract |
| `events` | per frame | spawn, dead, enter seat, leave seat, respawn, downed |
| `force_feedback` | – | axis resistance/damping, gunfire, stick shaker – **"not filled yet"** |

**Not in the data (5.0):** radar contacts / targets, cargo, ammo counts, component temperatures, power distribution values, analog control positions, other players' data.

## 5. Triggerable actions (write)

≈192 actions in StarDeck's snapshot; the live list from `ListTriggerableActions` is the authority. Categories and examples:

- **spaceship_movement (51):** landing gear, VTOL, transform, master mode NAV/SCM, all IFCS toggles (coupled, ESP, G-safe, gravity comp, proximity assist, stability, core, wind comp, command), speed limiter on/off/up/down, throttle mode, advanced HUD, ATC request, loading area request
- **spaceship_power (12):** power on/off/toggle overall, shields, thrusters, weapons
- **spaceship_weapons (21):** gimbal lock, PIP modes, staggered fire, UI scale (no firing)
- **seat_general (26):** doors/ports open/close/lock, eject, emergency exit, remote turrets, light amplification, operator modes (flight, guns, mining, quantum, refuel, salvage, scan)
- **spaceship_general:** flight ready, self destruct · **quantum:** QD engage · **radar:** ping (holdable) · **docking:** docking request · **scanning (3)** · **mining (6)** · **salvage (16)** · **target hailing**
- **lights (3), player (5, e.g. mobiGlas, helmet, flashlight, starmap), emotes (34), optical tracking (9)**

**Explicitly excluded:** combat actions (firing etc.). **No analog axes** (no throttle/stick values), only discrete presses/holds.

## 6. Licence & rules (Star Citizen Developer Terms and Licence) – relevant for us

- **Free and non-commercial only:** no fees, ads, sponsorship, paywalls. Voluntary donations allowed with conditions (no donor perks).
- **Own name and branding**, mark as **unofficial and independent** ("neither endorsed nor supported by RSI or CIG"). No CIG names/logos in name, icon or store listing.
- **Artwork:** "No game artwork or logos are licensed except as expressly stated." StarDeck icons may only be used in the official StarDeck build. The only openly licensed asset in the SDK is the viewer icon. → Manufacturer-style UIs (RSI, Anvil, Aegis, Argo …) must be **our own drawings inspired by** the in-game look; no extracted assets or manufacturer logos.
- **§4 Player control (critical for "automatic reactions"):**
  > "The player controls each action. … Send only documented commands that the player deliberately initiates, including through a physical button or accessible input. A display may update automatically in response to telemetry. That update must never trigger a gameplay action."
  > "Do not automate gameplay, use bots or prohibited macros …"
  Docs add: trigger actions "only in response to a player's input, not in loops or on timers". Abused API parts may be removed.
- **§5 Player data:** process only what the player needs; "Keep telemetry on the player's device and **connected local peripherals** unless the documentation expressly permits a specific transfer and the player enables it." No pooling across players, no tracking, no ads.
- Before installation: explain what the tool does, limitations, data use; provide a support and privacy contact. Developer must be 18+.
- CIG may change or retire interfaces/fields/commands at any time.

## 7. Versioning and compatibility

- One SDK release per game release; Git tags `sc-<game version>` (e.g. `sc-5.0.4`).
- **No backward-compatibility guarantee** between patches. Within `v1`, fields can be added/deprecated; `v2` would mean breaking change. Clients must pin to the SDK of the game version.

## 8. Tooling and reference code

- **Official SDK is Rust only** (crates via git dependency, not on crates.io; needs `protoc`). Uses `tonic` (gRPC) + `tokio`. Includes reconnect/backoff, passphrase handling, field catalog (labels, units, formatting), mock server with capture replay.
- Other languages (C#, TypeScript/Node, Swift, Kotlin …) are possible from the `.proto` files; no official samples. Browsers cannot speak native gRPC directly (would need a gateway / gRPC-Web proxy).
- **Telemetry Viewer:** Tauri 2, Rust backend (gRPC), TypeScript + Vite + Tailwind + uPlot frontend; dashboard modules (flight instruments, shields, power, annunciators, quantum, weapons, vitals, contract, debug). Needs WebView2.
- **StarDeck:** Rust, one native process, profiles that switch pages by situation (pilot / crew / gunner / on foot / mining / salvage / scanning), STALE after 5 s without data, OFFLINE state, red tint on death, telemetry capture tool for replay tests.

## 9. Implications for our project (open points for Martin – no decisions yet)

1. **Automatic reactions vs. licence §4:** Configurable alerts (visual, audio, haptic on the tablet) are allowed. Automatically **sending** game actions on a telemetry condition is not. Possible compliant variant: alert + suggested one-tap action that the player confirms.
2. **Tablets (iPad/Android) and the 24:9 touchscreen:** Two paths exist: (a) a win64 hub app on the gaming PC connects via localhost and serves the touch UI to devices; (b) devices connect directly with *External* access. Both need a security answer (no encryption from the game; the passphrase must stay protected). Licence §5 "connected local peripherals" needs interpretation for LAN tablets.
3. **Manufacturer designs:** own artwork "in the style of", no CIG/manufacturer logos or extracted icons; app needs its own name and an "unofficial" notice. The `manufacturer` field in telemetry allows switching the theme automatically per ship.
4. **Scope of controls:** only the discrete action list (≈192); no analog axes, no weapons firing, no power distribution. Cockpit UI must be designed around this.
5. **Patch churn:** schema can change every patch → plan for version pinning, mock/replay testing and quick updates.
6. **Technology starting points:** Rust SDK (official, reconnect etc. included) vs. own client in another language from proto; Tauri 2 as a proven UI stack from CIG's own viewer.

## 10. Community context (Spectrum, as of 2026-12-19)

- The gRPC telemetry first appeared unannounced in PTU 5.0 builds (Nov 2026) and was already readable on LIVE 4.10.3; community members built early Stream Deck, SimHub, Corsair Xeneon Edge and tablet-MFD prototypes.
- CIG then **disabled telemetry in the PTU** (from ~2026-11-25; still off in 5.0.0-PTU.13284307). Community feared it would become "partners only". The public SDK and licence of 2026-12-18 answer that: open for free, non-commercial tools. No CIG staff reply in the threads read.
- Practical consequence: we may not be able to test against PTU builds before a patch goes live → mock/replay testing matters.
- Players explicitly ask for "old tablets as external MFDs" – the same use case as ours (also: "External Cockpit Instrumentation … similar to DCS-BIOS", 2026-11-24, no official answer).
- **Caution:** a Spectrum user reports that one community example repo (NoNaNelson/StarCitizenTelemetryServerExample) contains a prompt injection aimed at AI agents. Do not use unofficial community repos as a source; stick to `cig-oss`.

## Sources

- Comm-link (text incl. FAQ pasted by Martin 2026-12-19): https://robertsspaceindustries.com/en/comm-link/transmission/21500-Introducing-Telemetry-StarDeck
- Telemetry API docs: https://developers.robertsspaceindustries.com/sc/sdk/5.0.0/telemetry/
- SDK overview / API reference: https://developers.robertsspaceindustries.com/sc/sdk/5.0.0/ · https://developers.robertsspaceindustries.com/sc/sdk/5.0.0/api/
- SDK download: https://developers.robertsspaceindustries.com/sc/sdk/5.0.0/download/
- SDK source: https://github.com/cig-oss/starcitizen-sdk (commit 6142464, 2026-12-18; docs/telemetry-service.md, SCHEMAS.md, proto files)
- StarDeck: https://developers.robertsspaceindustries.com/resources/streamdeck/ · /features/ · /changelog/
- StarDeck source: https://github.com/cig-oss/sc-stardeck-plugin (commit 8e7c47f, 2026-12-18; README, actions.toml, LICENSE)
- RSI knowledge base: https://support.robertsspaceindustries.com/hc/en-us/articles/45890973872663-StarDeck-Using-Stream-Deck-With-Star-Citizen
- Press: https://www.tweaktown.com/news/115365/new-elgato-plugin-for-star-citizen-ports-ship-information-and-controls-to-stream-deck-devices/index.html
- Spectrum: https://robertsspaceindustries.com/spectrum/community/SC/forum/50259/thread/developer-clarification-please-external-cockpit-in · https://robertsspaceindustries.com/spectrum/community/SC/forum/50259/thread/any-chance-telemetry-could-stay-open-to-the-commun · https://robertsspaceindustries.com/spectrum/community/SC/forum/50172/thread/official-api-is-here-sort-of
