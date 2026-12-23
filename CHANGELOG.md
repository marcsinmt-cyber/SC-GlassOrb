# Changelog

All notable changes to SC GlassOrb are listed in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/) (`0.x.y` until the first public release).

## [Unreleased]

## [0.1.0] - not released yet

The first version: live telemetry from the game on a touch panel, and cockpit controls that send their action with one tap. A private build for Windows (win64), built against the Star Citizen SDK `sc-5.0.4` (game version 5.0).

### Added

- **Panel window** for a 1920 × 720 touchscreen, scaled to fit other screens. It has no frame, never takes the keyboard focus from the game and goes to the screen chosen in the settings. As a safety net it also answers "do not activate" when Windows asks whether a tap or click may activate it, and hands the focus straight back to the window that was active before if it becomes the active window anyway. Tray icon with Settings, Show panel, Hide panel and Quit. A red power button at the right of the top bar quits the app when held for 2 seconds.
- **Six pages** in the RSI style, changed with the tabs FLIGHT, QUANTUM, LANDING, MINING, SALVAGE and ON FOOT. Shields with the ship's overall health (HULL), the four power controls and ten status lamps are on every ship page, the connection state on every page. A tab only changes what the panel shows. The tabs sit in the centre of the top bar and stay in place when the connection state changes; a long ship name ends in "…".
  - **Flight:** flight control states, speed, heading, altitude, G-force and throttle; the quantum panel with ENGAGE and, during a jump, a small jump progress bar in NAV mode, the defence panel with GIMBALS, PIP and STAGGER in SCM mode.
  - **Quantum:** NAV MODE, SCM MODE, QUANTUM NAV and STARMAP; destination, distance and ETA; drive spool and calibration, replaced during a jump by the jump progress (the ship on its way from the start to the destination ring, by the share of the route behind it); quantum and hydrogen fuel; a large ENGAGE that says what it waits for ("Waiting for calibration · 62 %").
  - **Landing:** landing gear, VTOL, lights, ATC REQUEST, LOADING AREA, DOCKING REQ, DOORS and DOOR LOCK; radar altitude and vertical speed; the location with jurisdiction and armistice zone.
  - **Mining:** MINING MODE and SCAN MODE (the seat's operator mode; a second tap leaves the mode for gunnery in SCM or quantum navigation in NAV, as SALVAGE MODE does), LASER TYPE, MODULE 1–3, RADAR PING, LIGHTS and JETTISON CARGO; the flight instruments; FOCUS − and FOCUS + in the lower right.
  - **Salvage:** SALVAGE MODE, GIMBAL, RESET GIMBAL, FOCUS LEFT / ALL / RIGHT, FRACTURE, DISINTEGRATE and MODIFIER; the flight instruments; beam SPACING − / + and AXIS in the lower right.
  - **On foot:** mobiGlas, helmet, flashlight, starmap, inventory, visor wipe, the last emote and an emote picker with all 34 emotes on four pages; the vitals around a pilot in a flight suit (own design, no game artwork; health, running ECG at the reported heart rate, oxygen, hunger, thirst, body temperature, intoxication, outside temperature, gravity, pressure, radiation, breathable air); the location as a list, credits, CrimeStat and the tracked contract. No lamp row on this page.
- **Anvil theme:** a second look for the panel in the mood of Anvil's cockpit displays (own artwork, no game artwork): teal glass with a fine line raster, mint title and value tags, keys with a ring that glows when the function is on, segmented bars, corner brackets, lamps as in Anvil's lamp block, yellow warnings, typeface Saira. Layout, controls and texts are the same as in the RSI theme. Chosen in the settings under Panel display › Theme: automatic by ship manufacturer (the default: Anvil ships get the Anvil theme, all other ships the RSI theme; without a ship the last theme stays), RSI or Anvil. The settings window shows the ship's manufacturer and which theme the automatic choice takes.
- **Ship models in the shield overview:** the shield ring shows a top view of the ship the player sits in, for 15 RSI ships (Polaris, Galaxy, Perseus, Constellation Mk V Centaurus, Hermes, Apollo Medivac, Constellation Andromeda, Zeus Mk II CL, Meteor, Mantis, Scorpius, Aurora Mk I CL, Salvation, Ursa Rover, Skylark). Own greybox models in the flat outline look, coloured with the theme; no game artwork. Other ships keep the generic shape. The settings window shows the class name the game sends for the current ship and whether a ship model exists for it.
- **Tap actions:** 88 controls send their game action with one tap. The tile keeps showing the state the game reports; a short flash shows that the game took the input, and a word shows why it did not (BLOCKED, TOO FAST, NOT NOW, N/A, FAILED). Controls without a state in the game's data (STARMAP, the three requests, and the mining and salvage actions, since the game sends no mining or salvage data) show TAP. So do VTOL on ships that report no VTOL state (for example the RSI Galaxy) and DOOR LOCK, whose state the game does not report. PROX ASSIST has two halves, ON and OFF, because the game ignores the toggle from the API, and shows no state, because the game reports none that is usable.
- **Hold to confirm:** JETTISON CARGO is sent only after its tile was held for 2 seconds; a plain tap sends nothing. The quit button works the same way.
- **Action gateway**, the only place that sends a game action: one tap sends at most one request and never repeats it. Nothing is sent without a tap, with "Send actions to the game" switched off, for an action the game does not offer, or where the action does not apply: flight, power and landing controls only from the pilot seat, mining, scan and salvage controls from any seat of the vehicle, personal controls and emotes wherever the game reports a player character.
- **Data sources:** the game on this computer (the passphrase is kept in the Windows Credential Manager, never in a file), a built-in demo flight with invented values (including player vitals, credits and a tracked contract), and replay of a recorded flight (`.sctcap`). The panel shows honestly when there is no ship, no connection, stale data (after 5 seconds without a frame) or a rejected passphrase.
- **Settings window:** data source, simulator, panel display, actions, and About with version, build date, SDK version and "What's new".
- **Windows installer** (NSIS, unsigned): installs for the current Windows user without administrator rights and adds a Start menu entry. A portable EXE is available too.
- **Documentation:** technical concept, UI concept, research notes on the telemetry API, scope of 0.1.0, idea list and bug list.

### Known issues

- The installer and the app are not signed. Windows SmartScreen warns on the first start: choose "More info", then "Run anyway".
