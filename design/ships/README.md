# Ship models for the shield overview (greybox)

Top view of the player's ship inside the shield ring, instead of one generic ship shape (idea I-023).
Greybox quality on purpose: each model is a coarse blockout that shows the ship's layout, not a copy of the game's ship.

## Rules

- Every model is our own geometry, built from boxes, extruded outlines and cylinders in `ships.py`.
- Proportions are judged by eye from a top-view reference chart (project file `Ship Designs/`).
  Nothing is traced or extracted; no game meshes, textures, markings or logos are used
  (Star Citizen Developer Terms: no game artwork).
- One model per ship, keyed by the ship name the telemetry sends (for example `RSI_Constellation_Mk5_Centaurus`).
  Ships without a model keep the generic shape.

## Status

| Ship | Telemetry name | Length | Status |
|---|---|---|---|
| RSI Constellation Mk V Centaurus | `RSI_Constellation_Mk5_Centaurus` | 82.5 m | first example, in review |

The other RSI ships of the reference chart follow after the example is approved.

## Build

1. Get Blender's Python module (Python 3.11): `pip install bpy` (Blender 5.0.1 was used).
2. `python ships.py <out_dir> [ship_id ...]` renders per ship `<id>-top.png` (orthographic top view, nose up,
   transparent background, 1024 x 1024) and `<id>-persp.png` (three-quarter view for reviewing the model).
   Cycles on the CPU, 48 samples, about 25 s per ship. `SHIP_SAMPLES=16` gives a quick preview,
   `SHIP_SAVE_BLEND=1` also saves `<id>.blend`.
