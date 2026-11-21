"""Mesh strokes, swept sections and pigment for the anatomical illustration."""

from collections import defaultdict
import math
import bpy
import numpy as np
from mathutils import Vector

V = Vector
TAU = math.tau
batches = defaultdict(lambda: [[], [], []])
materials = {}


def linear(rgb):
    a = np.asarray(rgb) / 255.0
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def material(name, hexcolor, roughness=0.5, paint=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    rgb = linear(tuple(bytes.fromhex(hexcolor)))
    bs = mat.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*rgb, 1)
    bs.inputs["Roughness"].default_value = roughness
    mat.diffuse_color = (*rgb, 1)
    if paint:
        attr = mat.node_tree.nodes.new("ShaderNodeVertexColor")
        attr.layer_name = "Pigment"
        mat.node_tree.links.new(attr.outputs["Color"], bs.inputs["Base Color"])
    materials[name] = mat
    return mat


def add(part, mat, verts, faces, colors=None):
    vs, fs, cs = batches[(part, mat)]
    offset = len(vs)
    vs.extend(tuple(v) for v in verts)
    fs.extend(tuple(offset + i for i in f) for f in faces)
    if colors is not None:
        cs.extend(colors)


def sample(rows, n):
    p = np.array(rows, dtype=float)
    if n == 1:
        return p
    pad = np.concatenate((2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]))
    t = np.arange(n)[:, None] / n
    out = []
    for i in range(len(p) - 1):
        a, b, c, d = pad[i : i + 4]
        out.extend(
            0.5
            * (
                (2 * b)
                + (-a + c) * t
                + (2 * a - 5 * b + 4 * c - d) * t * t
                + (-a + 3 * b - 3 * c + d) * t**3
            )
        )
    return np.array(out + [p[-1]])


def frame(direction):
    tangent = V(direction).normalized()
    ref = V((0, 1, 0)) if abs(tangent.y) < 0.91 else V((0, 0, 1))
    side = (ref - tangent * ref.dot(tangent)).normalized()
    return tangent, side, tangent.cross(side).normalized()


def rings_faces(count, sides):
    fs = [
        (
            i * sides + j,
            i * sides + (j + 1) % sides,
            (i + 1) * sides + (j + 1) % sides,
            (i + 1) * sides + j,
        )
        for i in range(count - 1)
        for j in range(sides)
    ]
    fs.extend(
        (
            tuple(reversed(range(sides))),
            tuple((count - 1) * sides + j for j in range(sides)),
        )
    )
    return fs


def sweep(part, mat, rows, steps=5, sides=20, warp=None):
    # Columns give center, lateral radius and perpendicular radius.
    data = sample(rows, steps)
    pts = data[:, :3]
    verts = []
    for i, (x, y, z, w, h) in enumerate(data):
        t, s, b = frame(pts[min(i + 1, len(pts) - 1)] - pts[max(0, i - 1)])
        for j in range(sides):
            a = TAU * j / sides
            p = (
                V((x, y, z))
                + s * (max(w, 0.00045) * math.cos(a))
                + b * (max(h, 0.00045) * math.sin(a))
            )
            verts.append(warp(p) if warp else p)
    add(part, mat, verts, rings_faces(len(data), sides))


def line(part, mat, points, radius, steps=4, sides=10):
    radii = [radius] * len(points) if isinstance(radius, (float, int)) else radius
    sweep(part, mat, [(*p, r, r) for p, r in zip(points, radii)], steps, sides)


def ovoid(part, mat, center, axes, dir=(1, 0, 0), warp=None, res=28, lat=16):
    c = V(center)
    t, s, b = frame(dir)
    vertices = [c - t * axes[0]]
    faces = []
    for i in range(1, lat):
        a = math.pi * i / lat
        for j in range(res):
            angle = TAU * j / res
            vertices.append(
                c
                - t * (axes[0] * math.cos(a))
                + (s * (axes[1] * math.cos(angle)) + b * (axes[2] * math.sin(angle)))
                * math.sin(a)
            )
    end = len(vertices)
    vertices.append(c + t * axes[0])
    for j in range(res):
        k = (j + 1) % res
        faces.append((0, 1 + k, 1 + j))
        for i in range(lat - 2):
            q = 1 + i * res
            faces.append((q + j, q + k, q + res + k, q + res + j))
        faces.append((end - res + j, end - res + k, end))
    add(part, mat, [warp(p) for p in vertices] if warp else vertices, faces)


def final_mesh(part, mat, group, collection, parent=None):
    vertices, faces, colors = group
    mesh = bpy.data.meshes.new(part + " · " + mat)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), dtype=bool))
    if colors:
        attr = mesh.color_attributes.new(
            name="Pigment", type="BYTE_COLOR", domain="POINT"
        )
        rgb = linear(colors)
        attr.data.foreach_set(
            "color", np.column_stack((rgb, np.ones(len(rgb)))).astype("f").ravel()
        )
    obj = bpy.data.objects.new(mesh.name, mesh)
    collection.objects.link(obj)
    obj.parent = parent
    mesh.materials.append(materials[mat])
    return obj
