# Technical test 1 – Touch window that does not take focus from the game

| | |
|---|---|
| **Status** | **Passed** on 2026-12-22 (run B: real touch, Star Citizen in flight). Results in section 6 |
| **Date** | 2026-12-19 |
| **Concept reference** | [Technical concept](../concept/technical-concept.md), sections 3.4, 10 and 11 (step 3) |
| **Kind** | Spike (throw-away test tool). No version number, no installer, no entry in `CHANGELOG.md`. |

## 1. Question

A tap on a second screen is a mouse click for Windows. A normal window that is tapped becomes the active window, and the game loses keyboard, mouse and joystick focus.

**Can a Tauri 2 window on the 1920×720 touchscreen take taps while Star Citizen stays the active window?**

The whole first version depends on the answer, because the first target display hangs on the gaming PC itself.

## 2. What is built

A small test app, `GlassOrb Touch Test`, in `spikes/touch-focus/`. It uses the stack chosen in the concept (Rust + Tauri 2 + WebView2) so that the result carries over to the real app. It does **not** connect to the game, does not use the network and sends no actions.

### Test panel (one borderless window, 1920×720)

| Area | Content |
|---|---|
| Window mode | Switch between the three modes below |
| Tap test | Large button with a tap counter, reset button |
| Hold test | Button that shows "held" while a finger is down and the measured hold time afterwards |
| Two-finger test | Two buttons that light up while pressed, to see whether two touches at once arrive |
| Focus monitor | Title of the window that is active right now (Windows reports every change, nothing is missed); a table per window mode that judges every tap: focus kept, focus taken, or not valid because the panel was already the active window; how often the focus was handed back; the last focus changes with their time |
| Window | "Next display" (moves the panel to the next monitor), "Save report" (counters and full log as a text file next to the EXE), "Reset counters", "Close" |

### Window modes that are compared

| Mode | What it does | Expected |
|---|---|---|
| 1 Normal | Ordinary window | Takes focus on every tap. This is the control: it proves that the focus monitor detects the problem. |
| 2 No-focus | Tauri's built-in option `focusable: false` (Windows style `WS_EX_NOACTIVATE`) | Should keep focus in the game. Open point: the WebView2 control inside the window may still take focus. |
| 3 Hardened | Mode 2, plus the window refuses activation by mouse or touch (`WM_MOUSEACTIVATE` → `MA_NOACTIVATE`), plus focus is handed back at once if it is taken anyway | Should keep focus even where mode 2 does not. |

Comparing the modes tells us not only whether it works but also which mechanism the real app needs.

## 3. How Martin runs it

1. Download the ZIP from the build page on GitHub (link is posted in the project thread) and unpack it.
2. Start `glassorb-touch-test.exe`. It is unsigned, so Windows SmartScreen asks once: "More info" → "Run anyway". No installation. WebView2 is part of Windows 10 and 11.
3. Move the panel to the touchscreen with "Next display".
4. Start Star Citizen, sit in a ship (Arena Commander free flight is enough).
5. Run the checklist in section 4 once per window mode, about 20 minutes in total.
6. Press "Save report" and send the file `glassorb-touch-test-report.txt` (it lies next to the EXE), plus anything odd that was noticed. A photo of the panel also works, because the counters of all three modes are on it.

### Two runs

Martin's touchscreen is not delivered yet (2026-12-19), so the test is split:

| Run | Screen | Covers |
|---|---|---|
| A – pre-test | Second monitor, mouse clicks instead of taps | Focus behaviour: C1–C3 and C6. A mouse click on another screen takes the focus in the same way as a tap. |
| B – full test | 1920×720 touchscreen | Everything, including touch input: C1–C6 |

Run A already shows whether the window mechanism works. Run B confirms it for touch, which Windows routes through a separate activation message (`WM_POINTERACTIVATE`).

Run A has two parts, because the game may keep the mouse pointer inside its own window during flight:

1. **Without the game:** open Notepad on the main monitor and click into it. For each window mode: select the mode, click into Notepad again, hold a letter key so that it repeats, and click TAP ten times with the mouse. In modes 2 and 3 the letters keep coming and every tap counts as "Focus kept"; in mode 1 the letters stop at the first click.
2. **With Star Citizen:** the same with the game instead of Notepad (checklist C1–C3, C6), if the mouse pointer can be moved to the second monitor while the game stays the active window. If the game holds the pointer, this part is skipped and left to run B; a touch does not need the mouse pointer.

**Finding of 2026-12-19:** part 2 is not possible in flight. Star Citizen locks the mouse pointer; the only ways out are Alt+Tab or the console, and both take the focus from the game before the first click (section 6). Part 2 is dropped; the in-flight test is run B.

### Notes for run B (touchscreen)

- Start the panel with `start-no-focus.cmd`, so that the window is non-activating from the first moment.
- Make the first tap on TAP before touching any other button, and do not press "Reset counters", so that the very first contact is in the report.
- Do not use Alt+Tab. Start the panel first, then click into the game with the mouse, then only touch.
- "Last input" must show `touch`. If it shows `mouse`, Windows treats the screen as a mouse and the result does not count as a touch test.
- Repeat with `start-hardened.cmd` only if mode 2 loses the focus.

## 4. Checklist and pass criteria

Run with the game in the display mode normally used (borderless or fullscreen); repeat in the other one if both are used.

| # | Step | Passes if |
|---|---|---|
| C1 | Fly straight, hold a key (e.g. throttle forward) and tap the tap button 20 times | Tap counter shows 20 |
| C2 | Same run | "Focus kept" shows 20, "Focus taken" and "Not valid" stay 0 for this mode, and the active window stays Star Citizen |
| C3 | Same run | The held key keeps working the whole time; mouse look works right after the taps without clicking into the game first |
| C4 | Hold the hold button for about 3 seconds, three times | "Held" appears while the finger is down; the measured time is about 3 s each time |
| C5 | Press both two-finger buttons at once | Both light up (nice to have, not needed to pass) |
| C6 | Watch the game while tapping | The game does not minimise, stutter or show the mouse cursor |

**Passed:** C1–C4 and C6 are met in mode 2 or mode 3. Mode 1 is expected to fail C2 and C3.

**Also noted, without pass or fail:** where the mouse pointer ends up after a tap, felt delay between tap and reaction, behaviour with the joystick or HOTAS.

## 5. What follows from the result

| Result | Consequence |
|---|---|
| Mode 2 passes | The panel window of the real app uses Tauri's built-in option. Simplest case. |
| Only mode 3 passes | The real app gets the extra Windows code from this spike. |
| No mode passes | Look at the details (which criterion fails) and decide with Martin: deeper Windows work, or the fallback from the concept (drive this screen from a small separate device over the network path). |

The result is recorded in this file and in the technical concept.

## 6. Results

### Run A, first pass – 2026-12-19, not conclusive

Setup: build `2cd5d35`, mouse clicks, panel on the second monitor (1920×1200, scale 150 %), Star Citizen running on the main monitor. Source: Martin's screenshot of the panel.

| Mode | Taps | Panel took focus | Handed back |
|---|---|---|---|
| 1 Normal | 25 | 16 | – |
| 2 No-focus | 25 | 1 | – |
| 3 Hardened | 25 | 0 | 0 |

Activation requests seen: mouse 0, touch 0.

What it shows:

- The control works. The normal window took the focus from the game, and the focus monitor saw it.
- Star Citizen lets the mouse pointer leave to the second monitor, so the mouse pre-test is possible with the game.
- `WM_MOUSEACTIVATE` never reached the window procedure of the panel (0 requests seen in all modes, although mode 1 was activated by clicks 16 times). The clicks land on WebView2's own child windows, which live in another process and answer the message themselves. The "refuse activation" part of mode 3 therefore cannot act; only the hand-back part can.
- The hand-back part did not act either (0). So during this pass modes 2 and 3 did the same thing, and the difference 1 : 0 does not come from the hardening.

Why it is not conclusive:

- In mode 2 the panel took the focus once. The log shows the panel becoming the active window at 22:03:01 and staying it for 71 seconds, with no return to the game in between. Taps made in that time prove nothing, because a window that is already active cannot take the focus again. Mode 2 was the selected mode at the end, so these were most likely the mode 2 taps: the first tap took the focus and the other 24 were not a test.
- The first version of the panel counted focus changes per mode but did not judge single taps, so it cannot tell how many of the 25 taps per mode were made while the game was the active window.

Changes to the test tool for the second pass:

- Every tap is judged on its own: focus kept, focus taken, or not valid (panel already active).
- The panel warns in amber while it is the active window.
- After a switch to mode 2 or 3 the panel hands the focus back to the window that was active before.
- Focus changes right after a mode switch are marked and not counted.
- "Save report" writes all counters and the full log with milliseconds to a text file.

### Run A, second pass – 2026-12-19, not conclusive

Setup: build `9ac4559`, mouse clicks, same displays, Star Citizen in flight. Source: Martin's report file and screenshot.

| Mode | Taps | Kept | Taken | Not valid | Focus events | Handed back |
|---|---|---|---|---|---|---|
| 1 Normal | 93 | 77 | 3 | 13 | 7 | – |
| 2 No-focus | 101 | 101 | 0 | 0 | 6 | – |
| 3 Hardened | 104 | 68 | 7 | 29 | 8 | 8 |

These numbers must not be read as a pass for mode 2:

- In flight the game locks the mouse pointer. Martin can only leave with Alt+Tab or the console (his statement). The log shows the Windows task switcher ("Programmumschaltung") before every block of taps. Alt+Tab itself takes the focus from the game, so in modes 2 and 3 the game was not the active window for a single tap.
- The tool judged these taps wrongly. After Alt+Tab, Windows reports the panel as active and then, one millisecond later, the task switcher window again. The tool took the last event as the truth and believed another window was active, while in fact the panel was. Proof: mode 1, an ordinary window, shows 77 taps as "kept", which is impossible.
- Valid taps, with the game active right before: three, all in mode 1 (taps 1, 15, 16), all "taken" as expected.
- Mode 3 shows clicks that made the panel the active window although the non-activating style should have been set (for example 22:17:23.618). They happened while the task switcher window was the nominal active window, so they are a warning sign, not a result.
- Martin reports that the held key kept working during the mode 2 taps. This is no proof either: a ship keeps its speed in space, and games often keep a key "pressed" when they lose the focus while it is held.

Consequences:

- A tap in flight cannot be imitated with a mouse. The in-flight test is only possible with the touchscreen (run B).
- What can be tested before that is the window mechanism itself with another program in place of the game (run A part 1, Notepad).

Changes to the test tool after this pass:

- A tap is judged by the window that Windows reports as active at that moment, not by the last focus event. The report names that window for every tap.
- The task switcher and similar short-lived shell windows, and windows without a title, are not accepted as "another window". Taps made in that state count as not valid, and the panel says so in amber.
- The focus is only handed back to real windows.
- The panel shows whether the non-activating window style is really set (read back from Windows). Mode 3 sets it itself if Tauri's option did not.

### Run A part 1 (Notepad in place of the game) – 2026-12-19, passed

Setup: build `80bfcab`, mouse clicks, panel on the second monitor (1920×1200, scale 150 %), Notepad and the Claude desktop app as the active windows. No Alt+Tab. Source: Martin's report file and screenshot. Every "kept" tap names the window that Windows reported as active at that moment.

| Mode | Taps | Kept | Taken | Not valid | Focus events | Handed back |
|---|---|---|---|---|---|---|
| 1 Normal | 13 | 0 | 7 | 6 | 13 | – |
| 2 No-focus | 56 | 55 | 1 | 0 | 1 | – |
| 3 Hardened | 57 | 57 | 0 | 0 | 0 | 0 |

Non-activating style read back from Windows: off in mode 1, on in modes 2 and 3. Activation requests seen: mouse 0, touch 0. Holds of up to 5.4 s arrived in modes 2 and 3.

What it shows:

- Control: in mode 1 every valid tap (7 of 7) took the focus.
- Mode 2, Tauri's built-in option alone: 55 of 56 taps left the focus with the other program.
- Mode 3: 57 of 57. The hand-back never had to act, and the activation guard saw no request (the requests go to WebView2's own windows, see first pass). So mode 3 passed by the same mechanism as mode 2; the extra code was not needed for mouse clicks.
- Tauri's `set_focusable(false)` really sets `WS_EX_NOACTIVATE`.

The one exception:

- The first tap after the switch from mode 1 to mode 2 (22:36:58.637) made Windows report the panel as the active window once. No event shows the focus going back, but at the next tap, 0.7 s later, Notepad was the active window again. The first pass of run A showed the same single event in mode 2.
- Working assumption (Claude, not verified): this comes from switching the style while the window is running and has been active before. Mode 3 was entered from mode 2, without such a switch, and shows no event. The real app would create its panel non-activating and never switch.
- To verify, the tool got start options that create the window non-activating from the first moment (`start-no-focus.cmd`, `start-hardened.cmd`).

Not covered by this run: whether the typed letters kept coming in Notepad was not watched (the verdict rests on the active window reported by Windows); touch input, which Windows routes differently from mouse clicks; the behaviour of Star Citizen itself. These belong to run B.

### Run A part 1, start variant – 2026-12-19, passed

Setup: build `cc13e48`, started with `start-no-focus.cmd` (window created non-activating, never switched), mouse clicks, Notepad as the active window. Source: Martin's report file.

| Mode | Taps | Kept | Taken | Not valid | Focus events |
|---|---|---|---|---|---|
| 2 No-focus | 10 | 10 | 0 | 0 | 0 |

Non-activating style read back from Windows: on. All ten taps name Notepad as the active window.

Limit of this run: the report starts after "Reset counters" was pressed, so the very first click on the panel after its start is not in the log. What is shown is that the first tap with Notepad active, and the nine after it, left the focus there. The single event seen after a run-time switch did not occur. Whether the very first click after creation behaves the same is checked in run B (first tap before any other button). Whether the letters kept coming in Notepad was not reported.

### Run B (touchscreen, Star Citizen in flight) – 2026-12-22, passed

Setup: build `cc13e48`, started by a double click on the EXE (as an ordinary window; modes 2 and 3 switched on while running), panel on the touchscreen (display 2 of 2, 1920×720, scale 100 %), Star Citizen in flight on the main monitor, a roll key held during the taps. Input reported as `touch`. Source: Martin's report file and his observations.

| Mode | Taps | Kept | Taken | Not valid | Focus events | Handed back |
|---|---|---|---|---|---|---|
| 1 Normal | 32 | 0 | 7 | 25 | 10 | – |
| 2 No-focus | 21 | 20 | 1 | 0 | 1 | – |
| 3 Hardened | 22 | 22 | 0 | 0 | 0 | 0 |

Every "kept" tap names `Star Citizen {CryENGINE}` as the active window. Two fingers at once: yes. Activation requests seen: mouse 0, touch 426.

| # | Criterion | Mode 2 | Mode 3 |
|---|---|---|---|
| C1 | All taps counted | yes (21) | yes (22) |
| C2 | Focus stays with Star Citizen | 20 of 21, see below | 22 of 22 |
| C3 | Held key keeps working, mouse control works at once afterwards | yes: the rolling was not interrupted (Martin) | yes: the rolling was not interrupted (Martin) |
| C4 | Hold of about 3 s, three times | 3.0, 3.1 and 2.2 s, no focus event | 3.2, 3.6 and 3.2 s, no focus event |
| C5 | Two fingers at once | – | yes |
| C6 | Nothing odd in the game | nothing reported | nothing reported |

Control, mode 1: every valid tap took the focus. Martin: the ship stops rolling, the game has to be clicked with the mouse again, and something odd is visible.

Findings:

- **Passed.** A non-activating Tauri window takes real touch input in flight and leaves the focus with the game.
- The one tap that took the focus in mode 2 is again the first tap after the run-time switch from mode 1 (20:25:04.194), now seen in all three runs that switched. The start option that avoids the switch was not used in this run; with the mouse it gave 10 of 10 on 2026-12-19.
- Touch differs from the mouse in one point: the activation request for touch (`WM_POINTERACTIVATE`) does reach the window procedure of the panel (426 requests seen, against 0 for mouse clicks). So in mode 3 the refusal (`PA_NOACTIVATE`) is really in effect for touch. In mode 2 the default answer was given and the focus stayed with the game as well.
- The hand-back of mode 3 never had to act (0).
- Martin: modes 2 and 3 were good; mode 3 felt the safest. The numbers do not show a difference between the two apart from the first tap after the switch.
- Not covered: the very first tap after starting the panel non-activating (`start-no-focus.cmd`) with touch, and the SC GlassOrb app itself, whose panel is created this way.

### Conclusion

- The panel window of the app is a Tauri 2 window created with `focusable(false)` and never switched while it runs. The app already does this.
- The fallback of the concept (drive the screen from a separate device over the network) is not needed.
- Decided by Martin on 2026-12-22: the app also takes over the extra protection of mode 3 (refuse touch and mouse activation, hand the focus back if it is lost) as a safety net, in version 0.1.0. It lives in `apps/desktop/src/focus_guard.rs`. Rejected: keep it as an idea for later, or leave it out.
- Confirmed in the app on 2026-12-22: Martin tried the development build `0690f34`, which has this protection, with touch in flight. His answer to whether the ship keeps rolling during the taps and the tiles switch as usual: "ja funktioniert einwandfre[i]". This was a check by eye, without a report file.

### Interim conclusion for the app (2026-12-19)

Kept for the record; superseded by the conclusion above.

- For mouse clicks, a Tauri 2 window with `focusable: false` keeps the focus in the other program. No extra Windows code was needed.
- The panel window should be created non-activating from the start, not switched at run time.
- The decision for the concept (section 3.4) is made after run B with the touchscreen.
