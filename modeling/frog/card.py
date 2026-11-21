"""Crop the transparent plate to the home card after running render.py."""

from pathlib import Path
from PIL import Image

art = Path(__file__).resolve().parents[2] / "public/models/red-eyed-tree-frog"
with Image.open(art / "plate.png") as plate:
    crop = plate.crop(plate.getchannel("A").getbbox())
    crop.thumbnail((1152, 720), Image.Resampling.LANCZOS)
    crop.save(art / "card.webp", quality=94, method=6)
