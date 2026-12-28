# UI Concept – Touch Cockpit

| | |
|---|---|
| **App name** | **SC GlassOrb** (Martin, 2026-12-19; name and spelling confirmed by him) |
| **Phase** | 2 – Graphical UI concept |
| **Status** | **Draft 0.8** – App name: **SC GlassOrb** (shown as SC GLASSORB in the header). U1 decided: layout A. U2 decided: RSI-evoking style first. U3 decided: lavender and amber (tuned to Martin's in-game screenshots). U4 decided: the alert takes no permanent space. U5 decided: quantum panel in NAV, defence panel in SCM. All layout A pages and the icon set are drawn in the chosen style: Flight (SCM with alert, NAV without), Quantum, Landing, Mining, Scan, Salvage, On foot, states board, icon set. Setup pages drawn as a first draft (section 8). |
| **Date** | 2026-12-19 |
| **Mockups** | Design canvas "Touch cockpit UI directions": https://claude.ai/artifact/R58WnXWVS8ZsSsCdC5cbdu |
| **Basis** | [technical-concept.md](technical-concept.md) v1.0, [research/telemetry-api-stardeck.md](../research/telemetry-api-stardeck.md) |

No app code is written in this phase. All mockup values are sample data.

## 1. Target display and size rules

First target: 12.3-inch touch monitor, 1920×720 (24:9), next to the gaming PC.

- Physical size about 293 × 110 mm, about 167 pixels per inch.
- A 10 mm finger target is 66 px. **Minimum touch target: 64 px in both directions**, preferred 80 px or more for flight controls.
- **Minimum text size: 16 px** (about 2.4 mm). Primary values 36–128 px.
- No sliders or sticks: the API offers only indicators, toggles and momentary buttons.

## 2. Design principles (proposed)

1. **Honest state.** A control shows the state reported by telemetry, not the state the app assumes after a tap. No data is shown as `—`, stale and offline are clearly marked.
2. **Dark cockpit.** Annunciator lamps stay dark while nominal, turn amber for minor and red for major. Colour is never the only signal: lamps also change fill, values also change text.
3. **Three kinds of control, three looks.** Toggle (label, state, indicator bar), momentary (label, "TAP"), hold-to-confirm for dangerous actions (red outline, "HOLD 2 s").
4. **Alert with one-tap action** (decision D3). A warning names the condition and offers one suggested action. Nothing is sent until the player taps. The text "Suggested action" is always visible.
5. **Pages by situation.** Flight, quantum, landing, mining, salvage, scan, on foot. Automatic page switching can be turned off.
6. **Own branding.** Own app name and mark, "unofficial" notice always visible, manufacturer names as plain text only, no CIG or manufacturer logos or artwork.

## 3. Layout directions (decision U1)

| | A · Three-zone cockpit | B · Triple MFD | C · Control deck |
|---|---|---|---|
| Idea | Fixed zones: controls left, instruments centre, systems right, lamp and alert strip at the bottom, page tabs at the top | Three equal panels side by side; each panel switches its own page with soft keys (FLT, CTRL, SYS, QT, SCAN, COMM) | Tile grid of 18 controls per group, group rail on the left, slim readout ribbon at the top |
| Strength | Most readable at a glance, largest instruments | One panel is a reusable building block: three on the 24:9 bar, two on a tablet, one on a small screen. Familiar to Star Citizen players | Largest buttons, most actions per page |
| Weakness | Tablets and each situation page need their own arrangement | Each panel is smaller; changing a page needs a tap | Instruments reduced to a ribbon |
| Alert | Banner in the bottom strip | Banner in the top bar | The matching tile is highlighted as "suggested" |

**Decision U1 (Martin, 2026-12-19): layout A, "for now".** The recommendation had been B; consequence of A: each situation page and each tablet shape gets its own arrangement of the three zones.

## 4. Style directions (decision U2: which one is worked out first)

Own artwork that evokes a manufacturer mood. Colours and shapes are a first interpretation and will be tuned against in-game references. Style 1 was tuned to the RSI screenshots (section 7); style 2 was redrawn from the Anvil screenshots on 2026-12-23 (section 7b).

| | 1 · Cold blue (evokes RSI) | 2 · Field green (evokes Anvil) | 3 · Industrial yellow (evokes Argo) |
|---|---|---|---|
| Colours | Deep blue-black, cyan accent | Olive-black, lime accent, amber warnings | Charcoal, signal yellow accent, orange warnings |
| Shapes | Thin lines, small radii, outlined active state | Square corners, label tabs | Rounded heavy frames, filled active state, hazard stripe |
| Typeface (free licence) | Saira | Chakra Petch | Barlow Condensed |
| Open point | – | – | Yellow "on" state sits close to orange warnings; needs a clearer split |

**Decision U2 (Martin, 2026-12-19): style 1, cold blue, is worked out first** as the base theme; the others follow as theme packages.

## 5. Layout A in detail (draft)

Fixed frame on every page: top bar (app mark, ship, page tabs, connection, setup), three zones, bottom strip with the 10 annunciator lamps. The alert has no reserved area (decision U4 below).

| Page | Left zone (controls) | Centre zone | Right zone |
|---|---|---|---|
| Flight | Gear, VTOL, lights, coupled, G-safe, ESP, speed limiter, gravity compensation, proximity assist | Speed, master mode, G, vertical speed, heading, altitude, radar altitude, atmosphere, boost, fuel | Shields, power, quantum summary |
| Quantum | NAV/SCM mode, quantum nav mode, starmap, gear, VTOL, coupled, G-safe, lights | Destination, distance, ETA, spool, calibration, fuel, engage button (shows "waiting for calibration" until ready) | Shields, power, flight summary |
| Mining | Mining mode, laser type, modules 1–3, jettison cargo (hold), scan mode, ping, lights | Flight instruments (the API has no mining data such as laser power or rock values) | Shields, power, scan controls |
| Landing | Gear, VTOL, lights, ATC request, loading area request, docking request, prox assist, doors, door lock | Radar altitude and vertical speed large, speed, touchdown state, heading, altitude, atmosphere, fuel | Shields, power, location (place, jurisdiction, armistice zone) |
| Scan | Scan mode, scan, radar ping (hold), scan focus down/up, hail target, light amplification, lights, coupled | Flight instruments (the API has no scan results or radar contacts) | Shields, power, quantum summary |
| On foot | mobiGlas, helmet, flashlight, starmap, inventory, visor wipe, push to talk (hold), last emote (repeats the last one), EMOTES (opens the emote picker: 9 emotes per page, page back / forward and close, 4 pages for the 34 emotes of the official action list; after a choice the personal controls come back) | No lamp row on this page (Martin, 2026-12-21); an alert appears at the bottom across the full width only while it is active. Vitals (redrawn 2026-12-25 after Martin's in-game screenshot of a medical scan; he chose the large figure): in the middle, over the full height of the panel, the player as a hologram scan, a see-through body with its complete skeleton down to fingers and toes, hands open to the viewer (own render of Blender Studio's CC0 Human Base Meshes, design/figure/hologram/; the game's picture was only the reference for the style). A bright band runs down the figure every 7 s and an amber heart beats in the chest at the reported heart rate. The colours follow the theme: blue as in the game's scan for RSI, mint for Anvil, orange for Drake. On its left health and the body values, on its right heart rate, the running ECG and the surroundings (before: the pilot in a flight suit of 2026-12-22, with health, ECG and heart rate in a row above him); and nine values each with its own symbol: oxygen, hunger, thirst (with level bars), body and outside temperature, gravity, pressure, radiation, intoxication | Location as a compact list, one value above the other: system, body, place, jurisdiction (Martin, 2026-12-21); balance and CrimeStat; tracked contract. The right column is 456 px wide (Martin's own resize). |
| Salvage | Salvage mode, gimbal free / locked, reset gimbal, focus left / all / right, fracture, disintegrate, modifier | Flight instruments (the API has no salvage telemetry) | Shields, power, beam spacing closer / wider and spacing axis |

Alert variants: suggested action with one-tap button plus DISMISS, alert only (DISMISS only), no alert.

**Decision U4 (Martin, 2026-12-19, by notes and arrows on the canvas): the alert is visible only when needed.** In his words: "Action Button only visible when needed and be above some not important part of the ui" and, at the lamp strip, "Make this smaller so the action and dismiss button fit here when they are needed, or do a dynamic resize". Drawn as a dynamic resize of the bottom strip:

- No alert: the 10 lamps span the full width (about 182 px each). No "no active alerts" placeholder.
- Alert active: the lamps shrink into two groups of five at the left and right edge (84 px each, same grouping as the in-game MFDs), and the alert appears between them (about 968 px): warning sign, condition, "Suggested action" line, action button (at least 220 px wide, 64 px high) and DISMISS (64 px high). It covers nothing; all lamps stay readable.
- Boards: "Flight page · alert shown" and "Flight page · no alert"; Mining shows the alert-only variant. Martin's marked-up Flight board is kept beside them.
- Open detail: the transition (lamps slide outwards, about 150 ms) and what happens with two alerts at once (proposal: the most severe one shows, a counter such as "1 of 2" allows stepping through).
- **Worked out (2026-12-28):** levels, rules, sounds and what happens with several alerts are in [alerts.md](alerts.md).

**Decision U5 (Martin, 2026-12-19, by note on the canvas): the quantum panel depends on the master mode.** In his words: "for the quantum window i have an idea - only show it when master mode is in NAV, in SCM Mode defence actions with Flares and Noise". Drawn for the lower right panel of the Flight and Scan pages:

- NAV: QUANTUM panel (destination, distance, ETA, ENGAGE). Board "Flight page · NAV · no alert".
- SCM: DEFENCE panel with the decoy count and the noise count (read-only) and three actions Martin approved on 2026-12-19: GIMBALS (lock / free), PIP (lead / lag) and STAGGER (staggered fire on / off). The missile warning stays on the MISL lamp. Board "Flight page · SCM · alert shown".
- Limit found in the official action list (checked 2026-12-19): there is **no action to launch decoys or noise**; combat actions are excluded by CIG. The telemetry does report both countermeasure counts. The counts are therefore read-only for now (idea I-018). To verify in the SDK field catalog: whether the telemetry reports the staggered-fire state; if not, that tile shows TAP instead of ON / OFF.

The states board defines the looks for: toggle off / on / sent / blocked / too fast / not available; momentary, accepted, primary, suggested, hold, hold in progress; value live / caution / no data / stale; connection live / stale / offline / passphrase rejected / display only; lamp nominal / off / minor / major.

Checked against the official action list (`cig-oss/sc-stardeck-plugin`, `actions.toml`, read 2026-12-19): every control in the mockups maps to a listed action. "Cruise" is a telemetry flag without an action, so it can only be an indicator.

## 6. Icons (requested by Martin, 2026-12-19)

Every control carries an own icon in addition to its text label; the text always stays. Icons are own drawings on a 24 px grid with a 2 px stroke and round ends, drawn as vector shapes so they scale and take the theme colour. No game artwork and no StarDeck icons are used.

- 2 icons added with the emote picker: emote picker, push to talk (60 in the set).
- 9 status symbols for the vitals panel (heart, oxygen, hunger, thirst, body temperature, outside temperature, pressure, radiation, intoxication; gravity reuses the gravity icon). They mark values, not controls, so they are not on the icon sheet.
- 58 icons in the set (33 first, 11 added with the Salvage page, 3 added with the SCM defence panel: gimbal lock, PIP lead / lag, staggered fire; 11 added with the Landing, Scan and On foot pages: loading area, docking request, door lock, hail target, light amp, mobiGlas, helmet, flashlight, visor wipe, inventory, emote). First 33 (board "Icon set · draft" on the canvas): landing gear, VTOL, lights, coupled, G-safe, ESP, speed limiter, limit up/down, gravity comp, prox assist, power, engines, shields, weapons, NAV mode, SCM mode, quantum drive, quantum nav, starmap, ATC request, flight ready, mining mode, laser type, mining module, jettison cargo, scan, radar ping, scan focus up/down, transform, doors, eject.
- Placement: top right of a button (32 px, 44 px on large tiles); on small buttons next to the state text (24 px).
- The icon takes the colour of the state: dim when off, accent when on, red for hold-to-confirm, amber when blocked.
- Not yet with icons: page tabs, annunciator lamps (text codes as in a real cockpit) and instrument labels.

## 7. Reference screenshots and tuned RSI style (2026-12-19)

Martin supplied 21 in-game screenshots (3440×1440, RSI Constellation cockpit; project files `ScreenShot-2026-12-19_18-*.jpg`). They are reference only and are not used as artwork.

What they show:

- **Colours:** black screen, pale lavender for text, outlines and surfaces, amber for lit lamps and active flags, red-orange for "off" switches and hot values. No cyan or blue.
- **Shapes:** buttons and lamps with cut corners and a thin bright outline, label tags as filled rectangles with dark text, thin separator lines, a bottom bar with the page title between previous/next arrows.
- **Lamps:** two columns of five at the outer edge of the two MFDs (PWR WPN THR SHLD COOL and QTM RADR PROX HIT MISL), each followed by three state flags (CPLD ESP LOCK and VTOL GEAR GSAF). Nominal lamps are outlined and bright, lit lamps are filled amber.
- **Pages of the in-game MFD:** Power management, Diagnostics, Weapon config, Shields, Target status, Configuration (Flight / Gunnery / HUD), Communications, Scanning.
- **HUD:** white-lavender text, heading tape, speed, H-fuel and Q-fuel in percent, radar altitude, vertical speed, atmosphere, G, afterburner.

Tuned variant (theme key `t1b` in the generator): near-black ground, lavender accent, amber warnings, red-orange critical, cut-corner buttons and lamps, label tags, typeface Oxanium (free licence, not the game's typeface). Own drawings only: own icons, own shield diagram, no ship hologram, no copied widgets.

Kept from our own rules instead of the game: amber and red are reserved for warnings, so "on" is shown in bright lavender, not amber.

**Decision U3 (Martin, 2026-12-19, by card): lavender and amber.** The tuned variant is the RSI style; cold blue is dropped. All layout A pages and the icon set are redrawn in it. The first cold-blue boards stay on the canvas as decision history only.

## 7b. Reference screenshots and Anvil theme (2026-12-23)

Martin supplied nine in-game screenshots for the Anvil design (3440×1440): eight of the Anvil F7C Hornet Mk II cockpit (MFD pages Power management, Shields, Self status, Target status, Scanning, Configuration, Diagnostics) and one of the Anvil Liberator cockpit (four displays, the lamp block, lit keys under the displays). Project files `In Game Captures/Anvil F7C Hornet Mk II/` and `In Game Captures/Anvil Liberator/`. Reference only, not used as artwork. They replace the guessed style 2 (olive and lime) of section 4.

What the in-game Anvil displays look like (Claude's reading):

- **Colours:** deep teal glass instead of black, with a fine line raster; pale mint for value tags, the page title bar and the open tab, always with dark text; mint white for text; slate blue for unlit segments, the arrow keys and an unlit switch; yellow (not amber) for warnings and lit warning lamps; red for damage.
- **Shapes:** square boxes with thin outlines, no cut corners; L-shaped corner brackets around a view; dotted separator lines; small yellow triangles as list bullets; power levels as segments.
- **Lamps:** lit lamp = dark box with a teal frame and mint word; warning = yellow box with dark word; off = only the word, grey, no box.
- **Keys under the displays (Liberator):** dark square keys with a rounded inner ring that glows green when the function is on and stays dim when it is off.
- **Typeface:** wide and squared, upper case with wide letter spacing.

Theme in the app (theme key `anvil`, file `ui/src/lib/theme-anvil.css`, switched on with `data-theme="anvil"` on the panel's root element): teal ground with a faint line raster, mint title tags and value tags, corner brackets and dotted rules on every panel, tabs as boxes with the open page filled mint, control tiles as dark keys with a rounded ring that glows when on, segmented bars (mint filled, slate blue empty), lamps as above, yellow warnings, typeface Saira (free licence, not the game's typeface) at 108 % width for words and normal width for numbers. Hold-to-confirm tiles get a yellow and black stripe. Layout, controls and texts stay exactly as in the RSI theme. Previews in project files `previews/anvil-theme/` (Flight page in SCM with warnings, in NAV during a jump, and RSI next to Anvil in the same state).

**Martin's review (2026-12-23): "sehr gut"**, built into the app. Setting Panel display › Theme, as in the setup draft of section 8 (idea I-006): automatic by ship manufacturer (default; an Anvil ship is one whose manufacturer text contains "Anvil" or whose class name starts with `ANVL_`, both confirmed in game on 2026-12-24 with a Super Hornet; without a ship the last theme stays), RSI or Anvil. The settings window stays in the RSI look. The shield ring shows the Anvil ship models of pull request 19.

## 7c. Reference screenshots and Drake theme (2026-12-24)

Martin asked to start the Drake design and supplied nine in-game screenshots of a Drake cockpit (3440×1440, eight in the dark, one in daylight; ship not named; MFD pages Power management, Shields, Self status, Target status, Configuration, Communications, Diagnostics). Project files `In Game Captures/Drake Cockpit/`. Reference only, not used as artwork. His words: Drake is "a very rough and very mechanical design with levers instead of buttons", and "the fan is Drake's trademark". They replace the first draft of the same evening (olive glass, orange key caps), which rested on a written description of another project only.

What the cockpit looks like (Claude's reading):

- **Colours:** dark amber-brown screens with a fine vertical raster; orange for words, cream for values, filled title bars and open tabs with dark text; matte olive-grey metal around them; mustard for paint lines and tubes; small windows with white text on blue-grey glass (speed, mode, counters).
- **Shapes:** bolted metal modules with bevelled frames, screws and grab handles; mustard paint lines around groups of switches, broken by the printed name; red switch guards and red and white stripes at critical switches; cables and plugs; a small metal fan beside the centre screen.
- **Controls:** toggle switches on a nut, round push buttons, a sliding lever; backlit keys, black with orange words, lit red-brown with a glowing rim.
- **Lamps:** fine = dark box with an orange outline and a white word; warning = the box filled cream inside its outline; critical = filled salmon red; off = only the word.
- **Typeface:** narrow monospace with wide spacing on the screens, wide white print on the metal.

The theme (key `drake`, file `ui/src/lib/theme-drake.css`, own drawings in `ui/src/lib/assets/drake/` and `ui/src/lib/Fan.svelte`):

- Modules with switches are metal plates, all others amber screens.
- A control with a state is a toggle switch: lever up and a lit key = on, lever down and a dark key = off. A momentary control (TAP) is a round push button, a hold-to-confirm control sits under a red guard. The whole plate takes the tap, as before.
- ENGAGE sits between red and white stripes and lights up when the drive is ready.
- The fan hangs in the top bar between the ship name and the tabs. It runs while the ship has power and stands still without. With "reduce motion" in Windows it never turns.
- Low values (minor and critical) are shown in inverse video, because orange and cream are normal here.
- Typefaces: Martian Mono on the screens and Saira on the metal (both SIL Open Font License, not the game's typefaces).

Layout, controls and texts stay as in the RSI theme. Previews in project files `previews/drake-theme/` (4 to 7; 1 to 3 are the dropped first draft).

**Martin's review (2026-12-24): "sehr gut"**, built into the app: on automatic a Drake ship gets the theme (manufacturer text contains "Drake" or the class name starts with `DRAK_`), and the picker offers it. The demo flight has a Drake ship as its third ship. Confirmed in the game by Martin (2026-12-25, in a Marauder): maker "Drake Interplanetary", class with "DRAK".

**Picture tube (Martin, 2026-12-25):** "the central area would be cool if it looked like an old tube monitor". On every page the centre panel is an old picture tube: a housing with four screws and a glass whose edges bulge outwards, dark lines across the picture, a glow with a slight colour fringe around the words, light falling on the glass from above, and a pale band that rolls down about every nine seconds (not with "reduce motion"). What is drawn on the tube is light only: the heading tape has no glass of its own, NAV / SCM are boxes and the active one is filled. The picture itself is not bent: at 1920 × 720 bent text came out jagged and hard to read. Own drawing: `ui/src/lib/assets/drake/tube.svg`. Previews 8 to 10. Martin tried it on the panel with dev build cc52207 (2026-12-25): "wunderbar".

## 7d. Hyperspace effect (2026-12-26, idea I-043)

While the quantum drive aligns and jumps, the whole panel becomes a window into the jump. Martin chose this layout ("Hinter dem ganzen Panel") from a moving preview; the other one showed the tunnel in the centre panel only.

- **Course:** aligning = calm stars; start = one soft flash, the stars stretch into streaks, the tunnel opens from the centre; travelling = the tunnel runs as fast as the distance falls, the light at its end grows with the progress; arrival = the tunnel dissolves from the centre outwards, the stars come to rest and fade. No strobe, one flash at the start and a weaker one at the end.
- **Readability first:** panels turn into dark glass (62 % clear, the centre 82 %, SETUP 30 %), words get a dark halo, tiles and lit lamps stay solid. Warnings look the same as without the effect.
- **Themes:** four colours per theme (`jump` in `THEMES`, `ui/src/lib/theme.ts`). Drake's metal does not turn into glass: there the picture tube in the centre shows the jump on every page.
- **Cost:** one WebGL2 canvas with two draw calls, at most about 60 to 70 frames per second, at most 1.5 times the size of the layout. Outside a jump there is no canvas. Without WebGL2 or with stale data the panel looks as always.
- **Switch:** HYPERSPACE on the SETUP page, on by default.

Code: `ui/src/lib/tunnel.ts` (the drawing), `ui/src/lib/jumpSpeed.ts` (the pace), `ui/src/panel/Hyperspace.svelte`, `ui/src/lib/hyperspace.css`. Own artwork, everything is computed. Previews in project files `previews/hyperspace/`.

## 7e. Reference screenshots and Origin theme (2026-12-26)

Martin supplied four in-game screenshots of an Origin cockpit at night (3440×1440, zone name `ORIG_m80`; MFD pages Shields, Power management, Scanning, Diagnostics) with the words "Origin Design Samples". Project files `In Game Captures/Origin M80/`. Reference only, not used as artwork. Read as: a theme for the panel, as with Anvil and Drake.

What the cockpit looks like (Claude's reading):

- **Colours:** deep red lacquer around smoked, burgundy glass; ice blue for outlines, lit keys and small words, white for values; blue bars with white page titles; pale yellow for warnings and waypoints; orange-red light along the edges of dash and displays.
- **Shapes:** long hexagons with rounded corners; armrests of silver metal with a crimson band and fine perforation; a flat-topped red hood around the radar in the middle.
- **Controls:** black keys with a small strip of light above the wide printed name; crimson keys and guards for ejection and self-destruct.
- **Gauges:** rows of chevrons between two brackets.
- **Lamps:** fine = rounded outline in ice blue; warning = filled yellow box inside a second frame; off = only the word.
- **Typeface:** narrow, bold capitals on the displays, wide technical letters on the keys.

The theme (key `origin`, file `ui/src/lib/theme-origin.css`, own drawings in `ui/src/lib/assets/origin/`):

- The centre display of every page sits in a lacquered red hood with lit edges. The other displays are smoked glass with light along the lower edge.
- Panels with keys are brushed aluminium with a crimson band. Keys are black; on = light strip and key lit in blue. Hold-to-confirm keys are crimson.
- ENGAGE is the start button of a sports car: a polished ring around dark glass that lights up when the drive is ready.
- Bars are chevron gauges. The ship stands over a red hexagon in the shield ring.
- During a jump the glass turns clear, metal and lacquer stay solid; the tunnel is crimson.
- The On foot figure is the blue one of the RSI theme, because it has the ice blue of the Origin displays.
- Typefaces: Barlow Condensed on the displays and Saira on the keys (both SIL Open Font License, not the game's typefaces).

Layout, controls and texts stay as in the RSI theme. Previews in project files `previews/origin-theme/`. The first previews show the generic ship shape; the ten Origin ship models followed the same day (`design/ships/README.md`).

**Martin's review (2026-12-26): "aww so nice"**, built into the app: on automatic an Origin ship gets the theme (manufacturer text contains "Origin" or the class name starts with `ORIG_`), and the picker offers it. The demo flight has an Origin M80 as its fourth ship. The prefix comes from the zone name in his screenshots; the manufacturer text "Origin Jumpworks" is not confirmed in the game yet.

## 7f. Grey's Market theme (2026-12-26)

Martin: Grey's Market "should get the same design as Drake, at most with loose cables hanging around". So it is the Drake theme (section 7c) unchanged, with cables:

- **Between the modules** loose cables hang from behind the top bar: a bundle with one tie left of the centre screen, two loops above it, single wires right of it, one end lying on the rim above the lamp row. Some end in bare copper, some in an open plug.
- **Behind the switch plates** of the left module the chassis is open: its wiring shows in the joints, and on the On foot page where a plate is missing.
- The cables take no taps and cover no value, name or control. They get their room from the modules of the page (`ui/src/lib/cables.ts`), so they fit every page and the tablet layout. Checked by comparing the cable pixels with all texts, controls, bars and lamps on eight pages, on the PC panel and on a tablet (1024 x 698), also with the parts that open on the SETUP page and with the emote picker. When such a part opens, the cables are laid again.
- They stand still.

Key `greys`; `base: 'drake'` in the list of themes lets the Drake style sheet carry it. Files `ui/src/lib/theme-greys.css`, `ui/src/lib/cables.ts`, `ui/src/panel/Cables.svelte`, `ui/src/lib/assets/greys/` (own drawings). On automatic: manufacturer text "Grey's Market" or a class name that starts with `GLSN_` or `GREY_`. According to the wiki database (api.star-citizen.wiki) the ships are `GLSN_Shiv` and `GLSN_Basher` and their parts `GREY_...`. Martin tested the joint build of pull request 31 ("alles perfekt", 2026-12-26) and merged it; the exact texts the game sends are not noted.

Previews in project files `previews/greys-market/`.

**Martin's review (2026-12-26): "so cool!"**, built into the app: automatic, picker, and a Grey's Market Shiv as the fifth ship of the demo flight.

## 8. Setup pages (draft, 2026-12-19)

Martin gave the go for this part and accepted the design of the flight pages ("das Design können wir für diesen Part lassen"). Setup uses the same frame: top bar with SETUP active, a rail of four sections on the left, the lamp row at the bottom, so alerts stay visible while in setup. Every control is at least 64 px high. Values are set with steppers and pickers, so no keyboard is needed except for the rule name and the passphrase. All texts and values are sample data; feedback from Martin is pending.

| Board | Content |
|---|---|
| Setup · Alert rules and rule editor | Left: rule list with on/off, name, condition in words, severity and the suggested action or "alert only". Right: editor for the selected rule: name; up to three conditions that must all be true (field, comparison, value); "true for at least" (against flicker); severity minor / major; extra signals sound, vibrate, switch page; one suggested action or none; "show again after" (pause after dismiss); pages on which the rule is active. Buttons: TEST (shows the alert in the lamp row, sends nothing), DUPLICATE, DELETE with a 2 s hold, SAVE. |
| Setup · Connection and paired devices | Game connection: address, game setting "Local only", stream rate, build / SDK match, passphrase (kept in the Windows Credential Manager, shown as dots), "send actions to the game" on or display only, reconnect, connection test. Device server for tablets: on / off, network, QR code and pairing code with time limit. Paired devices: name, state, permission (controls or display only), revoke with a 2 s hold. |
| Setup · Display and auto page | Theme (auto by ship manufacturer, or fixed), screen, UI scale (idea I-013), sound volume, lamp names API or in-game (idea I-016), night mode (idea I-014), touch without taking focus, always on top. Auto page: on / off, pause after a manual page change, and one line per situation (on foot, pilot seat, route set, gear down, mining, salvage, scan, major alert). |
| Setup · About | App name, version, build date, unofficial notice (final wording from the Developer Terms), SDK pin, support and privacy contact, licences, releases page. "What's new" of the installed version with a link to the full changelog. Data and diagnostics: data stays local, capture for bug reports (contains player data), log folder, export / import / reset of settings. |

**Built (2026-12-24, idea I-038):** one SETUP page in place of the rail, because 0.1.0 has neither alert rules nor paired devices: four columns CONNECTION, SIMULATOR, PANEL DISPLAY, ACTIONS and ABOUT above the lamp row. Theme choice as Martin asked: AUTO, and MANUAL, which turns the left half of the page into the theme picker. It lists the finished themes only (name and three colours each); 20 fit without scrolling (RSI's ship matrix lists 19 manufacturers), more scroll with the finger. A manufacturer without a theme gets the RSI theme on AUTO. All themes come from the list `THEMES` in `ui/src/lib/theme.ts`. Previews in project files `previews/setup-page/`. Since 2026-12-28 SCREEN works the same way (AUTO, and MANUAL, which opens the list of screens), so the column keeps its height with any number of screens (bug B-012).

**Top bar values (2026-12-25, idea I-041, approved by Martin: "sehr gut"):** server FPS, FPS, ping and video memory in use as label over value in their own frame beside SETUP, the shard below LIVE. Each is switched on by itself under TOP BAR VALUES, which opens the left half of the page like the theme picker; all are off by default, and the top bar then looks as before. With numbers on, the connection and tap action chips share one frame of two lines and the version text is hidden. With the shard on, that frame shows LIVE and TAPS (short for TAP ACTIONS) on the first line and the whole shard name on the second, because the game's names are long (`pub_euw1b_13459838_190`, Martin's test on 2026-12-25). Four numbers are the most that fits beside the centred tabs. Without a connection the usual chips return. The list is `TOP_ITEMS` in `ui/src/lib/topBar.ts`. Previews in project files `previews/top-bar-values/`.

**Auto page (2026-12-26, idea I-005, preview approved by Martin, built):** rules, timing, the AUTO key in the top bar and the switches on the SETUP page are described in [auto-page.md](auto-page.md), which replaces the "Auto page" part of the drawn board above.

Rules built into these pages: a rule can only show, sound, vibrate, switch the page and offer one action button (licence §4, decision D3); auto page only changes what is shown; the passphrase never appears in clear text.

Open on these pages: which telemetry fields and comparisons the condition picker offers (from the SDK field catalog), the default rule set, sounds and voice phrases per rule (ideas I-019 to I-021), and whether a rule may carry an OR.

## 9. Open points for the next step

- App name (licence §3): **SC GlassOrb**, set by Martin on 2026-12-19, spelling confirmed. All boards show SC GLASSORB with the line "unofficial fan tool". Open: whether the prefix "SC" is acceptable under the Developer Terms (no CIG names in the app name; "SC" abbreviates the game's name). To be asked together with the other questions to CIG.
- App mark: an orb with a spaceship in orbit, whose engine trail is the orbit. Idea by Martin, chosen from four drafts and approved for the app on 2026-12-24. Colours: orb in the accent colour, trail and ship in the warning colour of the theme (RSI: lavender and amber). Files and rules: `design/logo/`.
- Setup pages (section 8) and the Salvage page: Martin answered "sehr gut", no change requests.
- Sounds and voice warnings (ideas I-019 to I-021): Martin wants distinct tones per event and spoken warnings with a suggestion ("pull up", "missile lock"). The rule editor already has the hook ("also signal with: sound"); which sound or phrase a rule plays is not drawn yet. To be brainstormed once a base version exists (Martin). Built in 2026-12: [alerts.md](alerts.md).
- Tablet layouts (iPad 4:3, Android 16:10) for layout A.
- Ship model in the shield overview (idea I-023): Martin wants the actual ship in top view, greybox quality. Reference chart in `Ship Designs/`. For later, not drawn.
- Units of some vitals (pressure, radiation, hunger, thirst) are assumed in the mockup and must be checked against the SDK field catalog.
