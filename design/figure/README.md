# Player figure (greybox)

Own Blender model of a player in the standard space suit, front view, arms and legs slightly apart.
Greybox quality on purpose: it shows the player on the On foot page, not a copy of the game's suit.
No game artwork, meshes or textures are used (Star Citizen Developer Terms: no game artwork).

- `suit.py` builds the model from primitives, sets the lights and camera, saves `suit.blend` and renders `suit-front.png`.
- Run it with Blender's Python module (Python 3.11): `pip install bpy`, then `python suit.py <out_dir>`.
  Or open `suit.blend` in Blender 5.0 or later and render.
- The mockup generator uses a cropped WebP copy: `design/mockup-generator/assets/suit-front.webp` (888 px high).
