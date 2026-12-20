# SC GlassOrb: development build

A portable test build of the app: no installer, no version number. It is an unofficial fan-made
tool, neither endorsed nor supported by RSI or CIG.

The controls on the Flight page **send their action to the game with one tap**. Nothing is sent
without a tap. Switch "Send actions to the game" off in the settings window to make the panel
display only.

## Start

1. Unpack the folder and start `sc-glassorb.exe`. Windows may warn because the file is not
   signed: choose "More info", then "Run anyway". The app needs the WebView2 runtime, which
   Windows 11 already has.
2. The **panel** opens (1920 × 720, without a frame) and the **settings** window opens on the
   first start. The panel goes to a 1920 × 720 screen if there is one, otherwise to a second
   screen, otherwise to the main screen. Choose another one under "Panel display".
3. The first start shows the built-in demo flight (invented values, 90 seconds, repeating).

The panel never takes the keyboard focus. It has no close button: use the tray icon
(Settings, Show panel, Hide panel, Quit) or "QUIT SC GLASSORB" in the settings window.

## Data sources (settings window)

- **Simulator, demo flight**: needs nothing.
- **Simulator, recording**: choose a `.sctcap` file. Recordings contain player data; keep them
  private.
- **Game**: start Star Citizen 5.0 or later, enable the telemetry in the game options, copy the
  passphrase there and press PASTE in the settings window. The passphrase is kept in the
  Windows Credential Manager, never in a file. The app connects only to this computer
  (127.0.0.1, port 2942 unless changed).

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

To check in the game (development build):

- QUANTUM NAV: does a second tap leave quantum navigation mode, or does it stay on?
- ENGAGE on the Quantum page: "Waiting for calibration" until the drive is calibrated, then filled.
  The game names the destination only once the jump starts (aligning), so DESTINATION shows a
  dash while the drive calibrates.
- DOORS and DOOR LOCK switch all doors and follow the game; ATC REQUEST and LOADING AREA at a
  station or outpost; DOCKING REQ near a station.
- LOCATION: place, jurisdiction and armistice zone as in the game's HUD.

## Where settings are kept

`%APPDATA%\org.scglassorb.app\settings.json`. Delete the file to start again as on the first
start. Remove the passphrase with FORGET in the settings window.

## For developers

```
cd ui && npm ci && npm run build      # the web UI (must exist before the app is built)
cargo test -p glassorb-hub-core       # core tests against the SDK mock server (needs protoc)
cargo build --release -p sc-glassorb  # the app (Windows)
```

In the browser, `npm run dev` in `ui/` shows the panel with a fixture:
`http://127.0.0.1:5173/?fixture=demo-nav` (also `demo-scm`, `demo-hit`, `demo-landing`, `demo-pad`;
change the page with the tabs), and the settings window
at `/settings.html?fixture=settings-demo`.
