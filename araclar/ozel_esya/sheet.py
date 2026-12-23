"""contact sheet: python sheet.py out.png names..."""
import os
import sys, glob
from PIL import Image, ImageDraw

SC = os.path.expanduser("~/zemheri_gecici/ozel_esya/onizleme").replace("\\", "/")
out, names = sys.argv[1], sys.argv[2:]
files = [f for n in names for f in sorted(glob.glob(f"{SC}/{n}_[0-9].png"))]
cols, S = 4, 480
sheet = Image.new("RGB", (cols * S, ((len(files) + cols - 1) // cols) * S), (20, 20, 20))
for i, f in enumerate(files):
    im = Image.open(f).convert("RGB").resize((S, S), Image.LANCZOS)
    ImageDraw.Draw(im).text((8, 8), f.split("/")[-1].split("\\")[-1], fill=(255, 255, 0))
    sheet.paste(im, ((i % cols) * S, (i // cols) * S))
sheet.save(f"{SC}/{out}")
