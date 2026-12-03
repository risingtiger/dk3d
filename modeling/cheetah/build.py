"""Assemble the editable cheetah master and export the viewer's registered GLB."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import anatomy
import bpy
import hair
import numpy as np
import portrait
import skin
import thorax
import viscera
from facial_form import local_point
from form import TAIL, head_local, head_turn, neck_drop, on_tail, profile, running_pose
from geometry import V, batches, final_mesh, material
from mathutils.bvhtree import BVHTree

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
    "Follicle": ("5a4d3f", 0.78),
    "Lip sepia": ("35272a", 0.52),
    "Pinna down": ("9e927f", 0.84),
    "Wet lid": ("362e29", 0.19),
    "Whisker ivory": ("b9b8aa", 0.54),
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
    ("Ear velvet", 0.75),
]:
    material(n, "ffffff", r, True)
portrait_image = bpy.data.images.load(str(HERE / "pigment/Zimanga.jpg"))
portrait_image.pack()
for name, rough in [
    ("Nasal grain", 0.45),
    ("Amber iris", 0.15),
    ("Auricular fur", 0.89),
]:
    mat = material(name, "ffffff", rough)
    shader = mat.node_tree.nodes.get("Principled BSDF")
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = portrait_image
    mat.node_tree.links.new(tex.outputs["Color"], shader.inputs["Base Color"])
    if name == "Amber iris":
        shader.inputs["IOR"].default_value = 1.376
        shader.inputs["Coat Weight"].default_value = 0.22
        shader.inputs["Coat Roughness"].default_value = 0.11
    if name == "Nasal grain":
        noise = mat.node_tree.nodes.new("ShaderNodeTexNoise")
        coords = mat.node_tree.nodes.new("ShaderNodeTexCoord")
        mat.node_tree.links.new(coords.outputs["Object"], noise.inputs["Vector"])
        noise.inputs["Scale"].default_value = 1450
        noise.inputs["Detail"].default_value = 1.5
        bump = mat.node_tree.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.24
        bump.inputs["Distance"].default_value = 0.00055
        mat.node_tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        mat.node_tree.links.new(bump.outputs["Normal"], shader.inputs["Normal"])
coatmat = material("Savanna pelage", "ffffff", 0.79)
bs = coatmat.node_tree.nodes.get("Principled BSDF")
bs.inputs["Sheen Weight"].default_value = 0.11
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
credits = (
    "Facial and shoulder pigment adapted from Female Cheetah by Andy Morffew. "
    "https://commons.wikimedia.org/wiki/File:Female_Cheetah_(52655913086).jpg "
    "CC BY 2.0 https://creativecommons.org/licenses/by/2.0/ . "
    "Lateral facial pigment adapted from Cheetah portrait side by Bilby. "
    "https://commons.wikimedia.org/wiki/File:Cheetah_portrait_side.jpg "
    "CC BY 3.0 https://creativecommons.org/licenses/by/3.0/ . "
    "Both photographs were cropped, colour adjusted, reprojected and blended."
)
root["photographicPigment"] = credits
credit_text = bpy.data.texts.new("Photographic texture credits")
credit_text.use_fake_user = True
credit_text.write(credits)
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
typ[on_tail(x, y, z)] = "tail"
typ[hx < -2.07] = "face_fur"
# A reaching forepaw crosses the x coordinate of the head.
typ[(hx < -2.07) & (z < 1.67)] = "forelegs"
posed_xyz = running_pose(xyz)
pelt.vertices.foreach_set("co", posed_xyz.ravel())
pelt.update()
posed_norm = np.empty_like(norm)
pelt.vertices.foreach_get("normal", posed_norm.ravel())


def attribute(obj, co, part):
    x, y, z = co.T
    hx, hy = head_local(x, y)
    underside, _, w = profile(hx)
    tail_axis = np.interp(x, [r[0] for r in TAIL], [r[1] for r in TAIL])
    tail_width = np.interp(x, [r[0] for r in TAIL], [r[3] for r in TAIL])
    tail_region = on_tail(x, y, z)
    across = np.where(
        tail_region,
        (y - tail_axis) / np.maximum(0.025, tail_width),
        hy / np.maximum(0.20, w),
    )
    # Project head to tail, retaining the contralateral wall where the cut passes.
    longitudinal = np.where((x < -1.58) & (z > 1.90), hx, x)
    # An organ window through the rib cage leaves the distal legs intact.
    below_trunk = np.maximum(0, (underside - neck_drop(hx) - z) / 0.12)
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
    mesh.from_pydata(posed_xyz[used].tolist(), [], idx.reshape(-1, 3).tolist())
    mesh.update()
    mesh.polygons.foreach_set("use_smooth", np.ones(sum(take), dtype=bool))
    mesh.normals_split_custom_set_from_vertices(posed_norm[used].tolist())
    mesh.uv_layers.new(name="Pelt atlas").data.foreach_set("uv", uv[take].ravel())
    node, col = parts[part]
    obj = bpy.data.objects.new(mesh.name, mesh)
    col.objects.link(obj)
    obj.parent = node
    mesh.materials.append(coatmat)
    attribute(obj, coord, part)
hair.groom(xyz, tri, norm, posed_norm, uv, typ, parts, hairmat, attribute)
# The actual nose, pupils and other surface accents remain independently addressable.
skin.build_fur()
del batches["coat", "Pelage"]
portrait.face(bvh)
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
            clearance = 0.042 if part in {"teeth", "mandible", "cranium"} else 0.016
            if normal.dot(V(p) - hit) > -clearance:
                fitted.append(tuple(hit - normal * clearance))
            else:
                fitted.append(p)
        group[0][:] = fitted
    obj = final_mesh(part, mat, group, col, node)
    co = np.asarray(group[0], dtype="f")
    attribute(obj, co, part)
    obj.data.vertices.foreach_set("co", running_pose(co).ravel())
    obj.data.update()
    if (part, mat) in portrait.detail_uv:
        coords = np.array(portrait.detail_uv[part, mat], dtype="f")
        indices = np.empty(len(obj.data.loops), dtype="i")
        obj.data.loops.foreach_get("vertex_index", indices)
        obj.data.uv_layers.new(name="Portrait detail").data.foreach_set(
            "uv", coords[indices].ravel()
        )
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
    export_copyright=credits,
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
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = root["metersPerModelUnit"]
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


softbox("Warm key", (-4.1, -5.6, 7.2), (-0.45, 0, 1.7), 490, 5.3, (1, 0.95, 0.87))
softbox("Skylight", (1.3, -3.0, 5.9), (0, 0, 2), 190, 4.6, (0.77, 0.89, 1))
softbox("Coat rim", (3.0, 3.2, 5.5), (0.5, 0, 2), 620, 3.2, (1, 0.92, 0.80))
softbox(
    "Eye light", (-4.82, 0.72, 2.30), (-2.4, -0.15, 1.97), 68, 0.82, (1, 0.97, 0.94)
)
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
target = V((-0.05, 0.20, 1.85))
obj.location = target + V((-0.85, -13, 2.00))
aim(obj, target)
cam.type = "ORTHO"
cam.ortho_scale = 6.88
# Matched portrait cameras make the revised proportions inspectable in the master.
for name, target, direction, width in [
    ("Front portrait", (-2.43, -0.349, 2.16), (-0.889, -0.163, -0.427), 0.92),
    ("Three-quarter portrait", (-2.39, -0.31, 2.16), (-0.676, -0.694, -0.248), 1.11),
    ("Profile portrait", (-2.12, -0.24, 2.23), (0.147, -0.989, 0.052), 1.72),
]:
    data = bpy.data.cameras.new(name)
    portrait_camera = bpy.data.objects.new(name, data)
    studio.objects.link(portrait_camera)
    data.lens = 135
    target = V(running_pose(target))
    direction = V(direction).normalized()
    distance = width * data.lens / data.sensor_width
    portrait_camera.location = target + direction * distance
    aim(portrait_camera, target)
    data.dof.use_dof = True
    near_eye = V(running_pose(head_turn(local_point(170, 320))))
    data.dof.focus_distance = (portrait_camera.location - near_eye).dot(direction)
    data.dof.aperture_fstop = 5.6
scene.render.engine = "CYCLES"
scene.cycles.samples = 64
scene.cycles.use_denoising = True
scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.resolution_x = 3840
scene.render.resolution_y = 2160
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
    if image == portrait_image:
        image.filepath = "//pigment/Zimanga.jpg"
    elif image.packed_file:
        image.filepath = "//../maps/cheetah/" + Path(image.filepath).name
bpy.ops.wm.save_as_mainfile(
    filepath=str(HERE / "Cheetah.blend"), compress=True, relative_remap=False
)
print("Selectable parts:", len(parts), flush=True)
