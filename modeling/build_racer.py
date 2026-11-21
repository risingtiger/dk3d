"""Build the illustrated blue racer and its registered anatomy in an isolated Blender scene.

Run in a fresh Blender background session. Bake maps using textures.py first.
The _SECTION point attribute stores arc length (0–1) and local dorsoventral height.
"""

import bpy
import bisect
import json
import math
import os
from collections import defaultdict
from math import sin, cos, pi
from pathlib import Path
from mathutils import Vector

if not bpy.app.background:
    raise RuntimeError("Build the specimen in a dedicated Blender background process.")
ROOT = Path(__file__).resolve().parents[1]
MAPS = Path(os.environ.get("RACER_MAPS", ROOT / "modeling/maps"))
ASSETS = ROOT / "public/models"
ASSETS.mkdir(parents=True, exist_ok=True)
scene = bpy.data.scenes.new("Blue racer • anatomy plate")
bpy.context.window.scene = scene
# Drop references to the disposable staging scene only in this new output file.
for other in list(bpy.data.scenes):
    if other != scene:
        bpy.data.scenes.remove(other)
bpy.data.orphans_purge(do_recursive=True)
bpy.context.preferences.filepaths.save_version = 0
V = Vector
Z = V((0, 0, 1))


def srgb(c):
    n = c / 255
    return n / 12.92 if n <= 0.04045 else ((n + 0.055) / 1.055) ** 2.4


def mat(name, rgb, rough=0.4, texture=None, metallic=0, normal_map=True):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    c = tuple(srgb(k) for k in rgb) + (1,)
    m.diffuse_color = c
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = c
    p.inputs["Metallic"].default_value = metallic
    p.inputs["Roughness"].default_value = rough
    if texture:
        channels = [("Base Color", "-color.jpg")]
        if normal_map:
            channels.append(("Normal", "-normal.png"))
        for channel, suffix in channels:
            tex = m.node_tree.nodes.new("ShaderNodeTexImage")
            tex.image = bpy.data.images.load(
                str(MAPS / (texture + suffix)), check_existing=True
            )
            source = tex.outputs["Color"]
            if channel == "Normal":
                tex.image.colorspace_settings.name = "Non-Color"
                n = m.node_tree.nodes.new("ShaderNodeNormalMap")
                n.inputs["Strength"].default_value = 0.78
                m.node_tree.links.new(source, n.inputs["Color"])
                source = n.outputs["Normal"]
            m.node_tree.links.new(source, p.inputs[channel])
    return m


M = {}
for key, rgb, rough, tex in [
    ("Dorsal enamel", (74, 126, 131), 0.43, "scales"),
    ("Cephalic shields", (80, 113, 113), 0.41, "shields"),
    ("Ventral ivory", (216, 218, 188), 0.44, "scutes"),
    ("Orbit", (44, 71, 69), 0.35, None),
    ("Nasal opening", (13, 20, 20), 0.16, None),
    ("Labial suture", (58, 61, 56), 0.48, None),
    ("Lingual plum", (83, 49, 70), 0.31, None),
    ("Myofibrils", (211, 109, 93), 0.46, "fascicles"),
    ("Deep myofibrils", (153, 65, 69), 0.48, None),
    ("Aponeurosis", (230, 207, 173), 0.42, None),
    ("Motor axons", (237, 173, 56), 0.38, None),
    ("Neural tissue", (245, 202, 107), 0.44, None),
    ("Ivory cortex", (231, 215, 177), 0.47, None),
    ("Articular surface", (197, 174, 142), 0.45, None),
    ("Dentine", (247, 237, 207), 0.30, None),
    ("Ventricle", (171, 58, 65), 0.45, "myocardium"),
    ("Atrium", (197, 81, 92), 0.47, "auricle"),
    ("Artery", (184, 73, 69), 0.41, None),
    ("Coronary fat", (218, 173, 115), 0.55, None),
    ("Vein", (78, 122, 157), 0.38, None),
    ("Vascular lung", (215, 146, 147), 0.47, "faveoli"),
    ("Air sac", (224, 175, 162), 0.45, None),
    ("Trachea", (179, 167, 151), 0.45, None),
    ("Cartilage", (234, 216, 179), 0.4, None),
    ("Hepatic tissue", (127, 69, 86), 0.4, "liver"),
    ("Gastric wall", (222, 155, 126), 0.45, "stomach"),
    ("Bile", (122, 150, 79), 0.36, None),
    ("Renal cortex", (150, 79, 71), 0.43, "kidney"),
    ("Gut", (221, 163, 129), 0.44, None),
    ("Gastric folds", (193, 123, 104), 0.42, None),
]:
    M[key] = mat(key, rgb, rough, tex)

M["Racer eye"] = mat("Racer eye", (18, 18, 18), 0.145, "racer-eye", normal_map=False)

# Arc-length resampling keeps tiny organs, ribs and cutaway windows registered through bends.
anchors = list(
    map(
        V,
        [
            (-2.98, -1.91, 2.03),
            (-2.44, -1.73, 1.92),
            (-1.95, -1.45, 1.61),
            (-1.77, -0.82, 1.04),
            (-2.12, -0.19, 0.65),
            (-2.76, 0.55, 0.47),
            (-2.62, 1.55, 0.45),
            (-1.62, 2.17, 0.45),
            (-0.27, 1.95, 0.435),
            (1.42, 1.48, 0.54),
            (2.32, 0.77, 0.91),
            (1.86, 0.05, 0.68),
            (0.12, -0.49, 0.465),
            (-0.74, -1.19, 0.46),
            (-0.44, -1.90, 0.44),
            (0.72, -2.17, 0.42),
            (2.06, -1.91, 0.39),
            (2.67, -1.08, 0.32),
            (2.37, 0.06, 0.26),
            (2.18, 1.12, 0.20),
            (2.98, 1.93, 0.135),
            (4.14, 2.10, 0.085),
            (4.78, 1.82, 0.035),
            (5.16, 1.93, 0.015),
        ],
    )
)
axis = (anchors[1] - anchors[0]).normalized()
head_length = 1.52
snout = anchors[0] - axis * head_length
path = [snout]
for i in range(1, 91):
    path.append(snout + axis * (head_length * i / 90))
for i in range(len(anchors) - 1):
    a, b, c, d = [
        anchors[max(0, min(len(anchors) - 1, k))] for k in (i - 1, i, i + 1, i + 2)
    ]
    for j in range(1, 65):
        u = j / 64
        p = 0.5 * (
            2 * b
            + (-a + c) * u
            + (2 * a - 5 * b + 4 * c - d) * u * u
            + (-a + 3 * b - 3 * c + d) * u**3
        )
        path.append(p)
arc = [0.0]
for a, b in zip(path, path[1:]):
    arc.append(arc[-1] + (b - a).length)
length = arc[-1]
head = head_length / length


def frame(t):
    s = min(length, max(0, t * length))
    i = max(0, min(len(path) - 2, bisect.bisect_right(arc, s) - 1))
    w = (s - arc[i]) / (arc[i + 1] - arc[i])
    center = path[i].lerp(path[i + 1], w)
    tangent = (path[i + 1] - path[i]).normalized()
    side = Z.cross(tangent).normalized()
    return center, tangent, side, tangent.cross(side).normalized()


def interp(keys, x):
    if x <= keys[0][0]:
        return keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if x <= b:
            f = (x - a) / (b - a)
            return va + (vb - va) * f
    return keys[-1][1]


head_keys = [
    (0, 0.015, 0.014),
    (0.025, 0.102, 0.066),
    (0.07, 0.166, 0.105),
    (0.17, 0.225, 0.144),
    (0.33, 0.275, 0.185),
    (0.49, 0.319, 0.217),
    (0.64, 0.357, 0.227),
    (0.74, 0.349, 0.218),
    (0.84, 0.3, 0.196),
    (0.94, 0.229, 0.177),
    (1, 0.211, 0.17),
]
body_keys = [
    (head, 0.211),
    (0.12, 0.243),
    (0.19, 0.324),
    (0.28, 0.374),
    (0.43, 0.395),
    (0.58, 0.385),
    (0.70, 0.352),
    (0.78, 0.299),
    (0.86, 0.228),
    (0.92, 0.146),
    (0.96, 0.085),
    (0.991, 0.029),
    (1, 0.004),
]


def radius(t):
    if t < head:
        u = t / head
        bulk = 1 + 0.13 * sin(pi * u) ** 0.65
        return bulk * interp([(a, b) for a, b, c in head_keys], u), bulk * interp(
            [(a, c) for a, b, c in head_keys], u
        )
    r = interp(body_keys, t)
    return r, r * interp([(head, 0.806), (0.17, 0.9), (0.45, 0.93), (1, 0.91)], t)


def local(t, side=0, up=0):
    c, _, n, h = frame(t)
    rx, rz = radius(t)
    return c + n * (side * rx) + h * (up * rz)


def skinpoint(t, ang, scale=1):
    c, _, n, h = frame(t)
    rx, rz = radius(t)
    # A subtly flattened lower jaw and belly; a broad, faceted crown at the head.
    power = 0.82 if t < head else 0.97
    k = cos(ang)
    z = sin(ang)
    return c + scale * (
        n * (rx * math.copysign(abs(k) ** power, k))
        + h * (rz * math.copysign(abs(z) ** power, z))
    )


class Batch:
    def __init__(self):
        self.verts = []
        self.faces = []
        self.uv = []
        self.section = []

    def vertex(self, p, uv, t, height):
        self.verts.append(tuple(p))
        self.uv.append(uv)
        self.section.append((t, height, 0.0))
        return len(self.verts) - 1

    def grid(self, rings):
        for a, b in zip(rings, rings[1:]):
            for i in range(len(a) - 1):
                self.faces.append((a[i], a[i + 1], b[i + 1], b[i]))


batches = defaultdict(Batch)


def batch(part, material):
    return batches[part, material]


# All mesh vertices use specimen coordinates, including closed ends on internal pieces.
def sweep(part, material, points, radii, tags, sides=9, flatten=1, hint=None):
    if len(points) < 2:
        return
    g = batch(part, material)
    rings = []
    last = None
    for i, (p, r, t) in enumerate(zip(points, radii, tags)):
        tangent = points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]
        if tangent.length_squared < 1e-15:
            tangent = V((1, 0, 0))
        tangent.normalize()
        if last is None:
            ref = (
                hint
                if hint is not None
                else (Z if abs(tangent.z) < 0.9 else V((0, 1, 0)))
            )
            n = ref.cross(tangent).normalized()
        else:
            n = (last - tangent * tangent.dot(last)).normalized()
        if n.length_squared < 0.5:
            n = V((0, 1, 0)).cross(tangent).normalized()
        last = n
        h = tangent.cross(n)
        c, _, _, up = frame(t)
        rz = max(0.015, radius(t)[1])
        ring = []
        for k in range(sides + 1):
            a = 2 * pi * k / sides
            pos = p + n * (r * cos(a)) + h * (r * flatten * sin(a))
            ring.append(
                g.vertex(
                    pos, (i / (len(points) - 1), k / sides), t, (pos - c).dot(up) / rz
                )
            )
        rings.append(ring)
    g.grid(rings)
    g.faces.extend([tuple(reversed(rings[0][:-1])), tuple(rings[-1][:-1])])


def ellipsoid(part, material, center, axes, t, nu=12, nv=20):
    g = batch(part, material)
    rings = []
    c, T, n, h = frame(t)
    rz = max(0.015, radius(t)[1])
    for i in range(nu + 1):
        a = pi * i / nu
        ring = []
        for k in range(nv + 1):
            b = 2 * pi * k / nv
            p = (
                center
                - axes[0] * cos(a)
                + sin(a) * (axes[1] * cos(b) + axes[2] * sin(b))
            )
            ring.append(
                g.vertex(
                    p,
                    (i / nu, k / nv),
                    max(0, min(1, t + (p - center).dot(T) / length)),
                    (p - c).dot(h) / rz,
                )
            )
        rings.append(ring)
    g.grid(rings)


# Registered parametric surfaces also serve the vascular branches, keeping them on
# the tissue across bends, tapering lobes and changes in body diameter.
surfaces = {}


def tissue_surface(
    material, start, end, width, height, side, up, profile, f, a, lift=0
):
    t = start + (end - start) * f
    if material == "Ventricle":
        swell = max(0.003, (f**0.44) * ((1 - f) ** 0.73) / 0.462)
        side += 0.17 * sin(pi * f) - 0.1 * f
        up -= 0.1 * f * f
        swell *= 1 + 0.045 * cos(3 * a + 0.9 * f) + 0.028 * sin(2 * a - 4 * f)
    elif material == "Atrium":
        swell = max(0.008, sin(pi * f)) ** 0.46 * (
            1 + 0.06 * sin(4 * a + 3 * f) + 0.03 * sin(8 * a - 6 * f)
        )
    else:
        swell = max(0.010, sin(pi * f)) ** profile
        if material == "Vascular lung":
            swell = max(0.015, sin(pi * min(0.60, f))) ** 0.55 * (1 - 0.18 * f)
        if material == "Air sac":
            swell = (1 - f**1.6) ** 0.72
        if material == "Hepatic tissue":
            swell *= 1 + 0.055 * cos(3 * a + 2 * f) - 0.06 * cos(a + 4 * f)
        if material == "Renal cortex":
            swell *= 1 + 0.055 * cos(20 * pi * f)
    return local(
        t, side + (width * swell + lift) * cos(a), up + (height * swell + lift) * sin(a)
    )


def organ(
    part, material, start, end, width, height, side, up, profile=0.66, n=70, rows=24
):
    g = batch(part, material)
    rings = []
    params = (material, start, end, width, height, side, up, profile)
    surfaces.setdefault(part, params)
    for i in range(n + 1):
        f = i / n
        t = start + (end - start) * f
        c, _, _, H = frame(t)
        _, z = radius(t)
        ring = []
        for j in range(rows + 1):
            a = j / rows * 2 * pi
            p = tissue_surface(*params, f, a)
            ring.append(
                g.vertex(
                    p, (f * max(1, (end - start) * 21), j / rows), t, (p - c).dot(H) / z
                )
            )
        rings.append(ring)
    g.grid(rings)
    g.faces.extend([tuple(reversed(rings[0][:-1])), tuple(rings[-1][:-1])])


def vascular_path(part, material, coords, widths, params=None):
    params = params or surfaces[part]
    points = [tissue_surface(*params, f, a, 0.006) for f, a in coords]
    tags = [params[1] + (params[2] - params[1]) * f for f, a in coords]
    sweep(part, material, points, widths, tags, 8)


def vessel_tree(part, material, f0, f1, angle, span, thick, branches, params=None):
    params = params or surfaces[part]

    def spine(f):
        return angle + span * f + 0.14 * sin(2 * pi * f)

    fs = series(0, 1, 48)
    vascular_path(
        part,
        material,
        [(f0 + (f1 - f0) * f, spine(f)) for f in fs],
        [thick * (1 - 0.86 * f) for f in fs],
        params,
    )
    for j in range(branches):
        root = 0.08 + j * 0.76 / max(1, branches - 1)
        branchangle = (1 if j % 2 else -1) * (0.38 + 0.21 * (0.5 + 0.5 * cos(j * 4)))
        run = min(0.18, 1 - root)
        path = [
            (
                f0 + (f1 - f0) * (root + run * f),
                spine(root) + branchangle * (f + 0.15 * sin(pi * f)),
            )
            for f in series(0, 1, 12)
        ]
        vascular_path(
            part,
            material,
            path,
            [thick * (0.40 - 0.34 * f) for f in series(0, 1, 12)],
            params,
        )
        k = 7
        ff, aa = path[k]
        tip = [
            (
                ff + (f1 - f0) * run * 0.48 * f,
                aa + branchangle * 0.46 * f - branchangle * 0.70 * f * f,
            )
            for f in series(0, 1, 8)
        ]
        vascular_path(
            part,
            material,
            tip,
            [thick * (0.18 - 0.15 * f) for f in series(0, 1, 8)],
            params,
        )


# Surface. Pointwise texture density follows the local girth through the taper.
def shell(part, material, ts, v0, v1, cols):
    g = batch(part, material)
    rings = []
    for t in ts:
        ring = []
        for j in range(cols + 1):
            v = v0 + (v1 - v0) * j / cols
            a = 2 * pi * v - pi / 2
            u = (
                t / head
                if t <= head and part == "head_shields"
                else interp(texture_u, t)
            )
            ring.append(g.vertex(skinpoint(t, a), (u, v), t, sin(a)))
        rings.append(ring)
    g.grid(rings)
    if part == "head_shields":
        g.faces.append(tuple(reversed(rings[0][:-1])))
    if part != "head_shields":
        g.faces.append(tuple(rings[-1][:-1]))


def series(a, b, n):
    return [a + (b - a) * i / n for i in range(n + 1)]


texture_u = [(0, 0)]
for i in range(1, 501):
    t = i / 500
    texture_u.append((t, texture_u[-1][1] + length / 500 / (1.14 + 1.7 * radius(t)[0])))
shell("head_shields", "Cephalic shields", series(0, head, 90), 0, 1, 100)
shell("dorsal_scales", "Dorsal enamel", series(head, 1, 480), 0.115, 0.885, 64)
for a, b in ((0, 0.115), (0.885, 1)):
    shell("ventral_scutes", "Ventral ivory", series(head, 1, 480), a, b, 12)


def racer_eye(t, angle):
    surface = skinpoint(t, angle)
    along = (skinpoint(t + 0.0001, angle) - skinpoint(t - 0.0001, angle)).normalized()
    around = (skinpoint(t, angle + 0.002) - skinpoint(t, angle - 0.002)) / 0.004
    outward = around.cross(along).normalized()
    across = outward.cross(along).normalized()

    # Pupil and iris share one optical surface. The smooth spectacle reflects
    # the lights continuously as the observer moves around the head.
    ellipsoid(
        "eyes",
        "Racer eye",
        surface - outward * 0.044,
        (outward * 0.091, along * 0.111, across * 0.109),
        t,
        80,
        128,
    )

    # Follow the existing head shields around the rim, continuing their exact
    # UVs across the shallow fold where skin meets the clear spectacle.
    rim = batch("eyes", "Cephalic shields")
    rings = []
    for radius_xy, lift in (
        (0.084, 0.002),
        (0.095, 0.007),
        (0.104, 0.0085),
        (0.112, 0.004),
        (0.123, -0.0015),
    ):
        ring = []
        for phase in series(0, 2 * pi, 112):
            q = t + radius_xy * cos(phase) / length
            theta = angle + radius_xy * sin(phase) / around.length
            p = skinpoint(q, theta) + outward * lift
            center, _, _, up = frame(q)
            uv = (q / head, (theta + pi / 2) / (2 * pi))
            ring.append(rim.vertex(p, uv, q, (p - center).dot(up) / radius(q)[1]))
        rings.append(ring)
    rim.grid(rings)


# The mouth line wraps under the rostrum and rises toward each jaw articulation.
for side in (-1, 1):
    pts = []
    tags = []
    for f in series(0.018, 0.87, 66):
        t = head * f
        angle = -0.18 + 0.07 * cos(f * pi * 2) + 0.16 * f**5
        if side < 0:
            angle = pi - angle
        pts.append(skinpoint(t, angle, 1.009))
        tags.append(t)
    sweep(
        "head_shields",
        "Labial suture",
        pts,
        [0.003 + 0.005 * sin(i * pi / (len(pts) - 1)) for i in range(len(pts))],
        tags,
        8,
    )
    racer_eye(head * 0.445, 0.41 if side > 0 else pi - 0.41)
    # Nasal openings and a raised nasal rim on each side.
    t = head * 0.15
    c, T, N, H = frame(t)
    ang = 0.50 if side > 0 else pi - 0.50
    p = skinpoint(t, ang, 1.007)
    out = (side * N * 0.78 + H * 0.62).normalized()
    b = out.cross(T).normalized()
    for material, offset, sz in (("Orbit", 0, 1), ("Nasal opening", 0.006, 0.72)):
        ellipsoid(
            "head_shields",
            material,
            p + out * offset,
            (T * 0.037 * sz, b * 0.022 * sz, out * 0.009),
            t,
            12,
            18,
        )
c, T, N, H = frame(0)


def tonguepoint(f, spread):
    return (
        c
        - T * f
        + N * (0.04 * sin(f * 3.4) + spread)
        - H * (0.020 + 0.069 * sin(f * 4.2))
    )


tongue = [tonguepoint(f, 0) for f in series(0, 0.39, 23)]
sweep(
    "tongue",
    "Lingual plum",
    tongue,
    [0.020 - 0.008 * i / 23 for i in range(24)],
    [0] * 24,
    14,
    0.56,
)
for sign in (-1, 1):
    pts = [
        tonguepoint(0.37 + 0.27 * f, sign * 0.078 * f**1.4) for f in series(0, 1, 18)
    ]
    sweep(
        "tongue",
        "Lingual plum",
        pts,
        [0.012 * (1 - i / 19) for i in range(19)],
        [0] * 19,
        10,
        0.7,
    )


# Muscle bundles are flattened in the circumferential direction. Their long axes
# cross several vertebrae before converging on narrow collagen insertions.
def fascicle(part, start, end, angle):
    g = batch(part, "Myofibrils")
    rings = []

    def surface(f, b):
        t = start + (end - start) * f
        a = angle + 0.23 * (f - 0.5) + 0.033 * sin(pi * f)
        bulge = 0.065 + 0.935 * max(0, sin(pi * f)) ** 0.72
        radial = 0.803 + 0.049 * sin(pi * f) - 0.088 * bulge * sin(b)
        across = 0.253 * bulge * cos(b)
        side = radial * cos(a) - across * sin(a)
        up = radial * sin(a) + across * cos(a)
        return local(t, side, up), t, up

    for f in series(0, 1, 25):
        ring = []
        for k in range(19):
            p, t, h = surface(f, 2 * pi * k / 18)
            ring.append(g.vertex(p, (f, k / 18), t, h))
        rings.append(ring)
    g.grid(rings)
    g.faces.extend([tuple(reversed(rings[0][:-1])), tuple(rings[-1][:-1])])
    for offset in (-0.49, 0.49):
        fs = series(0.57, 1, 13)
        pts = []
        tags = []
        for f in fs:
            p, t, _ = surface(f, 1.5 * pi + offset * (1 - f) * 2.3)
            pts.append(p)
            tags.append(t)
        sweep(
            "tendons",
            "Aponeurosis",
            pts,
            [
                radius(t)[0] * (0.005 + 0.015 * sin(pi * i / 13))
                for i, t in enumerate(tags)
            ],
            tags,
            7,
        )


for part, angles in (
    ("epaxial", (0.40, 0.88, 1.34, 1.80, 2.26, 2.74)),
    ("hypaxial", (-0.18, -0.72, -1.24, -1.90, -2.40, -2.91)),
):
    for k, angle in enumerate(angles):
        ts = series(head * 0.9, 0.997, 440)
        sweep(
            part,
            "Deep myofibrils",
            [local(t, 0.626 * cos(angle), 0.626 * sin(angle)) for t in ts],
            [radius(t)[0] * 0.195 for t in ts],
            ts,
            12,
            0.82,
        )
        for i in range(44):
            start = head * 0.93 + (i + (k % 3) * 0.24) * (0.93 / 44)
            end = min(0.997, start + 0.031)
            if start < end:
                fascicle(part, start, end, angle)
# Jaw closers fill out the postorbital region.
for sign in (-1, 1):
    organ(
        "jaw_muscles",
        "Myofibrils",
        head * 0.48,
        head * 1.12,
        0.30,
        0.41,
        sign * 0.57,
        0.03,
        0.75,
        43,
    )

# Axial skeleton, including neural arches, transverse processes, and free-ended ribs.
for i, t in enumerate(series(head * 0.83, 0.998, 217)):
    c, T, N, H = frame(t)
    r, z = radius(t)
    base = local(t, 0, 0.36)
    pitch = length * (0.998 - head * 0.83) / 217
    ellipsoid(
        "vertebrae",
        "Ivory cortex",
        base,
        (T * pitch * 0.61, N * r * 0.164, H * z * 0.148),
        t,
        7,
        10,
    )
    for sign in (-1, 1):
        pts = [
            base + N * (r * sign * x) + H * (z * y) + T * (pitch * f)
            for x, y, f in (
                (0.13, 0, -0.19),
                (0.18, 0.18, -0.07),
                (0.13, 0.31, 0.05),
                (0, 0.35, 0.10),
            )
        ]
        sweep(
            "vertebrae",
            "Ivory cortex",
            pts,
            [r * 0.052, r * 0.065, r * 0.055, r * 0.05],
            [t] * 4,
            7,
        )
        pts = [
            base + N * r * sign * 0.11,
            base + N * r * sign * 0.28 + T * pitch * 0.24 + H * z * 0.04,
        ]
        sweep("vertebrae", "Ivory cortex", pts, [r * 0.075, r * 0.047], [t] * 2, 7)
    sweep(
        "vertebrae",
        "Ivory cortex",
        [base + H * z * 0.33, base + H * z * 0.51 + T * pitch * 0.36],
        [r * 0.062, r * 0.027],
        [t] * 2,
        7,
    )
    if head * 1.04 < t < 0.805:
        for sign in (-1, 1):
            pts = []
            rs = []
            for j in range(16):
                f = j / 15
                a = 0.13 + f * 2.20
                pts.append(
                    c
                    + N * (sign * r * (0.15 + 0.68 * sin(a)))
                    + H * (z * (-0.04 + 0.55 * cos(a) - 0.27 * f))
                    + T * (pitch * (0.22 + f * 1.00))
                )
                rs.append(r * (0.056 * (1 - 0.60 * f)))
            sweep("ribs", "Ivory cortex", pts, rs, [t] * 16, 9)
# Fenestrated snake cranium and paired independent mandibles.
organ("skull", "Ivory cortex", head * 0.19, head * 0.86, 0.32, 0.37, 0, 0.18, 0.66, 52)
for sign in (-1, 1):
    for ptspec, part in [
        (
            [
                (0.04, 0.2, 0.04),
                (0.20, 0.67, 0.17),
                (0.36, 0.73, 0.12),
                (0.54, 0.74, 0.02),
                (0.69, 0.66, 0.1),
            ],
            "skull",
        ),
        (
            [
                (0.26, 0.45, 0.32),
                (0.38, 0.48, 0.49),
                (0.54, 0.55, 0.57),
                (0.69, 0.63, 0.44),
                (0.79, 0.55, 0.2),
            ],
            "skull",
        ),
        ([(0.65, 0.30, 0.22), (0.84, 0.72, 0.18), (0.90, 0.78, -0.25)], "skull"),
        (
            [
                (0.045, 0.22, -0.30),
                (0.21, 0.61, -0.44),
                (0.52, 0.79, -0.50),
                (0.75, 0.79, -0.42),
                (0.90, 0.77, -0.25),
            ],
            "jaws",
        ),
    ]:
        pts = [local(head * f, sign * x, y) for f, x, y in ptspec]
        sweep(
            part,
            "Ivory cortex",
            pts,
            [0.019 + 0.019 * sin(pi * i / (len(pts) - 1)) for i in range(len(pts))],
            [head * f for f, x, y in ptspec],
            12,
            0.9,
        )
    for i in range(17):
        f = 0.14 + i * 0.026
        t = head * f
        x = sign * (0.62 + 0.14 * f)
        for y, dy in ((0.10, -0.24), (-0.40, 0.18)):
            pts = [
                local(t, x, y),
                local(t + head * 0.008, x * 0.98, y + dy * 0.65),
                local(t + head * 0.025, x * 0.96, y + dy),
            ]
            sweep("teeth", "Dentine", pts, [0.012, 0.006, 0.0006], [t] * 3, 8)

# Paired palatal elements, quadrate hinges and the bridge over the nasal cavity.
for sign in (-1, 1):
    for coords, radii in [
        (
            [
                (0.10, 0.22, 0.35),
                (0.23, 0.33, 0.42),
                (0.35, 0.30, 0.46),
                (0.48, 0.29, 0.42),
            ],
            [0.017, 0.024, 0.027, 0.021],
        ),
        (
            [
                (0.18, 0.30, 0.03),
                (0.37, 0.43, -0.09),
                (0.57, 0.51, -0.14),
                (0.76, 0.56, -0.12),
                (0.85, 0.73, -0.19),
            ],
            [0.015, 0.023, 0.029, 0.033, 0.021],
        ),
        (
            [
                (0.55, 0.27, 0.50),
                (0.66, 0.49, 0.48),
                (0.80, 0.54, 0.34),
                (0.87, 0.52, 0.14),
            ],
            [0.018, 0.022, 0.026, 0.02],
        ),
    ]:
        tags = [head * f for f, x, y in coords]
        sweep(
            "skull",
            "Ivory cortex",
            [local(t, sign * x, y) for t, (f, x, y) in zip(tags, coords)],
            radii,
            tags,
            12,
            0.73,
        )
    t = head * 0.87
    c, T, N, H = frame(t)
    ellipsoid(
        "jaws",
        "Articular surface",
        local(t, sign * 0.73, -0.24),
        (T * 0.055, N * 0.042, H * 0.034),
        t,
        12,
        18,
    )
    for f in series(0.24, 0.58, 9):
        t = head * f
        sweep(
            "teeth",
            "Dentine",
            [
                local(t, sign * 0.40, -0.05),
                local(t + head * 0.013, sign * 0.41, -0.19),
                local(t + head * 0.021, sign * 0.40, -0.27),
            ],
            [0.007, 0.004, 0.0005],
            [t] * 3,
            8,
        )
# Brain, olfactory bulbs, medulla, spinal cord, and branching segmental nerves.
for sign in (-1, 1):
    organ(
        "brain",
        "Neural tissue",
        head * 0.27,
        head * 0.53,
        0.15,
        0.17,
        sign * 0.13,
        0.24,
        0.53,
        28,
    )
    organ(
        "brain",
        "Neural tissue",
        head * 0.47,
        head * 0.74,
        0.20,
        0.21,
        sign * 0.16,
        0.27,
        0.55,
        30,
    )
    organ(
        "brain",
        "Neural tissue",
        head * 0.66,
        head * 0.81,
        0.16,
        0.15,
        sign * 0.13,
        0.28,
        0.64,
        22,
    )
    st = series(head * 0.45, head * 0.63, 15)
    sweep(
        "cranial_nerves",
        "Motor axons",
        [local(t, sign * (0.77 - 0.65 * i / 14), 0.30) for i, t in enumerate(st)],
        [0.012] * 15,
        st,
        10,
    )
ts = series(head * 0.73, 0.997, 450)
sweep(
    "spinal_cord",
    "Neural tissue",
    [local(t, 0, 0.57) for t in ts],
    [radius(t)[0] * 0.072 for t in ts],
    ts,
    12,
)
for i, t in enumerate(series(head * 0.97, 0.967, 110)):
    for sign in (-1, 1):
        tags = series(t, t + 0.006, 13)
        pts = [
            local(s, sign * 0.73 * sin(j / 12 * 1.68), 0.57 * cos(j / 12 * 1.9))
            for j, s in enumerate(tags)
        ]
        r = radius(t)[0]
        sweep(
            "spinal_nerves",
            "Motor axons",
            pts,
            [r * (0.023 - 0.013 * j / 12) for j in range(13)],
            tags,
            7,
        )
        start = pts[7]
        s = tags[7]
        sweep(
            "spinal_nerves",
            "Motor axons",
            [
                start,
                local(s + 0.003, sign * 0.62, 0.33),
                local(s + 0.007, sign * 0.78, 0.18),
            ],
            [r * 0.014, r * 0.011, r * 0.003],
            [s, s + 0.003, s + 0.007],
            6,
        )

# Three-chambered heart and the paired outflow arches.
organ("heart", "Ventricle", 0.216, 0.247, 0.50, 0.51, -0.09, -0.17, 0.87, 75, 56)
for sign in (-1, 1):
    organ(
        "heart", "Atrium", 0.207, 0.223, 0.29, 0.33, sign * 0.255, -0.07, 0.57, 39, 36
    )
    atrium = ("Atrium", 0.207, 0.223, 0.29, 0.33, sign * 0.255, -0.07, 0.57)
    vessel_tree("heart", "Vein", 0.16, 0.83, sign * 1.6, 0.48, 0.0023, 6, atrium)
# A short ventricular outflow tract bifurcates into the two systemic arches.
pts = [
    local(t, x, y)
    for t, x, y in (
        (0.229, -0.16, 0.19),
        (0.225, -0.12, 0.27),
        (0.220, -0.04, 0.33),
        (0.215, 0, 0.33),
    )
]
sweep(
    "heart",
    "Artery",
    pts,
    [0.032, 0.036, 0.035, 0.027],
    [0.229, 0.225, 0.220, 0.215],
    20,
)
for sign in (-1, 1):
    stations = [
        (0.216, 0, 0.33),
        (0.213, 0.13 * sign, 0.39),
        (0.211, 0.29 * sign, 0.40),
        (0.2118, 0.38 * sign, 0.34),
        (0.215, 0.43 * sign, 0.30),
        (0.221, 0.42 * sign, 0.28),
        (0.225, 0.32 * sign, 0.27),
        (0.230, 0.14 * sign, 0.25),
    ]
    curve = []
    tags = []
    for (t1, x1, z1), (t2, x2, z2) in zip(stations, stations[1:]):
        for f in series(0, 1, 6)[:-1]:
            t = t1 + (t2 - t1) * f
            tags.append(t)
            curve.append(local(t, x1 + (x2 - x1) * f, z1 + (z2 - z1) * f))
    sweep(
        "heart",
        "Artery",
        curve,
        [0.018 + 0.006 * sin(pi * i / (len(curve) - 1)) for i in range(len(curve))],
        tags,
        15,
    )
# Small coronary vessels and a pale fatty groove mark the ventricular surface.
for j, (a, span) in enumerate(
    ((0.18, 0.98), (1.87, -0.70), (3.05, 0.94), (4.73, -0.55))
):
    vessel_tree(
        "heart", "Artery" if j % 2 == 0 else "Vein", 0.12, 0.95, a, span, 0.0047, 9
    )
    if j % 2 == 0:
        vessel_tree(
            "heart", "Coronary fat", 0.14, 0.75, a + 0.08, span * 0.74, 0.003, 5
        )
ts = series(0.219, 0.78, 270)
sweep(
    "vessels",
    "Artery",
    [local(t, -0.105, 0.25) for t in ts],
    [radius(t)[0] * (0.085 - 0.045 * i / 270) for i, t in enumerate(ts)],
    ts,
    12,
)
ts = series(0.22, 0.79, 230)
sweep(
    "vessels",
    "Vein",
    [local(t, 0.12, -0.12) for t in ts],
    [radius(t)[0] * 0.072 for t in ts],
    ts,
    12,
)
# Airway with cartilaginous C rings, leading into the functional right lung.
ts = series(0.026, 0.226, 160)
sweep(
    "trachea",
    "Trachea",
    [local(t, 0.17, -0.32) for t in ts],
    [max(0.015, radius(t)[0] * 0.105) for t in ts],
    ts,
    16,
)
for t in series(0.035, 0.223, 69):
    c, T, N, H = frame(t)
    r = max(0.015, radius(t)[0] * 0.108)
    base = local(t, 0.17, -0.32)
    pts = [
        base + (N * cos(a) + H * sin(a)) * r for a in series(0.72, 2 * pi + 0.33, 14)
    ]
    sweep("trachea", "Cartilage", pts, [0.0035] * 15, [t] * 15, 6)
organ(
    "right_lung", "Vascular lung", 0.216, 0.417, 0.38, 0.36, 0.30, 0.02, 0.55, 110, 40
)
organ("right_lung", "Air sac", 0.416, 0.493, 0.308, 0.293, 0.30, 0.02, 0.74, 66, 40)
for j, a in enumerate((0.02, 1.61, 3.16, 4.76)):
    vessel_tree(
        "right_lung",
        "Artery" if j % 2 else "Vein",
        0.035,
        0.966,
        a,
        0.25 * sin(a + 0.6),
        0.0068,
        28,
    )
organ("liver", "Hepatic tissue", 0.292, 0.51, 0.49, 0.38, -0.23, -0.19, 0.68, 110, 40)
for a in (1.05, 3.03, 5.0):
    vessel_tree("liver", "Vein", 0.66, 0.14, a, 0.75, 0.0034, 13)
organ("gallbladder", "Bile", 0.509, 0.535, 0.22, 0.20, -0.01, -0.24, 0.59, 28)
organ("esophagus", "Gastric wall", 0.036, 0.447, 0.15, 0.14, -0.28, 0.0, 0.22, 145)
organ("stomach", "Gastric wall", 0.437, 0.574, 0.51, 0.47, -0.16, -0.1, 0.73, 86, 38)
for a in (0.32, 1.02, 1.78, 2.39, 3.04, 4.7):
    ts = series(0.45, 0.558, 58)
    pts = []
    for t in ts:
        f = (t - 0.437) / (0.574 - 0.437)
        k = sin(pi * f) ** 0.73
        pts.append(
            local(
                t,
                -0.16 + 0.51 * k * cos(a + 0.14 * sin(f * 5)),
                -0.10 + 0.47 * k * sin(a + 0.14 * sin(f * 5)),
            )
        )
    sweep("stomach", "Gastric folds", pts, [0.004] * len(pts), ts, 6)
ts = series(0.565, 0.799, 285)
pts = [
    local(
        t,
        0.31 * sin(i / 285 * pi * 16) * sin(pi * i / 285),
        -0.22 + 0.15 * cos(i / 285 * pi * 16),
    )
    for i, t in enumerate(ts)
]
sweep(
    "intestine",
    "Gut",
    pts,
    [radius(t)[0] * (0.157 + 0.025 * cos(i * 0.54)) for i, t in enumerate(ts)],
    ts,
    18,
)
for start, end, sign, part in (
    (0.636, 0.703, 1, "right_kidney"),
    (0.683, 0.756, -1, "left_kidney"),
):
    organ(part, "Renal cortex", start, end, 0.29, 0.25, sign * 0.33, 0.04, 0.65, 60)
    for i in range(12):
        t = start + (end - start) * (i + 0.65) / 12
        s = sin(pi * (t - start) / (end - start))
        c, T, N, H = frame(t)
        p = local(t, sign * 0.34, 0.11)
        r = radius(t)[0]
        ellipsoid(
            part,
            "Renal cortex",
            p,
            (T * 0.050, N * (0.27 * r * s**0.65), H * (0.21 * r * s**0.65)),
            t,
            8,
            14,
        )
organ("cloaca", "Gastric wall", 0.785, 0.813, 0.24, 0.23, 0, -0.31, 0.58, 25)

catalog = json.loads((ROOT / "modeling/anatomy.json").read_text())


def group(name, parent, collection, uid):
    obj = bpy.data.objects.new(name, None)
    collection.objects.link(obj)
    obj.parent = parent
    obj.empty_display_size = 0.06
    obj["id"] = uid
    return obj


root = group("Blue racer", None, scene.collection, "racer")
# The posed centerline models a 1.35 m adult. glTF uses metres; Blender's
# studio and procedural brushes use scaled modelling coordinates.
metres_per_unit = 1.35 / length
root["bodyLengthMeters"] = 1.35
root["metersPerModelUnit"] = metres_per_unit
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = metres_per_unit
parts = {}
for layer in catalog:
    collection = bpy.data.collections.new(layer["name"])
    scene.collection.children.link(collection)
    parent = group(layer["name"], root, collection, "racer." + layer["id"])
    for part, label in layer["parts"].items():
        uid = "racer." + layer["id"] + "." + part
        parts[part] = (group(label, parent, collection, uid), collection, uid)
for (part, material), g in batches.items():
    parent, collection, uid = parts[part]
    mesh = bpy.data.meshes.new(parent.name + " · " + material)
    # Tangent baking supports triangles and quads. Fan-triangulate the tiny
    # convex end caps while retaining the editable longitudinal quad strips.
    faces = []
    for face in g.faces:
        if len(face) <= 4:
            faces.append(face)
        else:
            faces.extend(
                (face[0], face[i], face[i + 1]) for i in range(1, len(face) - 1)
            )
    mesh.from_pydata(g.verts, [], faces)
    mesh.update()
    if any(node.type == "TEX_IMAGE" for node in M[material].node_tree.nodes):
        uv = mesh.uv_layers.new(name="Illustration UV")
        uv.data.foreach_set(
            "uv", [axis for loop in mesh.loops for axis in g.uv[loop.vertex_index]]
        )
    attr = mesh.attributes.new(name="_SECTION", type="FLOAT_VECTOR", domain="POINT")
    attr.data.foreach_set("vector", [x for item in g.section for x in item])
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(mesh.name, mesh)
    if material == "Racer eye":
        optical_surface = obj
    collection.objects.link(obj)
    obj.parent = parent
    obj.data.materials.append(M[material])
    obj["partId"] = uid
    obj.select_set(True)
# Export specimen only. Area lighting and camera remain in the editable studio scene.
for o in scene.objects:
    o.select_set(True)
bpy.context.view_layer.objects.active = root
root.scale = (metres_per_unit,) * 3
bpy.context.view_layer.update()
bpy.ops.export_scene.gltf(
    filepath=str(ASSETS / "blue-racer.glb"),
    export_format="GLB",
    use_selection=True,
    export_extras=True,
    export_attributes=True,
    export_yup=True,
    export_texcoords=True,
    export_normals=True,
    export_tangents=True,
    export_cameras=False,
    export_lights=False,
)
root.scale = (1, 1, 1)
bpy.context.view_layer.update()
studio = bpy.data.collections.new("Illustration studio")
scene.collection.children.link(studio)


def area(name, pos, power, color, size, target=(0, 0, 0.5)):
    l = bpy.data.lights.new(name, "AREA")
    l.energy = power
    l.shape = "DISK"
    l.size = size
    l.color = color
    o = bpy.data.objects.new(name, l)
    studio.objects.link(o)
    o.location = pos
    o.rotation_euler = (V(target) - o.location).to_track_quat("-Z", "Y").to_euler()
    return o


area("Broad north light", (-4, -4, 8), 760, (1, 0.91, 0.76), 6)
area("Cool sky fill", (3, -1, 5), 460, (0.73, 0.87, 1), 5)
area("Edge of scales", (1, 5, 6), 930, (1, 0.94, 0.77), 5)
area("Eye light", (-5, -5, 3), 85, (0.79, 0.92, 1), 2)

# The broad portrait discs would each fill much of the tiny spectacle.
# Use a narrower daylight reflection for each side of the head.
exclude_eyes = bpy.data.collections.new("Portrait lighting exclusions")
exclude_eyes.objects.link(optical_surface)
exclude_eyes.collection_objects[0].light_linking.link_state = "EXCLUDE"
for light in studio.objects:
    light.light_linking.receiver_collection = exclude_eyes
eye_lighting = bpy.data.collections.new("Spectacle lighting receivers")
eye_lighting.objects.link(optical_surface)
eye_center = frame(head * 0.445)[0]
for side, name in ((-1, "Near window"), (1, "Far window")):
    window = area(
        name,
        eye_center + V((-2.3, side * 3.7, 3.75)),
        135,
        (0.86, 0.94, 1),
        1.85,
        eye_center,
    )
    window.data.shape = "RECTANGLE"
    window.data.size_y = 0.63
    window.light_linking.receiver_collection = eye_lighting

world = bpy.data.worlds.new("Soft daylight")
scene.world = world
world.use_nodes = True
world.node_tree.nodes.get("Background").inputs["Color"].default_value = (
    0.76,
    0.83,
    0.87,
    1,
)
world.node_tree.nodes.get("Background").inputs["Strength"].default_value = 0.32
cam = bpy.data.cameras.new("Field plate")
camera = bpy.data.objects.new("Field plate camera", cam)
studio.objects.link(camera)
target = V((0.0, 0, 0.73))
camera.location = target + V((-1.91, -10.83, 14.08))
camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
cam.type = "ORTHO"
cam.ortho_scale = 10.85
scene.camera = camera
scene.render.engine = "CYCLES"
scene.cycles.samples = 48
scene.cycles.use_denoising = True
scene.render.film_transparent = True
scene.render.resolution_x = 3840
scene.render.resolution_y = 2048
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
for o in scene.objects:
    o.select_set(False)
bpy.context.view_layer.objects.active = root
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type == "VIEW_3D":
            a.spaces.active.region_3d.view_perspective = "CAMERA"
            a.spaces.active.shading.color_type = "TEXTURE"
            a.spaces.active.overlay.show_overlays = False
bpy.ops.file.pack_all()
scene.render.filepath = "//../public/models/blue-racer.png"
bpy.ops.wm.save_as_mainfile(
    filepath=str(ROOT / "modeling/Blue Racer.blend"), compress=True
)
result = {
    "parts": len(parts),
    "meshes": len(batches),
    "vertices": sum(len(g.verts) for g in batches.values()),
    "length": length,
    "glbBytes": (ASSETS / "blue-racer.glb").stat().st_size,
}
