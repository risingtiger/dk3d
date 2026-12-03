"""Render the transparent plate and content-specific specimen thumbnails."""

import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from form import running_pose

OUT = HERE.parents[1] / "public/models/cheetah"
scene = bpy.context.scene
cam = scene.camera


def frame(target, delta, scale):
    cam.location = Vector(target) + Vector(delta)
    cam.rotation_euler = (-Vector(delta)).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = scale


def render(path):
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


if "--proof" in sys.argv:
    scene.cycles.samples = 5
    scene.render.resolution_percentage = 48
    render(OUT / "proof.png")
else:
    for obj in scene.objects:
        if "partId" in obj:
            obj.hide_render = not obj["partId"].startswith("cheetah.skin.")
    render(OUT / "plate.png")
    cache = HERE.parent / "maps" / "cheetah"
    cache.mkdir(parents=True, exist_ok=True)
    scene.render.resolution_x = 1240
    scene.render.resolution_y = 1050
    scene.cycles.samples = 80
    for name in ("Front portrait", "Three-quarter portrait", "Profile portrait"):
        scene.camera = bpy.data.objects[name]
        render(cache / (name + ".png"))
    scene.camera = cam
    scene.render.resolution_x = 620
    scene.render.resolution_y = 410
    scene.render.resolution_percentage = 100
    scene.cycles.samples = 16
    crops = {
        "skin": (running_pose((-2.35, -0.30, 2.16)), (-5.6, -7.0, -0.1), 1.15),
        "muscles": ((0.20, 0, 2.03), (-1.1, -8, 1.45), 4.05),
        "nerves": ((-1.48, 0, 2.19), (-1.2, -6.5, 1.8), 2.65),
        "organs": ((-0.60, 0, 2.0), (-1.65, -6.6, 1.50), 2.12),
        "bones": ((-0.53, 0, 2.08), (-2.0, -6.5, 1.60), 4.3),
    }
    for layer, (p, delta, scale) in crops.items():
        for o in scene.objects:
            if "partId" in o:
                _, system, part = o["partId"].split(".")
                o.hide_render = system != layer or (
                    layer == "organs" and part == "left_lung"
                )
        frame(p, delta, scale)
        render(OUT / (layer + ".png"))
