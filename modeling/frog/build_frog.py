"""Build Agalychnis callidryas in a private Blender background process.
Run textures.py first. The root scale in glTF corresponds to 65 mm snout to vent.
"""

import bpy
from mathutils import Vector
import json
import math
from pathlib import Path
from collections import defaultdict
from math import sin, cos, pi, exp

HERE = Path(__file__).resolve().parent
DEST = HERE.parents[1] / "public/models/red-eyed-tree-frog"
DEST.mkdir(parents=True, exist_ok=True)
CATALOG = json.loads((HERE / "anatomy.json").read_text())
V = Vector
UP = V((0, 0, 1))
TAU = 2 * pi
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "Agalychnis callidryas"
bpy.context.preferences.filepaths.save_version = 0
M = {}


def linear(c):
    x = c / 255
    return x / 12.92 if x < 0.04045 else ((x + 0.055) / 1.055) ** 2.4


def pigment(name, rgb, rough=0.42, paint=None, relief=None, strength=0.15, tile=(1, 1)):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*map(linear, rgb), 1)
    m.use_nodes = True
    nodes = m.node_tree.nodes
    links = m.node_tree.links
    bs = nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = m.diffuse_color
    bs.inputs["Roughness"].default_value = rough
    if paint:
        n = nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(str(HERE / "maps" / paint), check_existing=True)
        links.new(n.outputs["Color"], bs.inputs["Base Color"])
    if relief:
        n = nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(str(HERE / "maps" / relief), check_existing=True)
        n.image.colorspace_settings.name = "Non-Color"
        # The pore map repeats independently of the species markings.
        if tile != (1, 1):
            uv = nodes.new("ShaderNodeTexCoord")
            mapping = nodes.new("ShaderNodeMapping")
            mapping.inputs["Scale"].default_value = (*tile, 1)
            links.new(uv.outputs["UV"], mapping.inputs["Vector"])
            links.new(mapping.outputs["Vector"], n.inputs["Vector"])
        b = nodes.new("ShaderNodeNormalMap")
        b.inputs["Strength"].default_value = strength
        links.new(n.outputs["Color"], b.inputs["Color"])
        links.new(b.outputs["Normal"], bs.inputs["Normal"])
    M[name] = m


pigment(
    "Rainforest mantle", (113, 174, 57), 0.39, "mantle.jpg", "pores.png", 0.22, (5, 3)
)
pigment("Limb flash colors", (111, 173, 55), 0.42, "limb.jpg", "limb-relief.png", 0.30)
pigment("Leaf green", (114, 172, 50), 0.44, "joint.jpg", relief="pores.png")
pigment("Wrist transition", (170, 163, 49), 0.42, "ankle.jpg", "limb-relief.png", 0.23)
pigment("Golden lid margin", (161, 175, 44), 0.40, relief="pores.png")
pigment("Vermilion iris", (206, 46, 24), 0.27, "iris.jpg")
pigment("Lip shadow", (62, 74, 39), 0.46)
pigment("Ochre tympanum", (107, 137, 59), 0.48, "tympanum.jpg", relief="pores.png")
pigment("Nostril", (56, 59, 30), 0.48)
pigment("Apricot toes", (242, 116, 19), 0.41, relief="pores.png", strength=0.23)
pigment("Persimmon pads", (234, 89, 20), 0.39, relief="disc-cells.png", strength=0.42)
pigment("Disc margin", (250, 162, 63), 0.43)
pigment("Web membrane", (239, 150, 45), 0.46, relief="pores.png")
pigment("Striated muscle", (174, 78, 71), 0.43, "muscle.jpg", "fibers.png", 0.34)
pigment("Silvery aponeurosis", (223, 189, 156), 0.42, relief="fibers.png")
pigment("Tendon pearl", (234, 215, 177), 0.40, relief="fibers.png")
pigment("Neural gold", (247, 194, 65), 0.4)
pigment("Pale axon", (250, 221, 127), 0.42)
pigment("Brain tissue", (233, 174, 115), 0.41, relief="pores.png")
pigment(
    "Ivory cortex", (223, 202, 149), 0.54, "bone.jpg", relief="pores.png", strength=0.32
)
pigment("Articular cartilage", (206, 218, 184), 0.44)
pigment("Lung parenchyma", (213, 137, 144), 0.40, "lung.jpg", "lung-relief.png", 0.36)
pigment("Arterial coral", (187, 59, 55), 0.37)
pigment("Venous indigo", (90, 99, 151), 0.39)
pigment(
    "Myocardium",
    (199, 63, 70),
    0.39,
    "ventricle.jpg",
    relief="fibers.png",
    strength=0.14,
)
pigment("Atrial wall", (164, 83, 105), 0.41, "atrium.jpg", relief="pores.png")
pigment("Auricular venules", (151, 82, 108), 0.39)
pigment("Hepatic umber", (145, 72, 50), 0.36, "liver.jpg", relief="pores.png")
pigment("Biliary green", (109, 150, 67), 0.32)
pigment("Gastric rose", (232, 154, 132), 0.4, "stomach.jpg", relief="pores.png")
pigment("Intestinal ochre", (222, 155, 101), 0.42, relief="pores.png")
pigment("Pancreatic gold", (232, 183, 94), 0.48, relief="pores.png")
pigment("Splenic wine", (137, 66, 90), 0.41)
pigment("Renal burgundy", (147, 72, 79), 0.42, "kidney.jpg", relief="pores.png")
pigment("Bladder pearl", (220, 199, 151), 0.38, relief="pores.png")


class Batch:
    def __init__(self):
        self.verts = []
        self.uv = []
        self.faces = []

    def add(self, pts, uv, faces):
        start = len(self.verts)
        self.verts.extend(pts)
        self.uv.extend(uv)
        self.faces.extend(tuple(start + i for i in face) for face in faces)


batches = defaultdict(Batch)


def patch(part, mat, rows, uvrows, flip=False):
    width = len(rows[0])
    faces = []
    for i in range(len(rows) - 1):
        for j in range(width - 1):
            n = i * width + j
            face = (n, n + width, n + width + 1, n + 1)
            faces.append(face[::-1] if flip else face)
    batches[part, mat].add(
        [p for row in rows for p in row], [p for row in uvrows for p in row], faces
    )


def spline(keys, t):
    """Cardinal interpolation through every anatomical landmark."""
    x = max(0, min(1, t)) * (len(keys) - 1)
    i = min(len(keys) - 2, int(x))
    f = x - i
    a = keys[max(0, i - 1)]
    b = keys[i]
    c = keys[i + 1]
    d = keys[min(len(keys) - 1, i + 2)]
    return tuple(
        0.5
        * (
            2 * y
            + (-x0 + z) * f
            + (2 * x0 - 5 * y + 4 * z - w) * f * f
            + (-x0 + 3 * y - 3 * z + w) * f * f * f
        )
        for x0, y, z, w in zip(a, b, c, d)
    )


def sweep(part, mat, keys, steps=30, sides=20):
    # keys contain center XYZ, horizontal radius and vertical radius.
    rows = []
    uv = []
    prev = None
    for i in range(steps + 1):
        t = i / steps
        x, y, z, r, h = spline(keys, t)
        tangent = V(spline(keys, min(1, t + 0.0002))[:3]) - V(
            spline(keys, max(0, t - 0.0002))[:3]
        )
        tangent.normalize()
        across = UP.cross(tangent)
        if across.length < 0.025:
            across = prev.copy() if prev is not None else V((1, 0, 0))
            across -= tangent * across.dot(tangent)
        across.normalize()
        if prev is not None and across.dot(prev) < 0:
            across.negate()
        prev = across
        normal = tangent.cross(across).normalized()
        rows.append(
            [
                V((x, y, z))
                + across * (max(0.0001, r) * cos(TAU * j / sides))
                + normal * (max(0.0001, h) * sin(TAU * j / sides))
                for j in range(sides + 1)
            ]
        )
        uv.append([(t, j / sides) for j in range(sides + 1)])
    patch(part, mat, rows, uv, True)
    # End caps keep exposed details solid at the ends.
    g = batches[part, mat]
    for row, t, rev in [(rows[0], 0, True), (rows[-1], 1, False)]:
        ring = row[:-1]
        center = sum(ring, V()) / len(ring)
        faces = [
            (sides, (j + 1) % sides, j) if rev else (sides, j, (j + 1) % sides)
            for j in range(sides)
        ]
        g.add(
            ring + [center], [(t, j / sides) for j in range(sides)] + [(t, 0.5)], faces
        )


def line(part, mat, points, r, steps=18, sides=10, ends=0.65):
    keys = []
    for i, p in enumerate(points):
        size = r * (ends if i in (0, len(points) - 1) else 1)
        keys.append((*p, size, size))
    sweep(part, mat, keys, steps, sides)


def oval(part, mat, center, scale, axes=None, lat=24, lon=40):
    a, b, c = axes or (V((1, 0, 0)), V((0, 1, 0)), UP)
    rows = []
    uv = []
    for i in range(lat + 1):
        t = i / lat
        ph = pi * (t - 0.5)
        rows.append(
            [
                V(center)
                + a * (scale[0] * cos(ph) * cos(TAU * j / lon))
                + b * (scale[1] * cos(ph) * sin(TAU * j / lon))
                + c * (scale[2] * sin(ph))
                for j in range(lon + 1)
            ]
        )
        uv.append([(j / lon, t) for j in range(lon + 1)])
    patch(part, mat, rows, uv, a.cross(b).dot(c) > 0)


# Profile stations, from the projecting muzzle to the folded tail end. Dorsal
# and gular heights are separate, so the throat rounds under a flattened snout.
profile = [
    (-2.48, 1.60, 0.015, 0.018, 0.019),
    (-2.41, 1.60, 0.27, 0.10, 0.09),
    (-2.17, 1.60, 0.57, 0.20, 0.18),
    (-1.81, 1.58, 0.76, 0.32, 0.27),
    (-1.38, 1.55, 0.83, 0.40, 0.45),
    (-1.04, 1.47, 0.79, 0.45, 0.55),
    (-0.70, 1.36, 0.72, 0.48, 0.51),
    (-0.26, 1.28, 0.72, 0.54, 0.54),
    (0.29, 1.19, 0.75, 0.57, 0.49),
    (0.85, 1.09, 0.72, 0.50, 0.45),
    (1.31, 0.99, 0.64, 0.38, 0.37),
    (1.66, 0.91, 0.50, 0.30, 0.29),
    (1.89, 0.88, 0.29, 0.20, 0.20),
    (2.00, 0.89, 0.016, 0.017, 0.018),
]
nose, vent = profile[0][0], profile[-1][0]


def section(x):
    lo = 0
    hi = 1
    for _ in range(16):
        t = (lo + hi) / 2
        if spline(profile, t)[0] < x:
            lo = t
        else:
            hi = t
    return spline(profile, (lo + hi) / 2)


def orbit_axes(side):
    n = V((-0.49, side * 0.82, 0.29)).normalized()
    a = V((1, side * 0.49 / 0.82, 0)).normalized()
    b = a.cross(n).normalized()
    if b.z < 0:
        b.negate()
    return V((-1.47, side * 0.720, 1.909)), n, a, b


def surface(st, angle):
    x, z, w, top, bottom = st
    h = cos(angle)
    s = sin(angle)
    # Broad snout, shallow median valley between the orbital hoods.
    squared = 0.77 if x < -0.80 else 0.98
    y = w * math.copysign(abs(s) ** squared, s)
    ridge = (
        0.29
        * exp(-(((x + 1.48) / 0.38) ** 2))
        * exp(-(((abs(s) - 0.80) / 0.22) ** 2))
        * max(0, h) ** 0.45
    )
    p = V(
        (
            x,
            y,
            z + (top if h >= 0 else bottom) * math.copysign(abs(h) ** 0.84, h) + ridge,
        )
    )
    if -2.08 < x < -0.87 and abs(y) > 0.18:
        side = 1 if y > 0 else -1
        center, n, a, b = orbit_axes(side)
        rel = p - center
        radius = math.hypot(rel.dot(a) / 0.348, rel.dot(b) / 0.293)
        alpha = max(0, min(1, (1.32 - radius) / 0.26))
        p -= n * max(0, rel.dot(n) + 0.065) * alpha * alpha * (3 - 2 * alpha)
    return p


def skin_point(x, angle):
    return surface(section(x), angle)


stations = [spline(profile, i / 200) for i in range(201)]
for start, end, part in [
    (-pi, -2.12, "belly"),
    (-2.12, 2.12, "mantle"),
    (2.12, pi, "belly"),
]:
    n = round((end - start) * 29)
    angles = [start + (end - start) * j / n for j in range(n + 1)]
    rows = [[surface(st, a) for a in angles] for st in stations]
    uv = [
        [((st[0] - nose) / (vent - nose), 0.5 + a / TAU) for a in angles]
        for st in stations
    ]
    patch(part, "Rainforest mantle", rows, uv)
# Seal snout and rump with matching sampled rings.
for st, rev in [(stations[0], True), (stations[-1], False)]:
    pts = [surface(st, -pi + TAU * j / 96) for j in range(96)]
    batches["mantle", "Rainforest mantle"].add(
        pts + [V((st[0], 0, st[1]))],
        [((st[0] - nose) / (vent - nose), j / 96) for j in range(96)] + [(0, 0.5)],
        [(96, j, (j + 1) % 96) if rev else (96, (j + 1) % 96, j) for j in range(96)],
    )


for s in (-1, 1):
    # Face aperture faces forwards, sideways and upwards. The green hood sweeps
    # behind the optical surface into the head, deepest at the upper eyelid.
    center, n, a, b = orbit_axes(s)
    rx, rz = 0.348, 0.293
    for mat, part, inner, outer, kind in [
        ("Vermilion iris", "eyes", 0, 1, "eye"),
        ("Lip shadow", "eyes", 1, 1.02, "rim"),
        ("Golden lid margin", "mantle", 1.02, 1.054, "gold"),
        ("Leaf green", "mantle", 1.054, 1.72, "hood"),
    ]:
        rows = []
        uv = []
        for i in range(23):
            f = i / 22
            rad = inner + (outer - inner) * f
            row = []
            tex = []
            for j in range(101):
                ang = TAU * j / 100
                k = sin(ang)
                if kind == "eye":
                    depth = 0.168 * (1 - rad**2) ** 0.72 + 0.035
                elif kind == "rim":
                    depth = 0.035 + 0.008 * sin(pi * f)
                elif kind == "gold":
                    depth = 0.035 + 0.027 * sin(f * pi * 0.85)
                else:
                    rad = 1.054 + (0.23 + 0.08 * k) * sin(f * pi) - 1.048 * f**2
                    depth = 0.047 - 0.41 * f + 0.016 * sin(f * pi)
                row.append(
                    center
                    + a * (rx * rad * cos(ang))
                    + b * (rz * rad * k * (1 - 0.21 * cos(ang) ** 2))
                    + n * depth
                )
                tex.append(
                    (0.5 + 0.495 * rad * cos(ang), 0.5 + 0.495 * rad * k)
                    if kind == "eye"
                    else (f, j / 100)
                )
            rows.append(row)
            uv.append(tex)
        patch(part, mat, rows, uv, a.cross(b).dot(n) < 0)
    rows = []
    uv = []
    for i in range(14):
        rad = 1.054 * i / 13
        rows.append(
            [
                center
                + a * (rx * rad * cos(TAU * j / 100))
                + b
                * (rz * rad * sin(TAU * j / 100) * (1 - 0.21 * cos(TAU * j / 100) ** 2))
                + n * (-0.045 + 0.092 * (i / 13) ** 3)
                for j in range(101)
            ]
        )
        uv.append([(i / 13, j / 100) for j in range(101)])
    patch("mantle", "Leaf green", rows, uv, a.cross(b).dot(n) < 0)

    # Skin-covered tympanic disc, just behind and below the eye.
    def tympanum(t, angle):
        x = -0.995 + 0.138 * t * cos(angle)
        phi = s * (1.48 + 0.263 * t * sin(angle))
        pt = skin_point(x, phi)
        pt.y += s * (0.006 + 0.010 * exp(-t * t * 7) + 0.0025 * sin(pi * t))
        return pt

    rows = []
    uv = []
    for i in range(20):
        t = i / 19
        rows.append([tympanum(t, TAU * j / 64) for j in range(65)])
        uv.append(
            [
                (
                    0.5 + 0.493 * t * cos(TAU * j / 64),
                    0.5 + 0.493 * t * sin(TAU * j / 64),
                )
                for j in range(65)
            ]
        )
    patch("tympana", "Ochre tympanum", rows, uv, s < 0)
    rim = [tympanum(1, TAU * j / 28) for j in range(29)]
    line("tympana", "Leaf green", rim, 0.0045, 58, 10, 1)
    # The commissure meets its counterpart at the rounded tip of the muzzle.
    lip = []
    for i in range(27):
        t = i / 26
        p = skin_point(
            nose + 0.002 + 1.48 * t, s * (1.71 + 0.30 * sin(pi * t) + 0.13 * t)
        )
        lip.append(p + V((-0.002, s * 0.006, -0.002)))
    line("mantle", "Lip shadow", lip, 0.013, 90, 10, 0.3)
    p = skin_point(-2.201, s * 0.95)
    normal = V((-0.56, s * 0.59, 0.64)).normalized()
    ax = V((0.75, s * 0.66, 0)).normalized()
    az = normal.cross(ax).normalized()
    oval(
        "mantle",
        "Golden lid margin",
        p + normal * 0.008,
        (0.058, 0.034, 0.016),
        (ax, az, normal),
        16,
        32,
    )
    oval(
        "mantle",
        "Nostril",
        p + normal * 0.019,
        (0.038, 0.018, 0.012),
        (ax, az, normal),
        16,
        32,
    )

# Limbs share landmarks across skin, skeleton, nerves, and tendons. Each hand
# has four digits and each foot five. Digit IV is the longest of the hind toes.
limbs = []
for s in (-1, 1):

    def side(x, y, z):
        return V((x, s * y, z))

    for hind in (False, True):
        if hind:
            hip = side(1.42, 0.45, 0.94)
            knee = side(0.28, 1.09, 0.58)
            ankle = side(1.96, 1.43, 0.33)
            knuckle = side(1.37, 1.77, 0.17)
            # The near hind toes reach forwards, while the far foot trails.
            if s == 1:
                ankle = side(2.04, 1.24, 0.39)
                knuckle = side(2.38, 1.76, 0.19)
            shoulder, elbow, wrist = hip, knee, ankle
            limbkeys = [
                (*hip, 0.22, 0.20),
                (*hip.lerp(knee, 0.34), 0.325, 0.32),
                (*hip.lerp(knee, 0.72), 0.287, 0.26),
                (*knee, 0.205, 0.185),
            ]
            fold = [
                (*knee, 0.19, 0.17),
                (*knee.lerp(ankle, 0.23), 0.205, 0.195),
                (*knee.lerp(ankle, 0.57), 0.177, 0.158),
                (*knee.lerp(ankle, 0.84), 0.124, 0.102),
                (*ankle, 0.108, 0.108),
            ]
            name = "hindlimbs"
        else:
            shoulder = side(-0.80, 0.49, 1.31)
            elbow = side(-0.31, 1.00, 0.74)
            wrist = side(-1.07, 1.38, 0.26)
            knuckle = side(-1.29, 1.56, 0.18)
            if s == 1:
                elbow = side(-0.50, 0.94, 0.82)
                wrist = side(-1.44, 1.15, 0.32)
                knuckle = side(-1.73, 1.23, 0.24)
            limbkeys = [
                (*shoulder, 0.18, 0.21),
                (*shoulder.lerp(elbow, 0.37), 0.205, 0.214),
                (*shoulder.lerp(elbow, 0.74), 0.145, 0.15),
                (*elbow, 0.133, 0.142),
            ]
            fold = [
                (*elbow, 0.13, 0.14),
                (*elbow.lerp(wrist, 0.26), 0.184, 0.177),
                (*elbow.lerp(wrist, 0.67), 0.133, 0.115),
                (*wrist, 0.075, 0.079),
            ]
            name = "forelimbs"
        # Individual swept sections penetrate the adjacent joint to give the
        # crouched limb its sharply folded silhouette without twisting the UVs.
        sweep(name, "Limb flash colors", limbkeys, 60, 44)
        sweep(name, "Limb flash colors", fold, 60, 44)
        oval(
            name,
            "Leaf green",
            elbow,
            (limbkeys[-1][3], limbkeys[-1][3], limbkeys[-1][4]),
            lat=28,
            lon=44,
        )
        sweep(
            name,
            "Wrist transition",
            [
                (*wrist, 0.094, 0.088),
                (*wrist.lerp(knuckle, 0.38), 0.104, 0.084),
                (*knuckle, 0.117, 0.061),
            ],
            34,
            32,
        )
        oval("digits", "Apricot toes", knuckle, (0.16, 0.14, 0.064), lat=22, lon=36)
        if hind and s == 1:
            forward = V((0.61, s * 0.79, 0)).normalized()
        else:
            forward = V((-0.84, s * 0.54, 0)).normalized()
        transverse = V((-forward.y, forward.x, 0)) * s
        lengths = [0.45, 0.61, 0.78, 0.90, 0.64] if hind else [0.40, 0.61, 0.75, 0.55]
        branches = []
        for j, length in enumerate(lengths):
            v = j / (len(lengths) - 1) - 0.5
            base = (
                knuckle
                + transverse * (v * 0.22)
                + forward * (0.055 + 0.035 * cos(v * pi))
            )
            direction = (
                forward * cos(v * 2.19) + transverse * sin(v * 2.19)
            ).normalized()
            p1 = base + direction * length * 0.31 + UP * 0.020
            p2 = (
                base
                + direction * length * 0.64
                + transverse * (0.046 * sin(j * 2 + 0.3))
                + UP * 0.045
            )
            end = (
                base
                + direction * length
                + transverse * (0.044 * cos(j * 2 + 0.3))
                - UP * 0.038
            )
            if hind and s < 0 and j == 3:
                end.z += 0.045
            paths = [base, p1, p2, end]
            branches.append(paths)
            sweep(
                "digits",
                "Apricot toes",
                [
                    (*p, r, r * 0.78)
                    for p, r in zip(paths, [0.047, 0.040, 0.041, 0.030])
                ],
                33,
                22,
            )
            # Tilted oval discs with a fine circummarginal groove and a broader distal rim.
            tipaxis = (end - p2).normalized()
            across = UP.cross(tipaxis).normalized()
            padup = tipaxis.cross(across)
            pad = end + tipaxis * 0.029
            wide = 0.088 if hind else 0.095
            oval(
                "pads",
                "Persimmon pads",
                pad,
                (0.108, wide, 0.041),
                (tipaxis, across, padup),
                22,
                40,
            )
            ellipse = [
                pad
                + tipaxis * (0.102 * cos(TAU * k / 24))
                + across * (wide * 0.94 * sin(TAU * k / 24))
                - padup * 0.012
                for k in range(25)
            ]
            line("pads", "Disc margin", ellipse, 0.0055, 48, 7, 1)
        # Concave scallops make a membrane between the basal phalanges, leaving
        # the flexible distal fingers and discs free.
        for left, right in zip(branches, branches[1:]):
            rows = []
            uv = []
            for k in range(11):
                t = k / 10
                depth = (0.79 if hind else 0.58) * (1 - 0.37 * sin(pi * t) ** 0.85)
                root = left[0].lerp(right[0], t)
                root.z -= 0.006
                outer = V(spline(left, depth)).lerp(V(spline(right, depth)), t)
                row = [
                    root.lerp(outer, l / 8)
                    + UP * (0.012 * sin(l * pi / 8) * sin(t * pi))
                    for l in range(9)
                ]
                rows.append(row)
                uv.append([(t, l / 8) for l in range(9)])
            patch(
                "digits",
                "Web membrane",
                rows,
                uv,
                (rows[1][0] - rows[0][0]).cross(rows[0][1] - rows[0][0]).z < 0,
            )
        limbs.append((s, hind, shoulder, elbow, wrist, knuckle, branches))


def muscle(part, points, width, height):
    starts = [0.18, 0.77, 1.0, 0.65, 0.15]
    keys = []
    for i, k in enumerate(starts):
        p = V(spline(points, i / 4))
        keys.append((*p, width * k, height * k))
    sweep(part, "Striated muscle", keys, 34, 28)


def longbone(part, a, b, r):
    keys = []
    for t, k in [
        (0, 0.72),
        (0.032, 1.25),
        (0.13, 0.89),
        (0.43, 0.63),
        (0.70, 0.67),
        (0.92, 1.0),
        (0.975, 1.23),
        (1, 0.80),
    ]:
        p = a.lerp(b, t)
        keys.append((*p, r * k, r * k * 0.85))
    sweep(part, "Ivory cortex", keys, 30, 16)


for s, hind, prox, bend, dist, palm, branches in limbs:
    longbone("femora" if hind else "humeri", prox, bend, 0.078 if hind else 0.054)
    longbone(
        "tibiofibulae" if hind else "radioulnae", bend, dist, 0.070 if hind else 0.051
    )
    for j in (-1, 1):
        offset = V((0, s * j * 0.037, 0.004))
        longbone(
            "tarsals" if hind else "digit_bones",
            dist + offset * 0.5,
            palm + offset,
            0.033 if hind else 0.026,
        )
    if hind:
        for j in (-1, 0, 1):
            off = V((0, s * j * 0.098, (1 - abs(j)) * 0.10))
            muscle(
                "thigh_muscles", [prox, prox.lerp(bend, 0.47) + off, bend], 0.122, 0.119
            )
        for j in (-1, 1):
            off = V((0, s * j * 0.063, 0.025 * j))
            muscle(
                "calf_muscles", [bend, bend.lerp(dist, 0.45) + off, dist], 0.089, 0.094
            )
    else:
        for j in (-1, 1):
            off = V((0, s * j * 0.049, 0.025 * j))
            muscle(
                "arm_muscles", [prox, prox.lerp(bend, 0.44) + off, bend], 0.080, 0.094
            )
            muscle(
                "arm_muscles", [bend, bend.lerp(dist, 0.4) + off, dist], 0.064, 0.074
            )
    line(
        "tendons",
        "Tendon pearl",
        [bend.lerp(dist, 0.68) + UP * 0.045, dist + UP * 0.021, palm + UP * 0.025],
        0.023 if hind else 0.019,
        28,
        10,
    )
    start = V((0.76 if hind else -0.65, s * 0.15, 1.26 if hind else 1.52))
    part = "sciatic" if hind else "brachial"
    for j in (-1, 1):
        line(
            part,
            "Neural gold",
            [start + V((j * 0.14, 0, 0)), start.lerp(prox, 0.40) + UP * 0.036, prox],
            0.022,
            28,
            12,
        )
    line(
        part,
        "Neural gold",
        [
            prox,
            prox.lerp(bend, 0.58) + UP * 0.045,
            bend,
            bend.lerp(dist, 0.45) + UP * 0.035,
            dist,
            palm,
        ],
        0.025,
        65,
        12,
    )
    for j, path in enumerate(branches):
        base, p1, p2, tip = path
        longbone("digit_bones", palm, base.lerp(p1, 0.27), 0.021)
        # Typical phalangeal formula 2-2-3-3 in hands and 2-2-3-4-3 in feet.
        count = ([2, 2, 3, 4, 3] if hind else [2, 2, 3, 3])[j]
        for k in range(count):
            a = V(spline(path, 0.09 + 0.90 * k / count))
            b = V(spline(path, 0.09 + 0.90 * (k + 1) / count))
            longbone("digit_bones", a, b, 0.019 * (1 - 0.28 * k / count))
        line(
            "tendons",
            "Tendon pearl",
            [base + UP * 0.010, p1 + UP * 0.010, p2 + UP * 0.010, tip],
            0.008,
            32,
            8,
        )
        line("digital_nerves", "Pale axon", [palm, base, p1, p2, tip], 0.009, 28, 8)


def paired(x, y, z, s):
    return V((x, y * s, z))


for s in (-1, 1):

    def P(x, y, z):
        return paired(x, y, z, s)

    # The skull is open below the orbits. Maxillary and suspensorial arches
    # surround these spaces, with narrow paired elements roofing the braincase.
    for points, r in [
        (
            [
                P(-2.16, 0.03, 1.58),
                P(-2.06, 0.35, 1.63),
                P(-1.77, 0.57, 1.63),
                P(-1.40, 0.69, 1.58),
                P(-1.07, 0.62, 1.52),
            ],
            0.062,
        ),
        (
            [
                P(-2.08, 0.07, 1.66),
                P(-1.90, 0.26, 1.75),
                P(-1.78, 0.33, 1.81),
                P(-1.69, 0.13, 1.82),
            ],
            0.082,
        ),
        (
            [
                P(-1.89, 0.045, 1.72),
                P(-1.62, 0.10, 1.80),
                P(-1.38, 0.134, 1.83),
                P(-1.04, 0.14, 1.71),
            ],
            0.099,
        ),
        (
            [
                P(-1.14, 0.14, 1.71),
                P(-1.1, 0.32, 1.72),
                P(-1.13, 0.47, 1.73),
                P(-1.07, 0.62, 1.52),
            ],
            0.09,
        ),
        ([P(-1.18, 0.38, 1.58), P(-1.51, 0.32, 1.53), P(-1.89, 0.40, 1.56)], 0.042),
    ]:
        line("skull", "Ivory cortex", points, r, 28, 18)
    line(
        "mandible",
        "Ivory cortex",
        [
            P(-2.14, 0, 1.51),
            P(-1.99, 0.38, 1.46),
            P(-1.57, 0.63, 1.37),
            P(-1.21, 0.65, 1.36),
            P(-1.06, 0.60, 1.48),
        ],
        0.045,
        38,
        16,
    )
    oval("skull", "Ivory cortex", P(-1.09, 0.21, 1.68), (0.18, 0.145, 0.13))
    line(
        "pectoral_girdle",
        "Ivory cortex",
        [
            P(-0.48, 0.24, 1.59),
            P(-0.57, 0.45, 1.49),
            P(-0.79, 0.52, 1.33),
            P(-0.74, 0.37, 1.13),
            P(-0.75, 0.06, 1.05),
        ],
        0.062,
        34,
        18,
    )
    line(
        "pectoral_girdle",
        "Ivory cortex",
        [P(-0.78, 0.49, 1.30), P(-0.91, 0.36, 1.16), P(-0.89, 0.03, 1.11)],
        0.039,
        22,
        14,
    )
    longbone("pelvis", P(0.57, 0.30, 1.42), P(1.41, 0.34, 0.96), 0.073)
    oval("pelvis", "Ivory cortex", P(1.44, 0.28, 0.95), (0.17, 0.18, 0.122))
    line(
        "pelvis",
        "Ivory cortex",
        [P(1.41, 0.39, 0.95), P(1.54, 0.21, 0.86), P(1.52, 0.016, 0.85)],
        0.068,
        22,
        15,
    )
    muscle(
        "jaw_muscles",
        [P(-1.10, 0.38, 1.68), P(-1.19, 0.55, 1.58), P(-1.32, 0.61, 1.39)],
        0.109,
        0.135,
    )
    # Back and ventral body wall follow the profile without crossing the skin.
    muscle(
        "epaxial",
        [
            P(-1.01, 0.16, 1.73),
            P(-0.45, 0.22, 1.66),
            P(0.31, 0.21, 1.66),
            P(1.42, 0.20, 1.13),
        ],
        0.135,
        0.095,
    )
    muscle(
        "pectorals",
        [P(-0.60, 0.04, 1.07), P(-0.70, 0.27, 1.10), P(-0.77, 0.50, 1.29)],
        0.115,
        0.077,
    )
    for j in range(4):
        x = -0.34 + j * 0.34
        muscle(
            "abdominal_wall",
            [
                P(x - 0.11, 0.30, section(x)[1] - 0.26),
                P(x, 0.56, section(x)[1] - 0.13),
                P(x + 0.19, 0.61 - max(0, x - 0.6) * 0.16, section(x)[1] + 0.10),
            ],
            0.137,
            0.063,
        )
    muscle(
        "abdominal_wall",
        [
            P(-0.55, 0.12, 0.99),
            P(0.14, 0.17, 0.84),
            P(0.73, 0.18, 0.78),
            P(1.36, 0.13, 0.81),
        ],
        0.119,
        0.052,
    )
    muscle(
        "throat_sheet",
        [
            P(-1.95, 0.14, 1.48),
            P(-1.57, 0.32, 1.36),
            P(-1.14, 0.30, 1.19),
            P(-0.88, 0.12, 1.12),
        ],
        0.215,
        0.039,
    )

# Broad sheets of oblique muscle curve around the coelom. The narrow fascial
# intersections and the paired rectus strips remain visible when zoomed in.
for s in (-1, 1):
    rows = []
    uv = []
    for i in range(85):
        t = i / 84
        row = []
        tex = []
        for j in range(37):
            f = j / 36
            angle = s * (0.78 + 1.96 * f)
            x = -0.64 + 1.97 * t + 0.20 * (f - 0.5) * sin(pi * t)
            st = section(x)
            surf = surface(st, angle)
            mid = V((x, 0, st[1]))
            taper = 0.82 + 0.060 * sin(pi * t) * sin(pi * f)
            row.append(mid + (surf - mid) * taper)
            tex.append((f, t + 0.29 * f))
        rows.append(row)
        uv.append(tex)
    patch("abdominal_wall", "Striated muscle", rows, uv, s < 0)
    for j in range(4):
        t = 0.16 + 0.19 * j
        seam = []
        for k in range(19):
            f = k / 18
            x = -0.64 + 1.97 * t + 0.20 * (f - 0.5) * sin(pi * t) + 0.016 * sin(f * pi)
            st = section(x)
            mid = V((x, 0, st[1]))
            seam.append(
                mid
                + (surface(st, s * (0.81 + 1.85 * f)) - mid)
                * (0.825 + 0.062 * sin(pi * t) * sin(pi * f))
            )
        line("abdominal_wall", "Silvery aponeurosis", seam, 0.0055, 25, 8, 0.27)
    # Fan-shaped mylohyoid, spanning the lower jaws on the floor of the mouth.
    for j in range(5):
        f = j / 4
        x = -1.89 + 0.78 * f
        muscle(
            "throat_sheet",
            [
                (x, s * 0.018, 1.38 - 0.21 * f),
                (x - 0.013, s * (0.18 + 0.06 * f), 1.38 - 0.18 * f),
                (x + 0.04, s * (0.37 + 0.15 * sin(pi * f)), 1.44 - 0.11 * f),
            ],
            0.087,
            0.027,
        )
    # The pectoral girdle includes a sternum, and the broad suprascapula wraps
    # around the shoulder. The paired ilia converge at the acetabula.
    sweep(
        "pectoral_girdle",
        "Articular cartilage",
        [
            (-0.64, s * 0.47, 1.44, 0.055, 0.038),
            (-0.51, s * 0.43, 1.52, 0.10, 0.053),
            (-0.38, s * 0.38, 1.58, 0.135, 0.040),
            (-0.29, s * 0.34, 1.60, 0.040, 0.023),
        ],
        26,
        20,
    )
    sweep(
        "skull",
        "Ivory cortex",
        [
            (-2.18, s * 0.14, 1.63, 0.084, 0.036),
            (-2.02, s * 0.22, 1.70, 0.172, 0.056),
            (-1.89, s * 0.23, 1.74, 0.180, 0.042),
            (-1.73, s * 0.16, 1.77, 0.07, 0.024),
        ],
        30,
        26,
    )
    # Broad insertion along the upper hind limb, splitting into flexor and
    # extensor groups at the knee.
    muscle(
        "thigh_muscles",
        [
            (1.50, s * 0.35, 0.90),
            (1.27, s * 0.54, 0.83),
            (0.81, s * 0.84, 0.67),
            (0.32, s * 1.04, 0.53),
        ],
        0.118,
        0.085,
    )
    muscle(
        "pectorals",
        [(-0.40, s * 0.035, 1.06), (-0.52, s * 0.28, 1.08), (-0.78, s * 0.49, 1.26)],
        0.11,
        0.070,
    )
sweep(
    "pectoral_girdle",
    "Articular cartilage",
    [
        (-0.86, 0, 1.09, 0.068, 0.027),
        (-0.72, 0, 1.06, 0.047, 0.035),
        (-0.49, 0, 1.01, 0.057, 0.040),
        (-0.35, 0, 1.03, 0.124, 0.030),
    ],
    30,
    24,
)

# Eight presacral vertebrae followed by the sacrum and an unsegmented urostyle.
centers = []
for i in range(9):
    t = i / 8
    x = -0.93 + 1.50 * t
    z = 1.67 - 0.22 * t
    p = V((x, 0, z))
    centers.append(p)
    oval("vertebrae", "Ivory cortex", p, (0.103, 0.103, 0.080), lat=18, lon=24)
    for s in (-1, 1):
        reach = (0.125 + 0.087 * sin(pi * t)) if i < 8 else 0.309
        line(
            "vertebrae",
            "Ivory cortex",
            [
                p + V((-0.045, s * 0.062, 0)),
                p + V((0.032, s * reach * 0.70, 0.071)),
                p + V((0.047, s * reach, 0.046)),
            ],
            0.033 if i < 8 else 0.051,
            14,
            12,
        )
    arch = [
        p + V((0, 0.079 * cos(pi * j / 12), 0.032 + 0.092 * sin(pi * j / 12)))
        for j in range(13)
    ]
    line("vertebrae", "Ivory cortex", arch, 0.029, 21, 12)
sweep(
    "urostyle",
    "Ivory cortex",
    [
        (0.60, 0, 1.43, 0.068, 0.071),
        (0.89, 0, 1.34, 0.060, 0.078),
        (1.24, 0, 1.18, 0.044, 0.047),
        (1.65, 0, 0.98, 0.014, 0.019),
    ],
    36,
    16,
)
line(
    "spinal_cord",
    "Pale axon",
    [
        (-1.20, 0, 1.76),
        (-0.86, 0, 1.73),
        (-0.16, 0, 1.65),
        (0.54, 0, 1.50),
        (0.96, 0, 1.28),
    ],
    0.045,
    55,
    20,
)
for i, p in enumerate(centers):
    for s in (-1, 1):
        reach = 0.49 if i > 1 else 0.37
        line(
            "spinal_nerves",
            "Neural gold",
            [
                p + UP * 0.069,
                p + V((0.03, s * 0.12, 0.063)),
                p + V((0.12, s * 0.28, 0.025)),
                p + V((0.21, s * reach, -0.19)),
            ],
            0.013,
            22,
            10,
        )
        line(
            "spinal_nerves",
            "Pale axon",
            [
                p + V((0.07, s * 0.19, 0.046)),
                p + V((0.02, s * 0.24, 0.095)),
                p + V((-0.04, s * 0.32, 0.10)),
            ],
            0.008,
            14,
            8,
        )
for s in (-1, 1):
    for x, y, z, scale in [
        (-1.85, 0.052, 1.72, (0.11, 0.051, 0.051)),
        (-1.64, 0.076, 1.77, (0.18, 0.077, 0.063)),
        (-1.41, 0.087, 1.78, (0.105, 0.083, 0.071)),
    ]:
        oval("brain", "Brain tissue", (x, s * y, z), scale)
    line(
        "optic_nerves",
        "Neural gold",
        [
            (-1.53, s * 0.035, 1.70),
            (-1.51, s * 0.19, 1.72),
            (-1.53, s * 0.41, 1.80),
            (-1.52, s * 0.59, 1.84),
        ],
        0.036,
        28,
        16,
    )
oval("brain", "Brain tissue", (-1.27, 0, 1.77), (0.084, 0.13, 0.046))
sweep(
    "brain",
    "Brain tissue",
    [
        (-1.29, 0, 1.75, 0.108, 0.061),
        (-1.18, 0, 1.75, 0.090, 0.054),
        (-1.04, 0, 1.74, 0.043, 0.043),
    ],
    26,
    20,
)

# The paired sac-like lungs have a painted polygonal wall and a branching
# superficial vessel tree. Bronchi enter near their cranial ends.
for s, part in [(-1, "left_lung"), (1, "right_lung")]:
    lung_profile = [
        (-0.66, s * 0.32, 1.39, 0.018, 0.022),
        (-0.49, s * 0.365, 1.40, 0.12, 0.145),
        (-0.23, s * 0.395, 1.37, 0.166, 0.188),
        (0.11, s * 0.393, 1.34, 0.169, 0.18),
        (0.41, s * 0.36, 1.29, 0.136, 0.158),
        (0.62, s * 0.31, 1.24, 0.055, 0.073),
        (0.69, s * 0.29, 1.23, 0.009, 0.011),
    ]
    sweep(part, "Lung parenchyma", lung_profile, 84, 62)

    def lung_wall(t, angle):
        x, y, z, r, h = spline(lung_profile, t)
        return V((x, y + s * r * cos(angle) * 1.02, z + h * sin(angle) * 1.02))

    line(
        part,
        "Venous indigo",
        [
            lung_wall(0.10 + i * 0.80 / 17, 0.11 + 0.12 * sin(i * 0.25))
            for i in range(18)
        ],
        0.013,
        40,
        10,
        0.40,
    )
    for j in range(7):
        t = 0.17 + j * 0.097
        for d in (-1, 1):
            a = 0.84 + 0.19 * sin(j * 2 + d)
            line(
                part,
                "Arterial coral",
                [
                    lung_wall(t + 0.078 * f, 0.12 + d * a * f)
                    for f in (0, 0.28, 0.60, 1)
                ],
                0.0076,
                16,
                8,
                0.38,
            )
            line(
                part,
                "Arterial coral",
                [
                    lung_wall(t + 0.043 + f * 0.05, 0.12 + d * (a * 0.55 + 0.19 * f))
                    for f in (0, 0.5, 1)
                ],
                0.004,
                10,
                7,
                0.30,
            )
    line(
        part,
        "Gastric rose",
        [(-0.91, 0, 1.39), (-0.84, s * 0.15, 1.41), (-0.62, s * 0.30, 1.39)],
        0.035,
        22,
        14,
    )

# The ventricle tapers caudally and ventrally. There is one atrium on each side.
sweep(
    "heart",
    "Myocardium",
    [
        (-0.78, 0, 1.30, 0.077, 0.081),
        (-0.70, 0, 1.287, 0.158, 0.128),
        (-0.57, 0, 1.25, 0.142, 0.127),
        (-0.47, 0, 1.21, 0.088, 0.082),
        (-0.401, 0, 1.19, 0.008, 0.012),
    ],
    48,
    40,
)
for s in (-1, 1):
    # Thin-walled auricles are slightly lobulated and unequal. Their broad
    # bases meet the ventricle, with a narrower, folded caudal margin.
    def atrial_surface(latitude, longitude, offset=0):
        h = sin(latitude)
        r = cos(latitude)
        form = (
            1
            + 0.055 * sin(3 * longitude + 0.65) * r
            + 0.022 * cos(5 * longitude + latitude)
        )
        wide = (0.102 if s < 0 else 0.112) * form
        return (
            V(
                (
                    -0.755 + 0.115 * r * cos(longitude) - 0.034 * h,
                    s * (0.087 + wide * r * sin(longitude) + 0.015 * h),
                    1.378
                    + (0.095 if s < 0 else 0.101) * h
                    + 0.017 * r * cos(longitude),
                )
            )
            + V((r * cos(longitude), s * r * sin(longitude), h)) * offset
        )

    rows = []
    uv = []
    for i in range(41):
        phi = pi * (i / 40 - 0.5)
        rows.append([atrial_surface(phi, TAU * j / 72) for j in range(73)])
        uv.append([(j / 72, i / 40) for j in range(73)])
    patch("heart", "Atrial wall", rows, uv, s > 0)
    for j in range(4):
        lon = 0.46 + j * 0.64
        root_phi = -0.90 + 0.07 * sin(j)

        def venule(f, spread=0):
            return atrial_surface(
                root_phi + 1.61 * f, lon + 0.10 * sin(4.7 * f + j) + spread, 0.0006
            )

        line(
            "heart",
            "Auricular venules",
            [venule(i / 8) for i in range(9)],
            0.0018,
            23,
            8,
            0.28,
        )
        for k in (-1, 1):
            line(
                "heart",
                "Auricular venules",
                [venule(0.33 + 0.34 * f, k * 0.26 * f) for f in (0, 0.3, 0.6, 1)],
                0.0011,
                10,
                7,
                0.22,
            )
    for j in range(4):
        y = (j - 1.1) * 0.024
        line(
            "heart",
            "Arterial coral",
            [
                (-0.739, s * (0.104 + y), 1.39),
                (-0.67, s * (0.142 + y * 0.4), 1.32),
                (-0.57, s * (0.135 + y * 0.42), 1.26),
                (-0.475, s * (0.080 + y * 0.22), 1.22),
            ],
            0.005,
            23,
            8,
            0.40,
        )
line(
    "heart",
    "Arterial coral",
    [
        (-0.59, -0.039, 1.343),
        (-0.68, -0.065, 1.401),
        (-0.77, -0.046, 1.46),
        (-0.83, 0, 1.48),
    ],
    0.049,
    30,
    18,
)
for s in (-1, 1):
    line(
        "vessels",
        "Arterial coral",
        [
            (-0.82, 0, 1.47),
            (-0.84, s * 0.16, 1.48),
            (-0.65, s * 0.25, 1.53),
            (-0.40, s * 0.14, 1.53),
            (-0.24, 0, 1.49),
        ],
        0.030,
        32,
        14,
    )
    line(
        "vessels",
        "Venous indigo",
        [(-0.77, s * 0.085, 1.40), (-0.71, s * 0.20, 1.405), (-0.43, s * 0.285, 1.416)],
        0.028,
        17,
        12,
    )
line(
    "vessels",
    "Arterial coral",
    [(-0.25, 0, 1.49), (0.26, 0.015, 1.43), (0.77, 0.02, 1.32), (1.30, 0, 1.08)],
    0.031,
    35,
    14,
)
line(
    "vessels",
    "Venous indigo",
    [
        (1.12, 0.08, 1.23),
        (0.72, 0.085, 1.34),
        (0.26, 0.07, 1.42),
        (-0.22, 0.10, 1.44),
        (-0.64, 0.10, 1.39),
        (-0.75, 0.06, 1.38),
    ],
    0.026,
    43,
    12,
)
# Three flattened ventral liver lobes have individually shaped margins.
for path in [
    [
        (-0.50, 0.14, 1.15, 0.10, 0.063),
        (-0.31, 0.231, 1.15, 0.236, 0.129),
        (0.02, 0.235, 1.08, 0.242, 0.144),
        (0.28, 0.238, 1.025, 0.163, 0.124),
        (0.48, 0.242, 1.02, 0.015, 0.024),
    ],
    [
        (-0.54, -0.10, 1.15, 0.052, 0.040),
        (-0.37, -0.168, 1.13, 0.179, 0.124),
        (-0.12, -0.19, 1.071, 0.190, 0.142),
        (0.08, -0.22, 1.0, 0.122, 0.08),
        (0.17, -0.22, 0.99, 0.013, 0.014),
    ],
    [
        (-0.25, -0.065, 1.13, 0.055, 0.06),
        (-0.04, -0.09, 1.06, 0.116, 0.112),
        (0.18, -0.107, 0.99, 0.125, 0.107),
        (0.38, -0.083, 0.95, 0.103, 0.087),
        (0.54, -0.115, 0.942, 0.012, 0.02),
    ],
]:
    sweep("liver", "Hepatic umber", path, 50, 36)
oval("gallbladder", "Biliary green", (0.22, 0.115, 1.17), (0.108, 0.066, 0.074))
line(
    "gallbladder",
    "Biliary green",
    [(0.20, 0.11, 1.18), (0.27, 0.056, 1.19), (0.39, -0.012, 1.13)],
    0.014,
)
sweep(
    "esophagus",
    "Gastric rose",
    [
        (-1.37, 0, 1.48, 0.11, 0.049),
        (-1.04, 0, 1.42, 0.103, 0.063),
        (-0.74, -0.12, 1.38, 0.071, 0.066),
        (-0.31, -0.27, 1.26, 0.095, 0.087),
    ],
    42,
    28,
)
sweep(
    "stomach",
    "Gastric rose",
    [
        (-0.34, -0.27, 1.27, 0.076, 0.074),
        (-0.13, -0.311, 1.20, 0.132, 0.13),
        (0.21, -0.36, 1.105, 0.161, 0.147),
        (0.52, -0.34, 1.035, 0.14, 0.132),
        (0.69, -0.27, 1.003, 0.104, 0.097),
        (0.72, -0.14, 1.015, 0.067, 0.064),
        (0.56, -0.07, 1.058, 0.057, 0.057),
    ],
    68,
    36,
)
gut = [
    (0.56, -0.07, 1.06),
    (0.37, -0.067, 1.036),
    (0.23, 0.067, 1.03),
    (0.36, 0.22, 1.025),
    (0.57, 0.25, 1.01),
    (0.76, 0.16, 0.992),
    (0.82, -0.11, 0.975),
    (0.99, -0.26, 0.966),
    (1.12, -0.19, 0.95),
    (1.12, 0.07, 0.97),
    (1.02, 0.20, 0.99),
    (0.90, 0.20, 1.05),
    (0.91, 0.007, 1.09),
    (1.05, -0.07, 1.08),
    (1.23, 0.02, 1.036),
]
sweep("small_intestine", "Intestinal ochre", [(*p, 0.063, 0.061) for p in gut], 146, 24)
sweep(
    "large_intestine",
    "Gastric rose",
    [
        (1.20, 0.04, 1.04, 0.06, 0.061),
        (1.32, 0.036, 1.017, 0.108, 0.091),
        (1.51, 0.012, 0.981, 0.107, 0.075),
        (1.72, 0, 0.901, 0.061, 0.052),
        (1.87, 0, 0.865, 0.026, 0.027),
    ],
    40,
    26,
)
sweep(
    "pancreas",
    "Pancreatic gold",
    [
        (0.25, -0.130, 1.13, 0.02, 0.02),
        (0.44, -0.15, 1.12, 0.066, 0.035),
        (0.61, -0.14, 1.09, 0.055, 0.031),
        (0.71, -0.17, 1.062, 0.018, 0.015),
    ],
    36,
    22,
)
oval("spleen", "Splenic wine", (0.80, 0.036, 1.089), (0.069, 0.061, 0.066))
for s, part in [(-1, "left_kidney"), (1, "right_kidney")]:
    sweep(
        part,
        "Renal burgundy",
        [
            (0.40, s * 0.13, 1.40, 0.043, 0.032),
            (0.55, s * 0.15, 1.38, 0.103, 0.061),
            (0.81, s * 0.15, 1.31, 0.105, 0.071),
            (1.12, s * 0.14, 1.20, 0.082, 0.063),
            (1.29, s * 0.11, 1.11, 0.021, 0.028),
        ],
        44,
        28,
    )
    line(
        part,
        "Bladder pearl",
        [(0.99, s * 0.121, 1.20), (1.30, s * 0.11, 1.075), (1.61, s * 0.035, 0.936)],
        0.014,
        23,
        10,
    )
    oval("bladder", "Bladder pearl", (1.31, s * 0.103, 0.834), (0.194, 0.115, 0.062))
oval("tongue", "Gastric rose", (-1.71, 0, 1.50), (0.30, 0.22, 0.051), lat=24, lon=40)


# Separate part parents make every illustrated structure addressable. Each mesh
# has a single material, preserving picking metadata in Three.js.
def group(label, uid, collection, parent=None):
    o = bpy.data.objects.new(label, None)
    collection.objects.link(o)
    o.empty_display_size = 0.04
    o.parent = parent
    o["id"] = uid
    return o


root = group("Red-eyed tree frog", "frog", scene.collection)
unit = 0.065 / (vent - nose)
root["scientificName"] = "Agalychnis callidryas"
root["snoutVentLengthMeters"] = 0.065
root["metersPerModelUnit"] = unit
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = unit
parts = {}
for layer in CATALOG:
    collection = bpy.data.collections.new(layer["name"])
    scene.collection.children.link(collection)
    g = group(layer["name"], "frog." + layer["id"], collection, root)
    for key, label in layer["parts"].items():
        uid = g["id"] + "." + key
        parts[key] = (group(label, uid, collection, g), collection, uid)


def pose(p):
    x, y, z = p
    load = max(0, min(1, (z - 0.34) / 1.14))
    lift = 0.29 * max(0, min(1, (-x + 0.30) / 1.93)) * load * load * (3 - 2 * load)
    return (x, y, z + lift)


for (part, mat), data in batches.items():
    parent, col, uid = parts[part]
    name = f"{parent.name} · {mat}"
    coordinates = [pose(v) for v in data.verts]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(coordinates, [], data.faces)
    mesh.update()
    uv = mesh.uv_layers.new(name="Anatomy paint")
    uv.data.foreach_set(
        "uv", [a for loop in mesh.loops for a in data.uv[loop.vertex_index]]
    )
    attribute = mesh.attributes.new("_SECTION", "FLOAT_VECTOR", "POINT")
    values = []
    for x, y, z in coordinates:
        # The viewing-side window opens the dorsal and lateral surfaces; a
        # thin ventral shell at the midline remains to outline the specimen.
        values.extend(
            (
                min(1, max(0, (x - nose) / (vent - nose))),
                max(-1, min(1, (z - 0.82) / 0.49)),
                abs(y),
            )
        )
    attribute.data.foreach_set("vector", values)
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.parent = parent
    obj.data.materials.append(M[mat])
    obj["partId"] = uid
assert set(parts) == {p for p, m in batches}
import sys

sys.path.insert(0, str(HERE))
from sculpt_skin import fuse_skin

fuse_skin(scene, nose, vent)
bpy.ops.file.pack_all()
root.scale = (unit,) * 3
bpy.context.view_layer.update()
bpy.ops.export_scene.gltf(
    filepath=str(DEST / "frog.glb"),
    export_format="GLB",
    export_extras=True,
    export_attributes=True,
    export_tangents=True,
    export_normals=True,
    export_texcoords=True,
    export_lights=False,
    export_cameras=False,
    export_yup=True,
)
root.scale = (1,) * 3
studio = bpy.data.collections.new("Transparent plate studio")
scene.collection.children.link(studio)
target = V((-0.25, -0.10, 1.07))


def orient(obj, position):
    obj.location = position
    obj.rotation_euler = (target - obj.location).to_track_quat("-Z", "Y").to_euler()


for name, pos, power, tint, size in [
    ("Canopy window", (-3.8, -4.5, 7), 480, (1, 0.944, 0.83), 4.2),
    ("Blue sky bounce", (2.1, -1.4, 5), 165, (0.72, 0.87, 1), 4),
    ("Golden rim", (2.8, 3.9, 5), 680, (1, 0.91, 0.73), 3.1),
    ("Throat fill", (-3, -4, 1.4), 44, (0.86, 1, 0.96), 3.5),
]:
    light = bpy.data.lights.new(name, "AREA")
    light.energy = power
    light.color = tint
    light.shape = "DISK"
    light.size = size
    if name == "Canopy window":
        light.shape = "RECTANGLE"
        light.size = 3.6
        light.size_y = 1.75
    obj = bpy.data.objects.new(name, light)
    studio.objects.link(obj)
    orient(obj, pos)
world = bpy.data.worlds.new("Diffuse rainforest daylight")
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.79, 0.88, 1, 1)
bg.inputs["Strength"].default_value = 0.28
scene.world = world
cam = bpy.data.cameras.new("Landscape plate")
camera = bpy.data.objects.new("Plate camera", cam)
studio.objects.link(camera)
orient(camera, target + V((-7.0, -10.0, 3.95)))
cam.type = "ORTHO"
cam.ortho_scale = 6.34
cam.clip_start = 0.01
scene.camera = camera
scene.render.engine = "CYCLES"
scene.cycles.samples = 36
scene.cycles.use_denoising = True
scene.render.film_transparent = True
scene.render.resolution_x = 2732
scene.render.resolution_y = 2048
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.render.filepath = "//../../public/models/red-eyed-tree-frog/plate.png"
# Store the source in an immediately usable camera view.
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"
            area.spaces.active.overlay.show_overlays = False
            area.spaces.active.shading.type = "MATERIAL"
bpy.ops.wm.save_as_mainfile(
    filepath=str(HERE / "Red-eyed Tree Frog.blend"), compress=True
)
result = {
    "parts": len(parts),
    "mesh_batches": len(batches),
    "file": str(DEST / "frog.glb"),
}
