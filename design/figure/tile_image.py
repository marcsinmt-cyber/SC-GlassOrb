"""Step 5 of 5: crop the render to the figure and write the WebP for the VITALS tile (888 px high).

Run:  python tile_image.py suit-front.png suit-front.webp
"""
import sys
from PIL import Image

HEIGHT = 888

image = Image.open(sys.argv[1])
left, top, right, bottom = image.getchannel('A').point(lambda a: 255 if a > 8 else 0).getbbox()
pad = round(5 * image.height / 1080)
figure = image.crop((max(0, left - pad), max(0, top - pad), min(image.width, right + pad), min(image.height, bottom + pad)))
figure = figure.resize((round(figure.width * HEIGHT / figure.height), HEIGHT), Image.LANCZOS)
figure.save(sys.argv[2], quality=86, method=6)
print('size', figure.size)
