<img src="design/logo/svg/icon-large.svg" width="96" height="96" alt="SC GlassOrb app icon: an orb with a spaceship in orbit">

# SC GlassOrb

A free, unofficial touch cockpit for Star Citizen. SC GlassOrb shows live ship and player data and offers cockpit controls on a touchscreen next to the gaming PC, and on iPads and Android tablets in the home network. It uses the Telemetry API that Cloud Imperium Games released with Star Citizen 5.0.

> **Status:** version 0.1.0 is prepared and waits for the acceptance; the touch test passed on 2026-12-22. It has a panel window that never takes the focus, settings on the panel and in a window, a simulator mode and six pages (Flight, Quantum, Landing, Mining, Salvage, On foot) with live data and tap actions. No version has been released yet. How to install and run it: [apps/desktop/README.md](apps/desktop/README.md).

## What it will do

- Show flight instruments, ship states, shields, quantum travel, vitals and game events, read from the game about 20 times per second.
- Offer touch controls (toggles and momentary buttons) for the discrete actions the game exposes.
- Raise configurable alerts in critical situations and suggest an action that the player confirms with one tap.
- Follow the look of the ship manufacturers with own artwork, starting with an RSI-evoking style.

## How it is built

| Part | Choice |
|---|---|
| Hub app on the gaming PC | Rust + Tauri 2, Windows (win64) |
| Touch UI | Svelte 5 + TypeScript + Vite, served by the hub to every device |
| Game link | Official Star Citizen SDK crates (gRPC, local only) |
| Tablets | QR pairing with a device token; HTTPS as a later option |
| Installer | NSIS, unsigned at first |

First target display: a 12.3-inch 1920×720 touch monitor (24:9).

The full reasoning is in the [technical concept](docs/concept/technical-concept.md) and the [UI concept](docs/concept/ui-concept.md).

## Repository layout

```
crates/hub-core/  telemetry link, simulator and panel state (Rust, tested without a window)
crates/hub-server/ the panel for paired tablets in the home network (HTTP, QR pairing)
apps/desktop/     the Windows app (Tauri 2): panel window, settings window, tray icon
ui/               the web UI (Svelte 5 + TypeScript + Vite)
spikes/           throw-away tools of the technical tests
docs/tests/       plans and results of the technical tests
docs/concept/      technical concept and UI concept
docs/research/     research notes on the Telemetry API and StarDeck
docs/backlog/      IDEAS.md (idea list) and BUGS.md (bug list)
docs/releases/     scope of each version, how to release (RELEASING.md)
scripts/          check-version.mjs: all files name the same version
design/            mockup generator for the UI concept, app logo, ship models, player figure
CHANGELOG.md       all changes per version
WHATS_NEW.md       short overview of the latest version
```

The app code follows the layout proposed in the technical concept. Every push that touches the app runs the workflow "App - build (win64)", which tests it and builds the installer and a portable EXE as a development build (marked "dev build", no version number).

## Versions

Versions follow [Semantic Versioning](https://semver.org/) as `0.x.y` until the first public release. Every version gets an entry in [CHANGELOG.md](CHANGELOG.md) and a short overview in [WHATS_NEW.md](WHATS_NEW.md). A version is created only after the project owner has approved it, with the workflow "Release (win64)": see [docs/releases/RELEASING.md](docs/releases/RELEASING.md).

## Rules this project follows

SC GlassOrb is built under the Star Citizen Developer Terms and Licence. In short:

- The app is free: no fees, no ads.
- The player starts every action. The app never sends a game action because of telemetry, a timer or a loop.
- No game artwork, logos or extracted assets. All artwork is our own, "in the style of".
- No secrets and no capture files in this repository. Capture files contain player data.

## Disclaimer

This is an unofficial fan project. It is not affiliated with, endorsed by or sponsored by Cloud Imperium Games or Roberts Space Industries. Star Citizen®, Roberts Space Industries® and Cloud Imperium® are registered trademarks of Cloud Imperium Rights LLC.

## Licence

Not decided yet. Until then all rights are reserved, see [LICENSE](LICENSE).
