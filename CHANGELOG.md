# Changelog

All notable changes to SC GlassOrb are listed in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/) (`0.x.y` until the first public release).

## [Unreleased]

## [0.1.0] - not released yet

The first version: live telemetry from the game on a touch panel, and cockpit controls that send their action with one tap. A private build for Windows (win64), built against the Star Citizen SDK `sc-5.0.4` (game version 5.0).

### Added

- **Panel window** for a 1920 × 720 touchscreen, scaled to fit other screens. It has no frame, never takes the keyboard focus from the game and goes to the screen chosen in the settings. Tray icon with Settings, Show panel, Hide panel and Quit.
- **Seven pages** in the RSI style, changed with the tabs FLIGHT, QUANTUM, LANDING, MINING, SALVAGE, SCAN and ON FOOT. Shields, the four power controls and ten status lamps are on every ship page, the connection state on every page. A tab only changes what the panel shows. A long ship name in the top bar ends in "…".
  - **Flight:** flight control states, speed, heading, altitude, G-force and throttle; the quantum panel with ENGAGE in NAV mode, the defence panel with GIMBALS, PIP and STAGGER in SCM mode.
  - **Quantum:** NAV MODE, SCM MODE, QUANTUM NAV and STARMAP; destination, distance and ETA; drive spool, calibration, quantum and hydrogen fuel; a large ENGAGE that says what it waits for ("Waiting for calibration · 62 %").
  - **Landing:** landing gear, VTOL, lights, ATC REQUEST, LOADING AREA, DOCKING REQ, DOORS and DOOR LOCK; radar altitude and vertical speed; the location with jurisdiction and armistice zone.
  - **Mining:** MINING MODE and SCAN MODE (the seat's operator mode), LASER TYPE, MODULE 1–3, RADAR PING, LIGHTS and JETTISON CARGO; the flight instruments; SCAN, FOCUS − and FOCUS + in the lower right.
  - **Salvage:** SALVAGE MODE, GIMBAL, RESET GIMBAL, FOCUS LEFT / ALL / RIGHT, FRACTURE, DISINTEGRATE and MODIFIER; the flight instruments; beam SPACING − / + and AXIS in the lower right.
  - **Scan:** SCAN MODE, SCAN, RADAR PING, FOCUS − / +, HAIL TARGET, LIGHT AMP, LIGHTS and COUPLED; the flight instruments; QUANTUM or DEFENCE in the lower right as on the Flight page.
  - **On foot:** mobiGlas, helmet, flashlight, starmap, inventory, visor wipe, push to talk, the last emote and an emote picker with all 34 emotes on four pages; the vitals around a suit figure (health, running ECG at the reported heart rate, oxygen, hunger, thirst, body temperature, intoxication, outside temperature, gravity, pressure, radiation, breathable air); the location as a list, credits, CrimeStat and the tracked contract. No lamp row on this page.
- **Ship models in the shield overview:** the shield ring shows a top view of the ship the player sits in, for 15 RSI ships (Polaris, Galaxy, Perseus, Constellation Mk V Centaurus, Hermes, Apollo Medivac, Constellation Andromeda, Zeus Mk II CL, Meteor, Mantis, Scorpius, Aurora Mk I CL, Salvation, Ursa Rover, Skylark). Own greybox models in the flat outline look, coloured with the theme; no game artwork. Other ships keep the generic shape. The settings window shows the class name the game sends for the current ship and whether a ship model exists for it.
- **Tap actions:** 91 controls send their game action with one tap. The tile keeps showing the state the game reports; a short flash shows that the game took the input, and a word shows why it did not (BLOCKED, TOO FAST, NOT NOW, N/A, FAILED). Controls without a state in the game's data (STARMAP, the three requests, and the mining and salvage actions, since the game sends no mining or salvage data) show TAP.
- **Held actions:** RADAR PING (2 s), SCAN (3 s) and PUSH TO TALK (5 s) are held by the game for a fixed time after one tap, when the game lists the action as holdable. Still one request per tap.
- **Hold to confirm:** JETTISON CARGO is sent only after its tile was held for 2 seconds; a plain tap sends nothing.
- **Action gateway**, the only place that sends a game action: one tap sends at most one request and never repeats it. Nothing is sent without a tap, with "Send actions to the game" switched off, for an action the game does not offer, or where the action does not apply: flight, power and landing controls only from the pilot seat, mining, scan and salvage controls from any seat of the vehicle, personal controls and emotes wherever the game reports a player character.
- **Data sources:** the game on this computer (the passphrase is kept in the Windows Credential Manager, never in a file), a built-in demo flight with invented values (including player vitals, credits and a tracked contract), and replay of a recorded flight (`.sctcap`). The panel shows honestly when there is no ship, no connection, stale data (after 5 seconds without a frame) or a rejected passphrase.
- **Settings window:** data source, simulator, panel display, actions, and About with version, build date, SDK version and "What's new".
- **Windows installer** (NSIS, unsigned): installs for the current Windows user without administrator rights and adds a Start menu entry. A portable EXE is available too.
- **Documentation:** technical concept, UI concept, research notes on the telemetry API, scope of 0.1.0, idea list and bug list.

### Known issues

- DOOR LOCK on the Landing page does not work in the game (B-001, found on the RSI Constellation Mk V). DOORS works.
- The installer and the app are not signed. Windows SmartScreen warns on the first start: choose "More info", then "Run anyway".
