"""Greater blue-ringed octopus in a crawling pose, with paired suckers on each arm."""

from bisect import bisect_left
from math import sin, cos, pi, exp, radians, atan2
from random import Random
from mathutils import Vector as V
from studio import pigment
from anatomy_mesh import batches
from forms import loft, strand, lens, rim
from anatomy_mesh import line, oval, sweep, spline, patch, TAU, UP

ENVELOPE = {"head", "hood", "web", "arms", "funnel"}
SLUG = "greater-blue-ringed-octopus"
SKIN_MATERIALS = {"Mantle rings", "Head rings", "Arm rings", "Web skin", "Eye hood"}
HUB = V((-0.68, 0, 0.50))
# Eight different reaches. The final turn curls the tip back towards the arm.
ARMS = [
    (11, 2.47, 0.36, 1.9, 0.15),
    (52, 2.27, -0.33, -1.3, 0.34),
    (96, 2.14, 0.43, 2.8, 0.23),
    (140, 2.47, -0.48, -1.9, 0.19),
    (181, 2.15, 0.31, 2.8, 0.45),
    (222, 2.53, -0.39, -2.3, 0.26),
    (266, 2.55, 0.46, 2.95, 0.43),
    (316, 2.19, 0.45, -2.75, 0.69),
]


def section(x, y, z):
    return (min(1, max(0, (x + 1.32) / 3.22)), (z - 0.65) / 0.76, abs(y))


def arm_path(index):
    angle, length, bend, curl, lift = ARMS[index]
    length *= 1.31 if index in (0, 3, 5, 6, 7) else 1.16
    pos = HUB.copy()
    result = []
    for i in range(81):
        t = i / 80
        heading = (
            radians(angle)
            + bend * 1.65 * sin(t * pi * 1.9)
            + curl * 1.53 * max(0, (t - 0.43) / 0.57) ** 1.26
        )
        if i:
            pos += V((cos(heading), sin(heading), 0)) * length / 80
        z = (
            0.12
            + 0.38 * exp(-5 * t)
            + 0.065 * sin(pi * t) ** 2
            + lift * max(0, (t - 0.6) / 0.4) ** 2
        )
        r = 0.235 * (1 - t) ** 0.8 + 0.006
        result.append((pos.x, pos.y, z, r, r * 0.83))
    return result


def hollow(part, mat, c, n, a, b, r, depth):
    # Raised lip, concave cup and central hollow. All faces share the cup's part ID.
    rows = []
    for radius, h in [
        (0.80, -0.62),
        (1.02, 0.03),
        (0.90, 0.39),
        (0.70, 0.41),
        (0.59, 0.15),
        (0.38, -0.11),
        (0.001, -0.16),
    ]:
        rows.append(
            [
                c
                + n * (depth * h)
                + r * radius * (a * cos(TAU * j / 18) + b * sin(TAU * j / 18))
                for j in range(19)
            ]
        )
    for k in range(6):
        patch(
            part,
            mat if k < 4 else "Sucker well",
            rows[k : k + 2],
            [[(j / 18, i / 6) for j in range(19)] for i in (k, k + 1)],
        )


def wrist_roll(index, t):
    return (0.34 + 0.97 * t) * sin(1.5 * index + 3 * t) + (
        2.85 if index in (5, 6, 7) else 0.42
    ) * t


def papilla_field(seed, count, prominence):
    """Fixed dermal papillae, with a few tall asymmetric peaks above a folded base."""
    rng = Random(seed)
    peaks = []
    for i in range(count):
        station = rng.uniform(0.12, 0.91)
        azimuth = rng.uniform(-0.42, pi + 0.42)
        primary = i < count // 5
        radius = rng.uniform(0.025, 0.047) if primary else rng.uniform(0.013, 0.032)
        spread = rng.uniform(0.12, 0.21) if primary else rng.uniform(0.060, 0.13)
        height = (
            prominence * rng.uniform(0.78, 1.32)
            if primary
            else prominence * rng.uniform(0.15, 0.48)
        )
        peaks.append(
            (station, azimuth, radius, spread, height, rng.uniform(-0.75, 0.75))
        )

    def deform(t, a, y, z):
        fold = 0.023 * sin(7 * a + 9 * t + sin(18 * t)) + 0.014 * sin(11 * a - 17 * t)
        for station, azimuth, radius, spread, height, lean in peaks:
            dx = (t - station) / radius
            if abs(dx) > 2.8:
                continue
            da = ((a - azimuth + pi) % TAU - pi) / spread
            if abs(da) > 3:
                continue
            base = exp(-0.78 * (dx * dx + da * da))
            apex = exp(-3.4 * ((dx - 0.29 * lean) ** 2 + (da - 0.27 * lean) ** 2))
            fold += height * (0.58 * base + 0.42 * apex)
        return y * (1 + fold), z * (1 + fold)

    return deform


def arm_skin(index, keys):
    # Twist the skin UVs with the two sucker rows. Preserve the tiny distal tip
    # at full mesh resolution where the voxel sculpt relaxes the arm bases.
    rows = []
    for k, (x, y, z, r, h) in enumerate(keys):
        t = k / 80
        tangent = (
            V(keys[min(k + 1, 80)][:3]) - V(keys[max(0, k - 1)][:3])
        ).normalized()
        across = UP.cross(tangent).normalized()
        up = tangent.cross(across)
        row = []
        for j in range(33):
            angle = TAU * j / 32 + wrist_roll(index, t)
            # Undulating aboral tissue remains clear of the sucker-bearing face.
            dorsal = max(0, sin(TAU * j / 32))
            swell = (
                (
                    0.07 * sin(28 * t + index + 0.8 * cos(3 * angle))
                    + 0.026 * sin(61 * t - 4 * angle)
                )
                * (1 - t)
                * dorsal
            )
            row.append(
                V((x, y, z))
                + (1 + swell) * (across * r * cos(angle) + up * h * sin(angle))
            )
        rows.append(row)
    for mat, start, end in [("Arm rings", 0, 65), ("Arm tip rings", 63, 80)]:
        patch(
            "arms",
            mat,
            rows[start : end + 1],
            [[(k / 80, j / 32) for j in range(33)] for k in range(start, end + 1)],
            True,
        )
        for k in [start, end]:
            ring = rows[k][:-1]
            cap = [(32, j, (j + 1) % 32) for j in range(32)]
            batches["arms", mat].add(
                ring + [V(keys[k][:3])],
                [(k / 80, j / 32) for j in range(32)] + [(k / 80, 0.5)],
                cap if k == end else [f[::-1] for f in cap],
            )


def arms():
    paths = [arm_path(i) for i in range(8)]
    for i, keys in enumerate(paths):
        arm_skin(i, keys)
        inner = [(x, y, z, r * 0.86, h * 0.87) for x, y, z, r, h in keys]
        sweep("arm_pull", "Muscle", inner, 84, 18)
        for side in [-1, 1]:
            bundle = [
                (x, y + side * r * 0.39, z + h * 0.56, r * 0.24, h * 0.18)
                for x, y, z, r, h in keys[3:]
            ]
            sweep("arm_pull", "Tendon", bundle, 64, 8)
        strand(
            "arm_nerves",
            "Nerve",
            [p[:3] for p in keys],
            [p[3] * 0.25 for p in keys],
            72,
            12,
        )
        for k in range(7, 76, 2):
            x, y, z, r, h = keys[k]
            t = k / 80
            tangent = (V(keys[k + 1][:3]) - V(keys[k - 1][:3])).normalized()
            side = UP.cross(tangent).normalized()
            up = tangent.cross(side).normalized()
            roll = wrist_roll(i, t)
            for sign in (-1, 1):
                a = roll + sign * 0.48
                n = (side * sin(a) - up * cos(a)).normalized()
                c = (
                    V((x, y, z))
                    + side * (r * sin(a))
                    - up * (h * cos(a))
                    + tangent * (0.012 * sign)
                )
                across = n.cross(tangent).normalized()
                hollow(
                    "cups",
                    "Sucker lip",
                    c + n * r * 0.115,
                    n,
                    tangent,
                    across,
                    r * (0.42 + 0.10 * t),
                    r * 0.33,
                )
                if k % 6 == 1:
                    strand(
                        "cup_nerves",
                        "Nerve",
                        [(x, y, z), V((x, y, z)).lerp(c, 0.74), c - n * 0.025],
                        [0.014, 0.012, 0.007],
                        6,
                        7,
                    )
    # Elastic web: scalloped midpoints recede between the more muscular arm bases.
    for i, first in enumerate(paths):
        second = paths[(i + 1) % 8]
        margins = []
        for face in (-1, 1):
            rows = []
            for k in range(21):
                t = k / 20
                row = []
                for j in range(21):
                    v = j / 20
                    reach = t * (0.38 - 0.17 * sin(pi * v))
                    a = V(spline(first, reach)[:3])
                    b = V(spline(second, reach)[:3])
                    p = a.lerp(b, v)
                    p.z += (
                        face * (0.145 * (1 - t) + 0.065 * t) - 0.035 * sin(pi * v) * t
                    )
                    row.append(p)
                rows.append(row)
            margins.append(rows[-1])
            patch(
                "web",
                "Web skin",
                rows,
                [[(k / 20, j / 20) for j in range(21)] for k in range(21)],
                face < 0,
            )

        patch(
            "web",
            "Web skin",
            margins,
            [[(j / 20, edge) for j in range(21)] for edge in (0, 1)],
            True,
        )


def blend_orbit_paint(head):
    """Project the eye folds into the head's UV space before the skin union.

    A papilla or lid then inherits the pigment directly beneath it, even where
    the remesher changes which original patch owns a face.
    """
    hood = batches.pop(("head", "Eye hood"))
    outer = batches["head", "Head rings"]
    profile = [spline(head, i / 768) for i in range(769)]
    xs = [row[0] for row in profile]
    projected = []
    for x, y, z in hood.verts:
        k = min(768, max(1, bisect_left(xs, x)))
        t = (k - 1 + (x - xs[k - 1]) / (xs[k] - xs[k - 1])) / 768
        _, cy, cz, w, h = spline(head, t)
        angle = atan2((z - cz) / h, (y - cy) / w) / TAU
        projected.append((t, angle % 1))
    for face in hood.faces:
        coords = [projected[i] for i in face]
        ref = coords[0][1]
        outer.add(
            [hood.verts[i] for i in face],
            [(u, v - round(v - ref)) for u, v in coords],
            [tuple(range(len(face)))],
        )


def build():
    for label, filename in [
        ("Mantle rings", "ringed-mantle"),
        ("Head rings", "ringed-head"),
        ("Arm rings", "ringed-arm"),
        ("Arm tip rings", "ringed-arm"),
    ]:
        pigment(label, "c7974e", 0.36, filename, filename + "-normal", 0.80)
    pigment("Web skin", "c29656", 0.40, "ochre", "ringed-head-normal", 0.70)
    pigment("Sucker well", "c49e82", 0.42, relief="pores.png", strength=0.10)
    pigment("Sucker lip", "efcfaa", 0.33, relief="pores.png", strength=0.13)
    pigment("Octopus eye", "997a41", 0.23, "octopus-iris")
    pigment(
        "Funnel",
        "b79b76",
        0.40,
        "funnel-skin",
        relief="ringed-head-normal",
        strength=0.25,
    )
    pigment("Funnel lining", "9f8374", 0.39, relief="pores.png", strength=0.16)
    pigment("Beak horn", "493729", 0.35)
    mantle = [
        (-0.40, 0, 0.87, 0.08, 0.09),
        (-0.26, 0, 0.94, 0.43, 0.40),
        (0.02, 0.01, 1.02, 0.53, 0.49),
        (0.39, 0.03, 1.14, 0.64, 0.56),
        (0.85, 0.07, 1.20, 0.67, 0.61),
        (1.27, 0.12, 1.20, 0.60, 0.56),
        (1.57, 0.15, 1.16, 0.45, 0.43),
        (1.80, 0.16, 1.09, 0.24, 0.23),
        (1.88, 0.17, 1.05, 0.012, 0.012),
    ]

    loft("hood", "Mantle rings", mantle, 200, 144, papilla_field(731, 112, 0.34))
    loft(
        "hood_pull",
        "Muscle",
        [(x, y, z, w * 0.93, h * 0.92) for x, y, z, w, h in mantle],
    )
    head = [
        (-1.24, 0, 0.53, 0.045, 0.025),
        (-1.12, 0, 0.65, 0.36, 0.24),
        (-0.88, 0, 0.75, 0.48, 0.34),
        (-0.66, 0, 0.86, 0.56, 0.39),
        (-0.45, 0, 0.92, 0.54, 0.37),
        (-0.22, 0, 0.94, 0.34, 0.27),
        (-0.06, 0, 0.94, 0.035, 0.04),
    ]
    loft("head", "Head rings", head, 124, 96, papilla_field(356, 47, 0.21))
    for s in (-1, 1):
        c = V((-0.64, s * 0.474, 1.047))
        n = V((-0.22, s * 0.92, 0.32)).normalized()
        oval("head", "Eye hood", c, (0.258, 0.163, 0.199))
        for dx, size in ((-0.048, 0.084), (0.04, 0.054)):
            base = c + V((dx, s * 0.018, 0.132))
            strand(
                "head",
                "Eye hood",
                [
                    base,
                    base + V((0.009, s * 0.019, size * 0.65)),
                    base + V((0.019, s * 0.014, size * 1.52)),
                    base + V((0.025, s * 0.01, size * 1.98)),
                ],
                [size * 0.94, size * 0.69, size * 0.30, 0.004],
                18,
                16,
            )
        center = c + n * 0.135
        a, b, n = lens("eyes", "Octopus eye", center, n, 0.146, 0.088, 0.045)
        rim("head", "Eye hood", center - n * 0.004, a, b, 0.150, 0.095, 0.023)
        # A muscular supraocular fold overhangs the narrow horizontal iris.
        arc = [
            center
            + a * (0.153 * cos(pi * j / 16))
            + b * (0.095 * sin(pi * j / 16))
            + n * 0.002
            for j in range(17)
        ]
        strand(
            "head",
            "Eye hood",
            arc,
            [0.013 + 0.021 * sin(pi * j / 16) for j in range(17)],
            32,
            13,
        )
    blend_orbit_paint(head)
    arms()
    p = V((-0.49, -0.39, 0.63))
    axis = V((-0.69, -0.62, -0.17)).normalized()
    a = UP.cross(axis).normalized()
    b = axis.cross(a)
    rows = []
    for d, r in [
        (-0.26, 0.165),
        (-0.12, 0.169),
        (0, 0.150),
        (0.12, 0.129),
        (0.21, 0.103),
        (0.249, 0.099),
        (0.254, 0.084),
        (0.202, 0.074),
        (0.096, 0.061),
        (-0.07, 0.049),
    ]:
        row = []
        for j in range(45):
            angle = TAU * j / 44
            flare = max(0, d / 0.25)
            lip = 0.022 * flare * cos(angle + 0.45)
            pleat = 1 + 0.039 * cos(5 * angle + 0.80) * flare
            row.append(
                p
                + axis * (d + lip)
                + r * pleat * (a * 1.08 * cos(angle) + b * 0.89 * sin(angle))
            )
        rows.append(row)
    for k in range(len(rows) - 1):
        patch(
            "funnel",
            "Funnel" if k < 6 else "Funnel lining",
            rows[k : k + 2],
            [[(i / (len(rows) - 1), j / 44) for j in range(45)] for i in (k, k + 1)],
            True,
        )
    strand(
        "jet_pull",
        "Muscle",
        [p - axis * 0.20, p - axis * 0.09, p + axis * 0.03],
        [0.11, 0.10, 0.072],
    )
    for s in (-1, 1):
        sweep(
            "beak",
            "Beak horn",
            [
                (-0.81 + s * 0.09, 0, 0.50, 0.11, 0.10),
                (-0.85 + s * 0.09, 0, 0.39, 0.10, 0.08),
                (-0.89 + s * 0.05, 0, 0.30, 0.07, 0.05),
                (-0.89, 0, 0.27, 0.008, 0.01),
            ],
            18,
            18,
        )
    oval("mouth_pull", "Muscle", (-0.82, 0, 0.50), (0.23, 0.24, 0.19))
    # Brain lobes meet around the food tube and send a stout cord to each arm.
    for s in (-1, 1):
        oval("brain", "Brain", (-0.61, s * 0.081, 0.78), (0.16, 0.115, 0.12))
        oval("eye_lobes", "Brain", (-0.60, s * 0.30, 0.94), (0.16, 0.104, 0.14))
        line(
            "eye_nerves",
            "Nerve",
            [(-0.63, s * 0.11, 0.82), (-0.60, s * 0.29, 0.94), (-0.65, s * 0.47, 1.04)],
            0.049,
        )
        line(
            "arm_nerves",
            "Nerve",
            [(-0.64, s * 0.07, 0.78), (-0.68, s * 0.075, 0.63), HUB],
            0.047,
        )
    oval("body_heart", "Heart", (0.82, 0, 1.20), (0.18, 0.17, 0.17))
    for s in (-1, 1):
        oval("gill_hearts", "Heart", (0.85, s * 0.39, 1.03), (0.118, 0.10, 0.105))
        pts = [
            (0.94, s * 0.38, 1.04),
            (0.66, s * 0.42, 1.02),
            (0.34, s * 0.43, 0.95),
            (0.09, s * 0.35, 0.91),
        ]
        line("gills", "Vein", pts, 0.031)
        for j in range(14):
            t = (j + 0.45) / 15
            x, y, z = spline(pts, t)
            h = 0.048 + 0.13 * sin(pi * t)
            for d in (-1, 1):
                sweep(
                    "gills",
                    "Gill",
                    [
                        (x, y, z, 0.017, 0.016),
                        (x + 0.026, y + s * 0.022, z + d * h * 0.52, 0.029, 0.016),
                        (x + 0.075, y + s * 0.006, z + d * h, 0.015, 0.007),
                        (x + 0.092, y, z + d * h * 1.06, 0.002, 0.002),
                    ],
                    10,
                    8,
                )
        line(
            "blood_tubes",
            "Vein",
            [(0.82, 0, 1.20), (0.80, s * 0.23, 1.19), (0.85, s * 0.39, 1.03)],
            0.038,
        )
    oval("food_gland", "Liver", (0.38, 0.06, 1.22), (0.47, 0.27, 0.30))
    oval("stomach", "Gut", (1.13, 0.07, 1.34), (0.27, 0.20, 0.20))
    line(
        "food_tube",
        "Gut",
        [
            (-0.82, 0, 0.52),
            (-0.63, 0, 0.76),
            (-0.30, 0.04, 0.97),
            (0.20, 0.21, 1.26),
            (0.76, 0.18, 1.38),
            (1.13, 0.07, 1.34),
        ],
        0.047,
    )
