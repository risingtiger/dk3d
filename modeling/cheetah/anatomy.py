"""An illustrative felid anatomy fitted to the same running landmarks as the coat."""

import math

import numpy as np
from form import LEGS, TAIL, head_turn, profile, smoothstep
from geometry import TAU, V, add, frame, line, ovoid, rings_faces, sample, sweep


def path(part, mat, pts, r, **kw):
    line(part, mat, pts, r, **kw)


def bone(part, a, b, r):
    a, b = V(a), V(b)
    t = (b - a).normalized()
    vals = [
        (0, 0.68),
        (0.045, 1.2),
        (0.105, 1.03),
        (0.21, 0.72),
        (0.47, 0.57),
        (0.72, 0.60),
        (0.86, 0.82),
        (0.95, 1.11),
        (1, 0.73),
    ]
    sweep(
        part,
        "Bone ivory",
        [(*a.lerp(b, k), r * w, r * w * 0.90) for k, w in vals],
        3,
        18,
    )
    for p in (a.lerp(b, 0.045), a.lerp(b, 0.95)):
        ovoid(
            part, "Joint enamel", p, (r * 0.56, r * 1.07, r * 0.83), t, res=18, lat=10
        )


def spine_points():
    neck = [
        (-2.27, 0, 2.40),
        (-2.18, 0, 2.385),
        (-2.08, 0, 2.372),
        (-1.98, 0, 2.359),
        (-1.88, 0, 2.351),
        (-1.77, 0, 2.355),
        (-1.66, 0, 2.37),
    ]
    thor = [
        (-1.53 + i * 0.122, 0, 2.387 + 0.040 * math.sin(math.pi * i / 12))
        for i in range(13)
    ]
    lumbar = [
        (0.075 + i * 0.157, 0, 2.43 + 0.022 * math.sin(i * 0.50)) for i in range(7)
    ]
    sacral = [(1.16 + i * 0.105, 0, 2.417 - i * 0.018) for i in range(3)]
    return [V(head_turn(p)) for p in neck + thor + lumbar + sacral]


def cage():
    spine = spine_points()
    for i, p in enumerate(spine):
        t = (spine[min(i + 1, len(spine) - 1)] - spine[max(i - 1, 0)]).normalized()
        r = 0.052 if i < 7 else 0.065
        ovoid(
            "vertebrae",
            "Bone ivory",
            p,
            (0.072 if i < 20 else 0.083, r, r * 0.85),
            t,
            res=20,
            lat=10,
        )
        ovoid(
            "discs",
            "Disc cartilage",
            p + t * 0.062,
            (0.016, r * 0.91, r * 0.8),
            t,
            res=18,
            lat=8,
        )
        for s in (-1, 1):
            path(
                "vertebrae",
                "Bone ivory",
                [
                    p + V((0, s * 0.04, 0.012)),
                    p + V((-0.016, s * 0.056, 0.064)),
                    p + V((0.008, 0, 0.087)),
                ],
                [0.023, 0.018, 0.014],
            )
            path(
                "vertebrae",
                "Bone ivory",
                [
                    p,
                    p + V((0.012, s * 0.077, 0.007)),
                    p + V((0.026, s * (0.095 if i < 20 else 0.137), 0.012)),
                ],
                [0.031, 0.022, 0.011],
            )
        path(
            "vertebrae",
            "Bone ivory",
            [
                p + V((0.005, 0, 0.064)),
                p + V((0.034, 0, 0.104)),
                p + V((0.058, 0, 0.139 if 7 <= i < 16 else 0.114)),
            ],
            [0.024, 0.020, 0.009],
        )
    tail = sample(TAIL, 7)
    dist = np.r_[0, np.cumsum(np.linalg.norm(np.diff(tail[:, :3], axis=0), axis=1))]
    for i, u in enumerate(np.linspace(0, dist[-1] - 0.065, 28)):

        def at(d):
            return V(tuple(np.interp(d, dist, tail[:, k]) for k in range(3)))

        p, q = at(u), at(u + 0.095)
        bone("caudals", p, q, 0.041 * (1 - u / dist[-1]) + 0.009)
    stern = []
    for i in range(13):
        p = spine[7 + i]
        x = p.x
        xend = x + 0.22 + 0.13 * (i / 12)
        low, high, w = profile(x + 0.10)
        bottom = low + 0.077
        for s in (-1, 1):
            pts = [
                p + V((0, s * 0.045, 0.018)),
                (x + 0.015, s * w * 0.51, p.z + 0.006),
                (x + 0.09, s * w * 0.86, p.z - 0.13),
                (x + 0.17, s * w * 0.91, (p.z + bottom) / 2),
                (xend, s * w * 0.69, bottom + 0.12),
                (xend - 0.022, s * w * 0.34, bottom + 0.045),
            ]
            if i >= 9:
                pts = pts[:-1]
            if i == 12:
                pts = pts[:-1]
            path(
                "ribs",
                "Bone ivory",
                pts,
                [0.023, 0.025, 0.021, 0.017, 0.015, 0.012][: len(pts)],
                steps=6,
                sides=12,
            )
            if i < 9:
                end = (xend - 0.063, s * 0.025, bottom + 0.023)
                path(
                    "costal_cartilage",
                    "Hyaline aqua",
                    [pts[-1], (xend - 0.04, s * w * 0.19, bottom + 0.019), end],
                    [0.013, 0.012, 0.012],
                )
                if s == 1:
                    stern.append(V((end[0], 0, end[2])))
    for a, b in zip(stern, stern[1:]):
        bone("sternum", a, b, 0.031)
    for s in (-1, 1):
        # Scapular blade with a tapering neck and raised spine.
        poly = [
            (-1.43, s * 0.258, 2.015),
            (-1.43, s * 0.24, 2.20),
            (-1.15, s * 0.208, 2.53),
            (-0.933, s * 0.196, 2.536),
            (-0.913, s * 0.222, 2.42),
            (-1.07, s * 0.277, 2.211),
            (-1.34, s * 0.284, 2.012),
        ]
        plate("scapulae", poly, 0.020)
        path(
            "scapulae",
            "Bone ivory",
            [
                (-1.37, s * 0.29, 2.06),
                (-1.19, s * 0.29, 2.28),
                (-0.98, s * 0.233, 2.49),
            ],
            [0.033, 0.022, 0.012],
        )
        # Ilium, ischium and pubis surround an actual obturator opening.
        poly = [
            (0.84, s * 0.151, 2.46),
            (0.89, s * 0.224, 2.52),
            (1.06, s * 0.274, 2.50),
            (1.24, s * 0.27, 2.27),
            (1.22, s * 0.22, 2.15),
            (1.09, s * 0.18, 2.25),
        ]
        plate("pelvis", poly, 0.026)
        p = V((1.18, s * 0.24, 2.18))
        path(
            "pelvis",
            "Bone ivory",
            [
                p,
                (1.38, s * 0.23, 2.10),
                (1.57, s * 0.174, 2.07),
                (1.51, s * 0.12, 1.995),
                (1.35, s * 0.087, 1.99),
                (1.20, s * 0.145, 2.04),
                p,
            ],
            [0.050, 0.028, 0.034, 0.027, 0.025, 0.022, 0.041],
        )
        path(
            "pelvis",
            "Bone ivory",
            [(1.30, s * 0.10, 2.005), (1.30, s * 0.045, 1.99), (1.30, 0, 1.99)],
            0.021,
        )
    for name, leg in LEGS.items():
        a, b, c, d, e = map(V, leg)
        fore = name.startswith("fore")
        bone("humeri" if fore else "femora", a, b, 0.062 if fore else 0.075)
        bone("radii" if fore else "tibiae", b, c, 0.044 if fore else 0.047)
        off = V((0.024, 0.023 if a.y > 0 else -0.023, 0.016))
        bone(
            "ulnae" if fore else "fibulae",
            b + off * 1.4,
            c + off * 0.67,
            0.029 if fore else 0.018,
        )
        if not fore:
            ovoid(
                "patellae",
                "Joint enamel",
                b + V((-0.078, 0, 0.01)),
                (0.038, 0.047, 0.061),
                res=20,
            )
        for i in range(5):
            ovoid(
                "wrist_ankle",
                "Bone ivory",
                c
                + V(
                    (
                        (i % 2) * 0.032 - 0.015,
                        ((i % 3) - 1) * 0.033,
                        (i // 2) * 0.017 - 0.015,
                    )
                ),
                (0.034, 0.025, 0.029),
                res=16,
                lat=10,
            )
        t = (e - d).normalized()
        _, side, sole = frame(t)
        for i in range(4):
            off = side * ((i - 1.5) * 0.042)
            base = d + off
            tip = e + off
            bone("metapodials", c + off * 0.57, base, 0.015)
            for u, v, r in [(0, 0.43, 0.016), (0.43, 0.78, 0.014), (0.78, 1.12, 0.012)]:
                bone("phalanges", base.lerp(tip, u), base.lerp(tip, v), r)


def plate(part, points, thick):
    p = [V(v) for v in points]
    n = len(p)
    mid = sum(p, V()) / n
    verts = (
        p
        + [v + V((0, thick * (1 if v.y > 0 else -1), 0)) for v in p]
        + [mid, mid + V((0, thick * (1 if mid.y > 0 else -1), 0))]
    )
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.extend([(2 * n, j, i), (2 * n + 1, i + n, j + n), (i, j, j + n, i + n)])
    add(part, "Bone ivory", verts, faces)


def skull():
    def cranial_point(p):
        x, y, z = p
        tuck = float(smoothstep(-2.53, -2.91, x))
        return head_turn((x + 0.175 * tuck, y * (1 - 0.20 * tuck), z + 0.011 * tuck))

    def tube(part, pts, r, mat="Bone ivory"):
        path(part, mat, [cranial_point(p) for p in pts], r)

    ovoid(
        "cranium",
        "Bone ivory",
        (-2.35, 0, 2.395),
        (0.192, 0.19, 0.149),
        warp=cranial_point,
        res=36,
    )
    for s in (-1, 1):
        # Zygomatic arch and orbital rim frame a hollow orbit.
        tube(
            "cranium",
            [
                (-2.27, s * 0.131, 2.42),
                (-2.35, s * 0.21, 2.348),
                (-2.47, s * 0.231, 2.321),
                (-2.59, s * 0.203, 2.324),
                (-2.67, s * 0.154, 2.35),
            ],
            [0.043, 0.029, 0.024, 0.027, 0.045],
        )
        tube(
            "cranium",
            [
                (-2.39, s * 0.13, 2.48),
                (-2.49, s * 0.177, 2.493),
                (-2.58, s * 0.187, 2.456),
                (-2.65, s * 0.151, 2.398),
                (-2.68, s * 0.125, 2.35),
            ],
            [0.054, 0.036, 0.026, 0.029, 0.036],
        )
        tube(
            "cranium",
            [
                (-2.51, s * 0.082, 2.448),
                (-2.62, s * 0.072, 2.403),
                (-2.72, s * 0.063, 2.329),
                (-2.864, s * 0.050, 2.277),
            ],
            [0.059, 0.052, 0.037, 0.028],
        )
        tube(
            "cranium",
            [
                (-2.67, s * 0.139, 2.34),
                (-2.75, s * 0.139, 2.274),
                (-2.85, s * 0.103, 2.235),
                (-2.89, s * 0.027, 2.226),
            ],
            [0.048, 0.039, 0.029, 0.024],
        )
        tube(
            "mandible",
            [
                (-2.37, s * 0.167, 2.329),
                (-2.431, s * 0.176, 2.202),
                (-2.58, s * 0.135, 2.165),
                (-2.76, s * 0.104, 2.129),
                (-2.86, s * 0.03, 2.143),
            ],
            [0.042, 0.045, 0.032, 0.021, 0.018],
        )
        tube(
            "mandible",
            [
                (-2.418, s * 0.154, 2.206),
                (-2.449, s * 0.154, 2.31),
                (-2.417, s * 0.151, 2.377),
            ],
            [0.044, 0.033, 0.009],
        )
        for upper in (True, False):
            sign = -1 if upper else 1
            for j, x in enumerate([-2.835, -2.747, -2.676, -2.615]):
                z = 2.235 if upper else 2.151
                yy = s * (0.105 + (x + 2.835) * 0.17)
                length = 0.075 if j == 0 else 0.024 + 0.007 * (j % 2)
                tube(
                    "teeth",
                    [
                        (x, yy, z),
                        (x + 0.004, yy, z + sign * length * 0.53),
                        (x + 0.016, yy, z + sign * length),
                    ],
                    [0.017, 0.010, 0.001],
                    "Tooth enamel",
                )
            for j in range(3):
                y = (0.015 + j * 0.026) * s
                x = -2.889 + j * 0.009
                z = 2.223 if upper else 2.153
                tube(
                    "teeth",
                    [(x, y, z), (x, y, z + 0.022 * sign)],
                    [0.009, 0.004],
                    "Tooth enamel",
                )


def muscle(part, rows, seed=0):
    # Streaks run from origin to insertion and turn with the belly of each muscle.
    d = sample(rows, 5)
    pts = d[:, :3]
    n = 48
    verts = []
    colors = []
    colorset = [
        (168, 69, 65),
        (184, 79, 65),
        (163, 62, 69),
        (191, 85, 73),
        (178, 67, 58),
    ]
    base = np.array(colorset[seed % len(colorset)])
    for i, (x, y, z, w, h) in enumerate(d):
        u = i / (len(d) - 1)
        _, side, normal = frame(pts[min(i + 1, len(d) - 1)] - pts[max(i - 1, 0)])
        end = (abs(2 * u - 1) ** 5) * 0.56
        for j in range(n):
            a = j / n * TAU
            stripe = 0.5 + 0.5 * math.cos(
                a * 16 + u * 2.4 + seed * 0.91 + math.sin(2 * a) * 0.52
            )
            raised = 1 + 0.016 * stripe
            verts.append(
                V((x, y, z))
                + (side * (w * math.cos(a)) + normal * (h * math.sin(a))) * raised
            )
            colors.append(
                np.clip(
                    base
                    + stripe**3 * np.array([37, 30, 18])
                    + 12 * math.sin(math.pi * u)
                    + end * np.array([73, 91, 73]),
                    0,
                    255,
                )
            )
    add(part, "Fascicles", verts, rings_faces(len(d), n), colors)


def mlong(part, pts, width, height, seed):
    pathpts = sample(pts, 3)
    rows = []
    for j, p in enumerate(pathpts):
        t = j / (len(pathpts) - 1)
        swell = 0.11 + 0.89 * math.sin(math.pi * t) ** 0.65
        rows.append((*p, width * swell, height * swell))
    muscle(part, rows, seed)


def body_surface(x, ang, s, inset=0.048):
    lo, hi, w = profile(x)
    return V(
        (
            x,
            s * max(0.018, w - inset) * math.cos(ang),
            (hi + lo) * 0.5 + max(0.03, (hi - lo) * 0.5 - inset) * math.sin(ang),
        )
    )


def muscles():
    for s in (-1, 1):
        for j in range(3):
            pts = [
                body_surface(x, a, s, 0.060)
                for x, a in [
                    (-1.64, 0.60 + j * 0.19),
                    (-0.83, 0.74 + j * 0.19),
                    (0.1, 0.76 + j * 0.19),
                    (0.84, 0.76 + j * 0.19),
                    (1.42, 0.62 + j * 0.19),
                ]
            ]
            mlong("epaxials", pts, 0.041, 0.067, 3 + j)
        # Broad lateral and abdominal sheets are laid over the serratus slips in thorax.py.
        for j in range(5):
            x = -1.50 + j * 0.11
            pts = [
                body_surface(x, -0.02, s, 0.067),
                body_surface(x + 0.09, -0.33, s, 0.051),
                body_surface(x + 0.166, -0.59, s, 0.051),
            ]
            mlong("serratus", pts, 0.046, 0.054, 2 + j)
        for j in range(4):
            pts = [
                body_surface(-1.05 + j * 0.14, -1.23, s, 0.068),
                body_surface(-1.20 + j * 0.09, -0.75, s, 0.058),
                (-1.42, s * 0.23, 1.98),
            ]
            mlong("pectorals", pts, 0.044, 0.070, j + 1)
        mlong(
            "cervicals",
            [
                head_turn((-2.31, s * 0.15, 2.35)),
                head_turn((-2.03, s * 0.147, 2.36)),
                (-1.64, s * 0.191, 2.37),
                (-1.30, s * 0.219, 2.57),
            ],
            0.075,
            0.110,
            2,
        )
        mlong(
            "cervicals",
            [
                head_turn((-2.27, s * 0.155, 2.23)),
                head_turn((-1.97, s * 0.145, 2.22)),
                (-1.56, s * 0.18, 2.17),
                (-1.40, s * 0.145, 1.87),
            ],
            0.066,
            0.11,
            4,
        )
        mlong(
            "masseters",
            [
                head_turn((-2.35, s * 0.18, 2.36)),
                head_turn((-2.46, s * 0.211, 2.29)),
                head_turn((-2.48, s * 0.152, 2.17)),
            ],
            0.045,
            0.104,
            4,
        )
        for j in range(2):
            pts = [
                (p[0], p[1] + s * p[3] * 0.39, p[2] + (-1) ** j * p[3] * 0.29)
                for p in TAIL[:-1]
            ]
            muscle(
                "tail_muscles",
                [(*p, TAIL[i][3] * 0.34, TAIL[i][3] * 0.41) for i, p in enumerate(pts)],
                j,
            )
    for name, leg in LEGS.items():
        a, b, c, d, e = map(V, leg)
        s = -1 if a.y < 0 else 1
        fore = name.startswith("fore")
        if fore:
            mlong(
                "deltoids",
                [
                    (-0.98, s * 0.212, 2.49),
                    (-1.19, s * 0.285, 2.28),
                    a,
                    a.lerp(b, 0.38),
                ],
                0.108,
                0.127,
                1,
            )
            mlong(
                "triceps",
                [
                    (-1.12, s * 0.25, 2.34),
                    a + V((0.065, s * 0.047, 0.04)),
                    a.lerp(b, 0.52) + V((0.052, s * 0.055, 0)),
                    b,
                ],
                0.100,
                0.126,
                2,
            )
            mlong(
                "biceps",
                [
                    a,
                    a.lerp(b, 0.50) + V((-0.046, -s * 0.032, 0)),
                    b + V((-0.034, 0, 0)),
                ],
                0.067,
                0.079,
                0,
            )
        else:
            mlong(
                "gluteals",
                [
                    (0.87, s * 0.176, 2.49),
                    (1.09, s * 0.264, 2.40),
                    a + V((0.065, s * 0.06, 0.02)),
                    a.lerp(b, 0.35),
                ],
                0.116,
                0.173,
                2,
            )
            mlong(
                "quadriceps",
                [
                    a + V((-0.044, 0, 0.16)),
                    a.lerp(b, 0.42) + V((-0.075, s * 0.05, 0)),
                    b + V((-0.063, 0, 0.014)),
                ],
                0.112,
                0.153,
                0,
            )
            mlong(
                "hamstrings",
                [
                    (1.43, s * 0.194, 2.19),
                    a + V((0.14, s * 0.051, -0.02)),
                    a.lerp(b, 0.55) + V((0.115, s * 0.06, 0)),
                    b.lerp(c, 0.19),
                ],
                0.109,
                0.121,
                1,
            )
        mlong(
            "forearm" if fore else "calves",
            [
                b,
                b.lerp(c, 0.27) + V((0.015, s * 0.038, 0.038)),
                b.lerp(c, 0.62),
                b.lerp(c, 0.85),
            ],
            0.072 if fore else 0.091,
            0.091 if fore else 0.111,
            4,
        )
        mlong(
            "forearm" if fore else "calves",
            [
                b + V((-0.027, 0, -0.01)),
                b.lerp(c, 0.32) + V((-0.02, -s * 0.03, -0.035)),
                b.lerp(c, 0.79),
            ],
            0.045,
            0.06,
            3,
        )
        for i in range(3):
            off = V((0, (i - 1) * 0.023, 0))
            pts = [
                b.lerp(c, 0.57) + off + V((0, 0, 0.034)),
                b.lerp(c, 0.85) + off + V((0, 0, 0.036)),
                c + off + V((0, 0, 0.035)),
                c.lerp(d, 0.60) + off,
                d + off,
                e + off,
            ]
            path(
                "tendons",
                "Tendon silk",
                pts,
                [0.012, 0.014, 0.013, 0.010, 0.006, 0.003],
                steps=4,
            )
            if not fore:
                path(
                    "achilles",
                    "Tendon silk",
                    [
                        b.lerp(c, 0.52) + off + V((0, 0, 0.067)),
                        b.lerp(c, 0.80) + off + V((0, 0, 0.075)),
                        c + off + V((0.033, 0, 0.050)),
                    ],
                    [0.019, 0.015, 0.012],
                )
