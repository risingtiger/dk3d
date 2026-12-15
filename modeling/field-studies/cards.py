"""Crop each plate to its animal's silhouette for the home screen."""

from pathlib import Path
import sys
from PIL import Image

here = Path(__file__).resolve().parent
for study in here.glob("*/study.json"):
    if sys.argv[1:] and study.parent.name not in sys.argv[1:]:
        continue
    directory = here.parents[1] / "public/models" / study.parent.name
    with Image.open(directory / "plate.png") as plate:
        card = plate.crop(plate.getchannel("A").getbbox())
        card.thumbnail((1152, 720), Image.Resampling.LANCZOS)
        card.save(directory / "card.webp", quality=94, method=6)
