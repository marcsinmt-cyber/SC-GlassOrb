# GlassOrb Telemetry Test (spike)

Throw-away test tool for **technical test 2**: can we read the Star Citizen telemetry and send one game action, with the official SDK inside a Tauri 2 app on Windows? Test plan, checklist and pass criteria: [docs/tests/T2-telemetry-link.md](../../docs/tests/T2-telemetry-link.md).

This is not a version of SC GlassOrb. It has no version number and no installer. It is an unofficial fan-made tool, neither endorsed nor supported by RSI or CIG.

## What it does and does not do

- Connects to the **simulator** (the mock server from the official SDK, running inside the tool) or to the **game on this PC** (`127.0.0.1`, port 2942 unless changed). It never connects to another computer.
- Shows the connection state, the frame rate, a selection of live values, the ten warning lamps and the list of actions the game offers.
- Sends a game action **only** when the send button is clicked or the chosen key is pressed: one press, one request. It never sends on its own, never repeats a request and has no timers or rules that could send one. This is the licence rule (Star Citizen Developer Terms, section 4) and it is covered by automated tests.
- The passphrase is kept in memory while the tool runs. It is not written to any file, not to the log and not to the report.
- It writes files only when asked, next to the EXE:
  - **Save report** → `glassorb-telemetry-test-report.txt`: counters, the results of the sent actions, the last live values (ship, location and so on), the game's action list and the log. For every sent action the log names the window that was active at that moment (its title). No passphrase, no player name.
  - **Start recording** → `glassorb-capture-<date>-<time>.sctcap`: the data stream in the SDK's capture format. The player name and the aUEC balance are removed before writing. Everything else stays in it (ship, location, CrimeStat, tracked contract and so on), so treat the file as private. A recording stops by itself after 30 minutes.
- WebView2 keeps its usual cache folder under `%LOCALAPPDATA%\org.scglassorb.spike.telemetrylink`; it can be deleted after the test.

## Game settings

In the game under **Options › Comms, FOIP, VR & Head Tracking**:

| Setting | Value |
|---|---|
| Game Telemetry | On |
| Game Telemetry Actions | On (needed for sending; without it the action list is empty) |
| Local Services Access | Local Only (the default; leave it) |
| Game Telemetry Passphrase | Copy it; the tool has a **Paste** button |

## Run

1. Start `glassorb-telemetry-test.exe`. The file is unsigned, so Windows SmartScreen asks once: **More info → Run anyway**. Move the window to the second monitor.
2. **Simulator** is selected. Press **Connect**: the status turns to *Connected* and invented flight data appears.
3. For the game: **Disconnect**, select **Star Citizen**, press **Paste** (passphrase from the clipboard), **Connect**.
4. Follow the checklist in the test plan.

Needs Windows 10 or 11 (64-bit) with WebView2, which is part of both.

`start-no-focus.cmd` starts the window so that a click or tap does not make it the active window (result of technical test 1). It is meant for the later run with the touchscreen. Typing is not possible in that mode; the passphrase comes in through **Paste**.

## Reading the panel

| Area | Meaning |
|---|---|
| **1 Connection** | *Connected*: frames arrive. *No connection*: nothing answers (game not running, or Game Telemetry off); the tool keeps trying by itself. *Passphrase refused*: disconnect, copy the passphrase again, connect. |
| Rate | Frames per second over the last two seconds. The game sends about 19 to 20. |
| Longest pause | The longest time between two frames since the connection was made. The game pauses for one to two seconds after a quantum jump. |
| Repeated frames | Frames with the same frame number as the one before: the game sent its state again without having advanced. |
| Connection lost | How often an established connection broke. The tool reconnects by itself. |
| **2 Live data** | Values as the SDK's field catalog formats them. A value that is a word or on/off turns amber for a moment when it changes. |
| Lamps | Dim = nominal, dark = off, amber = minor, red = major, blinking as the game reports it. |
| **3 Action** | The list comes from the game. Select one action, then **SEND ONCE** or the chosen key. |
| Key | Sends the selected action wherever the keyboard focus is, also while the game is the active window. A held key counts once. Choose *off* to release the key again. |
| Last result | The game's answer (`OK`, `RATE_LIMITED`, `FILTERED`, …), the time until the answer, and which on/off or state values changed in the three seconds after the request, with the delay. |
| **4 Recording & log** | Newest line on top. The report contains the whole log. |

## Build

Built by GitHub Actions on `windows-latest` (workflow `spike-telemetry-link.yml`): it first runs the automated tests against the SDK mock server, then builds the EXE. The EXE is in the artifact `glassorb-telemetry-test-win64` of the run.

Local build on Windows with Rust (stable, MSVC) and `protoc` on the `PATH`:

```
cd spikes/telemetry-link
cargo test -p glassorb-link-spike
cargo build --release -p glassorb-telemetry-test
```

Layout:

| Folder | Content |
|---|---|
| `link/` | Everything that talks to the game, on top of the SDK crates (`sc-telemetry-client`, `sc-field-catalog`, `sc-telemetry-mock`), with its tests. No window code. |
| `src-tauri/` | The test window (Tauri 2): forwards button and key to `link`, draws its state. |
| `ui/` | Plain HTML, CSS and JavaScript, embedded into the EXE; no Node.js is needed. |

The SDK is pinned to the tag `sc-5.0.4` in `Cargo.toml`. The telemetry interface can change with every game patch; the tag has to match the game version.
