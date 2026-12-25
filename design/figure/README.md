# Player figure

- `hologram/`: the figure in the app since 2026-12-25, a see-through body with its skeleton.
- The scripts in this folder: the pilot in a flight suit, used until then and still in the mockup generator.

# Hologram scan

The player in the middle of the VITALS panel on the On foot page. Martin asked for a figure like the medical
scan in the game, with the same amount of detail, and chose the large version on 2026-12-25.

## Sources and rights

- **Skeleton:** "Skeleton - Realistic" (author Paul Kotelevets) and **body:** "Body Male - Realistic" (author
  Dan Ulrich), both from the same CC0 bundle as below. No attribution is required; we credit it anyway.
- The game's screen was only the reference for the style. No game artwork is used.

## Build

Python 3.11 with `pip install bpy scipy pillow numba`. `BUNDLE` is the path to `human_base_meshes_bundle.blend`
(download link below). Run in `hologram/`; the whole run takes under a minute.

1. `python export_meshes.py BUNDLE raw.npz`: skeleton and body as arrays
2. `python fit_skeleton.py raw.npz figure.npz`: every bone goes to its place in the body, hands to the viewer
3. `python render.py figure.npz ../../../ui/src/lib/assets/figure`: one WebP per theme, 774 x 1400 px

A new theme needs its colours in `RAMPS` (render.py) and `--figure` and `--figure-dot` in its style sheet. The
heart sits at 53.4 % of the width and 25 % of the height (`ui/src/panel/BodyScan.svelte`).

# Flight suit (until 2026-12-25)

The pilot in the middle of the VITALS tile on the On foot page: front view, arms and legs slightly apart.
Martin asked for a figure that looks like a human, not a robot, and accepted this design on 2026-12-22.

## Sources and rights

- **Body, face and hands:** "Body Male - Realistic" (author Dan Ulrich) from Blender Studio's
  **Human Base Meshes** asset bundle, version 1.4.1, released under **CC0 1.0** (public domain;
  the bundle's README and the asset's metadata say so). No attribution is required; we credit it anyway.
  The text block "License" inside the bundle file is about the Rain rig and does not cover this body.
  Download: https://download.blender.org/demo/asset-bundles/human-base-meshes/human-base-meshes-bundle-v1.4.1.zip
- **The suit is our own design**, made by the scripts in this folder: overall, helmet with clear visor,
  comms cap, vest, chest plates, chest and wrist displays, harness, belt, pouches, pads, gloves and boots.
- It follows the general style of science-fiction flight suits and is **not a remodel of a suit from the
  game**. The design of the game's suits is protected even without logos, and the Star Citizen Developer
  Terms license no game artwork. Keep it that way when you change the figure.

## Build

Python 3.11 with `pip install bpy scipy scikit-image pillow` (Blender 5.0.1 was used). `BUNDLE` is the path to
`human_base_meshes_bundle.blend` from the download above. The whole run takes about three minutes on four CPU cores.

1. `python body_export.py BUNDLE body.npz`: the body as arrays
2. `python cloth.py BUNDLE overall.npz`: the fabric overall, draped with a cloth simulation (real folds)
3. `python parts.py body.npz parts.npz`: the suit parts, which follow the shape of the body
4. `SUIT_SAMPLES=72 SUIT_SCALE=1.5 python render.py BUNDLE overall.npz parts.npz suit-front.png`
5. `python tile_image.py suit-front.png suit-front.webp`: cropped to the figure, 459 x 888 px

The WebP is used by the mockup generator (`design/mockup-generator/assets/suit-front.webp`). The pulsing heart sits on the chest display,
at 59.4 % of the width and 23.6 % of the height; move it when the crop changes.
