"""Render the landscape plate and illustrated layer swatches from the editable master."""

import os
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "public/models/emperor-angelfish"
scene = next(
    s
    for s in bpy.data.scenes
    if s.get("specimenId") == "imperator" or s.name.startswith("Pomacanthus imperator")
)
bpy.context.window.scene = scene
camera = scene.camera
scene.render.threads_mode = "FIXED"
scene.render.threads = 8
quick = bool(os.environ.get("EMPEROR_PROOF"))
scene.render.resolution_percentage = 40 if quick else 100
scene.cycles.samples = 5 if quick else 32
scene.render.filepath = str(OUT / ("proof.png" if quick else "plate.png"))
bpy.ops.render.render(write_still=True, scene=scene.name)
if not quick:
    scene.render.resolution_x = 960
    scene.render.resolution_y = 535
    scene.cycles.samples = 16
    scene.render.image_settings.file_format = "WEBP"
    scene.render.image_settings.quality = 94
    scene.render.filepath = str(OUT / "card.webp")
    bpy.ops.render.render(write_still=True, scene=scene.name)
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_x = 480
    scene.render.resolution_y = 360
    scene.cycles.samples = 14
    for layer, center, width in [
        ("skin", (-2.72, -0.12, 0.15), 2.34),
        ("muscles", (-0.68, -0.18, 0.12), 3.60),
        ("nerves", (-2.65, -0.03, 0.35), 1.91),
        ("organs", (-1.05, -0.1, -0.51), 3.95),
        ("bones", (-1.14, -0.13, -0.06), 4.38),
    ]:
        for obj in scene.objects:
            if obj.type == "MESH":
                obj.hide_render = obj["partId"].split(".")[1] != layer
        target = Vector(center)
        camera.location = target + Vector((-0.96, -12, 1.15))
        camera.rotation_euler = (
            (target - camera.location).to_track_quat("-Z", "Y").to_euler()
        )
        camera.data.ortho_scale = width
        scene.render.filepath = str(OUT / (layer + ".png"))
        bpy.ops.render.render(write_still=True, scene=scene.name)
