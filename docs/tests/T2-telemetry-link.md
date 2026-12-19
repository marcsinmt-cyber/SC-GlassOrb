# Technical test 2 – Read telemetry and send one action

| | |
|---|---|
| **Status** | Part A (automated, SDK mock server): **passed** on Linux and on Windows; the win64 EXE builds. Parts B and C (EXE on Martin's PC, simulator and game): open |
| **Date** | 2026-12-19 |
| **Concept reference** | [Technical concept](../concept/technical-concept.md), sections 8 (tests), 10 (risks) and 11 (step 3: "SDK connection with mock in CI") |
| **Kind** | Spike (throw-away test tool). No version number, no installer, no entry in `CHANGELOG.md`. |

## 1. Questions

The concept builds the hub on the official Rust SDK (`cig-oss/starcitizen-sdk`). This test checks that foundation before the app is built on it.

1. Do the SDK crates build for win64 inside a Tauri 2 app, in GitHub Actions?
2. Can the hub connect, read the data stream and send one action, first against the SDK mock server, then against the running game?
3. Does the licence rule hold in code: an action is sent only on a deliberate input of the player, exactly once?
4. What does the real game send: frame rate, the values the Flight page needs, the list of actions, the answer time?
5. Does an action arrive while the game is the active window, and while it is not?

It also produces a **recording of a real flight**, which the app skeleton needs to be built and tested without the running game (simulator mode in the concept).

## 2. What is built

A small test app, `GlassOrb Telemetry Test`, in `spikes/telemetry-link/`, with the stack from the concept (Rust + Tauri 2 + WebView2, SDK pinned to tag `sc-5.0.4`).

| Part | Content |
|---|---|
| `link` (Rust library) | Connect with the passphrase, follow the stream, count frames and gaps, list the game's actions, send one action, watch the data for the reaction, record the stream. The only function that sends an action needs a player input (button or key) as an argument. |
| Simulator | The SDK mock server inside the tool, playing an invented flight (take-off, climb, a cooler warning, descent) with 17 real action names. |
| Test window | Four columns: connection, live data, action, recording and log. Preview: project file `tests/telemetry-test-panel-preview.png`. |

Details on the panel and on what the tool writes: [spike README](../../spikes/telemetry-link/README.md).

### Licence rules in the tool

- An action is sent only by a click on **SEND ONCE** or a press of the chosen key. One press is one request; a held key counts once; a refused request is not repeated.
- The data stream cannot trigger anything. The code that reads frames has no access to sending.
- The tool connects only to `127.0.0.1`. The game stays on "Local Only".
- The passphrase is never written to a file.

## 3. Part A – automated tests (no game, run in GitHub Actions on Windows)

Run with `cargo test -p glassorb-link-spike` against the SDK mock server.

| # | Test | Shows |
|---|---|---|
| A1 | `connects_reads_frames_and_lists_actions` | Connect with passphrase, frames arrive, values come out of the SDK field catalog, the action list arrives |
| A2 | `a_burst_ends_on_the_newest_frame_and_counts_skipped_ones_as_missing` | Frames that arrive at once: the panel ends on the newest, the skipped ones are counted as missing |
| A3 | `a_wrong_passphrase_is_reported_and_not_retried` | Wrong passphrase is shown and not sent again |
| A4 | `an_empty_passphrase_is_refused_before_anything_is_sent` | No passphrase, no connection attempt |
| A5 | `one_player_input_sends_exactly_one_action` | **Licence guard:** one input, exactly one `TriggerGameAction`, as a tap |
| A6 | `telemetry_alone_never_sends_an_action` | **Licence guard:** 200 frames with major warnings, no input: zero requests |
| A7 | `a_refused_action_is_reported_and_not_repeated` | `RATE_LIMITED` is shown, no retry |
| A8 | `nothing_is_sent_without_a_connection_or_for_an_unlisted_action` | Only actions from the game's own list are sent |
| A9 | `reconnects_after_the_stream_drops` | The stream breaks, the link comes back by itself |
| A10 | `a_recording_leaves_out_the_player_name_and_balance` | The recording has no player name and no balance, and the SDK reads it back |
| A11 | `the_simulator_answers_like_the_game` | Simulator mode of the tool: connect, read, send, report without passphrase |
| A12–A14 | unit tests in `link/src/lib.rs` | A change in the data after an action is noted with its delay; no change is said once; missing frame numbers are counted exactly |

## 4. How Martin runs parts B and C

1. Download the ZIP from the build page on GitHub (link is posted in the project thread) and unpack it.
2. Start `glassorb-telemetry-test.exe`. It is unsigned, so Windows SmartScreen asks once: "More info" → "Run anyway". Move the window to the second monitor.

### Part B – simulator (2 minutes, no game)

| # | Step | Passes if |
|---|---|---|
| B1 | "Simulator" is selected. Press **Connect** | Status *Connected*, rate about 20 Hz, missing frames 0 |
| B2 | Watch "Live data" for a minute | Speed and altitude move, landing gear changes, the COOL lamp blinks amber for ten seconds per minute |
| B3 | Select `v_lights`, press **SEND ONCE** three times, slowly | Last result `OK`; "Sent 3 · OK 3 · simulator received 3" |
| B4 | **Disconnect** | Status *Not connected* |

### Part C – the game (about 20 minutes)

Game settings first, under **Options › Comms, FOIP, VR & Head Tracking**: *Game Telemetry* on, *Game Telemetry Actions* on, *Local Services Access* stays "Local Only". Copy the passphrase there.

| # | Step | Passes if |
|---|---|---|
| C1 | In the tool: select **Star Citizen**, **Paste**, **Connect** (the game may still be in the main menu) | Status *Connected* within a few seconds; "Game" shows the state of the game |
| C2 | Load into the universe and sit in the pilot seat of a ship, an RSI ship if possible | Rate 18–22 Hz |
| C3 | Compare "Live data" with the cockpit: ship, manufacturer, speed, fuel, landing gear, lights, master mode, location | The values match what the game shows |
| C4 | Look at "Actions offered by the game" | The list is filled (about 190 expected) |
| C5 | Choose the key **Pause** (or another one from the list) in the tool. Click into the game. In the pilot seat, with `v_lights` selected, press the key once | The ship's lights switch in the game; last result `OK`; the log shows "active window: Star Citizen" and "data changed: … Lights …" |
| C6 | Press the key five more times, about one second apart | Each press switches the lights once; "Sent" rises by exactly one per press |
| C7 | Hold the key down for two seconds | Exactly one more request |
| C8 | Switch to the tool with Alt+Tab and click **SEND ONCE** | Noted without pass or fail: does the action arrive while the game is not the active window? (The log shows "active window: this panel".) |
| C9 | Select `v_toggle_landing_system`, click into the game, hover or fly, press the key | The landing gear moves; "data changed: … Landing gear …" appears, possibly in two steps |
| C10 | **Start recording**, then fly 3–5 minutes: take-off, some flying, lights and gear, quantum travel if convenient, landing. **Stop recording** | A file `glassorb-capture-….sctcap` lies next to the EXE; the frame count rose during the flight |
| C11 | **Disconnect**, change one character of the passphrase by hand, **Connect** | Status *Passphrase refused*. Then **Disconnect**, **Paste** the right one, **Connect**: *Connected* again |
| C12 | Optional: leave to the main menu or quit the game while connected, then start it again | *No connection … trying again*, later *Connected* by itself; "Connection lost" counts 1 |
| C13 | Press **Save report** | `glassorb-telemetry-test-report.txt` lies next to the EXE |

Then upload the report and the recording to the project thread, plus anything odd that was noticed.

**Passed:** B1–B4, C1–C7, C9–C11 and C13 are met.

**Also noted, without pass or fail:** the number of missing frames, the answer time and the reaction time in the data, the result of C8, the exact text of "Manufacturer" for an RSI ship (the app switches its style on it), the size of a frame in the recording, the game version.

### What the files contain

- **Report:** numbers, the results of the sent actions, the last live values (ship, location and so on), the game's action list, the log with the title of the window that was active at each sent action. No passphrase, no player name.
- **Recording:** the full data stream except player name and aUEC balance. It still holds ship, location, CrimeStat and tracked contract. It stays in the private project and is not committed to the repository (`*.sctcap` is in `.gitignore`).

## 5. What follows from the result

| Result | Consequence |
|---|---|
| All passed | The hub is built on the SDK crates as planned. The `link` library is the starting point for the hub's telemetry module; the recording becomes the first entry of the capture library for simulator mode. |
| The EXE does not build or start with the SDK | Look at the cause (protoc, dependency versions, WebView2) before any app code depends on it. |
| Connect or read fails against the game but works against the mock | Compare the game version with the SDK tag; the interface can change with a patch. Pin the matching tag and repeat. |
| Actions arrive only while the game is the active window (C8 fails, C5 passes) | No problem for the app: the touch panel never takes the focus (test 1). Noted in the concept. |
| Actions do not arrive at all | Check "Game Telemetry Actions" and the answer code; if the game refuses in flight, the first version is planned as read-only and the question goes to CIG. |
| Values differ from the cockpit | List the fields; decide per field whether the Flight page shows it. |

The result is recorded in this file and in the technical concept.

## 6. Results

### Part A – 2026-12-19, passed

14 of 14 tests pass on Linux in the cloud build environment and on Windows in GitHub Actions (`windows-latest`, build `b04a94e`): 11 integration tests against the SDK mock server, 3 unit tests, SDK tag `sc-5.0.4`. The same workflow run built the win64 EXE (release build about 8 minutes, ZIP about 2.8 MB). This answers question 1: the SDK crates build for win64 inside a Tauri 2 app in GitHub Actions, with `protoc` installed by `arduino/setup-protoc`.

Findings so far:

- The four SDK crates build as git dependencies with `protoc` on the `PATH`; reading and sending against the mock server work as documented.
- The whole Tauri app type-checks for the target `x86_64-pc-windows-msvc`.
- **The SDK hands on only the newest frame.** Its connection task publishes frames on a "latest value" channel. When several frames arrive at once, the ones in between are never seen by the hub. The first Windows run showed it: a test that expected every frame number failed with 10 numbers missing shortly after the start, with the mock server sending every 10 ms (Windows timers are coarser than that, so frames left in groups). The same happens on Linux when the mock server sends fast enough. For a cockpit display this is the right behaviour, the panel always shows the newest state. Consequences: "Missing frames" counts such skipped frames too and is not a fault by itself; a recording can lack single frames; one-frame events (the `events` list) can be missed in the frames; for death and respawn the SDK keeps its own counter (`receivers.life`), which the hub should use. If the hub ever needs every frame, it has to read the stream itself with `sc-telemetry-proto`.
- A frame of the invented flight is about 330 bytes in the recording, so 30 minutes at 20 Hz stay near 12 MB. Real frames carry more fields; the real size comes from part C.
- The SDK's connection task tells a refused passphrase apart from a missing game and stops retrying after a refusal, as the game's throttle requires. The hub can rely on that.
- The mock server cannot change its frames in answer to an action. The reaction of the data to an action can therefore only be tested against the game (C5, C9).

### Parts B and C

Open.
