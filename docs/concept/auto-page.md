# Auto Page – Concept

| | |
|---|---|
| **Idea** | I-005, automatic page switching by situation |
| **Status** | **Done** (2026-12-26, pull request 29). Martin approved the preview ("ja") and decided A1 and A2 by card (section 7). The in-game test of the page changes at take-off, landing and a quantum jump passed. Not reported from the game yet: mining, salvage, EVA, gunner seats and ground vehicles. |
| **Asked for by** | Martin, 2026-12-26: work out the concept for switching the pages automatically |
| **Basis** | [ui-concept.md](ui-concept.md) sections 5 and 8, [research/telemetry-api-stardeck.md](../research/telemetry-api-stardeck.md), SDK `sc-5.0.4`, the recorded flight of 2026-12-20 (RSI Constellation Mk V, 18 min) |
| **Previews** | Project files `previews/auto-page/` (1 to 3 drawn with the real panel code, 4 computed from the recording) |

## 1. Goal and limits

The panel opens the page that fits what the player is doing, so nobody has to reach for a tab during an approach or a jump. The tabs stay and always win.

- Auto page **only changes what is shown**. It never sends an action to the game, so it is within the Developer Terms (§4: telemetry must not trigger a gameplay action).
- It can be switched off, as a whole and per situation.
- A page change must never make a finger hit the wrong tile (section 4).

## 2. Which situation opens which page

The first line that is true wins.

| # | Situation | Read from the telemetry | Page |
|---|---|---|---|
| 1 | Not in a ship seat: walking, EVA, getting up or sitting down | no `vehicle` data and no crew role | On foot |
| 2 | Quantum jump | quantum state ALIGNING or TRAVELING | Quantum |
| 3 | Mining mode | seat with a crew role, operator mode MINING | Mining |
| 4 | Salvage mode | seat with a crew role, operator mode SALVAGE | Salvage |
| 5 | Landing gear down, on the ground included | spaceship, gear DEPLOYING or DEPLOYED; for a ship without gear data: `is_landed` | Landing |
| 6 | Preparing a jump | NAV mode and calibration above 0 (decision A1) | Quantum |
| 7 | Everything else in a ship | – | Flight |

A gunner's or crew seat may come without vehicle data (not in a recording yet). It still counts as a seat of the ship, so mining or salvage from there opens its page.

Reasons:

- **Gear before calibration (5 before 6):** on the pad with a route set, ATC and doors matter first. Once the gear is up, the Quantum page follows.
- **Landing also covers the time on the ground:** ATC request, doors and door lock are needed there before take-off as well.
- **No "approach" trigger from height and speed.** The recording has low passes at 50 to 70 m and over 110 m/s that are no landings. Lowering the gear is a clear decision by the pilot. For an earlier ATC request the player taps LANDING.
- **Combat needs no line of its own.** Switching to SCM or to the guns leads to Flight, where the DEFENCE panel is. The HIT and MISL lamps are on every ship page. Page changes by an alert come with the alert rules (I-001).
- **Scanning, missile and refuel modes** have no page and show Flight.
- **Ground vehicles** never show Landing through line 5, because they are always on the ground.

### Trap found in the recording

While the player gets up from the pilot seat (5.6 s) and sits down again (5.3 s), the game reports the operator mode **MINING**, in a Constellation that cannot mine. A rule that only looks at the mode would flash the Mining page every time. Hence the crew role in lines 3 and 4: it is not set during these seconds.

## 3. Timing

| Rule | Value | Why |
|---|---|---|
| A new situation must hold before the page changes | 1 s | Cycling through the seat modes passes unwanted ones for 0.4 to 1.5 s in the recording; 1 s filters most of them without feeling slow |
| Quantum page after a jump or a broken calibration, while still in NAV | stays 5 s | Between two legs the calibration drops to 0 for a few seconds; without the wait the page jumps to Flight and back |
| Leaving NAV for SCM | 1 s, no extra wait | It is a decision by the pilot, often because of a fight |
| Data stale, game not connected, loading screen, main menu | page stays | Nothing is known; the stream also pauses 1 to 2 s after a jump |

Replayed on the recorded flight (preview 4), depending on when the Quantum page opens:

| Quantum page opens | Page changes in 18 min | Shortest stay on a page | Time on Quantum |
|---|---|---|---|
| when the calibration starts | 11 | 9.5 s | 155 s |
| with NAV mode | 11 | 10.1 s | 303 s |
| only during the jump | 14 | 4.0 s | 92 s |
| for comparison: calibration, no waiting times at all | 21 | 0.7 s | |

The built rules give the same 11 changes on this recording, to the second. This is one flight. Mining, salvage, EVA, gunner seats and ground vehicles are in no recording yet.

## 4. Protection against wrong taps

One tap sends one action, and the same spot holds different tiles on different pages (top left is LANDING GEAR on Flight, NAV MODE on Quantum). Therefore:

1. No page change while a finger is on the panel, nor in the 1.5 s after it. The change follows afterwards if the situation still holds.
2. For 0.4 s after an automatic change the page's tiles take no taps; they fade in during that time.
3. No change while SETUP is open. The page underneath is right when SETUP closes.

LANDING GEAR is in the same place on Flight and Landing, so the most common change keeps the used tile under the finger.

## 5. Operation

**AUTO key** in the top bar, left of the tabs, on every page (preview 2). The tabs stay centred and do not move (bug B-005). With all top bar values on, everything still fits; the ship's name is cut about 70 px earlier.

| State | Looks | Means | A tap on AUTO |
|---|---|---|---|
| ON | accent colour | the page follows the game | switches it off |
| HOLD | amber; the tab AUTO would open is outlined in amber too | the player tapped another tab | goes to that page, back to ON |
| OFF | dashed, dim | tabs only, as today | switches it on |

HOLD ends when the situation changes (decision A2). Tapping the tab that AUTO wants also returns to ON.

**SETUP page** (preview 3): the key AUTO PAGE under PANEL DISPLAY opens the left half of the page like the theme picker, with one switch per situation. A situation that is off is skipped, and the next line of the table counts. To make room, ALWAYS ON TOP becomes a half-width key. All situations and AUTO itself are on by default.

## 6. How it is built

- **`hub-core`** (`situation.rs`): reads the situations of a frame in the order of section 2 and applies the waiting times to each line by itself. The result, `situations`, goes to the UI with the panel state. Tests in `tests/situation.rs`: made-up frames for each line and for the traps above, the demo flight, and a real recording when `GLASSORB_CAPTURE` names one.
- **UI** (`ui/src/lib/autoPage.ts`, `App.svelte`): picks the page from the situations, the switches, HOLD and the finger protection. Every device decides for itself, so a tablet can later stay on Mining while the main panel follows the game. A finger whose end the system never reports blocks the change for 5 s at most.
- **Settings:** `autoPage` (on / off) and `autoPageOff`, the situations switched off; both also in the settings window. Unknown names of a newer version are ignored, as with the top bar values.
- **Simulator:** the demo flight shows Landing, On foot, Flight and Quantum in turn, so the switching can be tried without the game.

To check in the game before the merge: take-off and landing, a jump with two legs, a fight right after NAV, mining and salvage mode, a gunner or co-pilot seat, EVA, a ground vehicle, and whether the calibration starts when the player only looks at a marker in NAV.

## 7. Decisions

| ID | Question | Options | Decision (Martin, 2026-12-26, by card) |
|---|---|---|---|
| A1 | When does the Quantum page open? | from the start of the calibration · the whole time in NAV · only during the jump | **From the calibration on** (as recommended): ENGAGE is large and in reach when it is needed, and flying in NAV without a jump stays on Flight |
| A2 | How long does a page stay that the player tapped? | until the situation changes · back after 30 s · until AUTO is tapped | **Until the situation changes** (as recommended): no page change without a reason in the game. CIG's own StarDeck plugin has the same three choices and the same default |

Defaults without a card, open to change: gear down as the landing trigger, the times in sections 3 and 4, on by default, part of 0.1.0 like the other additions of the last days.
