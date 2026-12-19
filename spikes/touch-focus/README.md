# GlassOrb Touch Test (spike)

Throw-away test tool for **technical test 1**: can a Tauri 2 window on the touchscreen take taps while Star Citizen stays the active window? Test plan, checklist and pass criteria: [docs/tests/T1-touch-focus.md](../../docs/tests/T1-touch-focus.md).

This is not a version of SC GlassOrb. It has no version number and no installer.

## What it does and does not do

- Shows one borderless panel (1920×720, or smaller if the display is smaller) with test buttons and a focus monitor.
- Watches which window is the active one. For this it reads the **title of the active window**; the titles are shown on the panel only and are not stored or sent anywhere.
- Does **not** connect to the game, does not use the network, sends no game actions and writes no files of its own. WebView2 keeps its usual cache folder under `%LOCALAPPDATA%\org.scglassorb.spike.touchfocus`; it can be deleted after the test.

## Run

1. Start `glassorb-touch-test.exe`. The file is unsigned, so Windows SmartScreen asks once: **More info → Run anyway**.
2. Use **Next display** until the panel sits on the touchscreen (or the second monitor).
3. Start Star Citizen and follow the checklist in the test plan.
4. **Close** ends the tool. In modes 2 and 3 the panel may have no taskbar button, this is expected.

Needs Windows 10 or 11 (64-bit) with WebView2, which is part of both.

## Window modes

| Mode | Mechanism |
|---|---|
| 1 Normal | Ordinary window. Control: it takes the focus on a tap. |
| 2 No-focus | Tauri's `set_focusable(false)`, which sets `WS_EX_NOACTIVATE`. |
| 3 Hardened | Mode 2, plus `WM_MOUSEACTIVATE` → `MA_NOACTIVATE` and `WM_POINTERACTIVATE` → `PA_NOACTIVATE` in the window procedure of the panel and its in-process child windows, plus `SetForegroundWindow` back to the previous window if the panel becomes the active window anyway. |

After switching the mode, click into the game once so that the game is the active window when the test starts.

## Reading the panel

| Field | Meaning |
|---|---|
| Active window | Title of the window that has the focus right now. "this panel" means the panel took it. |
| Taps | Taps counted on the TAP button in that mode. |
| Panel took focus | How often the panel became the active window in that mode. Should stay 0 in modes 2 and 3. |
| Handed back | Mode 3 only: how often the focus was given back to the previous window. |
| Last input | `mouse`, `touch` or `pen`, as the browser engine reports it. |
| Activation requests seen | How many activation requests reached the window procedure (diagnostics for the developer). |

## Build

Built by GitHub Actions on `windows-latest` (workflow `spike-touch-focus.yml`); the EXE is in the artifact `glassorb-touch-test-win64` of the run.

Local build on Windows with Rust (stable, MSVC) installed:

```
cd spikes/touch-focus/src-tauri
cargo build --release
```

The UI is plain HTML, CSS and JavaScript in `ui/` and is embedded into the EXE; no Node.js is needed.
