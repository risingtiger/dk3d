"""Fuse the running silhouette and unwrap its continuous coat for pigment painting."""

from pathlib import Path
import sys
import math

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import bpy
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
coat.data.remesh_voxel_size = 0.012
bpy.ops.object.voxel_remesh()
for name, kind in [
    ("Blend junctions", "SMOOTH"),
    ("Retain curvature", "DECIMATE"),
    ("Regular triangles", "TRIANGULATE"),
]:
    mod = coat.modifiers.new(name, kind)
    if kind == "SMOOTH":
        mod.factor = 0.85
        mod.iterations = 9
    if kind == "DECIMATE":
        mod.ratio = 0.53
    bpy.ops.object.modifier_apply(modifier=name)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(
    angle_limit=math.radians(72), island_margin=0.0018, area_weight=0.25
)
bpy.ops.object.mode_set(mode="OBJECT")
mesh = coat.data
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
