<img src="design/logo/svg/icon-large.svg" width="96" height="96" alt="SC GlassOrb app icon: an orb with a spaceship in orbit">

# SC GlassOrb

A free, unofficial touch cockpit for Star Citizen. SC GlassOrb shows live data of your ship and character and offers cockpit controls on a touchscreen next to the gaming PC, and on iPads and Android tablets in your home network. It uses the Telemetry API that Cloud Imperium Games released with Star Citizen 5.0.

![The Flight page: flight controls, instruments, shields, power and warning lamps](docs/images/flight.webp)

![The Quantum page during a jump](docs/images/quantum.webp)

## What it does

- Six pages: Flight, Quantum, Landing, Mining, Salvage and On foot. The panel can open the page that fits what you are doing.
- One tap on a control sends one action to the game. The app never sends an action by itself.
- Warns you with a strip, a tone and a voice: collision, missile, shields, hull and more. You can build your own alerts. An alert only offers an action, you tap it.
- The keyboard, mouse and stick stay with the game when you tap the panel.
- The look follows the maker of your ship: RSI, Anvil, Drake, Origin and Grey's Market. The shield overview shows the outline of your ship, for 96 ships and vehicles of nine makers.
- Works without a touchscreen on the PC: pair a tablet with a QR code.
- Has a demo flight, so you can try it without the game.

**Limits.** It offers only the data and actions that the game releases for such tools. It replaces neither stick nor throttle, and it cannot fire weapons. Do not rely on the alerts alone: they can be late or miss something. A game update can change or stop functions. The connection to a tablet is not encrypted, so use it only in a network that you trust.

## Install

You need 64-bit Windows 10 or 11, and Star Citizen 5.0 or later.

1. Download the installer (`...-setup.exe`) from the [releases](https://github.com/marcsinmt-cyber/SC-GlassOrb/releases). The portable EXE runs without an installation.
2. Start it. Windows warns, because the files are not digitally signed: choose **More info**, then **Run anyway**. If Smart App Control is on in Windows 11, it can block the app completely, and Windows has no exception for a single app. Each release lists the SHA-256 of its files, so you can check your download.
3. In the game options, switch on **Game Telemetry** and **Game Telemetry Actions**, and copy the passphrase (Options › Comms, FOIP, VR & Head Tracking).
4. In SC GlassOrb, choose **Star Citizen on this PC** and tap **PASTE**.

Everything else, including tablets, themes and known issues, is in the [guide](apps/desktop/README.md).

## Your data

The app sends no data to its author or to anyone on the internet. Details: [PRIVACY.md](PRIVACY.md).

## Help and contact

- Questions, support and privacy: marcsin.mt@gmail.com
- Bugs: open an [issue](https://github.com/marcsinmt-cyber/SC-GlassOrb/issues). Please do not attach recordings (`.sctcap`) or your passphrase; they are private.
- Security problems: by email, please, not as a public issue.

## Disclaimer

This is an unofficial fan project. It is not affiliated with, endorsed by or sponsored by Cloud Imperium Games or Roberts Space Industries. Star Citizen®, Roberts Space Industries® and Cloud Imperium® are registered trademarks of Cloud Imperium Rights LLC.

## Licence

The app is free to use. The source code is here for viewing only, all rights reserved: see [LICENSE](LICENSE). The Star Citizen SDK, the fonts and the open source software in the app keep their own licences; the app shows them under Settings › About › LICENCES.

---

## For developers

| Part | Choice |
|---|---|
| Hub app on the gaming PC | Rust + Tauri 2, Windows (win64) |
| Touch UI | Svelte 5 + TypeScript + Vite, served by the hub to every device |
| Game link | Official Star Citizen SDK crates (gRPC, local only) |
| Tablets | QR pairing with a device key, plain HTTP in the home network |
| Installer | NSIS, unsigned |

First target display: a 12.3-inch 1920×720 touch monitor (24:9). The full reasoning is in the [technical concept](docs/concept/technical-concept.md) and the [UI concept](docs/concept/ui-concept.md). How to build the app: [apps/desktop/README.md](apps/desktop/README.md#for-developers).

```
crates/hub-core/   telemetry link, simulator and panel state (Rust, tested without a window)
crates/hub-server/ the panel for paired tablets in the home network (HTTP, QR pairing)
apps/desktop/      the Windows app (Tauri 2): panel window, settings window, tray icon
ui/                the web UI (Svelte 5 + TypeScript + Vite)
spikes/            throw-away tools of the technical tests
docs/tests/        plans and results of the technical tests
docs/concept/      technical concept and UI concept
docs/research/     research notes on the Telemetry API and StarDeck
docs/backlog/      IDEAS.md (idea list) and BUGS.md (bug list)
docs/releases/     scope of each version, how to release (RELEASING.md)
docs/licenses/     licence texts that a package does not bring along
scripts/           version check, licence texts, release text
design/            mockup generator for the UI concept, app logo, ship models, player figure
CHANGELOG.md       all changes per version
WHATS_NEW.md       the short overview per version, for players
```

Every push that touches the app runs the workflow "App - build (win64)", which tests it and builds the installer and a portable EXE as a development build (marked "dev build", no version number). A version follows [Semantic Versioning](https://semver.org/) and is released only after the project owner has approved it: [docs/releases/RELEASING.md](docs/releases/RELEASING.md).

### Rules this project follows

SC GlassOrb is built under the Star Citizen Developer Terms and Licence. In short:

- The app is free: no fees, no ads.
- The player starts every action. The app never sends a game action because of telemetry, a timer or a loop.
- No game artwork, logos or extracted assets. All artwork is our own, "in the style of".
- No secrets and no capture files in this repository. Capture files contain player data.
