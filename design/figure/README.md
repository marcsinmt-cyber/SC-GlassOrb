# Player figure (greybox)

Player in a space suit, front view, arms and legs slightly apart, for the vitals tile of the On foot page.
Greybox quality on purpose: it shows the player, it is not a copy of the game's suit.
No game artwork, meshes or textures are used (Star Citizen Developer Terms: no game artwork).

## Sources

- **Body:** "Body Male - Realistic" (author Dan Ulrich) from Blender Studio's
  **Human Base Meshes** asset bundle, version 1.4.1, released under **CC0 1.0** (public domain;
  the bundle's README and each asset's metadata say so). No attribution is required; we credit it anyway.
  Download: https://download.blender.org/demo/asset-bundles/human-base-meshes/human-base-meshes-bundle-v1.4.1.zip
- **Everything else is our own geometry**, made in `suit.py`: smoothed and inflated suit surface,
  helmet, visor, collar ring, chest plate, abdomen plates, shoulder pads, belt and buckle, hip pouches,
  forearm guards, knee pads, shin guards, boots, glove colour. Decided by Martin on 2026-12-21 (the base mesh
  replaces the earlier model built only from primitives, which looked too much like a robot).

## Build

1. Get Blender's Python module (Python 3.11): `pip install bpy` (Blender 5.0.1 was used).
2. Download and unzip the bundle above.
3. `python suit.py <path>/human_base_meshes_bundle.blend <out_dir>` renders `suit-front.png`
   (Cycles on the CPU, 64 samples, transparent background; about 20 s).
   `SUIT_SAVE_BLEND=1` also saves `suit.blend` (about 14 MB, so it is not kept in the repository);
   `SUIT_SAMPLES=16` gives a quick preview.

The mockup generator uses a cropped WebP copy: `design/mockup-generator/assets/suit-front.webp` (470 x 888 px).
