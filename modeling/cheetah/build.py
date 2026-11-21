"""Assemble the editable cheetah master and export the viewer's registered GLB."""

from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bpy
from mathutils.bvhtree import BVHTree
import numpy as np
from geometry import V, batches, final_mesh, material
from form import TAIL, head_local, profile
import skin
import anatomy
import viscera
import thorax
import hair

CACHE = HERE.parent / "maps/cheetah"
OUT = HERE.parents[1] / "public/models/cheetah"
OUT.mkdir(parents=True, exist_ok=True)
# This generator always runs in its own background Blender process.
if not bpy.app.background:
    raise RuntimeError("Run the cheetah generator in a fresh background process.")
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "Cheetah · extended gallop"
catalog = json.loads((HERE / "anatomy.json").read_text())
palette = {
    "Graphite leather": ("403838", 0.77),
    "Claw horn": ("867258", 0.54),
    "Nose leather": ("403537", 0.41),
    "Nostril velvet": ("211d21", 0.71),
    "Lip sepia": ("35272a", 0.52),
    "Kohl": ("302724", 0.47),
    "Lid fur": ("ba935f", 0.80),
    "Ivory fur": ("ecddbb", 0.81),
    "Eye glint": ("fff2d7", 0.19),
    "Follicle": ("59443a", 0.68),
    "Whisker ivory": ("ded4b9", 0.48),
    "Bone ivory": ("dccba5", 0.62),
    "Joint enamel": ("eee3c8", 0.40),
    "Disc cartilage": ("9cbbb5", 0.63),
    "Hyaline aqua": ("a3c7c1", 0.49),
    "Tooth enamel": ("f2e7d4", 0.32),
    "Tendon silk": ("edc7a1", 0.43),
    "Pulmonary tracery": ("b77583", 0.50),
    "Bronchial cream": ("eed4ae", 0.49),
    "Windpipe": ("bc9b80", 0.57),
    "Coronary fat": ("dbab6e", 0.52),
    "Coronary artery": ("c87860", 0.40),
    "Coronary vein": ("8b747e", 0.42),
    "Arterial red": ("ba4e4e", 0.42),
    "Venous teal": ("5798a4", 0.41),
    "Pulmonary blue": ("629aaa", 0.44),
    "Gullet rose": ("ca8d88", 0.54),
    "Ureter cream": ("dec8a5", 0.45),
    "Intestinal peach": ("d69b89", 0.50),
    "Colon rose": ("bc8286", 0.51),
    "Cerebral blush": ("d6a395", 0.50),
    "Cerebellar rose": ("c28f81", 0.50),
    "Gyri": ("e5b6a2", 0.52),
    "Neural gold": ("e8aa41", 0.45),
    "Neural lemon": ("f5cb67", 0.43),
}
for n, (c, r) in palette.items():
    material(n, c, r)
for n, r in [
    ("Fascicles", 0.50),
    ("Organ capsule", 0.40),
    ("Amber iris", 0.24),
    ("Ear velvet", 0.75),
    ("Rhinarium", 0.52),
]:
    material(n, "ffffff", r, True)
coatmat = material("Savanna pelage", "ffffff", 0.79)
bs = coatmat.node_tree.nodes.get("Principled BSDF")
bs.inputs["Sheen Weight"].default_value = 0.16
for file, is_normal in [("Savanna coat.jpg", False), ("Hair relief.jpg", True)]:
    img = bpy.data.images.load(str(CACHE / file))
    img.pack()
    tex = coatmat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    if is_normal:
        img.colorspace_settings.name = "Non-Color"
        nm = coatmat.node_tree.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = 0.60
        coatmat.node_tree.links.new(tex.outputs["Color"], nm.inputs["Color"])
        coatmat.node_tree.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    else:
        coatmat.node_tree.links.new(tex.outputs["Color"], bs.inputs["Base Color"])
lungmat = material("Lung parenchyma", "ffffff", 0.44)
lungtex = lungmat.node_tree.nodes.new("ShaderNodeTexImage")
lungtex.image = bpy.data.images.load(str(CACHE / "Pulmonary lobules.jpg"))
lungtex.image.pack()
lungmat.node_tree.links.new(
    lungtex.outputs["Color"],
    lungmat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"],
)
hairmat = material("Short guard hairs", "ffffff", 0.85)
hairtex = hairmat.node_tree.nodes.new("ShaderNodeTexImage")
hairtex.image = bpy.data.images["Savanna coat.jpg"]
hairmat.node_tree.links.new(
    hairtex.outputs["Color"],
    hairmat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"],
)


def empty(name, parent, col, uid):
    obj = bpy.data.objects.new(name, None)
    col.objects.link(obj)
    obj.parent = parent
    obj["id"] = uid
    obj.empty_display_size = 0.035
    return obj


root = empty("Cheetah", None, scene.collection, "cheetah")
root["scientificName"] = "Acinonyx jubatus"
root["metersPerModelUnit"] = 0.285
root["pose"] = "Extended suspension, rotary gallop"
parts = {}
for layer in catalog:
    col = bpy.data.collections.new(layer["name"])
    scene.collection.children.link(col)
    node = empty(layer["name"], root, col, "cheetah." + layer["id"])
    for part, label in layer["parts"].items():
        parts[part] = (empty(label, node, col, node["id"] + "." + part), col)
with bpy.data.libraries.load(str(CACHE / "pelt.blend")) as (a, b):
    b.objects = ["Continuous pelt"]
pelt = b.objects[0].data
xyz = np.empty(len(pelt.vertices) * 3, "f")
pelt.vertices.foreach_get("co", xyz)
xyz = xyz.reshape(-1, 3)
norm = np.empty(xyz.size, "f")
pelt.vertices.foreach_get("normal", norm)
norm = norm.reshape(-1, 3)
tri = np.array([p.vertices[:] for p in pelt.polygons], dtype="i")
bvh = BVHTree.FromPolygons(xyz.tolist(), tri.tolist(), all_triangles=True)
uv = np.empty(len(pelt.loops) * 2, "f")
pelt.uv_layers.active.data.foreach_get("uv", uv)
uv = uv.reshape(-1, 2)[np.array([p.loop_indices[:] for p in pelt.polygons])]
center = xyz[tri].mean(axis=1)
x, y, z = center.T
hx, _ = head_local(x, y)
typ = np.full(len(tri), "coat", dtype="<U10")
typ[
    (x < 0)
    & (
        z
        < np.interp(x, [-3.2, -1.65, -1.3, -0.98, -0.56], [1.9, 1.85, 1.75, 1.58, 1.34])
    )
] = "forelegs"
typ[
    (x > 0.35)
    & (
        z
        < np.interp(
            x, [0.35, 0.74, 1.22, 1.63, 2, 3.2], [1.55, 1.75, 1.84, 1.97, 1.88, 1.85]
        )
    )
] = "hindlegs"
typ[(x > 1.70) & (z > 1.91)] = "tail"
typ[hx < -2.07] = "face_fur"
# A reaching forepaw crosses the x coordinate of the head.
typ[(hx < -2.07) & (z < 1.80)] = "forelegs"


def attribute(obj, co, part):
    x, y, z = co.T
    hx, hy = head_local(x, y)
    underside, _, w = profile(hx)
    tail_axis = np.interp(x, [r[0] for r in TAIL], [r[1] for r in TAIL])
    tail_width = np.interp(x, [r[0] for r in TAIL], [r[3] for r in TAIL])
    tail_region = (x > 1.70) & (z > 1.91)
    across = np.where(
        tail_region,
        (y - tail_axis) / np.maximum(0.025, tail_width),
        hy / np.maximum(0.20, w),
    )
    # Project head to tail, retaining the contralateral wall where the cut passes.
    longitudinal = np.where((x < -1.58) & (z > 1.90), hx, x)
    # An organ window through the rib cage leaves the distal legs intact.
    below_trunk = np.maximum(0, (underside - z) / 0.12)
    section = np.column_stack(
        (
            np.clip((longitudinal + 2.97) / 7.678, 0, 1),
            np.clip(-across, -1, 1),
            below_trunk,
        )
    )
    obj.data.attributes.new("_SECTION", "FLOAT_VECTOR", "POINT").data.foreach_set(
        "vector", section.astype("f").ravel()
    )
    obj["partId"] = parts[part][0]["id"]


for part in np.unique(typ):
    take = typ == part
    used, idx = np.unique(tri[take].ravel(), return_inverse=True)
    coord = xyz[used]
    mesh = bpy.data.meshes.new("Painted " + part)
    mesh.from_pydata(coord.tolist(), [], idx.reshape(-1, 3).tolist())
    mesh.update()
    mesh.polygons.foreach_set("use_smooth", np.ones(sum(take), dtype=bool))
    mesh.normals_split_custom_set_from_vertices(norm[used].tolist())
    mesh.uv_layers.new(name="Pelt atlas").data.foreach_set("uv", uv[take].ravel())
    node, col = parts[part]
    obj = bpy.data.objects.new(mesh.name, mesh)
    col.objects.link(obj)
    obj.parent = node
    mesh.materials.append(coatmat)
    attribute(obj, coord, part)
hair.groom(xyz, tri, norm, uv, typ, parts, hairmat, attribute)
# The actual nose, pupils and other surface accents remain independently addressable.
skin.build_fur()
del batches["coat", "Pelage"]
skin.face(bvh)
anatomy.skull()
anatomy.cage()
anatomy.muscles()
thorax.sheets()
viscera.organs()
viscera.nerves()
skinparts = set(catalog[0]["parts"])
for (part, mat), group in batches.items():
    node, col = parts[part]
    # Tuck an illustration stroke under the shell when it reaches the short-haired surface.
    if part not in skinparts:
        fitted = []
        for p in group[0]:
            hit, normal, _, dist = bvh.find_nearest(p)
            if normal.dot(V(p) - hit) > -0.015:
                fitted.append(tuple(hit - normal * 0.016))
            else:
                fitted.append(p)
        group[0][:] = fitted
    obj = final_mesh(part, mat, group, col, node)
    co = np.asarray(group[0], dtype="f")
    attribute(obj, co, part)
    if mat == "Lung parenchyma":
        x, y, z = co.T
        coords = np.column_stack((x * 2.6 + y * 0.91, z * 2.6 + y * 0.71))
        indices = np.empty(len(obj.data.loops), dtype="i")
        obj.data.loops.foreach_get("vertex_index", indices)
        obj.data.uv_layers.new(name="Pleural detail").data.foreach_set(
            "uv", coords[indices].astype("f").ravel()
        )
missing = [k for k, (node, col) in parts.items() if not node.children]
assert not missing, missing
bpy.ops.object.select_all(action="DESELECT")
for obj in scene.objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = root
root.scale = (root["metersPerModelUnit"],) * 3
bpy.context.view_layer.update()
bpy.ops.export_scene.gltf(
    filepath=str(OUT / "cheetah.glb"),
    export_format="GLB",
    use_active_scene=True,
    use_selection=True,
    export_extras=True,
    export_attributes=True,
    export_yup=True,
    export_normals=True,
    export_texcoords=True,
    export_cameras=False,
    export_lights=False,
    export_animations=False,
    export_image_format="AUTO",
)
root.scale = (1, 1, 1)
bpy.ops.object.select_all(action="DESELECT")
studio = bpy.data.collections.new("Illustration studio")
scene.collection.children.link(studio)


def aim(obj, p):
    obj.rotation_euler = (V(p) - obj.location).to_track_quat("-Z", "Y").to_euler()


def softbox(name, pos, p, power, size, tint):
    lamp = bpy.data.lights.new(name, "AREA")
    lamp.energy = power
    lamp.shape = "DISK"
    lamp.size = size
    lamp.color = tint
    obj = bpy.data.objects.new(name, lamp)
    studio.objects.link(obj)
    obj.location = pos
    aim(obj, p)


softbox("Warm key", (-4.1, -5.6, 7.2), (-0.45, 0, 1.7), 490, 5.3, (1, 0.88, 0.72))
softbox("Skylight", (1.3, -3.0, 5.9), (0, 0, 2), 190, 4.6, (0.77, 0.89, 1))
softbox("Coat rim", (3.0, 3.2, 5.5), (0.5, 0, 2), 620, 3.2, (1, 0.86, 0.64))
softbox("Eye light", (-5, -2.6, 3.1), (-2.5, 0, 2.3), 80, 2, (1, 0.96, 0.90))
scene.world = bpy.data.worlds.new("Soft daylight")
scene.world.use_nodes = True
scene.world.node_tree.nodes.get("Background").inputs[0].default_value = (
    0.64,
    0.72,
    0.83,
    1,
)
scene.world.node_tree.nodes.get("Background").inputs[1].default_value = 0.42
cam = bpy.data.cameras.new("Landscape plate")
obj = bpy.data.objects.new(cam.name, cam)
studio.objects.link(obj)
scene.camera = obj
target = V((0.75, 0, 1.59))
obj.location = target + V((-2.4, -13, 2.05))
aim(obj, target)
cam.type = "ORTHO"
cam.ortho_scale = 8.42
scene.render.engine = "CYCLES"
scene.cycles.samples = 24
scene.cycles.use_denoising = True
scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.resolution_x = 2048
scene.render.resolution_y = 1536
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.render.filepath = "//../../public/models/cheetah/plate.png"
bpy.context.preferences.filepaths.save_version = 0
for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        area.spaces.active.region_3d.view_perspective = "CAMERA"
        area.spaces.active.overlay.show_overlays = False
        area.spaces.active.shading.type = "MATERIAL"
        area.spaces.active.shading.use_scene_world = True
        area.spaces.active.shading.use_scene_lights = True
for image in bpy.data.images:
    if image.packed_file:
        image.filepath = "//../maps/cheetah/" + Path(image.filepath).name
bpy.ops.wm.save_as_mainfile(
    filepath=str(HERE / "Cheetah.blend"), compress=True, relative_remap=False
)
print("Selectable parts:", len(parts), flush=True)
