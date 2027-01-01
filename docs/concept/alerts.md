# Alerts and Feedback – Concept

| | |
|---|---|
| **Ideas** | I-001 (alert with a suggested action), I-019 (a tone per event), I-020 (spoken warnings), I-021 (levels for sound), I-022 (what the data can tell), I-046 (rule editor), I-053 (several voices, three deliveries) |
| **Status** | **Built and on main** (2026-12-28, pull requests 35 and 36, merged by Martin after his test). Open: a real interdiction. Martin's decisions the same day: the proposed rules plus the rule editor; tones in the manner of a fighter jet; the voice Nova; COLLISION ALERT instead of PULL UP, with COLLISION WARNING as its early stage; INTERDICTION instead of JUMP INTERRUPTED; no warning about the landing gear; hits in three colours only |
| **Asked for by** | Martin, 2026-12-28: "Wir können beginnen an den automatischen Rückmeldungen und Warnungen zu arbeiten" |
| **Basis** | Decision D3 (alert plus one tap), decision U4 (alert only when needed, between the lamp groups), SDK `sc-5.0.4`, the recorded flights of 2026-12-20 (Constellation, 18 min) and 2026-12-22 (Galaxy) |
| **Previews** | Interactive page (private, linked in the project), stills in the project files `previews/alerts/` |

## 1. Goal and limits

The app tells the player what matters while the eyes are on the game: a warning before something goes wrong, a short confirmation when something worked. It must stay rare enough to be trusted.

- **An alert never sends anything** (Developer Terms §4: a display may update in response to telemetry, "that update must never trigger a gameplay action"). It shows, sounds and offers at most one action. Only the player's tap sends it, through the same action gateway as every tile.
- **No countermeasure button.** The action list of the API has none (idea I-018). The missile warning says what to do, the player presses the key.
- **Suggestions set a state, they never toggle.** `v_deploy_landing_system` instead of the gear toggle, for example: a tap that comes a second late cannot switch the wrong way. No suggestion where the state is unknown (the helmet, for example).
- Tones are our own synthesis, the voice is a free model. Nothing comes from the game.

## 2. Three levels, and hits

| Level | Look | Sound | Meaning |
|---|---|---|---|
| Critical | Red strip, the edge of the panel pulses once a second | A tone of its own per rule, then speech: urgent, loud, called twice | Act now |
| Caution | Amber strip, folds away after 30 s | One chime for all, then speech: firm, between calm and urgent | Look at it |
| Feedback | Nothing extra, the panel shows the new state anyway | One soft tone, two of them spoken: calm | It worked |

The strip opens in the lamp row (decision U4): five lamps on each side, between them the title, the values behind it, the suggested action and DISMISS. With several alerts the worst one shows and `+1` counts the others. The worst is HULL CRITICAL, before everything else, so that EJECT is always in reach (B-016). There EJECT blinks and goes at the first tap (Martin, 2027-01-01: "In dieser Situation sollte dieser blinken und bei Klick unmittelbar den Eject ausführen"). Against an accident the tap must begin on the key, at least 0.4 s after it appeared, and DISMISS keeps its distance. A rule of the player that suggests EJECT still asks for the 2 s hold. On the On foot page, which has no lamps, the strip takes the whole width. DISMISS closes the alert on every device.

**Hits show in three colours and no other** (Martin, 2026-12-28), the same in every theme:

| Colour | Meaning | In the ship drawing |
|---|---|---|
| Blue `#3fa9ff` | The shields took the hit | The face that lost charge lights up |
| Yellow `#ffd21f` | The shields are down | The whole ring blinks |
| Red `#ff3b30` | The hull lost health | The ship itself lights up |

Each hit is one short flash of the panel's edge (0.4 s, never more than two and a half in a second). The HIT lamp and the strips about hits and shields have the same colour. Shield faces at 0 % are yellow, not red: red is for the hull.

## 3. The rules

A condition must hold for the given time before its alert starts. "Again" is the pause before the same rule may speak up a second time.

### Critical

| Rule | Starts when | Speech | Suggested action |
|---|---|---|---|
| HULL | Ship health below 20 %; 1 s | "Hull critical! Eject! Eject!" | EJECT, blinks and goes at the first tap |
| COLLISION ALERT, over ground | In flight, faster than 25 m/s, not in a quantum jump: the braking needed to stop above the ground is over 8 m/s², or the ground is less than 2.5 s away at more than 10 m/s down; 0.3 s. With the gear down only the braking counts, from 16 m/s² | "Collision alert! Collision alert!" | – |
| COLLISION ALERT, in space | No radar altitude, faster than 50 m/s, gear not down, and the PROX lamp turned red within the last 8 s while the RADR lamp is not red | the same | – (no time for a tap, only turning away helps; Martin, 2026-12-29) |
| MISSILE | MISL lamp is MAJOR; 0.1 s | "Missile! Missile! Countermeasures!" | – (not in the API) |
| SHIELDS | Hits while the shields are switched off; 0.2 s. Down, or below 25 %, in SCM, once they had been full. Shields that load again after they were down are no alert | "Shields down! Shields down!" / "Shield low! Shield low!" | NAV mode: SCM MODE. Switched off: SHIELDS ON. Else none |
| INTERDICTION | The quantum state leaves TRAVELING with more than 4 s and 1,000 km left while the ship is still in NAV mode. A jump the player ends must not warn (Martin): that is a change to SCM mode, which the data shows before the jump ends | "Interdiction! Interdiction!" | SCM MODE |
| VITALS | Health or blood oxygen below 25 %; 1 s | "Oxygen low! Oxygen low!" / "Health critical! Health critical!" | – |

### Caution

| Rule | Starts when | Suggested action |
|---|---|---|
| COLLISION WARNING, over ground | Early stage of COLLISION ALERT: faster than 25 m/s, braking over 4 m/s², or the ground less than 6 s away at more than 15 m/s down, gear not down; again after 10 s | – |
| COLLISION WARNING, in space | Early stage of COLLISION ALERT: PROX lamp MINOR over 50 m/s, gear not down, RADR lamp not red, 60 s after the last hit; 0.2 s; again after 10 s | – (no time for a tap, only turning away helps; Martin, 2026-12-29) |
| PROXIMITY, near a planet only | PROX lamp MAJOR over 50 m/s, gear not down, 60 s after the last hit; 0.5 s; again after 30 s | PROX ASSIST ON |
| UNDER FIRE | HIT lamp MAJOR with shields on, once per fight (again after 60 s without a hit); hull damage. OFF also switches the flashes of the hits off | – |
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

The engine of the app, run over Martin's recordings (`GLASSORB_CAPTURE=<file> cargo test -p glassorb-hub-core --test alerts a_real -- --nocapture`):

| Recording | Alerts | Urgent calls | Remarks |
|---|---|---|---|
| Constellation, 18 min, low flight, landings, one fight | 11 (2 critical, 9 caution) | 3 | COLLISION ALERT at 3:58: 24 m above the ground, 1.7 s left. MISSILE at 11:39, called twice: the first decoy left 7.4 s after the lamp. 12 hits, all on the shields |
| Galaxy, 98 s, under fire | 2 (1 critical, 1 caution) | 1 | SHIELDS OFFLINE: the shields had been switched off while taking hits. 7 hits, 6 of them on the hull |
| Galaxy, two recordings on the ground | 0 | 0 | |
| Galaxy, 146 s in space, five fast passes at a large object (2026-12-28, made for this) | 8 (3 critical, 5 caution) | 4 | COLLISION WARNING in all five passes, COLLISION ALERT in the three in which the lamp turned red. Nothing in between, also not in hard turns. The lamp turns yellow 2.0 to 2.4 s before it turns red, at 90 to 108 m/s; Martin turned away between 1 s after yellow and 0.6 s after red |
| Galaxy, 41 s, two quantum jumps ended by hand (2026-12-28, made for this) | 0 | 0 | Both ended by a change to SCM mode, 0.04 s and 0.19 s before the quantum state changed, with 133 s and 147 s left. Engines off for 5.6 s during the second jump did not end it. In the 18 minute flight every jump that arrived kept its mode in that moment |
| Galaxy, 23 s in a hangar in Levski, four hops down to the pad with the gear down (2026-12-28) | 0 | 0 | Reported by Martin as a false alarm: the first test build called COLLISION ALERT in all four. He came down from 23 m at up to 20 m/s, braked with 15 m/s² and touched the pad at up to 11 m/s without damage. The alert over ground therefore needs 25 m/s now. The one in the Constellation flight came at 100 m/s and stays |

What the raw lamps would have done, and why the filters are there:

- **PROX** turns red in normal low flight and at every landing (11 times in the Constellation flight). In the fight in space it turned red together with RADR and stayed so for 6 minutes, even while the ship stood still. So in space only the change to red counts, and only while RADR is not red.
- **THR** is MAJOR during every quantum jump. **SHLD** and **WPN** are MAJOR for a moment when they power up.
- **RADR** stayed red for more than 5 minutes in the fight. Its meaning is unknown, so there is no rule for it.
- **HIT** flashes for 1 to 5 s per hit. Each further loss of a shield face meanwhile counts as another hit. Shields that empty without the lamp were switched off (NAV mode). The hull loses steps of about 0.4 %, also without the lamp.
- Fuel reads 0 with the engines off and for one frame after sitting down.

**Known limit of HULL:** a ship can be lost long before its health reaches 0 %, when a critical component such as the power plant is destroyed first. In a recorded fight a Super Hornet blew up at 55 % (2026-12-29, B-014). The game reports one health value for the whole ship and nothing about single components, and the PWR lamp stayed normal until the loss. So HULL CRITICAL is no promise that there is always time to eject.

**Not confirmed by data:** the rule HULL itself (lowest recorded value 55 %), an interdiction and low vitals. These rules follow the API documentation and need a test in the game. The interdiction needs a second player with a snare: if the game itself puts the ship into SCM mode before it ends the jump, the rule stays silent and has to change.

## 6. Settings

SETUP › PANEL DISPLAY gets two keys. **SOUND** switches all sounds on or off. **ALERTS** opens the list: three groups (CRITICAL, CAUTION, FEEDBACK), one line per rule with its output, a key that plays it and a key that opens it in the editor. A fourth list, OWN, has the player's own rules. **VOICE** has the voices, the volume and three keys that let the chosen voice speak: CALM (feedback), FIRM (caution) and URGENT (critical). A tap on a voice takes it at once. A tablet speaks with the voice chosen on the PC.

| Output | Strip | Tone | Speech |
|---|---|---|---|
| VOICE | yes | yes | yes |
| TONE | yes | yes | – |
| SHOW | yes | – | – |
| OFF | – | – | – |

Feedback has no strip, so its outputs are VOICE, TONE and OFF.

## 7. Sound

- **Finished files** instead of the speech of the operating system: the same voice on the PC and on every tablet, no delay, no network. About 500 files and 4 MB per voice, for the built-in rules and everything a rule of the player can say in all three levels.
- **Generator:** `design/alerts/make_sounds.py`. The tones are synthesised (`tones.py`): hard square pulses as through a headset, no glides, no melodies. The phrases are spoken by Kokoro-82M (model and voices Apache 2.0; the app does not ship the model), in the voices Martin chose out of seven on 2027-01-01: Nova (`af_nova`, as delivered), Heart (`af_heart`) and Michael (`am_michael`).
- **Two ship's computers** (`computers.py`), chosen by Martin on 2027-01-01 after three robot variants did not convince him: **Dave**, soft, even and close to the microphone, in the manner of HAL 9000, and **Mother**, cool and slow with the echo of a corridor, in the manner of the ship's computer in "Alien". Both are mixes of free Kokoro voices. They copy no real speaker, and no film sound was used. They become firmer and louder with the level, but never lose their calm.
- **Three deliveries** (Martin, 2027-01-01: "Feedback (ruhig), Warnung (energischer) und Alarm"): `calm` as spoken, `firm` a little higher, livelier and louder, `urgent` clearly higher, pressed and loudest. A man's voice has pitch limits of its own. No delivery copies a real speaker.
- **Turns:** the core decides what is heard and when, `ui/src/lib/sounds.ts` only plays. Every sound has a number, so each device plays it once. A critical one interrupts.
- **Where it plays:** on the PC while its panel shows. A tablet stays silent unless the panel on the PC is hidden, otherwise two devices speak at once. Every tablet can choose for itself (SETUP › ALERTS there).
- **Permission:** WebView2 plays without a click because the app framework starts it that way (`--autoplay-policy=no-user-gesture-required`). A tablet is unlocked by the START tap.

## 8. Where it lives

- `crates/hub-core/src/alerts.rs`: the engine. It reads the state of every frame and names the open alerts, the sound and the hit. It has no handle to the action gateway. `own_rules.rs`: the player's rules. `tests/alerts.rs`: every rule, frame by frame. The recordings run on the developer's machine only, they hold player data and stay out of the repository.
- New controls in the gateway: gear down, gear up, shields on (set actions), eject (needs the 2 s hold, except on the strip HULL CRITICAL).
- `ui/src/lib`: `alertRules.json` (the built-in rules, their words and limits), `voices.ts` (the voices to choose from), `ruleFields.json` (the values a rule can look at) and `phrases.json` are read by the panel, the core and the sound generator. `suggestions.ts` has the actions a rule can offer.
- `ui/src/panel`: `AlertStrip.svelte`, `RuleEditor.svelte`, the lists in `SetupPage.svelte`.
- The demo flight has a short fight with all three kinds of hits.

## 9. The rule editor

Opened from SETUP › ALERTS, all by touch. A rule has one to three conditions out of 58 values (all must be true), a time they must hold, a pause before it speaks up again, a level, an output, one of six tones, a name of up to 22 characters and, if wanted, one suggested action out of 16. What is said follows from the first condition. Values the game does not send never make a rule true. Up to 24 rules, stored in the settings file. The built-in rules open in the same editor: their trigger is fixed, their limits and their output can be changed, RESET takes the delivered values back.

## 10. Later

- Pages opened by an alert, screens for downed and respawn, alerts that depend on the crew role.
- More built-in rules once there is data for them: boost empty, one weak shield side, temperature and radiation on foot, contract time running out, server trouble. All of these can be made with the editor.
