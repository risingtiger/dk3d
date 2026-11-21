"""Ventricular silhouette, ear-shaped atrial appendages and coronary circulation."""

import math
import numpy as np
from geometry import V, TAU, frame, add, rings_faces, sample, line


def build():
    base = V((-0.984, -0.018, 2.001))
    apex = V((-0.747, -0.089, 1.579))
    _, side, short = frame(apex - base)

    def surface(u, a):
        width = np.interp(
            u,
            [0, 0.045, 0.12, 0.23, 0.37, 0.52, 0.71, 0.85, 0.95, 1],
            [0.10, 0.63, 0.89, 1, 1.01, 0.93, 0.72, 0.50, 0.27, 0.014],
        )
        groove = 1 - 0.06 * math.exp(-((math.sin(a - 0.39 - 1.17 * u) / 0.15) ** 2))
        right = 1 + 0.14 * math.sin(a + 0.57) * (1 - u)
        center = base.lerp(apex, u) + short * (0.039 * math.sin(math.pi * u))
        return center + float(width * groove) * (
            side * (0.156 * math.cos(a)) + short * (0.180 * right * math.sin(a))
        )

    vs = []
    cs = []
    n = 116
    m = 65
    for i in range(m + 1):
        u = i / m
        for j in range(n):
            a = TAU * j / n
            p = surface(u, a)
            vs.append(p)
            ribbon = math.cos(29 * a + 9 * math.sin(4 * u + a) + 14 * u)
            cs.append(
                np.clip(
                    np.array([149, 51, 65])
                    + ribbon * np.array([4, 3, 2])
                    + 10 * math.sin(math.pi * u),
                    0,
                    255,
                )
            )
    add("heart", "Organ capsule", vs, rings_faces(m + 1, n), cs)
    # Wrinkled auricles drape over the base of the great vessels.
    for s in (-1, 1):
        center = V((-0.992, s * 0.090, 1.986))
        vs = []
        cs = []
        n = 64
        for i in range(27):
            u = i / 26
            r = 0.012 + math.sin(math.pi * u) ** 0.73
            for j in range(n):
                a = TAU * j / n
                fold = 0.007 * math.sin(4 * a + u * 7) * r
                vs.append(
                    center
                    + V(
                        (
                            0.113 * (u - 0.43),
                            s * (0.054 * r * math.cos(a) + 0.021 * math.sin(u * 3)),
                            0.063 * r * math.sin(a) - 0.070 * u + fold,
                        )
                    )
                )
                cs.append(np.array([139, 60, 72]) + 9 * math.cos(4 * a + 7 * u))
        add("heart", "Organ capsule", vs, rings_faces(27, n), cs)

    def vessel(mat, points, radii):
        line("heart", mat, points, radii, 4, 9)

    # Paired coronary arteries travel around the AV groove before descending.
    for s in (-1, 1):
        ang = np.linspace(0.31, math.pi + 0.10, 22) * s
        groove = [surface(0.205 + 0.03 * math.cos(a), a) for a in ang]
        vessel("Coronary fat", groove, [0.0095 - 0.0033 * i / 21 for i in range(22)])
        vessel(
            "Coronary artery",
            [p + V((0, 0.004 * math.cos(a), 0.003)) for p, a in zip(groove, ang)],
            [0.0058 - 0.0015 * i / 21 for i in range(22)],
        )
    for a0, max_u in [(2.63, 0.92), (0.20, 0.77), (4.76, 0.67)]:

        def th(u):
            return a0 + 0.88 * u + 0.17 * math.sin(5 * u)

        ulist = np.linspace(0.2, max_u, 18)
        for mat, off, r in [
            ("Coronary fat", 0, 0.0080),
            ("Coronary vein", 0.053, 0.0040),
            ("Coronary artery", -0.025, 0.0049),
        ]:
            vessel(
                mat,
                [surface(u, th(u) + off) for u in ulist],
                [r * (1 - 0.80 * i / 17) for i in range(18)],
            )
        for j in range(6):
            u = 0.24 + (max_u - 0.32) * j / 6
            sign = (-1) ** j
            pts = [surface(u + k * 0.029, th(u) + sign * 0.10 * k) for k in range(5)]
            vessel("Coronary artery", pts, [0.0033, 0.0028, 0.002, 0.0014, 0.0007])
            vessel(
                "Coronary vein",
                [
                    surface(u + 0.039 * k, th(u) + sign * (0.17 + 0.13 * k))
                    for k in range(1, 4)
                ],
                [0.0018, 0.0013, 0.0005],
            )

    def root(mat, points, r):
        # Cut ends have a genuine lumen and a visible wall when isolated and rotated.
        data = sample(points, 4)
        verts = []
        faces = []
        n = 36
        for layer in (1, 0.70):
            for i, p in enumerate(data):
                _, s, b = frame(data[min(i + 1, len(data) - 1)] - data[max(i - 1, 0)])
                for j in range(n):
                    a = TAU * j / n
                    verts.append(V(p) + layer * r * (s * math.cos(a) + b * math.sin(a)))
        ring = len(data) * n
        for i in range(len(data) - 1):
            for j in range(n):
                k = i * n + j
                q = i * n + (j + 1) % n
                faces.extend(
                    [
                        (k, q, q + n, k + n),
                        (k + ring, k + ring + n, q + ring + n, q + ring),
                    ]
                )
        for j in range(n):
            k = ring - n + j
            q = ring - n + (j + 1) % n
            faces.append((k, q, q + ring, k + ring))
        add("heart", mat, verts, faces)

    root(
        "Arterial red",
        [(-0.959, -0.013, 1.958), (-1.004, -0.026, 2.030), (-1.045, -0.034, 2.081)],
        0.046,
    )
    root(
        "Pulmonary blue",
        [(-0.954, -0.066, 1.953), (-0.994, -0.085, 2.004), (-1.027, -0.079, 2.049)],
        0.038,
    )
    root(
        "Venous teal",
        [(-0.97, 0.049, 1.958), (-0.982, 0.075, 2.024), (-0.966, 0.085, 2.061)],
        0.039,
    )
