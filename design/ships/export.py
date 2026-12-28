"""SC GlassOrb - export the ship models (look C) as masks for the app.

Reads the -fill and -lines renders of ships.py and writes three greyscale masks per ship to
ui/src/lib/ships/ (white = shape, black = empty), which ShieldDiagram.svelte colours with the theme:

  <id>.fill.png      the flat shape              -> var(--raised)
  <id>.lines.png     the model's edges inside it -> var(--line)
  <id>.outline.png   a thicker outer outline     -> var(--dim)

Every mask is cropped to the square around the image centre whose half side is the distance of the
ship's farthest point, so the app can scale all ships alike: the farthest point lands on the edge
of the circle that the picture spans.

Run:  python export.py <render_dir> [<out_dir>]   (needs Pillow)
"""
import math
import os
import sys

from PIL import Image, ImageChops, ImageFilter, ImageOps

SIZE = 320       # pixels of each exported mask
ERODE = 7        # outline width on the 512 px render (MinFilter size)
# Drake, Grey's Market and Crusader build lopsided ships too, so their symmetric ones are named (all RSI, Anvil, Origin, Aegis, ARGO and MISC ships are
# symmetric, except the ARGO ATLS with its long right arm).
SYMMETRIC = {'DRAK_Cutlass', 'DRAK_Herald', 'DRAK_Pitbull', 'DRAK_Golem', 'DRAK_Buccaneer', 'DRAK_Marauder', 'DRAK_Vulture',
             'DRAK_Cutter', 'DRAK_Mule', 'DRAK_Dragonfly', 'GLSN_Shiv', 'CRUS_Starlifter', 'CRUS_Spirit', 'CRUS_Spirit_A1'}
SRC = sys.argv[1]
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), '..', '..', 'ui', 'src', 'lib', 'ships')
os.makedirs(OUT, exist_ok=True)


def farthest(mask):
    px = mask.load()
    n = mask.size[0]
    c = n / 2
    return max((math.hypot(x + 0.5 - c, y + 0.5 - c) for y in range(n) for x in range(n) if px[x, y] > 40), default=c)


for sid in sorted(f[:-len('-fill.png')] for f in os.listdir(SRC) if f.endswith('-fill.png')):
    fill = Image.open(os.path.join(SRC, f'{sid}-fill.png')).getchannel('A')
    lines = Image.open(os.path.join(SRC, f'{sid}-lines.png')).getchannel('A')
    outline = ImageChops.subtract(fill, fill.filter(ImageFilter.MinFilter(ERODE)))
    inner = ImageChops.multiply(lines, fill)
    if (sid.startswith(('RSI_', 'ANVL_', 'ORIG_', 'AEGS_', 'ARGO_', 'MISC_')) and sid != 'ARGO_ATLS') or sid in SYMMETRIC:
        # These ships are symmetric; a folded top face can be split differently left and right, which leaves
        # stray lines on one side. Keep only lines that have a counterpart in the mirror image.
        inner = ImageChops.darker(inner, ImageOps.mirror(inner).filter(ImageFilter.MaxFilter(5)))
    r = farthest(fill)
    c = fill.size[0] / 2
    box = (round(c - r), round(c - r), round(c + r), round(c + r))
    for kind, img in (('fill', fill), ('lines', inner), ('outline', outline)):
        img.crop(box).resize((SIZE, SIZE), Image.LANCZOS).save(os.path.join(OUT, f'{sid}.{kind}.png'), optimize=True)
    print(sid, 'farthest point', round(r), 'px of', fill.size[0])
