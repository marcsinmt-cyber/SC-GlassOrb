# Ship models for the shield overview (greybox)

Top view of the player's ship inside the shield ring, instead of one generic ship shape (idea I-023).
Greybox quality on purpose: each model is a coarse blockout that shows the ship's layout, not a copy of the game's ship.

## Rules

- Every model is our own geometry, built from boxes, extruded outlines and cylinders in `ships.py`.
- Length, span and the hull width at a few stations were measured on a top-view reference chart
  (project file `Ship Designs/`); the outlines and blocks themselves are our own simplification.
  Nothing is traced or extracted; no game meshes, textures, markings or logos are used
  (Star Citizen Developer Terms: no game artwork).
- Look C, flat outline (Martin, 2026-12-21): flat shape in the theme's raised colour, the model's edges as thin lines,
  a thicker outline around it. `ships.py` renders two white masks per ship (`-fill`, `-lines`); the outline is
  cut from the fill mask (fill minus an eroded copy), so the colours can follow the theme.
- One model per ship, keyed by the ship name the telemetry sends (for example `RSI_Constellation_Mk5_Centaurus`).
  Ships without a model keep the generic shape.

## Status

| Ship | Telemetry name | Length | Name |
|---|---|---|---|
| RSI Polaris | `RSI_Polaris` | 155 m | to check in game |
| RSI Galaxy | `RSI_Galaxy` | 120 m | to check in game |
| RSI Perseus | `RSI_Perseus` | 100 m | to check in game |
| RSI Constellation Mk V Centaurus | `RSI_Constellation_Mk5_Centaurus` | 82.5 m | confirmed (recording 2026-12-20) |
| RSI Hermes | `RSI_Hermes` | 65 m | to check in game |
| RSI Apollo Medivac | `RSI_Apollo_Medivac` | 64.5 m | to check in game |
| RSI Constellation Andromeda | `RSI_Constellation_Andromeda` | 61 m | to check in game |
| RSI Zeus Mk II CL | `RSI_Zeus_CL` | 46 m | to check in game |
| RSI Meteor | `RSI_Meteor` | 30 m | to check in game |
| RSI Mantis | `RSI_Mantis` | 30 m | to check in game |
| RSI Scorpius | `RSI_Scorpius` | 24 m | to check in game |
| RSI Aurora Mk I CL | `RSI_Aurora_CL` | 18 m | to check in game |
| RSI Salvation | `RSI_Salvation` | 14.5 m | to check in game |
| RSI Ursa Rover (ground vehicle) | `RSI_Ursa_Rover` | 7.6 m | to check in game |
| RSI Skylark | `RSI_Skylark` | 7 m | to check in game |

Martin approved all 15 shapes on 2026-12-21 (Mantis and Salvation after one rework).

Anvil ships (reference: Martin's Anvil chart, 2026-12-23). The example comes first, the rest after Martin's review:

| Ship | Telemetry name | Length | Name |
|---|---|---|---|
| Anvil F7C Hornet Mk II | `ANVL_Hornet_F7C_Mk2` | 22.5 m | in-game HUD shows "ANVIL F7C HORNET MK II"; class name to check in the settings window |
The app matches a model by the class name; a model also covers class names that contain all words of its id
(`RSI_Aurora_CL` covers `RSI_Aurora_Mk1_CL`). The settings window shows the class name of the current ship.

## Build

1. Get Blender's Python module (Python 3.11): `pip install bpy` (Blender 5.0.1 was used).
2. `python ships.py <out_dir> [ship_id ...]` renders per ship `<id>-top.png` (shaded orthographic top view, nose up,
   transparent background, 1024 x 1024), `<id>-persp.png` (three-quarter view for reviewing the model) and the
   look C masks `<id>-fill.png` and `<id>-lines.png` (512 x 512, same framing as the top view).
   Cycles on the CPU, 48 samples, about 25 s per ship. `SHIP_SAMPLES=16` gives a quick preview,
   `SHIP_SHADED_TOP=0` skips the shaded top view, `SHIP_SAVE_BLEND=1` also saves `<id>.blend`.
3. `python export.py <out_dir>` (needs Pillow) writes the three masks per ship that the app uses to
   `ui/src/lib/ships/` (`<id>.fill.png`, `<id>.lines.png`, `<id>.outline.png`, 320 x 320, greyscale).
   `ui/src/lib/ShieldDiagram.svelte` colours them with the theme: fill `--raised`, lines `--line`, outline `--dim`.
