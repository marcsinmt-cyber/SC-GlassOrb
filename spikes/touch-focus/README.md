# GlassOrb Touch Test (spike)

Throw-away test tool for **technical test 1**: can a Tauri 2 window on the touchscreen take taps while Star Citizen stays the active window? Test plan, checklist and pass criteria: [docs/tests/T1-touch-focus.md](../../docs/tests/T1-touch-focus.md).

This is not a version of SC GlassOrb. It has no version number and no installer.

## What it does and does not do

- Shows one borderless panel (1920×720, or smaller if the display is smaller) with test buttons and a focus monitor.
- Watches which window is the active one. For this it reads the **title of the active window**; the titles are shown on the panel only and are not stored or sent anywhere.
- Does **not** connect to the game, does not use the network, and sends no game actions. It writes one file, and only when **Save report** is pressed: `glassorb-touch-test-report.txt` next to the EXE, with the counters and the log (the log contains the titles of the windows that were active). WebView2 keeps its usual cache folder under `%LOCALAPPDATA%\org.scglassorb.spike.touchfocus`; it can be deleted after the test.

## Run

1. Start `glassorb-touch-test.exe`. The file is unsigned, so Windows SmartScreen asks once: **More info → Run anyway**.
2. Use **Next display** until the panel sits on the touchscreen (or the second monitor).
3. Start Star Citizen and follow the checklist in the test plan. Do not use Alt+Tab to get to the panel: it takes the focus from the game before the first tap. With a mouse this means the test cannot be done in flight, because the game locks the pointer; use Notepad in place of the game, or a touchscreen.
4. **Close** ends the tool. In modes 2 and 3 the panel may have no taskbar button, this is expected.

Needs Windows 10 or 11 (64-bit) with WebView2, which is part of both.

## Window modes

| Mode | Mechanism |
|---|---|
| 1 Normal | Ordinary window. Control: it takes the focus on a tap. |
| 2 No-focus | Tauri's `set_focusable(false)`, which sets `WS_EX_NOACTIVATE`. |
| 3 Hardened | Mode 2 (and sets `WS_EX_NOACTIVATE` itself if Tauri did not), plus `WM_MOUSEACTIVATE` → `MA_NOACTIVATE` and `WM_POINTERACTIVATE` → `PA_NOACTIVATE` in the window procedure of the panel and its in-process child windows, plus `SetForegroundWindow` back to the previous window if the panel becomes the active window anyway. |

### Start options

Started by a double click on the EXE, the panel opens as an ordinary window (mode 1) and modes 2 and 3 are switched on while it runs. The real app would never switch: its panel would be non-activating from the first moment. Two small files next to the EXE start the panel that way:

| File | Starts the panel |
|---|---|
| `start-no-focus.cmd` | in mode 2, window created non-activating (`--no-focus`) |
| `start-hardened.cmd` | in mode 3, window created non-activating (`--hardened`) |

The header then shows "started as 2 No-focus" (or 3). Background: in the tests of 2026-12-19 the very first click after a switch from mode 1 to mode 2 made the panel the active window once; the start options show whether that also happens without a switch.

The game has to be the active window when a tap is made, otherwise the tap proves nothing. After a switch to mode 2 or 3 the panel hands the focus back to the window that was active before. While the panel itself is the active window it says so in amber; click into the game then.

## Reading the panel

| Field | Meaning |
|---|---|
| Active window | Title of the window that has the focus right now, asked from Windows four times per second. "this panel" means the panel has it; the task switcher (Alt+Tab) is not a real window. In both cases the field turns amber and taps do not count until the game is active again. |
| Taps | Taps counted on the TAP button in that mode. |
| Focus kept | Taps during which another real window was active and stayed active. This is the wanted result. The report names that window for every tap. |
| Focus taken | Taps during which the panel became the active window. Should stay 0 in modes 2 and 3. |
| Not valid | Taps made while the panel was already the active window, or while no real window was active (for example right after Alt+Tab). They prove nothing and are left out. |
| Handed back | Mode 3 only: how often the focus was given back to the previous window. |
| Last input | `mouse`, `touch` or `pen`, as the browser engine reports it. |
| Non-activating style | Whether the panel window really carries `WS_EX_NOACTIVATE`, read back from Windows. Expected: off in mode 1, on in modes 2 and 3. |
| Activation requests seen | How many activation requests reached the window procedure (diagnostics for the developer). |

Each tap is judged 150 ms after the release, so that a late focus change is still seen. **Save report** writes all counters and the full log with milliseconds to a text file.

## Build

Built by GitHub Actions on `windows-latest` (workflow `spike-touch-focus.yml`); the EXE is in the artifact `glassorb-touch-test-win64` of the run.

Local build on Windows with Rust (stable, MSVC) installed:

```
cd spikes/touch-focus/src-tauri
cargo build --release
```

The UI is plain HTML, CSS and JavaScript in `ui/` and is embedded into the EXE; no Node.js is needed.
