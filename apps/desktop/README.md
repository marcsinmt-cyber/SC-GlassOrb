# SC GlassOrb

The Windows app (win64). It is an unofficial fan-made tool, neither endorsed nor supported by
RSI or CIG.

The controls on the panel **send their action to the game with one tap**. Nothing is sent
without a tap. Switch "Send actions to the game" off in the settings window to make the panel
display only.

Support and privacy: marcsin.mt@gmail.com. The app sends no data to its author or to anyone on
the internet. The privacy notice and all licences are in the settings window under About.

A development build shows "dev build" and its commit in the top bar and under About. Only a
released version shows its version number.

## Install

- **Installer:** start `SC-GlassOrb-<version>-setup.exe` (in a development build
  `SC-GlassOrb-dev-<commit>-setup.exe`). It installs for the current Windows user, without
  administrator rights, into `%LOCALAPPDATA%\SC GlassOrb` and adds a Start menu entry. A newer
  installer replaces the installed version and keeps the settings.
- **Portable:** start `SC-GlassOrb-...-portable.exe` from any folder. Nothing is installed.
- Windows warns because the files are not signed: choose "More info", then "Run anyway". Smart App
  Control in Windows 11 can block the app completely; Windows has no exception for a single app.
- The app needs the WebView2 runtime, which Windows 11 already has. The installer fetches it if
  it is missing.
- **Uninstall:** Windows Settings › Apps › SC GlassOrb. Tick "Delete the application data" to
  remove the settings too. The passphrase stays in the Credential Manager until you press
  FORGET in the settings window before uninstalling.

## Start

1. The **panel** opens (1920 × 720, without a frame) and the **settings** window opens on the
   first start. The panel goes to a 1920 × 720 screen if there is one, otherwise to a second
   screen, otherwise to the main screen. Choose another one under SETUP › "Panel display".
2. The first start shows the built-in demo flight: invented values, six ships in
   turn (RSI, Anvil, Drake, Origin, Grey's Market, a neutral one). The first change of ship comes 10 seconds after the start.

The panel never takes the keyboard focus: a tap leaves keyboard, mouse and stick with the game. It has no close button: use the tray icon
(Settings, Show panel, Hide panel, Quit) or "QUIT SC GLASSORB" in the settings window.

## Settings

SETUP in the top bar of the panel opens the settings on the panel itself: everything there works
with a tap, without mouse or keyboard. SETUP again or a page tab closes them. The settings window
(tray icon › Settings, or SETTINGS WINDOW on the SETUP page) has the same settings and a field to
type the passphrase.

## Data sources

- **Simulator, demo flight**: needs nothing.
- **Simulator, recording**: choose a `.sctcap` file. Recordings contain player data; keep them
  private.
- **Game**: start Star Citizen 5.0 or later, enable the telemetry in the game options, copy the
  passphrase there and tap PASTE on the SETUP page (or press it in the settings window). The
  passphrase is kept in the Windows Credential Manager, never in a file. The app connects only to
  this computer (127.0.0.1, port 2942 unless changed).

## Tap actions

- In the game options, "Game Telemetry Actions" must be on. Otherwise the top bar of the panel
  shows NO ACTIONS.
- A tap sends one action. The tile then shows the state the game reports, so a tile changes
  only when the game has changed. A short flash means the game took the input.
- When the game does not take the input, the tile shows why for a moment: BLOCKED (menu,
  cutscene), TOO FAST (the game allows one per 200 ms), NOT NOW, N/A or FAILED.
- A dashed tile is not switchable right now: outside the pilot seat, or because the game says
  so. If the game says so, a tap is still sent and the game decides.
- The simulator takes taps too, but its data does not react to them.
- STARMAP, ATC REQUEST, LOADING AREA and DOCKING REQ show TAP: the game reports no state for
  them, so the panel cannot show whether they did something. NAV MODE and SCM MODE set the
  mode; a tap on the mode the ship is already in changes nothing.

## Pages

The tabs FLIGHT, QUANTUM and LANDING in the top bar change the page. Shields, power and the lamp
row are the same on every page. A tab sends nothing to the game.

ENGAGE on the Quantum page reads "Waiting for calibration" until the drive is calibrated, then
fills. The game names the destination only once the jump starts (aligning), so DESTINATION
shows a dash while the drive calibrates.

## Alerts

- The panel warns with a strip between the lamps, a tone and a voice, and confirms some things by
  sound (gear down, quantum drive ready). SETUP › ALERTS lists every rule: tap its name
  for the limits, its output to change it (VOICE, TONE, SHOW, OFF), and the play key to hear it.
  The list OWN has your own alerts.
- SETUP › SOUND switches all sounds off. A tablet is silent while the panel on the PC shows.
- An alert never sends anything. Its suggested action goes out only when you tap it.

## Known issues

- The game does not report every state the panel can switch (live test 2026-12-22, bugs B-001,
  B-003 and B-004 in `docs/backlog/BUGS.md`): DOOR LOCK and, on ships like the RSI Galaxy, VTOL
  show TAP; PROX ASSIST has ON and OFF halves and shows no state.

## Where settings are kept

`%APPDATA%\org.scglassorb.app\settings.json`. Delete the file to start again as on the first
start. Remove the passphrase with FORGET in the settings window.

## For developers

```
cd ui && npm ci && cd ..
node scripts/licenses.mjs             # the licence texts shown under About
cd ui && npm run build && cd ..       # the web UI (must exist before the app is built)
cargo test -p glassorb-hub-core       # core tests against the SDK mock server (needs protoc)
cargo build --release -p sc-glassorb  # the app (Windows)
node scripts/check-version.mjs        # all files name the version in Cargo.toml
```

The app and the NSIS installer together (Windows, PowerShell, in `ui/`):

```
$env:TAURI_APP_PATH = "../apps/desktop"; npx tauri build -- --locked
```

The installer is written to `target/release/bundle/nsis/`. How a version is released is in
`docs/releases/RELEASING.md`.

In the browser, `npm run dev` in `ui/` shows the panel with a fixture:
`http://127.0.0.1:5173/?fixture=demo-nav` (also `demo-scm`, `demo-hit`, `demo-landing`, `demo-pad`;
change the page with the tabs), and the settings window
at `/settings.html?fixture=settings-demo`.
