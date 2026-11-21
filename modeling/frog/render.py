"""Render transparent lesson art from the saved master. Use -- --proof for a quick plate."""

from pathlib import Path
import sys
import bpy

root = Path(bpy.data.filepath).resolve().parents[2]
dest = root / "public/models/red-eyed-tree-frog"
scene = bpy.context.scene
proof = "--proof" in sys.argv
if proof:
    scene.render.resolution_percentage = 35
    scene.cycles.samples = 6
    scene.render.filepath = str(dest / "proof.png")
else:
    scene.render.filepath = str(dest / "plate.png")
bpy.ops.render.render(write_still=True)
for layer in ("skin", "muscles", "nerves", "organs", "bones"):
    for obj in scene.objects:
        if obj.type == "MESH":
            obj.hide_render = obj["partId"].split(".")[1] != layer
    scene.render.resolution_x = 656
    scene.render.resolution_y = 448
    scene.render.resolution_percentage = 100
    scene.cycles.samples = 12
    if layer == "organs":
        scene.camera.data.ortho_scale = 4.76
    else:
        scene.camera.data.ortho_scale = 5.95
    scene.render.filepath = str(dest / (layer + ".png"))
    bpy.ops.render.render(write_still=True)
