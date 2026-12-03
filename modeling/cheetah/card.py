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


# A full-resolution review sheet from the same saved Blender master.
cache = Path(__file__).resolve().parents[1] / "maps" / "cheetah"
panel_width, panel_height, gap = 960, 813, 8
width = 3 * panel_width + 2 * gap
paper = (229, 226, 219)
backdrop = (78, 77, 72)
sheet = Image.new("RGB", (width, panel_height + gap + 968), paper)
for i, name in enumerate(
    ("Front portrait", "Three-quarter portrait", "Profile portrait")
):
    with Image.open(cache / (name + ".png")) as view:
        panel = Image.new("RGB", (panel_width, panel_height), backdrop)
        view = view.resize(panel.size, Image.Resampling.LANCZOS)
        panel.paste(view, (0, 0), view)
        sheet.paste(panel, (i * (panel_width + gap), 0))
with Image.open(out / "plate.png") as plate:
    body = plate.crop(plate.getchannel("A").getbbox())
    factor = min((width - 140) / body.width, 864 / body.height)
    body = body.resize(
        (round(body.width * factor), round(body.height * factor)),
        Image.Resampling.LANCZOS,
    )
    panel = Image.new("RGB", (width, 968), backdrop)
    panel.paste(body, ((width - body.width) // 2, (968 - body.height) // 2), body)
    sheet.paste(panel, (0, panel_height + gap))
sheet.save(
    Path(__file__).resolve().parent / "Cheetah views.jpg", quality=95, subsampling=0
)
