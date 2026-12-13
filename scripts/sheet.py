# Tile rendered frames into one numbered sheet:  python sheet.py <frames folder> <out.png> [every=3] [cols=4]
import sys, os
from PIL import Image, ImageDraw

src, out = sys.argv[1], sys.argv[2]
every = int(sys.argv[3]) if len(sys.argv) > 3 else 3
cols = int(sys.argv[4]) if len(sys.argv) > 4 else 4
files = sorted(f for f in os.listdir(src) if f.endswith(".png"))[::every]
ims = [Image.open(os.path.join(src, f)).convert("RGB") for f in files]
w, h = ims[0].size
rows = (len(ims) + cols - 1) // cols
sheet = Image.new("RGB", (cols * w, rows * h), "white")
d = ImageDraw.Draw(sheet)
for i, (im, f) in enumerate(zip(ims, files)):
    x, y = (i % cols) * w, (i // cols) * h
    sheet.paste(im, (x, y))
    d.rectangle([x + 6, y + 6, x + 70, y + 34], fill="black")
    d.text((x + 12, y + 10), f[:-4], fill="white", font_size=22)
sheet.thumbnail((2000, 2000))
sheet.save(out)
print(out, len(ims), "frames")
