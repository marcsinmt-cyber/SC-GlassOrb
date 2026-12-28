# Alerts and Feedback – Concept

| | |
|---|---|
| **Ideas** | I-001 (alert with a suggested action), I-019 (a tone per event), I-020 (spoken warnings), I-021 (levels for sound), I-022 (what the data can tell) |
| **Status** | **Draft for review** (2026-12-28). The strip and the settings list exist in the UI code and are fed by sample data only. The rules, the sounds in the app and the new actions follow after Martin's approval. |
| **Asked for by** | Martin, 2026-12-28: "Wir können beginnen an den automatischen Rückmeldungen und Warnungen zu arbeiten" |
| **Basis** | Decision D3 (alert plus one tap), decision U4 (alert only when needed, between the lamp groups), SDK `sc-5.0.4`, the recorded flights of 2026-12-20 (Constellation, 18 min) and 2026-12-22 (Galaxy) |
| **Previews** | Interactive page (private, linked in the project), stills in the project files `previews/alerts/` |

## 1. Goal and limits

The app tells the player what matters while the eyes are on the game: a warning before something goes wrong, a short confirmation when something worked. It must stay rare enough to be trusted.

- **An alert never sends anything** (Developer Terms §4: a display may update in response to telemetry, "that update must never trigger a gameplay action"). It shows, sounds and offers at most one action. Only the player's tap sends it, through the same action gateway as every tile.
- **No countermeasure button.** The action list of the API has none (idea I-018). The missile warning says what to do, the player presses the key.
- **Suggestions set a state, they never toggle.** `v_deploy_landing_system` instead of the gear toggle, for example: a tap that comes a second late cannot switch the wrong way. No suggestion where the state is unknown (the helmet, for example).
- Tones are our own synthesis, the voice is a free model. Nothing comes from the game.

## 2. Three levels

| Level | Look | Sound | Meaning |
|---|---|---|---|
| Critical | Red strip, the edge of the panel pulses once a second | A tone of its own per rule, then speech | Act now |
| Caution | Amber strip | One chime for all | Look at it |
| Feedback | Nothing extra, the panel shows the new state anyway | One soft tone, two of them spoken | It worked |

The strip opens in the lamp row (decision U4): five lamps on each side, between them the title, the values behind it, the suggested action and DISMISS. With several alerts the worst one shows and `+1` counts the others. On the On foot page, which has no lamps, the strip takes the whole width.

## 3. The rules

A condition must hold for the given time before its alert starts. "Again" is the pause before the same rule may speak up a second time.

### Critical

| Rule | Starts when | Speech | Suggested action |
|---|---|---|---|
| PULL UP | In flight, not in a quantum jump: the braking needed to stop above the ground is over 8 m/s², or the ground is less than 2.5 s away at more than 10 m/s down; 0.3 s | "Pull up! Pull up!" | – |
| MISSILE | MISL lamp is MAJOR; 0.1 s | "Missile! Countermeasures!" | – (not in the API) |
| SHIELDS | Hits while the shields are off; 0.2 s. Or below 25 % in SCM, once they had been full | "Shields offline!" / "Shields critical!" | NAV mode: SCM MODE. Switched off: SHIELDS ON. Else none |
| HULL | Ship health below 20 %; 1 s | "Hull critical! Eject! Eject!" | EJECT, hold 2 s |
| JUMP INTERRUPTED | The quantum state leaves TRAVELING well before the arrival | "Quantum jump interrupted." | SCM MODE |
| VITALS | Health or blood oxygen below 25 %; 1 s | "Oxygen low." / "Health low." | – |

### Caution

| Rule | Starts when | Suggested action |
|---|---|---|
| SINK RATE | Early stage of PULL UP: braking over 4 m/s², or the ground less than 6 s away at more than 15 m/s down, gear not down; again after 10 s | – |
| PROXIMITY | PROX lamp MAJOR over 50 m/s, gear not down, 60 s after the last hit; 0.5 s; again after 30 s | PROX ASSIST ON |
| LANDING GEAR | Up: below 60 m, slower than 30 m/s, not climbing, 30 s after take-off; 2 s. Down: faster than 120 m/s; 2 s | GEAR DOWN / GEAR UP |
| UNDER FIRE | HIT lamp MAJOR with shields on, once per fight (again after 60 s without a hit); hull damage | – |
| SYSTEM FAULT | PWR, THR, COOL or WPN lamp MAJOR for 2 s, power on, not in a jump | – |
| LOW FUEL | Hydrogen or quantum fuel below 20 % with the engines powered; 2 s | – |

### Feedback

| Rule | Heard when | Default |
|---|---|---|
| GEAR | The gear is down, or up | Voice |
| QUANTUM READY | The drive is calibrated, ENGAGE is possible | Voice |
| ARRIVAL | The jump is over | Tone |
| SHIELDS UP | Back at 100 % after they were below 50 % | Tone |
| ARMISTICE ZONE | Entered or left | Tone |
| CRIMESTAT | Changed | Tone |

## 4. So that it does not nag

- An alert that is dismissed stays silent until its cause was gone once.
- One voice at a time. A critical alert interrupts everything else, feedback never waits in a queue: what is a few seconds old is dropped.
- A critical alert repeats only while the danger lasts. Everything else sounds once.
- When the data goes stale all alerts close: nothing is known then.

## 5. Replayed on the recordings

| Recording | Alerts | Spoken | Remarks |
|---|---|---|---|
| Constellation, 18 min, low flight, landings, one fight | 13 (2 critical, 11 caution) | 2 | PULL UP at 3:58: 24 m above the ground, 14 m/s down. MISSILE at 11:39: the first decoy left 7.4 s after the lamp. LANDING GEAR at 4:30: about 10 s of hovering at 36 m with the gear up. Plus 15 times feedback |
| Galaxy, 98 s, under fire | 2 (1 critical, 1 caution) | 1 | SHIELDS OFFLINE: the shields had been switched off while taking hits |
| Galaxy, two recordings on the ground | 0 | 0 | |

What the raw lamps would have done, and why the filters are there:

- **PROX** turns red in normal low flight and at every landing (11 times in the Constellation flight).
- **THR** is MAJOR during every quantum jump. **SHLD** and **WPN** are MAJOR for a moment when they power up.
- **RADR** stayed red for more than 5 minutes in the fight. Its meaning is unknown, so there is no rule for it.
- **HIT** flashed 13 times in one fight.
- Fuel reads 0 with the engines off and for one frame after sitting down.

**Not confirmed by data:** the health at which a ship is lost (lowest recorded value 97 %), an interrupted jump and low vitals. These rules follow the API documentation and need Martin's test in the game.

## 6. Settings

SETUP › PANEL DISPLAY gets two keys. **SOUND** switches all sounds on or off. **ALERTS** opens the list: three groups (CRITICAL, CAUTION, FEEDBACK), one line per rule with its output and a key that plays it, and the volume.

| Output | Strip | Tone | Speech |
|---|---|---|---|
| VOICE | yes | yes | yes |
| TONE | yes | yes | – |
| SHOW | yes | – | – |
| OFF | – | – | – |

Feedback has no strip, so its outputs are VOICE, TONE and OFF.

## 7. Sound

- **Finished files** instead of the speech of the operating system: the same voice on the PC and on every tablet, no delay, no network. About 200 KB per voice.
- **Generator:** `design/alerts/make_sounds.py`. Tones are synthesised, phrases are spoken by Kokoro-82M (model and voices Apache 2.0; the app does not ship the model). The licence goes into the app's list.
- **Proposed voices:** Emma (female, British), Heart (female, American), George (male, British), Michael (male, American). Martin chooses.
- **Where it plays:** on the PC. A tablet stays silent unless the panel on the PC is hidden, otherwise two devices speak at once. Every device can be switched by itself.
- **To solve:** WebView2 allows sound without a click only with its autoplay switch. Safari allows it after the START tap that the tablet page already has.

## 8. Where it lives

- `crates/hub-core`: the alert engine reads the state store and returns alerts and sounds. It gets no handle to the action gateway, and a test proves that a matching rule sends nothing. The recordings run as tests on the developer's machine only, they hold player data and stay out of the repository.
- New controls in the gateway: gear down, gear up, shields on (set actions), eject (needs the 2 s hold).
- `ui/`: `lib/alerts.ts` (types and rule list), `panel/AlertStrip.svelte`, the ALERTS list in `panel/SetupPage.svelte`.
- The demo flight gets scenes with alerts, so they can be tried without the game.

## 9. Later

- **Rule editor** on the panel (drawn in the mockups of 2026-12-19): own conditions from any data point.
- Pages opened by an alert, screens for downed and respawn, alerts that depend on the crew role.
- More rules once there is data for them: boost empty, one weak shield side, temperature and radiation on foot, contract time running out, server trouble.
