# SC GlassOrb: development build

A portable test build of the app: no installer, no version number. It is an unofficial fan-made
tool, neither endorsed nor supported by RSI or CIG.

This build **only displays**. It sends no action to the game; the controls on the panel show
their state but do not react to a tap yet.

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
`http://127.0.0.1:5173/?fixture=demo-nav` (also `demo-scm`, `demo-hit`), and the settings window
at `/settings.html?fixture=settings-demo`.
