# Changelog

All notable changes to SC GlassOrb are listed in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/) (`0.x.y` until the first public release).

## [Unreleased]

### Added

- Repository set up with README, licence placeholder, changelog and "What's new" file.
- Concept documents: technical concept (version 1.0) and UI concept (draft).
- Research notes on the Star Citizen Telemetry API and StarDeck.
- Idea list and bug list.
- Mockup generator for the UI concept.
- Scope of version 0.1.0 agreed (`docs/releases/v0.1.0-scope.md`): Flight, Quantum and Landing pages with controls.
- App skeleton (development build, no version): Windows app with a borderless 1920 × 720 panel window that never takes the keyboard focus, an ordinary settings window and a tray icon.
- Flight page in layout A and RSI style with live data: ship header, flight control states, speed, heading, altitude, G-force, throttle, shields, quantum panel in NAV, defence panel in SCM, ten lamps and the connection state. Display only: taps do not send actions yet.
- Data sources: the game on this computer (passphrase kept in the Windows Credential Manager), a built-in demo flight with invented values, and replay of a recorded flight (`.sctcap`).
- States for "no ship", "not connected", "data stale" (after 5 seconds without a frame) and "passphrase rejected".
- GitHub Actions workflow that tests the app and builds a portable development EXE.
- Tap actions on the Flight page (development build): the nine flight controls, the four power controls, GIMBALS, PIP, STAGGER and quantum ENGAGE send their game action with one tap. The tile keeps showing the state the game reports; a short flash shows that the game took the input, and a word shows why it did not (BLOCKED, TOO FAST, NOT NOW, N/A, FAILED).
- Action gateway: the only place that sends a game action. One tap sends at most one request and never repeats it. Nothing is sent without a tap, with "Send actions to the game" switched off, for an action the game does not offer, without a ship or outside the pilot seat. Automated licence guard tests cover these rules.
- Setting "Send actions to the game" (on by default). Switched off, the panel only displays.

### Changed

- Flight page: taps on the controls now send actions; the top bar shows TAP ACTIONS, DISPLAY ONLY or NO ACTIONS instead of always DISPLAY ONLY.

No version has been released yet.
