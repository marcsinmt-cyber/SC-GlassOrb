# Idea list

Ideas for the app, collected over time. An idea is not a commitment; it moves into a version only with Martin's approval.

**Status values:** `new` · `needs clarification` · `planned (version)` · `done (version)` · `rejected`

| ID | Date | Idea | Source | Status | Notes |
|---|---|---|---|---|---|
| I-001 | 2026-12-19 | Alert with a suggested action that the player confirms with one tap | Technical concept, D3 | planned (version open) | Compliant form of "automatic reactions"; chosen by Martin in decision D3 on 2026-12-19 |
| I-002 | 2026-12-19 | Player-started sequences (one tap sends several actions) | Technical concept, 6.2 | needs clarification | Licence §4 "prohibited macros" – ask CIG first |
| I-003 | 2026-12-19 | Optional HTTPS mode for tablets (encrypted, screen stays awake) | Technical concept, 5.3 | planned (version open) | Martin chose "pairing now, HTTPS later" in decision D4 on 2026-12-19 |
| I-004 | 2026-12-19 | Native tablet shells (iPadOS, Android) around the same UI | Technical concept, 3.5 | new | Only if browser limits become annoying |
| I-005 | 2026-12-19 | Automatic page switching by situation (flight, mining, salvage, scanning, on foot) | StarDeck profiles | new | Display update, allowed by the licence |
| I-006 | 2026-12-19 | Automatic theme per ship manufacturer with manual override | Project goal | new | Uses the `manufacturer` telemetry field; own artwork only |
| I-007 | 2026-12-19 | Session recorder for capture files (development and bug reports) | Technical concept, 8 | new | Captures contain player data, keep private |
| I-008 | 2026-12-19 | In-app updater from GitHub Releases | Technical concept, P5 | new | Later versions |
| I-009 | 2026-12-19 | Share layouts and alert rules as files between players | Technical concept | new | Files only, no online service (licence §5) |
| I-010 | 2026-12-19 | Force-feedback data once CIG fills the `force_feedback` frame | Research, section 4 | new | Not filled in 5.0 |
| I-011 | 2026-12-19 | Suggested action highlights the matching control tile instead of (or in addition to) a banner | UI mockups, layout C | new | Keeps the action where the player expects it; decide with layout choice U1 |
| I-012 | 2026-12-19 | Each MFD panel remembers its own page per situation (e.g. left panel shows mining data while mining) | UI mockups, layout B | new | Only relevant if layout B is chosen |
| I-013 | 2026-12-19 | Player-adjustable UI scale (button and text size) per device | UI concept, size rules | drawn as a setting | 12.3-inch panel has 167 ppi; other screens differ |
| I-014 | 2026-12-19 | Night / low-brightness mode for dark rooms | UI concept | drawn as a setting | Dims fills, keeps warning colours |
| I-015 | 2026-12-19 | Annunciator lamps as two vertical columns at the left and right screen edge, as on the in-game MFDs (PWR WPN THR SHLD COOL / QTM RADR PROX HIT MISL plus state flags CPLD ESP LOCK / VTOL GEAR GSAF) | Martin's cockpit screenshots | partly drawn | Alternative to the bottom lamp strip of layout A. Since decision U4 the lamps already split into two groups of five at the edges while an alert is shown; vertical columns and the state flags are still open |
| I-016 | 2026-12-19 | Use the in-game short names on lamps and flags (QTM, GSAF, CPLD) instead of the API names (QDRV) | Martin's cockpit screenshots | drawn as a setting | Per manufacturer theme; text only |
| I-017 | 2026-12-19 | Bottom page bar with previous/next arrows and the page title, as on the in-game MFDs, in addition to the page tabs | Martin's cockpit screenshots | new | Swipe or arrow to change page |
| I-018 | 2026-12-19 | Launch buttons for decoy and noise in the SCM defence panel | Martin's canvas note | blocked by API | The 5.0 action list has no countermeasure action (combat excluded); counts are shown read-only. Re-check with every SDK release |
| I-019 | 2026-12-19 | Acoustic warnings: a distinct tone per event or lamp, so warnings can be told apart by ear without looking | Martin, voice chat moved into the project ("Akustische Gefahrenwarnungen für Glasorb", the app is named SC GlassOrb) | new | First test case: the collision warning, because it already exists as the PROX lamp. The rule editor has the hook "also signal with: sound"; choosing the tone per rule is not drawn yet |
| I-020 | 2026-12-19 | Voice assistant: spoken warnings for dangers together with a spoken suggestion, as in aircraft (e.g. "pull up" near the ground, "missile lock" with the call to drop countermeasures) | Martin, same chat | new | Speech only warns and suggests, it never sends an action (licence §4). Radar altitude, vertical speed and the MISL lamp are in the telemetry. Dropping decoys or noise stays a key press in the game (see I-018). Own recordings or synthetic voice only, no sounds taken from the game or from real aircraft systems (Claude's note) |
| I-021 | 2026-12-19 | Warning levels for sound: a quiet tone for hints, speech only for the few critical events, so the player keeps listening | Claude's suggestion in the same chat, Martin agreed | new | Guideline for I-019 and I-020. Fits the rule severity minor / major |
| I-022 | 2026-12-19 | Brainstorm which dangers and events can be derived from the telemetry and how to interpret them | Martin, same chat | new | Martin: do this once a base version exists and ideas come from using it |
| I-023 | 2026-12-19 | Shield overview shows the actual ship model (top view) instead of the generic ship shape, in greybox quality only | Martin, project chat; reference: `Ship Designs/RSI Roberts Space Industry Ships.png` (community fleet chart, top views of RSI ships; Martin: the graphics are third-party re-modelled versions, source hangar.link) | new | Not drawn yet (Martin: for later). The reference graphics belong to that third party, so they stay a reference only. Own simplified drawings per ship, no game renders, no extracted models and no copy of the chart (licence: no game artwork). Picked by the ship name from the telemetry, generic shape as fallback for ships without a drawing. Start with the RSI ships of the reference |
| I-024 | 2026-12-20 | Show the peak G-force of the last seconds beside the current value | App skeleton, recorded flight | new | The value changes too fast to read in a turn |
| I-025 | 2026-12-20 | Remember a free panel position and size, for screens that are not 1920 × 720 | App skeleton | new | The development build centres the panel on the chosen screen |
| I-026 | 2026-12-20 | Strict content security policy for the app windows | App skeleton | new | Switched off for now, as in the tested spikes, because the UI uses inline styles; do before the app is shared |
| I-027 | 2026-12-20 | Record a flight from inside the app (settings window) | App skeleton | new | See I-007; today a recording comes from the test tool of technical test 2 |
