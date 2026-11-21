"""Crop the transparent landscape illustration for the animal picker."""

from pathlib import Path
from PIL import Image

out = Path(__file__).resolve().parents[2] / "public/models/cheetah"
with Image.open(out / "plate.png") as plate:
    crop = plate.crop(plate.getchannel("A").getbbox())
    crop.thumbnail((1200, 700), Image.Resampling.LANCZOS)
    card = Image.new("RGBA", (crop.width + 42, crop.height + 32))
    card.alpha_composite(crop, (21, 16))
    card.save(out / "card.webp", quality=95, method=6)
