"""Superficial muscle sheets and asymmetric lobes of the felid lungs."""

import numpy as np
import math
from geometry import TAU, V, add, line, sample
from anatomy import body_surface, mlong
from form import head_turn, profile


def sheet(part, s, top, bottom, left, right, seed, color):
    # A musculoaponeurotic fan, traveling diagonally between its margins.
    cols = []
    verts = []
    faces = []
    nu = 76
    nv = 36
    for i in range(nu + 1):
        u = i / nu
        for j in range(nv + 1):
            v = j / nv
            start = left[0] + (left[1] - left[0]) * v
            stop = right[0] + (right[1] - right[0]) * v
            x = (
                start
                + (stop - start) * u
                + 0.040 * math.sin(math.pi * u) * math.sin(math.pi * v)
            )
            lo = bottom[0] + (bottom[1] - bottom[0]) * u
            hi = top[0] + (top[1] - top[0]) * u
            angle = hi + (lo - hi) * v + 0.04 * math.sin(math.pi * u)
            fiber = (
                0.5
                + 0.5
                * math.cos(
                    TAU
                    * (
                        u * 40
                        + 0.19 * math.sin(v * 3 + u * 8)
                        + 0.15 * math.sin(9 * u)
                        + v * 0.85
                        + seed * 0.17
                    )
                )
            ) ** 6
            body = math.sin(math.pi * u) ** 0.5 * math.sin(math.pi * v) ** 0.50
            aponeurosis = v**5 * 0.44 + abs(u * 2 - 1) ** 7 * 0.17
            verts.append(
                body_surface(x, angle, s, 0.070 - 0.034 * body - 0.004 * fiber)
            )
            cols.append(
                np.clip(
                    np.array(color)
                    + fiber * np.array([19, 22, 17])
                    + aponeurosis * np.array([76, 112, 91]),
                    0,
                    255,
                )
            )
    for i in range(nu):
        for j in range(nv):
            k = i * (nv + 1) + j
            f = (k, k + nv + 1, k + nv + 2, k + 1)
            faces.append(f if s > 0 else tuple(reversed(f)))
    # Rim and inner face support inspection from the deep surface.
    offset = len(verts)
    verts += [p - V((0, s * 0.014, 0)) for p in verts]
    cols += list(cols)
    faces += [tuple(offset + k for k in reversed(f)) for f in faces]
    edges = (
        list(range(nv + 1))
        + [i * (nv + 1) + nv for i in range(1, nu + 1)]
        + [nu * (nv + 1) + j for j in range(nv - 1, -1, -1)]
        + [i * (nv + 1) for i in range(nu - 1, 0, -1)]
    )
    for i, k in enumerate(edges):
        j = edges[(i + 1) % len(edges)]
        faces.append((k, j, j + offset, k + offset))
    add(part, "Fascicles", verts, faces, cols)


def sheets():
    for s in (-1, 1):
        for j in range(3):
            mlong(
                "temporalis",
                [
                    head_turn(p)
                    for p in [
                        (-2.21, s * 0.072, 2.5 + j * 0.008),
                        (-2.30, s * (0.123 + j * 0.017), 2.525 - j * 0.012),
                        (-2.432, s * (0.138 + j * 0.016), 2.49 - j * 0.018),
                        (-2.448, s * 0.164, 2.344),
                    ]
                ],
                0.036,
                0.048,
                2 + j,
            )
        for j in range(12):
            x = -1.47 + j * 0.122
            lo, hi, w = profile(x + 0.1)
            mlong(
                "intercostal_muscles",
                [
                    (x + 0.015, s * w * 0.50, 2.397),
                    (x + 0.104, s * w * 0.82, 2.257),
                    (x + 0.170, s * w * 0.84, 2.03),
                    (x + 0.225, s * w * 0.61, lo + 0.19),
                ],
                0.021,
                0.052,
                1 + j % 3,
            )
        sheet(
            "latissimus",
            s,
            (0.87, 1.10),
            (-0.52, 0.34),
            (-1.21, -1.44),
            (0.64, -0.26),
            4,
            (155, 61, 55),
        )
        sheet(
            "obliques",
            s,
            (0.44, 0.85),
            (-0.96, -0.89),
            (-0.52, -0.87),
            (1.24, 0.93),
            6,
            (181, 72, 59),
        )
        sheet(
            "rectus",
            s,
            (-0.86, -0.91),
            (-1.58, -1.56),
            (-1.16, -1.15),
            (1.00, 1.14),
            1,
            (166, 69, 62),
        )


# Each sagittal outline follows the pleural border and the slope of a fissure.
cranial = [
    (-1.495, 2.207),
    (-1.465, 2.27),
    (-1.330, 2.302),
    (-1.09, 2.307),
    (-0.958, 2.285),
    (-1.049, 2.178),
    (-1.19, 2.012),
    (-1.30, 1.879),
    (-1.376, 1.916),
    (-1.45, 2.058),
]
middle = [
    (-1.259, 1.874),
    (-1.168, 2.016),
    (-0.996, 2.198),
    (-0.894, 2.279),
    (-0.716, 2.278),
    (-0.755, 2.145),
    (-0.865, 1.912),
    (-0.934, 1.720),
    (-1.015, 1.750),
    (-1.095, 1.823),
]
caudal = [
    (-0.893, 1.688),
    (-0.825, 1.879),
    (-0.705, 2.141),
    (-0.655, 2.28),
    (-0.442, 2.298),
    (-0.221, 2.286),
    (-0.084, 2.235),
    (-0.113, 2.089),
    (-0.191, 1.941),
    (-0.279, 1.799),
    (-0.389, 1.641),
    (-0.526, 1.538),
    (-0.722, 1.546),
    (-0.843, 1.590),
]


def pulmonary_lobe(part, outline, s, base, hi):
    p = np.array(outline)
    loop = sample(np.concatenate((p[-1:], p, p[:2])), 7)[7 : 7 * (len(p) + 1)]
    mid = np.mean(p, axis=0)
    n = len(loop)
    m = 32
    verts = []
    faces = []
    for side in (1, -1):
        begin = len(verts)
        for i in range(m + 1):
            r = max(0.0001, i / m)
            for j, (ex, ez) in enumerate(loop):
                angle = j * TAU / n
                x, z = mid + (np.array((ex, ez)) - mid) * r
                # The medial wall flattens against the mediastinum and the heart.
                notch = 0.052 * math.exp(
                    -(((x + 0.89) / 0.24) ** 2) - ((z - 1.85) / 0.18) ** 2
                )
                line_y = base + 0.012 * math.sin(angle)
                y = s * (
                    line_y + side * hi * math.sqrt(max(0, 1 - r * r)) ** 0.85 + notch
                )
                verts.append((x, y, z))

        for i in range(m):
            for j in range(n):
                q = begin + i * n + j
                k = begin + i * n + (j + 1) % n
                faces.append(
                    (q, q + n, k + n, k) if side * s > 0 else (q, k, k + n, q + n)
                )
    add(part, "Lung parenchyma", verts, faces)
    # Segmental bronchi fan from the hilum into each lobe.
    center = V((mid[0], s * base, mid[1]))
    inlet = V((-1.12, s * 0.082, 2.109))
    stem = inlet.lerp(center, 0.63) + V((-0.014, -s * 0.018, 0.024))
    line(
        part,
        "Bronchial cream",
        [inlet, stem, center],
        [0.019, 0.013, 0.009],
        4,
        12,
    )
    for j in (0, 2, 4, 6, 8):
        ex, ez = p[j % len(p)]
        tip = V((ex, s * (base + 0.021), ez))
        origin = stem.lerp(center, 0.30 + 0.07 * j)
        start = origin.lerp(tip, 0.28) + V((0.012, s * 0.006, 0.012))
        node = origin.lerp(tip, 0.56) + V((0.008, s * 0.012, 0.008))
        line(
            part,
            "Bronchial cream",
            [origin, start, node, origin.lerp(tip, 0.83)],
            [0.008, 0.005, 0.003, 0.0013],
            4,
            8,
        )
        line(
            part,
            "Bronchial cream",
            [
                node,
                node.lerp(tip, 0.2) + V((0, -s * 0.03, 0.009)),
                node.lerp(tip, 0.40) + V((0.016, -s * 0.040, 0.020)),
            ],
            [0.005, 0.003, 0.0015],
            3,
            7,
        )
