"""Outer contours and the small features of a cheetah in extended suspension."""

import math
import random
import numpy as np
from geometry import TAU, V, add, frame, line, ovoid, rings_faces, sample, sweep
from form import LEGS, TAIL, TRUNK, head_turn, smoothstep


def build_fur():
    verts = []
    stations = sample(TRUNK, 5)
    n = 72
    for x, low, high, width in stations:
        for j in range(n):
            a = TAU * j / n
            y = width * math.cos(a) * (1 - 0.075 * math.sin(a))
            z = (low + high) / 2 + (high - low) * math.sin(a) / 2
            verts.append(head_turn((x, y, z)))
    add("coat", "Pelage", verts, rings_faces(len(stations), n))
    sweep("coat", "Pelage", [(*p[:3], p[3], p[3] * 0.96) for p in TAIL], 7, 32)
    for name, leg in LEGS.items():
        fore = name.startswith("fore")
        s = -1 if name.endswith("near") else 1
        a, b, c, d, e = map(V, leg)
        if fore:
            scap = V((-1.00, 0.22 * s, 2.52))
            seq = [
                (scap, 0.07, 0.09),
                (scap.lerp(a, 0.38), 0.167, 0.234),
                (a, 0.182, 0.225),
                (a.lerp(b, 0.47), 0.15, 0.187),
                (b, 0.107, 0.133),
                (b.lerp(c, 0.23), 0.10, 0.119),
                (b.lerp(c, 0.67), 0.067, 0.077),
                (c, 0.060, 0.069),
                (c.lerp(d, 0.50), 0.052, 0.055),
                (d, 0.062, 0.064),
            ]
        else:
            hip = V((1.25, 0.20 * s, 2.47))
            seq = [
                (hip, 0.10, 0.135),
                (hip.lerp(a, 0.50), 0.19, 0.307),
                (a, 0.197, 0.325),
                (a.lerp(b, 0.50), 0.177, 0.265),
                (b, 0.125, 0.155),
                (b.lerp(c, 0.30), 0.135, 0.154),
                (b.lerp(c, 0.65), 0.078, 0.093),
                (c, 0.066, 0.093),
                (c.lerp(d, 0.42), 0.055, 0.066),
                (d, 0.062, 0.067),
            ]
        seq.extend(
            [
                (d.lerp(e, 0.45), 0.088, 0.070),
                (d.lerp(e, 0.80), 0.079, 0.051),
                (e, 0.025, 0.02),
            ]
        )
        sweep("coat", "Pelage", [(*p, w, h) for p, w, h in seq], 6, 36)
        direction = (e - d).normalized()
        _, side, sole = frame(direction)
        for i in range(4):
            offset = (i - 1.5) * 0.050
            toe = e + side * offset + direction * (0.015 - 0.019 * abs(i - 1.5))
            ovoid("coat", "Pelage", toe, (0.090, 0.037, 0.048), direction)
            # A separate pad below each toe, plus the lobed central pad.
            ovoid(
                "pads",
                "Graphite leather",
                toe + sole * 0.037,
                (0.050, 0.025, 0.018),
                direction,
                res=20,
            )
            tip = toe + direction * 0.072
            line(
                "claws",
                "Claw horn",
                [
                    tip,
                    tip + direction * 0.026 + sole * 0.006,
                    tip + direction * 0.044 + sole * 0.025,
                ],
                [0.014, 0.010, 0.001],
                4,
                10,
            )
        ovoid(
            "pads",
            "Graphite leather",
            d.lerp(e, 0.60) + sole * 0.057,
            (0.063, 0.063, 0.020),
            direction,
        )
        for offset in (-0.04, 0, 0.04):
            ovoid(
                "pads",
                "Graphite leather",
                d.lerp(e, 0.45) + side * offset + sole * 0.055,
                (0.045, 0.026, 0.019),
                direction,
            )
        if fore:
            p = c.lerp(d, 0.56) + V((0, -s * 0.051, 0))
            line(
                "claws",
                "Claw horn",
                [
                    p,
                    p + direction * 0.029 + V((0, -s * 0.022, 0)),
                    p + direction * 0.060 + sole * 0.010,
                ],
                [0.018, 0.012, 0.001],
            )
    for s in (-1, 1):
        ovoid(
            "coat",
            "Pelage",
            (-2.817, s * 0.130, 2.207),
            (0.153, 0.093, 0.085),
            (-1, s * 0.20, 0.03),
            head_turn,
        )
    ovoid(
        "coat",
        "Pelage",
        (-2.731, 0, 2.122),
        (0.204, 0.147, 0.068),
        (-1, 0, 0.08),
        head_turn,
    )


def local_line(part, mat, pts, r, steps=5, sides=12):
    line(part, mat, [head_turn(p) for p in pts], r, steps, sides)


def face(shell):
    def on_skin(p, lift=0.002):
        hit, normal, _, _ = shell.find_nearest(head_turn(p))
        return hit + normal * lift

    # The broad triangular nasal pad has rolled wings and recessed comma-shaped nares.
    def nasal(u, v):
        naris = math.exp(
            -(((abs(u) - 0.645) / 0.174) ** 2)
            - ((v - 0.09 - 0.24 * (abs(u) - 0.62)) / 0.18) ** 2
        )
        bulge = 0.026 * (1 - u * u) * max(0.08, 1 - v * v) - 0.016 * naris
        taper = 0.64 + 0.36 * (v + 1) / 2
        y = 0.142 * u * taper
        z = (
            2.275
            + 0.052 * v
            + 0.018 * abs(u) ** 1.5
            - 0.006 * math.exp(-((u / 0.22) ** 2))
        )
        x = -2.965 + 0.042 * u * u + 0.020 * v - bulge
        return head_turn((x, y, z)), naris

    vs = []
    cols = []
    fs = []
    n = 80
    m = 30
    for i in range(m + 1):
        r = max(0.0001, i / m)
        for j in range(n):
            a = TAU * j / n
            u = r * math.cos(a)
            v = r * math.sin(a)
            p, naris = nasal(u, v)
            vs.append(p)
            grain = 4 * math.sin(117 * u + math.sin(83 * v)) * math.sin(126 * v)
            cols.append(np.array([63, 51, 51]) * (1 - 0.70 * naris) + grain)
    for i in range(m):
        for j in range(n):
            q = i * n + j
            k = i * n + (j + 1) % n
            fs.append((q, k, k + n, q + n))
    add("nose", "Rhinarium", vs, fs, cols)
    for s in (-1, 1):
        pts = [
            nasal(s * u, v)[0]
            for u, v in [
                (0.46, 0.02),
                (0.57, -0.015),
                (0.70, 0.029),
                (0.80, 0.14),
                (0.82, 0.28),
            ]
        ]
        line("nose", "Nostril velvet", pts, [0.001, 0.005, 0.006, 0.004, 0.001], 3, 8)
    line(
        "nose",
        "Nostril velvet",
        [
            on_skin(p)
            for p in sample(
                [(-2.975, 0, 2.241), (-2.968, 0, 2.222), (-2.945, 0, 2.193)], 4
            )
        ],
        [0.004] * 9,
        1,
        8,
    )
    for s in (-1, 1):
        lip = sample(
            [
                (-2.96, 0.007 * s, 2.197),
                (-2.937, s * 0.098, 2.173),
                (-2.846, s * 0.19, 2.151),
                (-2.75, s * 0.191, 2.143),
                (-2.684, s * 0.167, 2.155),
                (-2.647, s * 0.16, 2.172),
            ],
            5,
        )
        line(
            "muzzle",
            "Lip sepia",
            [on_skin(p, 0.0015) for p in lip],
            [
                0.001 + 0.005 * math.sin(math.pi * i / (len(lip) - 1)) ** 0.5
                for i in range(len(lip))
            ],
            2,
            10,
        )
        # Eyes face partly forward. The almond-shaped aperture sits in a black rim.
        normal = V((-0.49, s * 0.825, 0.27)).normalized()
        horizontal = V((0.86, s * 0.51, 0)).normalized()
        up = horizontal.cross(normal) * s
        up.normalize()
        center = V((-2.602, s * 0.211, 2.389))

        def eye_point(u, v, height):
            return head_turn(center + horizontal * u + up * v + normal * height)

        verts = []
        colors = []
        faces = []
        seg = 88
        for i in range(27):
            r = max(0.0001, i / 26)
            for j in range(seg):
                th = TAU * j / seg
                u, v = r * math.cos(th), r * math.sin(th)
                z = v * (1 - 0.25 * abs(u))
                verts.append(
                    eye_point(0.086 * u, 0.049 * z + 0.008 * u, 0.031 * (1 - r * r))
                )
                dist = math.sqrt((u * 0.086) ** 2 + (z * 0.049) ** 2)
                flick = (math.sin(th * 69 + 1.8 * math.sin(9 * th)) * 0.5 + 0.5) * 19
                if dist < 0.024:
                    col = (12, 17, 16)
                elif dist < 0.041:
                    ray = (
                        8 * math.sin(th * 103 + 0.8 * math.sin(dist * 803))
                        + 0.78 * flick
                    )
                    col = (139 + ray * 1.7, 95 + ray, 38 + ray * 0.50)
                elif dist < 0.048:
                    col = (85 + flick, 79 + flick * 0.7, 41)
                else:
                    col = (41 + 7 * r, 32 + 7 * r, 25 + 7 * r)
                colors.append(col)
        for i in range(26):
            for j in range(seg):
                q = i * seg + j
                k = i * seg + (j + 1) % seg
                faces.append(
                    (q, q + seg, k + seg, k) if s < 0 else (q, k, k + seg, q + seg)
                )
        add("eyes", "Amber iris", verts, faces, colors)
        for upper in (1, -1):
            pts = []
            brow = []
            for i in range(11):
                u = -1 + i / 5
                v = math.sqrt(max(0, 1 - u * u)) * (1 - 0.25 * abs(u))
                pts.append(eye_point(0.087 * u, 0.049 * v * upper + 0.008 * u, 0.002))
                brow.append(eye_point(0.093 * u, 0.065 * v * upper + 0.008 * u, -0.003))
            line(
                "eyes",
                "Kohl",
                pts,
                [0.004] + [0.010 if upper == 1 else 0.006] * 9 + [0.003],
            )
            if upper == 1:
                line("eyes", "Lid fur", brow, [0.001] + [0.004] * 9 + [0.001])
        ovoid(
            "eyes",
            "Eye glint",
            eye_point(-0.015, 0.018, 0.030),
            (0.006, 0.006, 0.005),
            res=12,
            lat=8,
        )
        rng = random.Random(406)
        for row in range(3):
            for j in range(4):
                x = -2.898 + j * 0.032 + row * 0.008
                z = 2.193 + row * 0.017 + j * 0.003
                y = (
                    0.13
                    + 0.092
                    * math.sqrt(
                        max(
                            0.01,
                            1 - ((x + 2.817) / 0.155) ** 2 - ((z - 2.207) / 0.089) ** 2,
                        )
                    )
                ) * s
                p = V((x, y, z))
                ovoid(
                    "muzzle",
                    "Follicle",
                    on_skin(p, 0.0007),
                    (0.005, 0.003, 0.004),
                    res=12,
                    lat=8,
                )
                if (j + row) % 2 == 0:
                    delta = V(
                        (
                            0.054 + 0.057 * rng.random(),
                            s * (0.23 + 0.11 * rng.random()),
                            -0.045 + 0.10 * rng.random(),
                        )
                    )
                    local_line(
                        "whiskers",
                        "Whisker ivory",
                        [
                            p,
                            p + delta * 0.35 + V((-0.020, 0, 0.018)),
                            p + delta * 0.72 + V((-0.017, 0, 0.016)),
                            p + delta,
                        ],
                        [0.0024, 0.0018, 0.0011, 0.00028],
                        6,
                        7,
                    )
        ears(s)


def ears(s):
    # A swept-back pinna is a shallow concave shell with a rolled helix and white ocellus.
    c = V((-2.230, s * 0.197, 2.531))
    w = V((0.93, s * 0.36, -0.05)).normalized()
    h = V((0.28, s * 0.24, 0.94)).normalized()
    normal = w.cross(h) * s
    if normal.x > 0:
        normal = -normal
    # Direct the opening slightly forward and laterally.
    normal = V((-0.51, s * 0.84, 0.17)).normalized()
    w = V((s * normal.y, 0.51 * s, 0)).normalized()
    h = w.cross(normal) * s

    def pt(r, a, front):
        sn, cs = math.sin(a), math.cos(a)
        p = (
            c
            + w * (0.142 * r * cs * (1 - 0.12 * max(0, sn)))
            + h * r * (0.155 * sn + 0.027)
            + V((0.113 * r * sn, s * 0.036 * r * sn, 0))
        )
        ridge = (
            0.017
            * math.exp(-(((r - 0.59 - 0.10 * cs) / 0.10) ** 2))
            * (max(0, cs) * 0.6 + max(0, -sn) * 0.7)
        )
        depth = (
            (0.020 * math.exp(-(((r - 0.86) / 0.103) ** 2)) - 0.025 * (1 - r) + ridge)
            if front
            else (-0.002 - 0.048 * (1 - r * r))
        )
        return head_turn(p + normal * depth)

    n = 68
    m = 20
    for front in (True, False):
        verts = []
        colors = []
        fs = []
        for i in range(m + 1):
            r = max(0.0001, i / m)
            for j in range(n):
                a = TAU * j / n
                u = r * math.cos(a)
                v = r * math.sin(a)
                verts.append(pt(r, a, front))
                grain = (math.sin(a * 49 + r * 27) + math.sin(a * 77 - r * 43)) * 4
                if front:
                    base = (
                        np.array((62, 39, 34)) * (1 - r) + np.array((167, 127, 99)) * r
                    )
                    base += 14 * math.cos(a * 3 + r * 6) * r * (1 - r)
                    if r > 0.79:
                        base = base * (1 - smoothstep(0.79, 0.94, r)) + np.array(
                            (223, 198, 151)
                        ) * smoothstep(0.79, 0.94, r)
                else:
                    pale = float(
                        smoothstep(
                            0.78, 0.50, ((u / 0.74) ** 2 + ((v - 0.08) / 0.43) ** 2)
                        )
                    )
                    base = (
                        np.array((41, 34, 31)) * (1 - pale)
                        + np.array((233, 222, 191)) * pale
                    )
                colors.append(np.clip(base + grain, 0, 255))
        for i in range(m):
            for j in range(n):
                q = i * n + j
                k = i * n + (j + 1) % n
                fs.append(
                    (q, q + n, k + n, k) if front == (s < 0) else (q, k, k + n, q + n)
                )
        add("ears", "Ear velvet", verts, fs, colors)
    rim = []
    outer = []
    for j in range(n):
        a = TAU * j / n
        rim.extend((pt(1, a, True), pt(1, a, False)))
        outer.append((2 * j, 2 * j + 1, 2 * ((j + 1) % n) + 1, 2 * ((j + 1) % n)))
    add("ears", "Lid fur", rim, outer)
    line(
        "ears",
        "Lid fur",
        [pt(1, TAU * j / n, True) for j in range(n + 1)],
        0.006,
        1,
        10,
    )
    rng = random.Random(82 + s)
    for i in range(150):
        a = rng.uniform(-1.6, 3.8)
        r = rng.uniform(0.67, 0.99)
        tip = r - rng.uniform(0.05, 0.21)
        line(
            "ears",
            "Lid fur" if i % 4 else "Ivory fur",
            [
                pt(r, a, True),
                pt((r + tip) * 0.5, a + 0.026, True),
                pt(tip, a + 0.075, True),
            ],
            [0.0016, 0.001, 0.0002],
            2,
            5,
        )
