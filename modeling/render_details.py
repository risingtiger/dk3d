"""Render HUD specimen details from the packed master. Run in a separate Blender process."""

import math
import os
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

out = Path(bpy.data.filepath).resolve().parents[1] / "public/models"
scene = bpy.context.scene
scene.render.resolution_x = 256
scene.render.resolution_y = 256
scene.render.resolution_percentage = 100
scene.cycles.samples = 20
models = [o for o in scene.objects if o.type == "MESH"]
for o in models:
    o.hide_render = True
samples = [
    ("skin", ["head_shields", "eyes"], 0, 0.054),
    ("muscles", ["epaxial", "tendons"], 0.338, 0.367),
    ("nerves", ["spinal_nerves", "spinal_cord"], 0.343, 0.384),
    ("organs", ["heart"], 0.197, 0.26),
    ("bones", ["vertebrae", "ribs"], 0.347, 0.374),
]
selected = os.environ.get("RACER_DETAIL")
if selected is not None:
    samples = [sample for sample in samples if sample[0] == selected]
    if not samples:
        raise ValueError(f"Unknown detail layer: {selected}")
for layer, parts, start, end in samples:
    originals = {}
    for obj in models:
        if obj.get("partId", "").split(".")[-1] not in parts:
            continue
        # Keep each object's light links active while cropping a temporary mesh.
        originals[obj] = obj.data
        obj.data = obj.data.copy()
        data = obj.data
        att = data.attributes["_SECTION"]
        remove = [
            v.index
            for v in data.vertices
            if not start <= att.data[v.index].vector.x <= end
        ]
        bm = bmesh.new()
        bm.from_mesh(data)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in remove], context="VERTS")
        bm.to_mesh(data)
        bm.free()
        obj.hide_render = False
    verts = [v.co for o in originals for v in o.data.vertices]
    lo = Vector(tuple(min(v[i] for v in verts) for i in range(3)))
    hi = Vector(tuple(max(v[i] for v in verts) for i in range(3)))
    center = (hi + lo) * 0.5
    view = Vector((-0.45, -1.6, 1.55)).normalized()
    if layer == "skin":
        view = Vector((-0.45, -1.6, 0.86)).normalized()
    scene.camera.location = center + view * 8
    scene.camera.rotation_euler = (-view).to_track_quat("-Z", "Y").to_euler()
    scene.camera.rotation_euler.rotate_axis(
        "Z", math.radians(-28 if layer != "skin" else 13)
    )
    rotation = scene.camera.rotation_euler.to_matrix().transposed()
    proj = [rotation @ (v - center) for v in verts]
    scene.camera.data.ortho_scale = 1.12 * max(
        max(p[k] for p in proj) - min(p[k] for p in proj) for k in (0, 1)
    )
    scene.render.filepath = str(out / (layer + ".png"))
    bpy.ops.render.render(write_still=True)
    for obj, original in originals.items():
        cropped = obj.data
        obj.data = original
        obj.hide_render = True
        bpy.data.meshes.remove(cropped)
result = {"details": len(samples)}
