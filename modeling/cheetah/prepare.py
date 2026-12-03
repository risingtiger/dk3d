"""Fuse the running silhouette and unwrap its continuous coat for pigment painting."""

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bpy
import numpy as np
from form import head_local
from geometry import batches, final_mesh, material
from skin import build_fur

CACHE = HERE.parent / "maps/cheetah"
CACHE.mkdir(parents=True, exist_ok=True)
material("Pelage", "c99858")
build_fur()
coat = final_mesh(
    "coat", "Pelage", batches["coat", "Pelage"], bpy.context.scene.collection
)
bpy.context.view_layer.objects.active = coat
bpy.ops.object.select_all(action="DESELECT")
coat.select_set(True)
coat.data.remesh_voxel_size = 0.009
bpy.ops.object.voxel_remesh()
for name, kind in [
    ("Blend junctions", "SMOOTH"),
    ("Retain curvature", "DECIMATE"),
    ("Regular triangles", "TRIANGULATE"),
]:
    mod = coat.modifiers.new(name, kind)
    if kind == "SMOOTH":
        mod.factor = 0.85
        mod.iterations = 6
    if kind == "DECIMATE":
        mod.ratio = 0.48
    bpy.ops.object.modifier_apply(modifier=name)
# Unwrap the face separately so the photographic fur holds up in a close shot.
mesh = coat.data
centers = np.array([p.center[:] for p in mesh.polygons])
hx, _ = head_local(*centers[:, :2].T)
portrait = (hx < -2.02) & (centers[:, 2] > 1.70)
bpy.context.tool_settings.mesh_select_mode = (False, False, True)
for selected, height, offset in [(~portrait, 0.64, 0.0), (portrait, 0.356, 0.644)]:
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="DESELECT")
    bpy.ops.object.mode_set(mode="OBJECT")
    mesh.polygons.foreach_set("select", selected)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.uv.smart_project(
        angle_limit=math.radians(72), island_margin=0.0023, area_weight=0.25
    )
    bpy.ops.object.mode_set(mode="OBJECT")
    coords = np.empty((len(mesh.loops), 2), dtype="f")
    mesh.uv_layers.active.data.foreach_get("uv", coords.ravel())
    inds = np.array([p.loop_indices[:] for p in mesh.polygons])[selected].ravel()
    coords[inds, 1] = offset + height * coords[inds, 1]
    mesh.uv_layers.active.data.foreach_set("uv", coords.ravel())
mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), dtype=bool))
verts = np.empty(len(mesh.vertices) * 3, "f")
mesh.vertices.foreach_get("co", verts)
mesh.calc_loop_triangles()
tri = np.array([t.vertices[:] for t in mesh.loop_triangles], dtype="i")
loops = np.array([t.loops[:] for t in mesh.loop_triangles], dtype="i")
uv = np.empty(len(mesh.loops) * 2, "f")
mesh.uv_layers.active.data.foreach_get("uv", uv)
np.savez(
    CACHE / "surface.npz",
    verts=verts.reshape(-1, 3),
    tri=tri,
    uv=uv.reshape(-1, 2)[loops],
)
coat.name = "Continuous pelt"
bpy.data.libraries.write(str(CACHE / "pelt.blend"), {coat}, compress=True)
print("Coat ready:", len(tri), "triangles", flush=True)
