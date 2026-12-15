"""Loft the soft parts in swimming position. Coordinates in 20 cm units."""

from math import cos, exp, pi, sin

from anatomy_mesh import TAU, UP, patch, spline, sweep
from forms import lens, rim, strand
from mathutils import Vector as V
from studio import pigment

import shell

SIDES = (-1, 1)


def materials():
    for name, key, n in [
        ("Tortoiseshell", "shell", 0.33),
        ("Honey", "belly", 0.37),
        ("Neck folds", "leather", 0.52),
        ("Fore scales", "front", 0.61),
        ("Hind scales", "rear", 0.58),
        ("Crown", "face", 0.51),
        ("Ivory mandible", "chin", 0.47),
        ("Lids", "lids", 0.45),
    ]:
        pigment(
            name,
            "aa693e",
            paint=key,
            relief=key + "_n",
            strength=n,
            rough_map=key + "_r",
        )
    pigment("Sutures", "4a2b19", 0.56)
    pigment("Bridge", "cf9b50", 0.49, "belly", "leather_n", strength=0.28)
    pigment("Iris", "211615", 0.14, "eye")
    pigment("Lid seam", "261917", 0.33)
    pigment("Lip", "311e1c", 0.47)
    pigment("Nostril", "140f0f", 0.65)
    pigment("Claw", "d5ac71", 0.36, relief="pores.png", strength=0.17)


def smooth(t):
    t = max(0, min(1, t))
    return t * t * (3 - 2 * t)


# x, z of mouth, max half-width, height above and below mouth, width at gape.
# The upper tomium extends below and in front of the chin.
PROFILE = [
    (-3.152, -0.012, 0.001, 0.004, 0.001, 0.05),
    (-3.143, -0.005, 0.066, 0.118, 0.001, 0.84),
    (-3.119, 0.024, 0.106, 0.183, 0.002, 0.89),
    (-3.058, 0.048, 0.135, 0.238, 0.077, 0.90),
    (-2.961, 0.053, 0.174, 0.284, 0.119, 0.91),
    (-2.839, 0.038, 0.207, 0.326, 0.146, 0.93),
    (-2.72, 0.027, 0.243, 0.339, 0.157, 0.94),
    (-2.59, 0.024, 0.267, 0.318, 0.166, 0.91),
    (-2.472, 0.028, 0.25, 0.268, 0.155, 0.89),
    (-2.384, -0.02, 0.206, 0.25, 0.134, 0.86),
    (-2.30, -0.044, 0.112, 0.165, 0.087, 0.84),
    (-2.27, -0.055, 0.009, 0.011, 0.007, 0.82),
]


def facial(t, v, s, lower):
    x, z, w, h, d, k = spline(PROFILE, t)
    a = v * pi / 2
    u = (x + 3.152) / 0.882
    if lower:
        x += 0.044 * (1 - smooth(u / 0.204))
        y = w * k * cos(a) ** 0.81 * 0.953
        z -= d * sin(a) ** 0.86 + 0.004 - 0.03 * (1 - smooth(u / 0.135))
    else:
        y = w * cos(a) ** 0.86 * (k + (1 - k) * sin(min(1, v * 2.9) * pi / 2))
        z += h * sin(a) ** 1.12
        # Orbital basin and pronounced supraocular arch.
        rad = ((x + 2.835) / 0.136) ** 2 + ((z - 0.206) / 0.123) ** 2
        y += (
            0.019 * exp(-(((rad - 1) / 0.62) ** 2)) - 0.03 * exp(-rad * 1.98)
        ) * smooth((1 - v) / 0.32)
        y *= 1 - 0.044 * smooth((v - 0.48) / 0.28) * sin(v * pi)
    return V((x, s * y, z)), (u, v)


def head():
    for s in SIDES:
        for lower in (True, False):
            rows, uv = [], []
            for i in range(177):
                pts, coords = zip(
                    *(facial(i / 176, j / 76, s, lower) for j in range(77))
                )
                rows.append(pts)
                uv.append(coords)
            # Keep adjacent beak and head vertices identical at the part boundary.
            stop = 84 if lower else 68
            mat = "Ivory mandible" if lower else "Crown"
            patch("beak", mat, rows[: stop + 1], uv[: stop + 1], (s > 0) != lower)
            patch("head", mat, rows[stop:], uv[stop:], (s > 0) != lower)
        # Recessed dark slit inside the hook, narrowing toward the cheek.
        rows, uv = [], []
        for i in range(177):
            upper, _ = facial(i / 176, 0, s, False)
            lower, _ = facial(i / 176, 0, s, True)
            groove = (upper + lower) * 0.5
            groove.y *= 0.887
            rows.append([upper, groove, lower])
            uv.append([(i / 176, j * 0.5) for j in range(3)])
        patch("beak", "Lip", rows[:77], uv[:77], s < 0)
        patch("head", "Lip", rows[76:], uv[76:], s < 0)
        # Nasal pits flank the raised bridge of the bill.
        p, _ = facial(0.199, 0.808, s, False)
        a, b, n = lens(
            "nares", "Nostril", p, V((-0.77, 0.35 * s, 0.57)), 0.014, 0.012, 0.001
        )
        rim("nares", "Lid seam", p, a, b, 0.014, 0.012, 0.0021)
        # Glossy cornea inside folded pebbled lids. The eye axis looks
        # outward and slightly forward, independent of the camera.
        c = V((-2.838, s * 0.199, 0.204))
        a, b, n = lens("eyes", "Iris", c, V((-0.32, s, 0.19)), 0.089, 0.075, 0.039)

        rows, uv = [], []
        for i in range(29):
            f = i / 28
            row = []
            for j in range(97):
                ang = TAU * j / 96
                x, y = cos(ang), sin(ang)
                off = (
                    0.017
                    + 0.017 * sin(pi * f) ** 0.7
                    - 0.059 * f**2
                    + 0.003 * sin(26 * f + 2 * x)
                    - 0.01 * x * x
                )
                off -= 0.03 * max(0, x * s) * f + 0.014 * max(0, -y) * f
                opening = 0.041 * (1 - 0.42 * x * x) + 0.004 * x * s
                row.append(
                    c
                    + n * off
                    + a * x * (0.076 + 0.076 * f)
                    + b * (y * (opening * (1 - f) + 0.131 * f) - 0.022 * s * x)
                )
            rows.append(row)
            uv.append([(j / 96, f) for j in range(97)])
        patch("eyes", "Lids", rows, uv)


def throat():
    path = [
        (-2.62, 0, 0.071, 0.154, 0.16),
        (-2.437, 0, 0.063, 0.225, 0.217),
        (-2.25, 0, 0.018, 0.234, 0.211),
        (-2.04, 0, -0.05, 0.263, 0.236),
        (-1.85, 0, -0.103, 0.329, 0.268),
        (-1.62, 0, -0.112, 0.524, 0.282),
        (-1.39, 0, -0.116, 0.667, 0.274),
        (-1.1, 0, -0.079, 0.558, 0.18),
    ]
    rows, uv = [], []
    for i in range(169):
        t = i / 168
        x, _, z, w, h = spline(path, t)
        row = []
        for j in range(145):
            a = TAU * j / 144
            p = 83 * t + 2.8 * sin(2 * a + 7 * t) + 1.4 * sin(3 * a - 9 * t)
            folds = (
                0.009 * sin(p)
                + 0.003 * sin(p * 2)
                + 0.008 * sin(p * 0.63 + cos(6 * a))
                + 0.007 * sin(16 * a + t * 29)
            ) * sin(t * pi)
            row.append((x, (w + folds) * cos(a), z + (h + folds) * sin(a)))
        rows.append(row)
        uv.append([(t * 1.17, j / 144) for j in range(145)])
    patch("neck", "Neck folds", rows, uv, True)
    sweep(
        "tail",
        "Neck folds",
        [
            (1.21, 0, -0.213, 0.095, 0.075),
            (1.54, 0, -0.22, 0.137, 0.105),
            (1.79, -0.012, -0.228, 0.094, 0.073),
            (1.97, -0.035, -0.22, 0.041, 0.038),
            (2.092, -0.067, -0.227, 0.002, 0.002),
        ],
        54,
        48,
    )


# Along each blade: centre, chord half-width, half-thickness, pitch.
# Pitch twists about the length of the limb rather than the body axis.
FRONT = [
    (-1.26, 0.239, -0.124, 0.205, 0.151, 0),
    (-1.389, 0.552, -0.119, 0.391, 0.253, 0.02),
    (-1.477, 0.862, -0.103, 0.336, 0.194, 0.20),
    (-1.624, 1.156, -0.098, 0.291, 0.144, 0.24),
    (-1.717, 1.442, -0.119, 0.357, 0.112, 0.35),
    (-1.746, 1.728, -0.154, 0.404, 0.099, 0.36),
    (-1.697, 2.021, -0.207, 0.37, 0.082, 0.34),
    (-1.597, 2.306, -0.28, 0.314, 0.064, 0.33),
    (-1.425, 2.588, -0.387, 0.229, 0.05, 0.24),
    (-1.275, 2.766, -0.47, 0.143, 0.031, 0.21),
    (-1.161, 2.849, -0.51, 0.061, 0.016, 0.18),
    (-1.117, 2.87, -0.526, 0.001, 0.001, 0.15),
]
REAR = [
    (1.05, 0.44, -0.18, 0.16, 0.101, 0.01),
    (1.275, 0.594, -0.203, 0.261, 0.166, 0.13),
    (1.474, 0.727, -0.21, 0.21, 0.126, 0.34),
    (1.674, 0.808, -0.241, 0.227, 0.109, 0.54),
    (1.868, 0.847, -0.29, 0.269, 0.087, 0.61),
    (2.074, 0.871, -0.362, 0.285, 0.076, 0.52),
    (2.273, 0.872, -0.42, 0.228, 0.056, 0.38),
    (2.417, 0.882, -0.451, 0.121, 0.031, 0.29),
    (2.465, 0.911, -0.454, 0.001, 0.001, 0.27),
]


def blade(fore, s, t, q=0, h=0):
    """Common coordinates for skin, muscles, nerves and finger bones."""
    path = FRONT if fore else REAR
    x, y, z, w, d, pitch = spline(path, t)
    if s < 0:
        if fore:
            pitch -= 0.68 * smooth((t - 0.18) / 0.46)
            z += 0.115 * smooth((t - 0.71) / 0.29)
        else:
            pitch -= 1.11 * smooth((t - 0.18) / 0.56)
    if s > 0:
        if fore:
            z += 0.87 * smooth((t - 0.1) * 1.14)
            x -= 0.32 * smooth(t)
            pitch -= 0.34 * smooth(2 * t)
        else:
            y -= 0.16 * smooth(t)
            z += 0.196 * smooth(t)
            pitch -= 0.55 * smooth(2 * t)
    a, b, *_ = spline(path, t - 0.005)
    c, e, *_ = spline(path, t + 0.005)
    f = V((e - b, s * (a - c), 0)).normalized()
    across = f * cos(pitch) - UP * sin(pitch)
    normal = UP * cos(pitch) + f * sin(pitch)
    return V((x, s * y, z)) + q * w * across + h * d * normal


def limbs():
    for fore, tag, mat in [
        (True, "front", "Fore scales"),
        (False, "rear", "Hind scales"),
    ]:
        for s in SIDES:
            rows, uv = [], []
            for i in range(211):
                t = i / 210
                row = []
                for j in range(113):
                    v = j / 112
                    q = -cos(TAU * v)
                    h = sin(TAU * v)
                    wave = smooth((t - 0.18) / 0.27)
                    # Full, round leading edge and a thinning, scalloped
                    # trailing edge. Small folds cross the axilla.
                    ruffle = (
                        (0.035 * sin(71 * t) + 0.031 * sin(113 * t + 0.8))
                        * max(q, 0) ** 6
                        * wave
                    )
                    h *= 1 - 0.41 * q * wave
                    h += 0.14 * (1 - q * q) * wave
                    h += (
                        0.058
                        * sin(95 * t + 2 * cos(v * 17))
                        * (1 - wave)
                        * sin(TAU * v)
                    )
                    row.append(blade(fore, s, t, q + ruffle, h))
                rows.append(row)
                # Even texel density around a flattened hydrofoil.
                uv.append(
                    [
                        (
                            t,
                            j / 112 * 0.23
                            + 0.77
                            * (
                                0.25 * (1 - cos(TAU * j / 112))
                                if j <= 56
                                else 0.75 + 0.25 * cos(TAU * j / 112)
                            ),
                        )
                        for j in range(113)
                    ]
                )
            patch(tag, mat, rows, uv, s > 0)
            for t, reach in [(0.484, 0.095), (0.618, 0.067)]:
                base = blade(fore, s, t, -0.885)
                reach *= 1 if fore else 0.67
                direction = (blade(fore, s, t, -1) - blade(fore, s, t, 0)).normalized()
                tip = base + direction * (reach + 0.019)
                bend = V((0.039, 0, -0.031)) if not fore else V((0, 0.028 * s, -0.033))
                strand(
                    "claws",
                    "Claw",
                    [base, base.lerp(tip, 0.54), tip + 0.32 * bend, tip + bend],
                    [0.024, 0.022, 0.013, 0.001],
                    18,
                    14,
                )


def build():
    materials()
    shell.base()
    shell.deck()
    throat()
    head()
    limbs()
