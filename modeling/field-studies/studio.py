"""Build the glTF registration hierarchy and a transparent specimen photography studio."""

import sys
from pathlib import Path
from tempfile import gettempdir
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
from anatomy_mesh import batches

PAINT = Path(gettempdir()) / "dk3d-field-paint"
M = {}


def pigment(
    name,
    hexcolor,
    rough=0.43,
    paint=None,
    relief=None,
    strength=0.5,
    metal=0,
    rough_map=None,
):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    rgb = [int(hexcolor[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    m.diffuse_color = tuple(
        x / 12.92 if x < 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in rgb
    ) + (1,)
    nodes, links = m.node_tree.nodes, m.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = m.diffuse_color
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Roughness"].default_value = rough

    def image_node(key, normal=False):
        tex = nodes.new("ShaderNodeTexImage")
        image = bpy.data.images.get(key)
        tex.image = image or bpy.data.images.load(
            str(PAINT / (key + ".jpg")), check_existing=True
        )
        if normal:
            tex.image.colorspace_settings.name = "Non-Color"
        return tex.outputs["Color"]

    if paint:
        links.new(image_node(paint), shader.inputs["Base Color"])
    if rough_map:
        channels = nodes.new("ShaderNodeSeparateColor")
        links.new(image_node(rough_map, True), channels.inputs["Color"])
        links.new(channels.outputs["Green"], shader.inputs["Roughness"])
    if relief:
        node = nodes.new("ShaderNodeNormalMap")
        node.inputs["Strength"].default_value = strength
        links.new(image_node(relief, True), node.inputs["Color"])
        links.new(node.outputs["Normal"], shader.inputs["Normal"])
    M[name] = m


def prepare():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    # The frog master packs these tissue paintings. Read images only, in order
    # to match its anatomical color and fibre treatment at macro distances.
    names = [
        "muscle.jpg",
        "fibers.png",
        "bone.jpg",
        "lung.jpg",
        "lung-relief.png",
        "ventricle.jpg",
        "stomach.jpg",
        "liver.jpg",
        "pores.png",
    ]
    with bpy.data.libraries.load(
        str(ROOT / "modeling/frog/Red-eyed Tree Frog.blend")
    ) as (src, dst):
        dst.images = [n for n in names if n in src.images]
    pigment("Muscle", "b85d53", 0.45, "muscle.jpg", "fibers.png", 0.26)
    pigment("Tendon", "e3c5a7", 0.39, relief="fibers.png", strength=0.24)
    pigment("Bone", "dfcfa3", 0.48, "bone.jpg", "pores.png", 0.14)
    pigment("Nerve", "efb841", 0.41)
    pigment("Brain", "e9ab73", 0.40, relief="pores.png", strength=0.18)
    pigment("Heart", "b94a56", 0.37, "ventricle.jpg")
    pigment("Lung", "c77982", 0.42, "lung.jpg", "lung-relief.png", 0.33)
    pigment("Gut", "df9e86", 0.40, "stomach.jpg")
    pigment("Liver", "9e5941", 0.38, "liver.jpg")
    pigment("Vessel", "aa555c", 0.39)
    pigment("Gill", "c4a69e", 0.46, relief="fibers.png", strength=0.26)
    pigment("Vein", "7d9cad", 0.38)


def group(name, uid, collection, parent=None):
    obj = bpy.data.objects.new(name, None)
    collection.objects.link(obj)
    obj.parent = parent
    obj.empty_display_size = 0.04
    obj["id"] = uid
    return obj


def tuck_under_skin(scene, skin_parts, clearance):
    """Keep teaching structures inside the final silhouette after smoothing.

    Use the nearest exterior triangle at the actual posed coordinates. This
    matters at small bent ankles, where two independently interpolated tubes
    can diverge by more than the thickness of the skin.
    """
    from mathutils.bvhtree import BVHTree

    verts, faces = [], []
    for obj in scene.objects:
        if obj.type != "MESH":
            continue
        _, system, part = obj["partId"].split(".")
        if system != "skin" or part not in skin_parts:
            continue
        # Thin surface decoration is outside the structural envelope.
        if obj.data.materials[0].name in {"Fine hair", "Pad ridges", "Lens caps"}:
            continue
        mesh = obj.data
        mesh.calc_loop_triangles()
        base = len(verts)
        verts.extend(v.co.copy() for v in mesh.vertices)
        faces.extend(
            tuple(base + i for i in tri.vertices) for tri in mesh.loop_triangles
        )
    boundary = BVHTree.FromPolygons(verts, faces, all_triangles=True)
    for obj in scene.objects:
        if obj.type != "MESH" or obj["partId"].split(".")[1] == "skin":
            continue
        for v in obj.data.vertices:
            point, normal, _, dist = boundary.find_nearest(v.co)
            offset = (v.co - point).dot(normal) + clearance
            if offset > 0:
                v.co = point - clearance * normal
        obj.data.update()


def finish(spec, section, envelope, skin_materials=()):
    scene = bpy.context.scene
    scene.name = spec["scientificName"]
    dest = ROOT / "public/models" / spec["slug"]
    dest.mkdir(exist_ok=True, parents=True)
    root = group(spec["name"], spec["id"], scene.collection)
    root["metersPerModelUnit"] = unit = spec["unit"]
    root["scientificName"] = spec["scientificName"]
    parts = {}
    for layer in spec["layers"]:
        col = bpy.data.collections.new(layer["name"])
        scene.collection.children.link(col)
        system = group(layer["name"], f"{spec['id']}.{layer['id']}", col, root)
        for key, name in layer["parts"].items():
            parts[key] = (col, group(name, system["id"] + "." + key, col, system))
    assert set(parts) == {p for p, m in batches}, set(parts).symmetric_difference(
        p for p, m in batches
    )
    for (key, mat), batch in batches.items():
        col, parent = parts[key]
        name = parent.name + " · " + mat
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(batch.verts, [], batch.faces)
        mesh.update()
        uv = mesh.uv_layers.new(name="Pigment")
        uv.data.foreach_set(
            "uv", [v for loop in mesh.loops for v in batch.uv[loop.vertex_index]]
        )
        attr = mesh.attributes.new("_SECTION", "FLOAT_VECTOR", "POINT")
        attr.data.foreach_set("vector", [v for p in batch.verts for v in section(*p)])
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        obj = bpy.data.objects.new(name, mesh)
        col.objects.link(obj)
        obj.parent = parent
        obj["partId"] = parent["id"]
        mesh.materials.append(M[mat])
    if skin_materials:
        from skin_union import fuse_surfaces

        surfaces = [
            o
            for o in scene.objects
            if o.type == "MESH"
            and o["partId"].split(".")[1] == "skin"
            and o.data.materials[0].name in skin_materials
        ]
        fuse_surfaces(scene, surfaces, section, voxel_size=0.015, smooth_steps=12)
    if envelope:
        tuck_under_skin(scene, envelope, 0.0035)
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = unit
    root.scale = (unit,) * 3
    bpy.ops.file.pack_all()
    bpy.context.view_layer.update()
    bpy.ops.export_scene.gltf(
        filepath=str(dest / "study.glb"),
        export_extras=True,
        export_attributes=True,
        export_tangents=True,
    )
    root.scale = (1,) * 3
    studio = bpy.data.collections.new("Plate studio")
    scene.collection.children.link(studio)

    def blender_coords(xyz):
        x, y, z = xyz
        return Vector((x, -z, y))

    target = blender_coords(spec["target"])

    def aim(obj, location):
        obj.location = location
        obj.rotation_euler = (target - obj.location).to_track_quat("-Z", "Y").to_euler()

    for label, pos, power, col, size in [
        ("Window", (-3.8, -4.5, 7), 480, (1, 0.944, 0.83), 4.2),
        ("Sky", (2.1, -1.4, 5), 165, (0.72, 0.87, 1), 4),
        ("Rim", (2.8, 3.9, 5), 680, (1, 0.91, 0.73), 3.1),
        ("Fill", (-3, -4, 1.4), 44, (0.86, 1, 0.96), 3.5),
    ]:
        light = bpy.data.lights.new(label, "AREA")
        light.energy, light.color, light.size = power, col, size
        light.shape = "DISK"
        if label == "Window":
            light.shape = "RECTANGLE"
            light.size, light.size_y = 3.6, 1.75
        obj = bpy.data.objects.new(label, light)
        studio.objects.link(obj)
        aim(obj, Vector(pos))
    world = bpy.data.worlds.new("Daylight")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.79, 0.88, 1, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.28
    scene.world = world
    cam = bpy.data.cameras.new("Landscape camera")
    scene.camera = bpy.data.objects.new("Atlas camera", cam)
    studio.objects.link(scene.camera)
    aim(scene.camera, target + blender_coords(spec["viewOffset"]))
    cam.type = "ORTHO"
    cam.ortho_scale = spec["frameWidth"]
    scene.render.engine = "CYCLES"
    scene.cycles.samples = spec.get("plateSamples", 24)
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.resolution_x, scene.render.resolution_y = spec.get("plateSize", (1920, 1280))
    scene.render.resolution_percentage = 100
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.filepath = str(dest / "plate.png")
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_perspective = "CAMERA"
                area.spaces.active.overlay.show_overlays = False
    bpy.ops.wm.save_as_mainfile(
        filepath=str(HERE / spec["slug"] / (spec["name"] + ".blend")), compress=True
    )
    render(spec, dest)


def render(spec, dest):
    scene = bpy.context.scene
    camera = scene.camera
    origin = camera.location.copy()
    rotation = camera.rotation_euler.to_quaternion()
    right = rotation @ Vector((1, 0, 0))
    up = rotation @ Vector((0, 1, 0))
    for layer in spec["layers"]:
        key = layer["id"]
        for obj in scene.objects:
            if obj.type == "MESH":
                obj.hide_render = obj["partId"].split(".")[1] != key
        if key == "skin":
            scene.render.filepath = str(dest / "plate.png")
            bpy.ops.render.render(write_still=True)
        scene.cycles.samples = 12
        scene.render.resolution_x, scene.render.resolution_y = 656, 448
        camera.location = origin.copy()
        camera.data.ortho_scale = spec["frameWidth"]
        bpy.context.view_layer.update()
        # Fit the visible system in the thumbnail, including sparse organs that
        # occupy only a small part of the intact animal.
        inv = camera.matrix_world.inverted()
        xs, ys = [], []
        for obj in scene.objects:
            if obj.type != "MESH" or obj.hide_render:
                continue
            transform = inv @ obj.matrix_world
            for v in obj.data.vertices:
                p = transform @ v.co
                xs.append(p.x)
                ys.append(p.y)
        camera.location += right * ((min(xs) + max(xs)) * 0.5) + up * (
            (min(ys) + max(ys)) * 0.5
        )
        camera.data.ortho_scale = 1.16 * max(
            max(xs) - min(xs), (max(ys) - min(ys)) * 656 / 448
        )
        scene.render.filepath = str(dest / (key + ".png"))
        bpy.ops.render.render(write_still=True)
