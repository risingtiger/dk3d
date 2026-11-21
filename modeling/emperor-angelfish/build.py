"""Build a layered adult emperor angelfish in Blender. See the adjacent README."""

import json
import math
import os
from collections import defaultdict
from math import cos, exp, pi, sin, sqrt
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector as V

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "public/models/emperor-angelfish"
MAPS = Path(
    os.environ.get("EMPEROR_MAPS", HERE.parents[1] / "modeling/maps/emperor-angelfish")
)
OUT.mkdir(parents=True, exist_ok=True)
catalog = json.loads((HERE / "anatomy.json").read_text())
# Build only in a dedicated unsaved background process.
if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError(
        "Start a fresh Blender background process to build this specimen"
    )
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "Pomacanthus imperator · anatomical plate"
scene["specimenId"] = "imperator"
materials = {}


def linear(rgb):
    return tuple(
        c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb
    )


def tint(hexcode):
    return linear(tuple(int(hexcode[i : i + 2], 16) / 255 for i in (0, 2, 4)))


def mat(name, hexcode, rough=0.42, metal=0.0, painted=False, colored=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    shader = m.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*tint(hexcode), 1)
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Metallic"].default_value = metal
    if painted:
        for fname, socket in [
            ("chromatophores.jpg", "Base Color"),
            ("scale-relief.png", "Normal"),
        ]:
            tex = m.node_tree.nodes.new("ShaderNodeTexImage")
            tex.image = bpy.data.images.load(str(MAPS / fname), check_existing=True)
            tex.image.pack()
            out = tex.outputs["Color"]
            if socket == "Normal":
                tex.image.colorspace_settings.name = "Non-Color"
                bump = m.node_tree.nodes.new("ShaderNodeNormalMap")
                bump.inputs["Strength"].default_value = 0.68
                m.node_tree.links.new(out, bump.inputs["Color"])
                out = bump.outputs["Normal"]
            m.node_tree.links.new(out, shader.inputs[socket])
    if colored:
        pigment = m.node_tree.nodes.new("ShaderNodeVertexColor")
        pigment.layer_name = "Pigment"
        m.node_tree.links.new(pigment.outputs["Color"], shader.inputs["Base Color"])
    materials[name] = m


mat("Scale enamel", "ffffff", 0.40, 0.07, painted=True)
mat("Chromatic tissue", "ffffff", 0.42, 0.02, colored=True)
mat("Pectoral membrane", "ffffff", 0.41, 0.015, colored=True)
materials["Pectoral membrane"].node_tree.nodes.get("Principled BSDF").inputs[
    "Alpha"
].default_value = 0.61
for name, hexcode, rough in [
    ("Dorsal ray", "829ba4", 0.49),
    ("Anal ray", "414e81", 0.47),
    ("Amber ray", "eabb50", 0.43),
    ("Orbit", "13223a", 0.37),
    ("Pupil", "080f1e", 0.14),
    ("Catchlight", "e9ffff", 0.19),
    ("Azure enamel", "3c97dc", 0.37),
    ("Sea glass", "85d9e4", 0.38),
    ("Nasal pit", "243342", 0.49),
    ("Mouth crease", "493d53", 0.56),
    ("Labial pearl", "b7c4c3", 0.45),
    ("Pearl fascia", "f6d3ab", 0.51),
    ("Fine fascia", "e5a392", 0.52),
    ("Branchial lamellae", "e96b76", 0.43),
    ("Gill filament", "b73852", 0.45),
    ("Arterial vermilion", "bb4952", 0.38),
    ("Venous plum", "65538a", 0.40),
    ("Neural ivory", "ffe7a1", 0.43),
    ("Axon gold", "dfa643", 0.46),
    ("Bone ivory", "ead7a4", 0.45),
    ("Bone crest", "f7e9bc", 0.4),
    ("Bone joint", "c39c79", 0.47),
]:
    mat(name, hexcode, rough)


# Accumulate disconnected details into one mesh per part and surface material.
class Geometry:
    def __init__(self):
        self.v = []
        self.faces = []
        self.colors = []

    def grid(self, rows, cols, point, wrap=False, reverse=False, color=None):
        start = len(self.v)
        for i in range(rows):
            for j in range(cols):
                p = point(i, j)
                self.v.append(tuple(p))
                if color:
                    self.colors.append(color(i, j))
        for i in range(rows - 1):
            for j in range(cols if wrap else cols - 1):
                a = start + i * cols + j
                b = start + i * cols + (j + 1) % cols
                f = (a, a + cols, b + cols, b)
                self.faces.append(f[::-1] if reverse else f)
        return start

    def caps(self, start, rows, cols):
        # first ring faces along the negative tangent, last along the positive
        self.faces.append(tuple(start + j for j in range(cols)))
        end = start + (rows - 1) * cols
        self.faces.append(tuple(end + j for j in reversed(range(cols))))


batches = defaultdict(Geometry)


def geom(part, material):
    return batches[part, material]


def smooth(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def blend(a, b, t):
    return tuple(i + (j - i) * t for i, j in zip(a, b))


# x, dorsal contour, ventral contour, half breadth. The tail bends out of plane.
stations = [
    (-3.83, -0.08, -0.17, 0.055),
    (-3.75, 0.02, -0.26, 0.18),
    (-3.55, 0.25, -0.40, 0.34),
    (-3.32, 0.60, -0.62, 0.46),
    (-3.04, 0.91, -0.81, 0.55),
    (-2.68, 1.21, -1.04, 0.66),
    (-2.20, 1.46, -1.24, 0.75),
    (-1.64, 1.57, -1.43, 0.805),
    (-0.85, 1.60, -1.51, 0.80),
    (0, 1.49, -1.47, 0.735),
    (0.77, 1.22, -1.29, 0.62),
    (1.46, 0.88, -0.97, 0.49),
    (2.05, 0.54, -0.62, 0.32),
    (2.49, 0.32, -0.36, 0.195),
    (2.80, 0.31, -0.27, 0.15),
]
xs = [row[0] for row in stations]


def contour(x):
    # Cubic Hermite interpolation with centered secants.
    import bisect

    i = min(len(xs) - 2, max(0, bisect.bisect_right(xs, x) - 1))
    p, q = stations[i : i + 2]
    before = stations[max(0, i - 1)]
    after = stations[min(i + 2, len(xs) - 1)]
    dx = q[0] - p[0]
    t = min(1, max(0, (x - p[0]) / dx))
    return [
        (2 * t**3 - 3 * t * t + 1) * p[k]
        + (t**3 - 2 * t * t + t) * dx * (q[k] - before[k]) / (q[0] - before[0])
        + (-2 * t**3 + 3 * t * t) * q[k]
        + (t**3 - t * t) * dx * (after[k] - p[k]) / (after[0] - p[0])
        for k in (1, 2, 3)
    ]


def mid(x):
    return 0.075 * sin((x + 2.9) * 0.9) + 0.43 * smooth(0.75, 4.1, x)


def sy(x, z, s, scale=1):
    top, bot, w = contour(x)
    n = (2 * z - top - bot) / (top - bot)
    return mid(x) + s * w * max(0, 1 - n * n) ** 0.54 * scale


def surface(x, z, s, offset=0):
    return (x, sy(x, z, s) + s * offset, z)


def tube(part, material, points, radius, sides=9):
    points = [V(p) for p in points]
    if len(points) < 2:
        return
    frames = []
    for i, p in enumerate(points):
        tang = (
            points[min(len(points) - 1, i + 1)] - points[max(0, i - 1)]
        ).normalized()
        if i == 0:
            ref = V((0, 1, 0)) if abs(tang.y) < 0.85 else V((0, 0, 1))
            u = tang.cross(ref).normalized()
        else:
            u = (u - tang * u.dot(tang)).normalized()
        frames.append((u, u.cross(tang)))

    def vertex(i, j):
        a = 2 * pi * j / sides
        u, v = frames[i]
        r = radius(i / (len(points) - 1)) if callable(radius) else radius
        return points[i] + (cos(a) * u + sin(a) * v) * r

    g = geom(part, material)
    g.caps(g.grid(len(points), sides, vertex, wrap=True), len(points), sides)


def path(points, n=24):
    # Catmull-Rom interpolation through anatomical landmarks.
    pts = [V(p) for p in points]
    out = []
    for k in range(n + 1):
        t = k * (len(pts) - 1) / n
        i = min(int(t), len(pts) - 2)
        t -= i
        a, b, c, d = (
            pts[max(0, i - 1)],
            pts[i],
            pts[i + 1],
            pts[min(i + 2, len(pts) - 1)],
        )
        out.append(
            0.5
            * (
                2 * b
                + (-a + c) * t
                + (2 * a - 5 * b + 4 * c - d) * t * t
                + (-a + 3 * b - 3 * c + d) * t**3
            )
        )
    return out


def duct(part, matkey, pts, r, n=30, sides=12):
    tube(part, matkey, path(pts, n), r, sides)


def lobe_surface(center, size, rotation, shape, t, a):
    X = -cos(t)
    Y = -sin(t) * cos(a)
    Z = sin(t) * sin(a)
    wav = 1 + shape * (
        0.25 * X + 0.12 * cos(3 * a) * sin(t) ** 2 + 0.065 * sin(7 * t + 2 * a)
    )
    dx = X * size[0]
    dz = Z * size[2] * wav
    return (
        center[0] + dx * cos(rotation) - dz * sin(rotation),
        center[1] + Y * size[1] * wav,
        center[2] + dx * sin(rotation) + dz * cos(rotation),
    )


def lobe(part, material, center, size, rotation=0, shape=0.0, palette=None, detail=1):
    # A lobule's asymmetric taper, undulating surface and mottling follow its long axis.
    n, m = (10, 16) if part in {"lateral_line", "nares"} else (34 * detail, 44 * detail)

    def point(i, j):
        t = pi * (i + 0.008) / (n + 0.016)
        a = 2 * pi * j / m
        return lobe_surface(center, size, rotation, shape, t, a)

    c0, c1 = (tint(k) for k in palette) if palette else (None, None)

    def color(i, j):
        a = 2 * pi * j / m
        t = pi * i / n
        return blend(
            c0,
            c1,
            0.46
            + 0.23 * sin(3 * t + 2 * a) * sin(t)
            + 0.15 * cos(13 * t + 4 * a)
            + 0.08 * sin(23 * t - 7 * a),
        )

    g = geom(part, material)
    g.caps(
        g.grid(n + 1, m, point, wrap=True, color=color if palette else None), n + 1, m
    )


def line_x(start, end, n):
    return [start + (end - start) * i / (n - 1) for i in range(n)]


def body(i, j):
    x = xs[0] + (xs[-1] - xs[0]) * i / 210
    top, bot, w = contour(x)
    a = 2 * pi * j / 120
    return (
        x,
        mid(x) - w * math.copysign(abs(cos(a)) ** 1.08, cos(a)),
        (top + bot) / 2 + (top - bot) * sin(a) / 2,
    )


g = geom("scales", "Scale enamel")
g.caps(g.grid(211, 120, body, wrap=True), 211, 120)


def under_cover(vertex):
    # Invert the x-z basis used by plate(). The overlapping lip of the
    # independent cover conceals the opening when the cover is in place.
    x, _, z = vertex
    dx, dz = x + 2.43, z + 0.14
    det = 0.59 * 0.83 + 0.11 * 0.10
    u, v = (0.83 * dx + 0.11 * dz) / det, (-0.10 * dx + 0.59 * dz) / det
    return u * u + v * v < 0.93**2


under = [under_cover(vertex) for vertex in g.v]
g.faces = [face for face in g.faces if not all(under[i] for i in face)]


def cheek(s):
    # Convex opercular lamina, feathered into the face along its forward edge.
    n, m = 26, 96

    def plate(i, j):
        r = 0.012 + 0.988 * i / n
        a = 2 * pi * j / m
        x = -2.43 + r * (0.59 * cos(a) - 0.11 * sin(a))
        z = -0.14 + r * (0.83 * sin(a) + 0.10 * cos(a))
        return surface(
            x, z, s, 0.007 + 0.045 * (1 - r * r) + 0.023 * (1 + cos(a)) * r / 2
        )

    g = geom("opercula", "Scale enamel")
    front = g.grid(n + 1, m, plate, wrap=True, reverse=s > 0)

    def underside(i, j):
        x, y, z = plate(i, j)
        return x, y - s * 0.043, z

    back = g.grid(n + 1, m, underside, wrap=True, reverse=s < 0)
    for j in range(m):
        k = (j + 1) % m
        quad = (
            front + n * m + j,
            back + n * m + j,
            back + n * m + k,
            front + n * m + k,
        )
        g.faces.append(quad if s < 0 else quad[::-1])
    for start, reverse in ((front, s > 0), (back, s < 0)):
        ring = tuple(start + j for j in range(m))
        g.faces.append(ring[::-1] if reverse else ring)
    rim = [plate(n, j % m) for j in range(-23, 19)]
    tube("opercula", "Orbit", rim, lambda t: 0.004 + 0.014 * sin(pi * t), 8)
    # Paired sensory openings in front of the orbit.
    for x, z, r in [(-3.47, 0.138, 0.034), (-3.40, 0.16, 0.022)]:
        lobe("nares", "Nasal pit", surface(x, z, s, 0.012), (r, 0.022, r * 0.64))
    # Projecting blue preopercular spine following the angle of the cheek.
    pts = [
        surface(-2.27, -0.63, s, -0.086),
        surface(-2.08, -0.70, s, 0.022),
        surface(-1.81, -0.75, s, 0.09),
        surface(-1.56, -0.77, s, 0.11),
    ]
    duct("opercula", "Azure enamel", pts, lambda t: 0.077 * (1 - t) ** 0.8 + 0.001, 24)
    # A narrow, broken series of sensory pore highlights just below the dorsal profile.
    for k, x in enumerate(line_x(-1.86, 2.55, 66)):
        z = 0.08 + 0.65 * exp(-(((x + 0.88) / 1.73) ** 2))
        lobe(
            "lateral_line",
            "Azure enamel",
            surface(x, z, s, 0.008),
            (0.022, 0.010, 0.010),
        )
    x, z = -2.98, 0.39
    y = sy(x, z, s)
    lobe("eyes", "Orbit", (x, y + s * 0.017, z), (0.236, 0.100, 0.217), detail=2)
    lobe(
        "eyes",
        "Chromatic tissue",
        (x, y + s * 0.075, z),
        (0.189, 0.081, 0.173),
        palette=("414242", "bc9265"),
        detail=2,
    )
    for k in range(98):
        a = 2 * pi * k / 98
        pts = []
        for t in (0, 0.33, 0.66, 1):
            r = 0.122 + 0.047 * t + 0.006 * sin(k * 2.8)
            pts.append(
                (
                    x + r * cos(a),
                    y + s * (0.077 + 0.080 * sqrt(max(0.01, 1 - (r / 0.185) ** 2))),
                    z + r * 0.92 * sin(a),
                )
            )
        tube("eyes", "Bone joint" if k % 3 else "Orbit", pts, 0.0017, 5)
    lobe(
        "eyes",
        "Pupil",
        (x - 0.008, y + s * 0.123, z + 0.004),
        (0.129, 0.050, 0.126),
        detail=2,
    )
    lobe(
        "eyes",
        "Catchlight",
        (x - 0.046, y + s * 0.170, z + 0.050),
        (0.027, 0.009, 0.019),
        rotation=0.42,
    )
    lobe(
        "eyes",
        "Catchlight",
        (x + 0.040, y + s * 0.17, z - 0.051),
        (0.009, 0.006, 0.008),
    )
    # A faint lower orbital fold, separate from the glossy globe.
    tube(
        "eyes",
        "Azure enamel",
        [
            surface(x + 0.236 * cos(a), z + 0.209 * sin(a), s, 0.028)
            for a in line_x(3.40, 5.86, 32)
        ],
        lambda t: 0.003 + 0.010 * sin(pi * t),
        8,
    )


for side in (-1, 1):
    cheek(side)

# Labial pads wrap around the snout and close against a dark oral opening.
for z, rx, rz, palette in [
    (-0.098, 0.126, 0.051, ("9aa4ab", "d7c6ad")),
    (-0.192, 0.115, 0.052, ("a4b2bb", "d9d3b9")),
]:
    lobe(
        "lips",
        "Chromatic tissue",
        (-3.765, mid(-3.76), z),
        (rx, 0.216, rz),
        palette=palette,
    )
for s in (-1, 1):
    duct(
        "lips",
        "Mouth crease",
        [
            (-3.868, mid(-3.8), -0.15),
            (-3.81, mid(-3.8) + s * 0.15, -0.151),
            surface(-3.70, -0.155, s, 0.006),
            surface(-3.58, -0.126, s, 0.011),
            surface(-3.47, -0.088, s, 0.006),
        ],
        lambda t: 0.014 * (1 - 0.8 * t),
        28,
        8,
    )


def median_fin(upper):
    part = "dorsal_fin" if upper else "anal_fin"
    sign = 1 if upper else -1
    start = -2.35 if upper else -0.91
    count = 34 if upper else 23
    nu, nv = count * 6, 35

    def loc(u, t, face=0):
        x = start + (2.22 - start) * u
        top, bot, _ = contour(x)
        z = top if upper else bot
        spread = (0.11 + 0.58 * sin(pi * u * 0.94) ** 0.7 + 0.16 * u) * smooth(
            0, 0.13, u
        )
        # Soft posterior lobe overhangs the caudal peduncle.
        sweep = (0.10 + 0.64 * u**1.45) * smooth(0, 0.12, u)
        spread *= 1 - 0.41 * smooth(0.83, 1, u)
        scallop = 0.024 * (1 - cos(2 * pi * u * count)) * 0.5 * (0.4 + 0.6 * (1 - u))
        x += sweep * t + 0.105 * sin(pi * t) * smooth(0.84, 1, u)
        z += sign * (-0.14 + (spread + 0.14 - scallop) * t)
        y = mid(x) + 0.047 * sin(5 * u + 1.5 * t) * t + face * 0.067 * (1 - 0.88 * t)
        return x, y, z

    for face in (-1, 1):

        def vertex(i, j):
            return loc(i / nu, j / nv, face)

        if upper:
            geom(part, "Scale enamel").grid(
                nu + 1, nv + 1, vertex, reverse=(face * sign > 0)
            )
        else:
            navy, blue, cobalt = map(tint, ["202650", "4062a5", "458fce"])

            def color(i, j):
                x, _, z = vertex(i, j)
                t = j / nv
                wave = abs(
                    ((z - 0.15 * x + 0.12 * sin(x * 1.4)) / 0.18 + 0.5) % 1 - 0.5
                )
                return blend(
                    blend(navy, blue, 0.26 + 0.28 * cos(pi * t)),
                    cobalt,
                    1 - smooth(0.07, 0.20, wave),
                )

            geom(part, "Chromatic tissue").grid(
                nu + 1, nv + 1, vertex, reverse=(face * sign > 0), color=color
            )
        # Colored margin breaks into tiny scallops between the rays.
        tube(
            part,
            "Bone crest" if upper else "Azure enamel",
            [loc(i / nu, 1, face * 0.4) for i in range(nu + 1)],
            lambda t: 0.010 + 0.010 * sin(pi * t),
            8,
        )
    for k in range(1, count + 1):
        u = k / count
        for face in (-1, 1):
            tube(
                part,
                "Dorsal ray" if upper else "Anal ray",
                [loc(u, t, face * 1.02) for t in line_x(0.08, 0.995, 14)],
                lambda t: 0.0032 * (1 - 0.66 * t),
                7,
            )
        tube(
            "fin_supports",
            "Bone ivory",
            [loc(u, t, 0) for t in line_x(0, 0.97, 12)],
            lambda t: 0.018 * (1 - 0.84 * t),
            8,
        )
        if k % 2 == 0 or (k < 13 and upper):
            x, y, z = loc(u, 0)
            duct(
                "fin_supports",
                "Bone joint",
                [
                    (x - 0.28, y, z - sign * max(0.13, abs(z) * 0.64)),
                    (x - 0.14, y, z - sign * max(0.08, abs(z) * 0.34)),
                    (x - 0.04, y, z - sign * 0.11),
                    (x, y, z),
                ],
                0.015,
                8,
                7,
            )
    # Close the trailing edge between the two flanks.
    geom(part, "Scale enamel" if upper else "Azure enamel").grid(
        nv + 1, 2, lambda i, j: loc(1, i / nv, 2 * j - 1), reverse=upper
    )


median_fin(True)
median_fin(False)


def fan(part, loc, palette, count, raymat):
    # A cambered, double-sided membrane incorporating rib relief. The narrow
    # mineralized rays are also registered as a distinct skeletal structure.
    nu, nv = count * 7, 44
    low, high, margin = [tint(c) for c in palette]
    for side in (-1, 1):

        def vertex(i, j):
            return loc(i / nu, j / nv, side)

        def color(i, j):
            u = i / nu
            t = j / nv
            rib = (0.5 + 0.5 * cos(u * count * 2 * pi)) ** 4
            return blend(
                blend(
                    low,
                    high,
                    min(1, 0.14 + 0.61 * t + 0.18 * rib + 0.06 * sin(7 * u + 3 * t)),
                ),
                margin,
                0.55 * smooth(0.91, 1, t),
            )

        # Flanks are laid out in (fan angle, outward length).
        a = V(vertex(0, nv // 2))
        b = V(vertex(1, nv // 2))
        c = V(vertex(0, nv // 2 + 1))
        flip = (b - a).cross(c - a).y * side < 0
        geom(
            part, "Pectoral membrane" if part == "pectoral_fins" else "Chromatic tissue"
        ).grid(nu + 1, nv + 1, vertex, reverse=flip, color=color)
    for k in range(count + 1):
        u = k / count
        for side in (-1, 1):
            tube(
                part,
                raymat,
                [loc(u, t, side) for t in line_x(0.02, 0.99, 24)],
                lambda t: 0.010 * (1 - 0.7 * t),
                7,
            )
            for branch in (-1, 1):
                tube(
                    part,
                    raymat,
                    [
                        loc(
                            min(1, max(0, u + branch * 0.29 * t / count)),
                            0.58 + 0.40 * t,
                            side,
                        )
                        for t in line_x(0, 1, 13)
                    ],
                    lambda t: 0.0045 * (1 - 0.68 * t),
                    6,
                )
        tube(
            "fin_supports",
            "Bone crest",
            [loc(u, t, 0) for t in line_x(0, 0.985, 18)],
            lambda t: 0.015 * (1 - 0.83 * t),
            8,
        )
    for side in (-1, 1):
        tube(part, raymat, [loc(i / nu, 1, side) for i in range(nu + 1)], 0.005, 6)


def tail(u, t, side):
    v = 2 * u - 1
    edge = 4.05 - 0.30 * v * v - 0.30 * v**6 + 0.009 * cos(2 * pi * u * 19)
    x = 2.53 + (edge - 2.53) * t
    z = 0.026 + 0.180 * v + t * ((0.53 + 0.15 * t) * v - 0.057 + 0.049 * sin(3 * u))
    y = (
        mid(x)
        + 0.14 * t * t
        + 0.030 * sin(3 * pi * u + 2 * t) * t
        + side * (0.052 * (1 - t) + 0.010 + 0.008 * cos(u * 19 * 2 * pi))
    )
    return x, y, z


fan("caudal_fin", tail, ("daa222", "ffda34", "fff1a3"), 19, "Amber ray")
for s in (-1, 1):

    def pectoral(u, t, side):
        v = 2 * u - 1
        x = -1.87 + 0.072 * v + t * (1.20 - 0.49 * abs(v) ** 2.4 + 0.27 * v + 0.10 * s)
        z = -0.25 + 0.115 * v + t * (0.08 + 0.40 * v + 0.095 * (1 - v * v) + 0.075 * s)
        y = sy(-1.83, -0.25, s) + s * (
            0.018 + 0.49 * sin(1.03 * t) + 0.061 * sin(pi * t) * cos(pi * u)
        )
        return x, y + side * (0.022 - 0.015 * t), z

    fan("pectoral_fins", pectoral, ("3c747f", "f0c45f", "eed986"), 16, "Amber ray")

    def pelvic(u, t, side):
        v = 2 * u - 1
        x = -1.87 + 0.12 * v + t * (0.64 + 0.21 * v)
        z = -1.14 + 0.045 * v + t * (-0.49 + 0.32 * u + 0.12 * sin(pi * u))
        y = mid(x) + s * (0.36 + 0.34 * t) + side * (0.027 - 0.022 * t)
        return x, y, z

    fan("pelvic_fins", pelvic, ("213c69", "4179ae", "78c6dd"), 5, "Azure enamel")


# W-shaped myomeres fold into the flank, from the operculum to the peduncle.
def muscle_point(u, t, s, sign):
    base = -2.06 + 4.72 * u
    warp = (
        (0.24 - 0.98 * sqrt((t - 0.48) ** 2 + 0.0025) + 0.055 * cos(2 * pi * t))
        * smooth(0, 0.06, u)
        * (1 - 0.72 * smooth(0.8, 1, u))
    )
    x = base + warp
    top, bot, _ = contour(x)
    z = 0.028 + (top - 0.028 if sign > 0 else bot - 0.028) * (0.015 + 0.89 * t)
    return V((x, mid(x) + (sy(x, z, s) - mid(x)) * 0.908, z))


for s in (-1, 1):
    for sign, part in [(1, "epaxial"), (-1, "hypaxial")]:
        count = 28
        for k in range(count):
            n, m = 10, 29

            def point(i, j):
                a = i / n
                t = j / m
                p = muscle_point((k + 0.012 + 0.976 * a) / count, t, s, sign)
                p.y += s * 0.015 * sin(pi * a) * sin(pi * t)
                return p

            deep, light = map(
                tint, ("ad5255", "e59979") if sign > 0 else ("b86262", "f3b59a")
            )

            def pigment(i, j):
                a = i / n
                t = j / m
                return blend(
                    deep,
                    light,
                    0.20
                    + 0.44 * sin(pi * a) ** 0.7
                    + 0.09 * sin(k * 4.47)
                    + 0.09 * sin(9 * t + 4 * a),
                )

            geom(part, "Chromatic tissue").grid(
                n + 1, m + 1, point, reverse=s * sign > 0, color=pigment
            )

            # The inner wall makes the muscle a real volume when isolated.
            def inner(i, j):
                p = point(i, j)
                p.y = mid(p.x) + (p.y - mid(p.x)) * 0.73
                return p

            geom(part, "Chromatic tissue").grid(
                n + 1, m + 1, inner, reverse=s * sign < 0, color=pigment
            )
            for edge in (0, n):
                geom(part, "Fine fascia").grid(
                    m + 1,
                    2,
                    lambda j, h: (point if h == 0 else inner)(edge, j),
                    reverse=(edge == 0) == (s * sign > 0),
                )
            for edge in (0, m):
                geom(part, "Fine fascia").grid(
                    n + 1,
                    2,
                    lambda i, h: (point if h == 0 else inner)(i, edge),
                    reverse=(edge == 0) == (s * sign < 0),
                )
            tube(
                "myosepta",
                "Pearl fascia",
                [point(0, j) + V((0, s * 0.004, 0)) for j in range(m + 1)],
                lambda t: 0.005 + 0.007 * sin(pi * t),
                7,
            )
            for f in range(6):
                pts = []
                for a in line_x(0.055, 0.98, 14):
                    t = (f + 0.47 + 0.39 * a) / 6.6
                    p = muscle_point((k + a) / count, t, s, sign)
                    p.y += s * (0.009 + 0.017 * sin(pi * a) * sin(pi * t))
                    pts.append(p)
                tube(
                    part, "Fine fascia", pts, lambda t: 0.0017 + 0.0023 * sin(pi * t), 6
                )
    for k in range(4):
        z = -0.09 - k * 0.109
        lobe(
            "jaw_muscles",
            "Chromatic tissue",
            (-2.67, mid(-2.67) + s * 0.318, z),
            (0.46 - 0.03 * k, 0.115, 0.13),
            rotation=0.43,
            shape=0.36,
            palette=("ae4d50", "e59579"),
        )
    lobe(
        "fin_muscles",
        "Chromatic tissue",
        (-1.83, sy(-1.83, -0.4, s) * 0.78, -0.38),
        (0.32, 0.137, 0.29),
        rotation=-0.52,
        shape=0.65,
        palette=("ad565a", "e6a18b"),
    )
    tube(
        "tendons",
        "Pearl fascia",
        [muscle_point(t, 0.022, s, 1) for t in line_x(0.01, 0.99, 110)],
        0.018,
        9,
    )
    for k in range(6):
        z = (k - 2.5) * 0.076
        duct(
            "tendons",
            "Pearl fascia",
            [
                (1.92, sy(1.92, z, s) * 0.88, z * 1.7),
                (2.36, sy(2.36, z, s) * 0.91, z * 1.21),
                (2.73, mid(2.73) + s * 0.10, z * 0.79),
            ],
            lambda t: 0.014 * (1 - 0.52 * t),
            20,
            8,
        )


# Bony scaffold. Paired arches enclose the cord and the main caudal vessels.
def spine_z(x):
    return 0.115 + 0.22 * exp(-(((x + 1.48) / 1.84) ** 2)) - 0.048 * smooth(1, 2.9, x)


for i, x in enumerate(line_x(-2.38, 2.70, 25)):
    y = mid(x)
    z = spine_z(x)
    k = i / 24
    scale = 1 - 0.49 * k
    r = 0.096 * scale
    half = 0.099
    # Amphicoelous centra with expanded articular rims and a pinched waist.
    g = geom("vertebrae", "Bone ivory")
    n, m = 12, 22

    def centrum(a, b):
        t = a / n
        theta = 2 * pi * b / m
        rad = r * (0.65 + 0.40 * abs(2 * t - 1) ** 1.75)
        return (x + (2 * t - 1) * half, y - rad * cos(theta), z + rad * sin(theta))

    g.caps(g.grid(n + 1, m, centrum, wrap=True), n + 1, m)
    for s in (-1, 1):
        duct(
            "neural_arches",
            "Bone ivory",
            [
                (x - 0.07, y + s * r * 0.84, z + 0.008),
                (x - 0.025, y + s * r * 1.04, z + r * 1.43),
                (x + 0.023, y + s * 0.018, z + r * 2.08),
                (x + 0.12 * scale, y, z + 0.38 * scale),
            ],
            lambda t: (0.029 * (1 - t) + 0.006) * scale,
            14,
            8,
        )
        if 2 <= i <= 15:
            top, bot, w = contour(x)
            duct(
                "ribs",
                "Bone ivory",
                [
                    (x, y + s * r * 0.57, z),
                    (x + 0.036, y + s * w * 0.43, z - 0.14),
                    (x + 0.094, y + s * w * 0.72, -0.24),
                    (x + 0.17, y + s * w * 0.68, bot * 0.54),
                    (x + 0.25, y + s * w * 0.35, bot * 0.82),
                ],
                lambda t: 0.031 * (1 - 0.82 * t),
                26,
                10,
            )
        if i > 15:
            duct(
                "haemal_arches",
                "Bone ivory",
                [
                    (x - 0.04, y + s * r * 0.75, z),
                    (x + 0.01, y + s * r, z - r * 1.32),
                    (x + 0.05, y + s * 0.012, z - r * 2.2),
                    (x + 0.20, y, z - 0.39 * scale),
                ],
                lambda t: 0.021 * (1 - 0.84 * t),
                14,
                8,
            )


# Cranial roof, circumorbital bones, suspensorium and paired jaws.
lobe(
    "skull",
    "Chromatic tissue",
    (-2.83, mid(-2.83), 0.47),
    (0.53, 0.26, 0.21),
    rotation=0.24,
    shape=0.51,
    palette=("c5ac85", "f1dfb6"),
)
for s in (-1, 1):

    def bone(part, pts, r):
        duct(part, "Bone ivory", [(x, mid(x) + s * y, z) for x, y, z in pts], r, 24, 12)

    bone(
        "skull",
        [
            (-3.62, 0.105, -0.068),
            (-3.41, 0.17, 0.19),
            (-3.22, 0.23, 0.42),
            (-3.03, 0.23, 0.57),
            (-2.56, 0.18, 0.65),
        ],
        0.052,
    )
    bone(
        "skull",
        [
            (-3.41, 0.17, 0.12),
            (-3.18, 0.25, 0.039),
            (-2.95, 0.34, 0.014),
            (-2.68, 0.32, 0.22),
            (-2.56, 0.23, 0.54),
        ],
        0.049,
    )
    bone(
        "jaws",
        [
            (-3.72, 0.046, -0.15),
            (-3.56, 0.18, -0.24),
            (-3.22, 0.26, -0.34),
            (-2.91, 0.26, -0.37),
            (-2.66, 0.27, -0.15),
        ],
        lambda t: 0.050 + 0.026 * sin(pi * t),
    )
    bone(
        "jaws",
        [
            (-3.74, 0.05, -0.095),
            (-3.57, 0.17, -0.063),
            (-3.26, 0.22, -0.07),
            (-3.02, 0.235, -0.18),
        ],
        lambda t: 0.055 * (1 - 0.55 * t),
    )
    bone(
        "skull",
        [
            (-2.60, 0.18, 0.60),
            (-2.49, 0.32, 0.28),
            (-2.54, 0.36, -0.04),
            (-2.81, 0.27, -0.29),
        ],
        0.063,
    )
    for k in range(21):
        x = -3.69 + 0.27 * k / 20
        y = 0.055 + 0.14 * sin(k / 20 * pi / 2)
        bone(
            "teeth",
            [(x, y, -0.098), (x + 0.006, y, -0.128), (x + 0.011, y, -0.148)],
            lambda t: 0.006 * (1 - 0.94 * t),
        )

    # Thin curved bony plates follow the back of the gill chamber.
    def opercular_plate(i, j):
        a = 2 * pi * j / 60
        t = pi * (i + 0.005) / 36.01
        x = -2.19 - 0.45 * cos(t) - 0.075 * sin(t) * sin(a)
        z = 0.015 + 0.67 * sin(t) * sin(a) * (0.83 + 0.25 * cos(t)) - 0.15 * cos(t)
        y = sy(x, z, s) * 0.78 + 0.055 * sin(t) * cos(a)
        return x, y, z

    g = geom("opercular_bones", "Bone crest")
    g.caps(g.grid(37, 60, opercular_plate, wrap=True, reverse=True), 37, 60)
    # Fan-shaped ridges radiate from the reinforced anterior attachment.
    for k in range(11):
        angle = -1.10 + 2.2 * k / 10
        ridge = []
        for t in line_x(0.05, 1, 22):
            # Parameterize the sculpted surface on the outward-facing side.
            phase = angle * (0.12 + 0.88 * t)
            j = (phase if s > 0 else pi - phase) * 60 / (2 * pi)
            ridge.append(opercular_plate(4 + 27 * t, j))
        tube(
            "opercular_bones", "Bone ivory", ridge, lambda t: 0.012 * (1 - 0.84 * t), 7
        )
    bone(
        "pectoral_girdle",
        [
            (-2.29, 0.27, 0.49),
            (-1.94, 0.43, 0.21),
            (-1.78, 0.51, -0.28),
            (-1.91, 0.42, -0.72),
            (-2.14, 0.15, -1.01),
        ],
        lambda t: 0.047 + 0.023 * sin(pi * t),
    )


# Broad basal plates distribute the last vertebra's force among caudal rays.
for k in range(5):
    a = (k - 2) * 0.075
    lobe(
        "caudal_plates",
        "Bone ivory",
        (2.63, mid(2.63), 0.07 + a),
        (0.17, 0.031, 0.046),
        rotation=(k - 2) * 0.28,
        shape=0.70,
    )
for s in (-1, 1):
    for k in range(4):
        z = -0.40 + 0.085 * k
        duct(
            "pectoral_girdle",
            "Bone ivory",
            [
                (-1.82, mid(-1.82) + s * 0.49, z),
                (-1.85, mid(-1.85) + s * 0.61, z - 0.02),
                (-1.87, sy(-1.83, -0.25, s), -0.35 + 0.065 * k),
            ],
            lambda t: 0.035 - 0.016 * t,
            12,
        )
    duct(
        "pelvic_girdle",
        "Bone ivory",
        [
            (-2.21, mid(-2.21) + s * 0.06, -0.92),
            (-2.06, mid(-2.06) + s * 0.21, -1.05),
            (-1.84, mid(-1.84) + s * 0.36, -1.14),
            (-1.67, mid(-1.67) + s * 0.33, -1.08),
        ],
        lambda t: 0.036 + 0.016 * sin(pi * t),
        19,
        10,
    )

# Lobed brain, bilateral optic tracts, spinal roots and the sensory lateral line.
for s in (-1, 1):
    for x, z, l, w, h in [
        (-3.28, 0.28, 0.13, 0.061, 0.068),
        (-3.06, 0.38, 0.18, 0.095, 0.107),
        (-2.80, 0.45, 0.204, 0.137, 0.149),
        (-2.53, 0.413, 0.14, 0.112, 0.104),
    ]:
        lobe(
            "brain",
            "Chromatic tissue",
            (x, mid(x) + s * w * 0.53, z),
            (l, w, h),
            rotation=0.18,
            shape=0.25,
            palette=("dc927d", "f7cdad"),
        )
    duct(
        "optic_nerves",
        "Neural ivory",
        [
            (-2.85, mid(-2.85) - s * 0.056, 0.37),
            (-2.92, mid(-2.92), 0.30),
            (-3.00, mid(-3) + s * 0.21, 0.33),
            (-2.98, sy(-2.98, 0.39, s) * 0.90, 0.39),
        ],
        lambda t: 0.049 - 0.020 * t,
        24,
    )
    for j in range(7):
        endx = -3.65 + 0.099 * j
        endz = -0.13 + 0.085 * j
        duct(
            "cranial_nerves",
            "Axon gold",
            [
                (-2.71, mid(-2.71) + s * 0.075, 0.35),
                (-2.91, mid(-2.9) + s * 0.20, 0.19),
                (-3.13, mid(-3.13) + s * 0.24, 0.14),
                surface(endx, endz, s, -0.06),
            ],
            lambda t: 0.021 * (1 - 0.73 * t),
            24,
            8,
        )
    line = []
    for x in line_x(-2.57, 2.57, 94):
        z = 0.08 + 0.65 * exp(-(((x + 0.88) / 1.73) ** 2))
        line.append(surface(x, z, s, -0.058))
    line = (
        path(
            [
                (-2.55, mid(-2.55) + s * 0.07, 0.42),
                (-2.54, mid(-2.54) + s * 0.34, 0.48),
                line[0],
            ],
            15,
        )[:-1]
        + line
    )
    tube("lateral_nerve", "Axon gold", line, lambda t: 0.024 - 0.012 * t, 10)
    for i, x in enumerate(line_x(-2.15, 2.61, 24)):
        z = spine_z(x) + 0.085
        y = mid(x)
        top, bot, w = contour(x)
        for sign, endz in [(1, top * 0.72), (-1, bot * 0.72)]:
            pts = [
                (x, y + s * 0.03, z),
                (x + 0.02, y + s * 0.12, z - 0.024),
                (x + 0.09, y + s * w * 0.61, z + (endz - z) * 0.37),
                (x + 0.13, sy(x + 0.13, endz, s) * 0.83, endz),
            ]
            duct(
                "spinal_nerves",
                "Neural ivory",
                pts,
                lambda t: 0.017 * (1 - 0.70 * t),
                18,
                8,
            )
            m = path(pts, 12)[7]
            duct(
                "spinal_nerves",
                "Axon gold",
                [
                    m,
                    (x + 0.18, m.y + s * 0.03, m.z + 0.06 * sign),
                    (x + 0.26, m.y, m.z + 0.13 * sign),
                ],
                lambda t: 0.009 * (1 - 0.78 * t),
                10,
                6,
            )
cord = [(-2.65, mid(-2.65), 0.425)] + [
    (x, mid(x), spine_z(x) + 0.105 * (1 - 0.5 * (x + 2.46) / 5.20))
    for x in line_x(-2.46, 2.74, 115)
]
tube("spinal_cord", "Neural ivory", cord, lambda t: 0.049 - 0.032 * t, 16)

# Branchial basket. Each side has four curved arches and two combs of
# primary filaments. The small transverse plates suggest secondary lamellae.
for s in (-1, 1):
    part = "left_gills" if s == -1 else "right_gills"
    for arch in range(4):

        def archpt(t):
            x = -2.40 + 0.125 * arch + 0.23 * sin(pi * t) - 0.19 * t
            z = 0.34 - 1.14 * t
            return V((x, mid(x) + s * (0.24 + 0.054 * arch + 0.11 * sin(pi * t)), z))

        tube(
            "gill_arches",
            "Bone ivory",
            [archpt(t) for t in line_x(0, 1, 39)],
            0.029,
            10,
        )
        tube(
            part,
            "Arterial vermilion",
            [archpt(t) + V((0.018, s * 0.022, 0)) for t in line_x(0, 1, 39)],
            0.022,
            11,
        )
        for k, t in enumerate(line_x(0.025, 0.98, 40)):
            for bank in (-1, 1):
                p = archpt(t) + V((0.01, s * 0.013, 0))
                length = 0.105 + 0.26 * sin(pi * t) ** 0.7
                d = V(
                    (
                        length,
                        s * (0.038 + 0.019 * bank),
                        (0.5 - t) * 0.34 - 0.088 + 0.072 * bank,
                    )
                )
                end = p + d
                pts = path([p, p + 0.48 * d + V((0.015, s * 0.031, 0.022)), end], 7)
                tube(part, "Gill filament", pts, lambda v: 0.013 * (1 - 0.74 * v), 7)
                for j in range(1, 7):
                    v = j / 8
                    m = pts[j]
                    e = V((-0.006, s * 0.009, 0.014)) * (1 - 0.5 * v)
                    tube(part, "Branchial lamellae", [m - e, m + e], 0.0036, 5)


def organ(part, pos, size, rot, shape, palette):
    lobe(part, "Chromatic tissue", pos, size, rot, shape, palette, detail=2)


# Ventricle, atrium, sinus venosus and elastic outflow bulb share the heart ID.
organ(
    "heart",
    (-2.17, -0.033, -0.856),
    (0.220, 0.148, 0.162),
    -0.80,
    -0.85,
    ("a73146", "dd5c61"),
)
organ(
    "heart",
    (-1.99, 0.042, -0.754),
    (0.18, 0.14, 0.115),
    0.25,
    0.88,
    ("803b61", "c67683"),
)
organ(
    "heart",
    (-1.86, 0.068, -0.75),
    (0.102, 0.088, 0.076),
    -0.09,
    0.50,
    ("746084", "b1849e"),
)
organ(
    "heart",
    (-2.32, -0.021, -0.753),
    (0.135, 0.094, 0.085),
    -0.65,
    0.52,
    ("d59289", "f5cbb0"),
)
# The surface branches stay attached as the ventricle tapers toward its apex.
ventricle = ((-2.17, -0.033, -0.856), (0.220, 0.148, 0.162), -0.80, -0.85)
for s in (-1, 1):
    meridian = 0.19 if s == -1 else pi - 0.19

    def epicardium(t, angle):
        return lobe_surface(*ventricle, t, angle)

    trunk = [
        epicardium(0.40 + 2.25 * t, meridian + 0.29 * sin(pi * t))
        for t in line_x(0, 1, 38)
    ]
    tube("heart", "Arterial vermilion", trunk, lambda t: 0.0083 - 0.0052 * t, 8)
    for k, t0 in enumerate(line_x(0.16, 0.76, 5)):
        turn = (-1) ** k
        angle0 = meridian + 0.29 * sin(pi * t0)
        pts = [
            epicardium(0.40 + 2.25 * t0 + 0.44 * t, angle0 + turn * 0.69 * t)
            for t in line_x(0, 1, 12)
        ]
        tube("heart", "Arterial vermilion", pts, lambda t: 0.0047 - 0.0035 * t, 7)
    duct(
        "vessels",
        "Arterial vermilion",
        [
            (-2.32, 0, -0.74),
            (-2.44, s * 0.04, -0.66),
            (-2.44, s * 0.145, -0.51),
            (-2.35, s * 0.28, -0.39),
        ],
        lambda t: 0.052 - 0.024 * t,
        28,
    )
    for a in range(4):
        duct(
            "vessels",
            "Arterial vermilion",
            [
                (-2.43, s * 0.14, -0.55),
                (-2.41 + 0.1 * a, s * (0.23 + 0.033 * a), -0.59),
                (-2.36 + 0.12 * a, s * (0.25 + 0.051 * a), -0.62),
            ],
            0.015,
            18,
            8,
        )
duct(
    "vessels",
    "Arterial vermilion",
    [(x, mid(x), spine_z(x) - 0.126) for x in line_x(-2.33, 2.61, 20)],
    lambda t: 0.035 - 0.022 * t,
    82,
)
duct(
    "vessels",
    "Venous plum",
    [(x, mid(x) + 0.071, spine_z(x) - 0.13) for x in line_x(-1.7, 2.55, 21)],
    lambda t: 0.033 - 0.018 * t,
    82,
)
for s in (-1, 1):
    organ(
        "kidney",
        (-0.54, mid(-0.54) + s * 0.09, 0.134),
        (1.13, 0.116, 0.097),
        -0.045,
        0.60,
        ("713e53", "ad6570"),
    )
organ(
    "swim_bladder",
    (-0.15, 0.02, -0.031),
    (1.18, 0.25, 0.247),
    -0.055,
    0.75,
    ("a3a797", "eadab1"),
)
for s in (-1, 1):
    for k in range(11):
        t = (k + 0.55) / 12
        x = -1.30 + 2.25 * t
        z = -0.014 - 0.055 * x
        radius = sqrt(max(0, 1 - ((x + 0.15) / 1.18) ** 2))
        duct(
            "swim_bladder",
            "Fine fascia",
            [
                (x - 0.075, 0.02 + s * 0.24 * radius, z + 0.02),
                (x - 0.028, 0.02 + s * 0.237 * radius, z + 0.062 * radius),
                (x + 0.045, 0.02 + s * 0.205 * radius, z + 0.132 * radius),
            ],
            lambda v: 0.006 * (1 - 0.7 * v),
            10,
            7,
        )
organ(
    "liver",
    (-1.46, -0.122, -0.63),
    (0.49, 0.24, 0.265),
    0.30,
    0.86,
    ("95503f", "d28655"),
)
organ(
    "liver",
    (-1.40, 0.155, -0.65),
    (0.51, 0.20, 0.24),
    -0.21,
    0.74,
    ("995240", "cf7b53"),
)
organ(
    "gallbladder",
    (-1.105, -0.17, -0.715),
    (0.16, 0.114, 0.086),
    -0.31,
    0.83,
    ("79945c", "c4c677"),
)
duct(
    "gallbladder",
    "Venous plum",
    [(-1.10, -0.15, -0.70), (-0.98, -0.10, -0.62), (-0.84, -0.03, -0.61)],
    0.017,
    16,
)
organ(
    "stomach",
    (-0.84, 0.082, -0.39),
    (0.50, 0.213, 0.207),
    -0.30,
    0.85,
    ("b67975", "e8b091"),
)
duct(
    "oesophagus",
    "Fine fascia",
    [
        (-3.49, 0.021, -0.12),
        (-3.13, 0.018, -0.17),
        (-2.67, 0.009, -0.23),
        (-2.13, 0.055, -0.24),
        (-1.64, 0.057, -0.24),
        (-1.15, 0.08, -0.29),
    ],
    lambda t: 0.057 + 0.034 * t,
    48,
    14,
)
# Coiled tube with a continuous centerline and progressively smaller caliber.
gut = path(
    [
        (-0.52, 0.09, -0.50),
        (-0.43, -0.03, -0.64),
        (-0.87, -0.24, -0.80),
        (-1.03, -0.17, -0.99),
        (-0.70, -0.09, -1.09),
        (-0.22, -0.12, -0.99),
        (0.18, -0.18, -0.78),
        (0.43, -0.17, -0.55),
        (0.31, -0.13, -0.40),
        (-0.10, -0.16, -0.43),
        (-0.46, -0.20, -0.59),
        (-0.60, 0.01, -0.77),
        (-0.38, 0.20, -0.91),
        (0.007, 0.20, -0.83),
        (0.37, 0.11, -0.69),
        (0.59, 0.00, -0.82),
        (0.72, mid(0.72), -1.22),
    ],
    210,
)
tube(
    "intestine",
    "Fine fascia",
    gut,
    lambda t: 0.099 - 0.034 * t + 0.005 * sin(24 * pi * t),
    20,
)
for k in range(8):
    x = -0.65 + 0.04 * k
    y = -0.025 + 0.047 * sin(k * 2.3)
    duct(
        "pyloric_caeca",
        "Pearl fascia",
        [
            (x, y, -0.57),
            (x - 0.032, y - 0.061, -0.65),
            (x - 0.084, y - 0.095, -0.75 - 0.08 * sin(k * 2.1)),
            (x - 0.12, y - 0.09, -0.80 - 0.10 * sin(k * 2.1)),
        ],
        lambda t: 0.032 * (1 - 0.72 * t),
        20,
        9,
    )


# Mesenteric branches follow the gut coil and disappear into its wall.
for k in range(7):
    m = 33 + k * 20
    target = gut[m]
    rise = 0.15 + 0.07 * sin(k * 1.9)
    root_pos = (target.x - 0.12, target.y + 0.11, target.z + rise)
    split = V(root_pos) + (target - V(root_pos)) * 0.55
    duct(
        "vessels",
        "Arterial vermilion",
        [root_pos, split, target],
        lambda t: 0.012 * (1 - 0.7 * t),
        12,
        7,
    )
    for idx in (-4, 4):
        duct(
            "vessels",
            "Arterial vermilion",
            [split, (split + gut[m + idx]) * 0.5 + V((0, 0.015, 0.018)), gut[m + idx]],
            lambda t: 0.006 * (1 - 0.7 * t),
            10,
            7,
        )


def empty(label, parent, collection, uid):
    obj = bpy.data.objects.new(label, None)
    collection.objects.link(obj)
    obj.parent = parent
    obj["id"] = uid
    obj.empty_display_size = 0.065
    return obj


root = empty("Emperor angelfish", None, scene.collection, "imperator")
root["scientificName"] = "Pomacanthus imperator"
root["metersPerModelUnit"] = 0.040
root["lifeStage"] = "Adult"
partnodes = {}
for layer in catalog:
    col = bpy.data.collections.new(layer["name"])
    scene.collection.children.link(col)
    node = empty(layer["name"], root, col, "imperator." + layer["id"])
    for part, label in layer["parts"].items():
        uid = node["id"] + "." + part
        partnodes[part] = (empty(label, node, col, uid), col, uid)
assert {p for p, m in batches} == set(partnodes), {p for p, m in batches} ^ set(
    partnodes
)
for (part, material), g in batches.items():
    node, col, uid = partnodes[part]
    mesh = bpy.data.meshes.new(node.name + " · " + material)
    # End caps may have dozens of vertices. Explicit fans preserve tangent export.
    faces = []
    for f in g.faces:
        if len(f) <= 4:
            faces.append(f)
        else:
            faces.extend((f[0], f[j], f[j + 1]) for j in range(1, len(f) - 1))
    # Tuck peripheral soft tissue under the changing width of the cheek and
    # peduncle, including the lateral bend in the tail. Fin rays occupy the fins.
    if node.parent["id"] != "imperator.skin" and part != "fin_supports":
        fitted = []
        for x, y, z in g.v:
            top, bot, w = contour(x)
            z = min(top - 0.013, max(bot + 0.013, z))
            half = max(0.003, abs(sy(x, z, 1) - mid(x)) - 0.020)
            offset = y - mid(x)
            if abs(offset) > half * 0.90:
                offset = math.copysign(
                    half * (0.90 + 0.10 * math.tanh((abs(offset) / half - 0.90) * 10)),
                    offset,
                )
            fitted.append((x, mid(x) + offset, z))
        g.v = fitted
    mesh.from_pydata(g.v, [], faces)
    mesh.update()
    xyz = np.asarray(g.v, dtype=np.float32)
    if material == "Scale enamel":
        inds = np.empty(len(mesh.loops), dtype=np.int32)
        mesh.loops.foreach_get("vertex_index", inds)
        uv = np.column_stack(((xyz[:, 0] + 4) / 8.32, (xyz[:, 2] + 2.4) / 4.8))
        mesh.uv_layers.new(name="Bilateral plate").data.foreach_set(
            "uv", uv[inds].ravel()
        )
    if g.colors:
        assert len(g.colors) == len(g.v)
        pigment = mesh.color_attributes.new(
            name="Pigment", type="BYTE_COLOR", domain="POINT"
        )
        pigment.data.foreach_set(
            "color", np.column_stack((g.colors, np.ones(len(g.v)))).astype("f").ravel()
        )
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), dtype=bool))
    # Front flank opens toward the viewer. Keep the far wall as a natural backing.
    local_y = xyz[:, 1] - np.asarray([mid(x) for x in xyz[:, 0]])
    # Normalize to the local breadth so the far wall survives in the narrow tail.
    half_width = np.interp(xyz[:, 0], xs, [r[3] for r in stations])
    attr = mesh.attributes.new(name="_SECTION", type="FLOAT_VECTOR", domain="POINT")
    attr.data.foreach_set(
        "vector",
        np.column_stack(
            (
                np.clip((xyz[:, 0] + 3.89) / 7.96, 0, 1),
                np.clip(-local_y / half_width, -1, 1),
                xyz[:, 2],
            )
        )
        .astype("f")
        .ravel(),
    )
    obj = bpy.data.objects.new(mesh.name, mesh)
    col.objects.link(obj)
    obj.parent = node
    obj["partId"] = uid
    mesh.materials.append(materials[material])
    g.faces.clear()
    g.colors.clear()
    g.v.clear()

bpy.context.view_layer.update()
for obj in scene.objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = root
root.scale = (root["metersPerModelUnit"],) * 3
bpy.context.view_layer.update()
bpy.ops.export_scene.gltf(
    filepath=str(OUT / "emperor-angelfish.glb"),
    export_format="GLB",
    use_active_scene=True,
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
root.scale = (1,) * 3
for obj in scene.objects:
    obj.select_set(False)

studio = bpy.data.collections.new("Illustration studio")
scene.collection.children.link(studio)


def aim(obj, target):
    obj.rotation_euler = (V(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def lamp(name, pos, color, power, size):
    light = bpy.data.lights.new(name, "AREA")
    light.energy = power
    light.color = color
    light.shape = "DISK"
    light.size = size
    obj = bpy.data.objects.new(name, light)
    studio.objects.link(obj)
    obj.location = pos
    aim(obj, (0, 0, 0))


lamp("Warm dorsal softbox", (-3.9, -4.1, 7.4), (1, 0.91, 0.78), 635, 5.1)
lamp("Cool opercular fill", (-4.4, -3.1, 0.7), (0.66, 0.85, 1), 130, 3.7)
lamp("Violet rim", (2.8, 2.8, 4.6), (0.72, 0.81, 1), 810, 4.0)
lamp("Ventral bounce", (2, -3.7, -3.8), (1, 0.80, 0.72), 170, 5.3)
world = bpy.data.worlds.new("Soft reflected daylight")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.66, 0.76, 0.92, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.34
scene.world = world
cam = bpy.data.cameras.new("Landscape specimen plate")
camera = bpy.data.objects.new("Specimen camera", cam)
studio.objects.link(camera)
camera.location = (-2.09, -15.1, 1.30)
aim(camera, (0.04, 0, 0))
cam.type = "ORTHO"
cam.ortho_scale = 9.05
scene.camera = camera
scene.render.engine = "CYCLES"
scene.cycles.samples = 24
scene.cycles.use_denoising = True
scene.render.film_transparent = True
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.render.resolution_x = 2400
scene.render.resolution_y = 1800
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.filepath = "//../../public/models/emperor-angelfish/plate.png"
# Keep this scene and its dependencies alone in the portable master.
for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        space = area.spaces.active
        space.region_3d.view_perspective = "CAMERA"
        space.overlay.show_overlays = False
        space.shading.type = "MATERIAL"
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(
    filepath=str(HERE / "Emperor Angelfish.blend"), compress=True
)
