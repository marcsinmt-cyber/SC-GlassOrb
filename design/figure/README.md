# Player figure (flight suit)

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

The WebP is used in two places: `ui/src/lib/assets/suit-front.webp` (app) and
`design/mockup-generator/assets/suit-front.webp` (mockups). The pulsing heart sits on the chest display,
at 59.4 % of the width and 23.6 % of the height; move it when the crop changes.
