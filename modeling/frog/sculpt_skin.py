"""Fuse overlapping skin masses and transfer their UV paint and anatomical IDs."""

from collections import defaultdict
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform, closest_point_on_tri
from math import isfinite


def fuse_skin(scene, nose, vent):
    eligible = {
        "Rainforest mantle",
        "Limb flash colors",
        "Wrist transition",
        "Leaf green",
        "Apricot toes",
        "Persimmon pads",
    }
    surfaces = [
        o
        for o in scene.objects
        if o.type == "MESH"
        and o.get("partId", "").startswith("frog.skin.")
        and o["partId"] != "frog.skin.tympana"
        and o.data.materials[0].name in eligible
    ]
    points = []
    triangles = []
    tags = []
    tex = []
    for obj in surfaces:
        mesh = obj.data
        start = len(points)
        points.extend(v.co.copy() for v in mesh.vertices)
        mesh.calc_loop_triangles()
        uv = mesh.uv_layers.active.data
        for tri in mesh.loop_triangles:
            indices = tuple(start + i for i in tri.vertices)
            a, b, c = (points[i] for i in indices)
            if (b - a).cross(c - a).length < 1e-10:
                continue
            triangles.append(indices)
            tags.append(obj)
            tex.append(tuple(Vector((*uv[i].uv, 0)) for i in tri.loops))
    tree = BVHTree.FromPolygons(points, triangles, all_triangles=True)
    raw = bpy.data.meshes.new("Skin union working mesh")
    raw.from_pydata(points, [], triangles)
    raw.update()
    bm = bmesh.new()
    bm.from_mesh(raw)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.00008)
    bm.to_mesh(raw)
    bm.free()
    proxy = bpy.data.objects.new("Skin union", raw)
    scene.collection.objects.link(proxy)
    remesh = proxy.modifiers.new("Blend intersecting volumes", "REMESH")
    remesh.mode = "VOXEL"
    remesh.voxel_size = 0.013
    smooth = proxy.modifiers.new("Relax joint transitions", "SMOOTH")
    smooth.factor = 0.90
    smooth.iterations = 9
    # The sampled union is one continuous surface; its normals are retained
    # across the seams between independently hideable parts.
    graph = bpy.context.evaluated_depsgraph_get()
    evaluated = proxy.evaluated_get(graph)
    skin = evaluated.to_mesh()
    # Keep the finest phalanges, tendon fibers and dorsal muscles beneath the
    # relaxed envelope, including where the thin distal toes change direction.
    boundary = BVHTree.FromPolygons(
        [v.co for v in skin.vertices], [f.vertices[:] for f in skin.polygons]
    )
    for obj in scene.objects:
        uid = obj.get("partId", "")
        if not uid or uid.startswith("frog.skin."):
            continue
        for v in obj.data.vertices:
            nearest, normal, _, dist = boundary.find_nearest(v.co, 0.10)
            if nearest is not None:
                excess = (v.co - nearest).dot(normal) + 0.009
                if excess > 0:
                    v.co -= normal * excess
        obj.data.update()
    groups = defaultdict(list)
    nearest = [tree.find_nearest(v.co)[2] for v in skin.vertices]
    for face in skin.polygons:
        face_tri = tree.find_nearest(face.center)[2]
        groups[tags[face_tri]].append((face, face_tri))
    for old, faces in groups.items():
        indices = {}
        coords = []
        normals = []
        quads = []
        uvs = []
        for face, face_tri in faces:
            corners = []
            for vi in face.vertices:
                co = skin.vertices[vi].co
                if vi not in indices:
                    indices[vi] = len(coords)
                    coords.append(co.copy())
                    normals.append(skin.vertices[vi].normal.copy())
                corners.append(indices[vi])
                source_tri = nearest[vi] if tags[nearest[vi]] == old else face_tri
                a, b, c = (points[i] for i in triangles[source_tri])
                value = barycentric_transform(
                    closest_point_on_tri(co, a, b, c), a, b, c, *tex[source_tri]
                )
                if not isfinite(value.x) or not isfinite(value.y):
                    value = tex[source_tri][0]
                # A face at a wrapping seam uses the same UV island at every corner.
                ref = tex[face_tri][0]
                u = value.x - round(value.x - ref.x)
                v = value.y - round(value.y - ref.y)
                uvs.extend((u, v))
            quads.append(corners)
        dst = bpy.data.meshes.new(old.data.name + " · sculpt")
        dst.from_pydata(coords, [], quads)
        dst.update()
        layer = dst.uv_layers.new(name="Anatomy paint")
        layer.data.foreach_set("uv", uvs)
        dst.polygons.foreach_set("use_smooth", [True] * len(dst.polygons))
        dst.normals_split_custom_set_from_vertices(normals)
        dst.materials.append(old.data.materials[0])
        attr = dst.attributes.new("_SECTION", "FLOAT_VECTOR", "POINT")
        attr.data.foreach_set(
            "vector",
            [
                n
                for x, y, z in coords
                for n in (
                    min(1, max(0, (x - nose) / (vent - nose))),
                    max(-1, min(1, (z - 0.82) / 0.49)),
                    abs(y),
                )
            ],
        )
        old_mesh = old.data
        old.data = dst
        bpy.data.meshes.remove(old_mesh)
    evaluated.to_mesh_clear()
    bpy.data.objects.remove(proxy, do_unlink=True)
    bpy.data.meshes.remove(raw)
