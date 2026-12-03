"""Lobated lungs, four-chambered heart, digestive tract and neural pathways."""

import math

import numpy as np
from anatomy import spine_points
from facial_form import local_point
from form import LEGS, TAIL, head_turn, profile, smoothstep
from geometry import TAU, V, add, frame, line, ovoid, rings_faces, sample, sweep


def lobe(part, center, axes, direction, color, shape=0):
    """Asymmetric soft tissue with a broad base, tapered pole and mottled capsule."""
    c = V(center)
    t, s, b = frame(direction)
    long, w, h = axes

    def surface(u, th):
        a = math.pi * u
        st = max(0.001, math.sin(a))
        taper = 0.89 + 0.20 * math.cos(a) + 0.035 * math.sin(3 * th + shape) * st
        return (
            c
            - t * (long * math.cos(a))
            + s * (w * st * taper * math.cos(th))
            + b * (h * st * taper * math.sin(th) + 0.055 * h * math.sin(2 * a))
        )

    vs = []
    cols = []
    n = 84
    lat = 45
    for i in range(lat + 1):
        u = i / lat
        for j in range(n):
            th = TAU * j / n
            p = surface(u, th)
            vs.append(p)
            micro = math.sin(83 * p.x + 12 * math.sin(46 * p.y)) * math.cos(
                65 * p.z + 17 * p.y
            )
            veil = (
                math.sin(p.x * 26 + 2 * math.sin(p.z * 46) + p.y * 32) * 0.5 + 0.5
            ) ** 7
            cols.append(
                np.clip(
                    np.array(color)
                    + micro * 4
                    + veil * np.array([6, 9, 8])
                    + 8 * math.sin(u * math.pi),
                    0,
                    255,
                )
            )
    add(part, "Organ capsule", vs, rings_faces(lat + 1, n), cols)


def organs():
    for s, part in [(-1, "left_lung"), (1, "right_lung")]:
        # The left cranial lobe has two divisions. Right accessory lobe is medial.
        from thorax import caudal, cranial, middle, pulmonary_lobe

        for outline, axis, width in [
            (cranial, 0.155, 0.09),
            (middle, 0.182, 0.113),
            (caudal, 0.151, 0.149),
        ]:
            pulmonary_lobe(part, outline, s, axis, width)
        if s == 1:
            lobe(
                part,
                (-0.58, 0.036, 1.856),
                (0.236, 0.080, 0.148),
                (1, 0, -0.1),
                (186, 112, 133),
                1.8,
            )
        line(
            "bronchi",
            "Bronchial cream",
            [(-1.23, 0, 2.111), (-1.17, s * 0.044, 2.111), (-1.12, s * 0.082, 2.109)],
            [0.031, 0.026, 0.023],
        )
    trachea = [
        head_turn((-2.60, 0, 2.202)),
        head_turn((-2.32, 0, 2.234)),
        head_turn((-2.04, 0, 2.222)),
        (-1.74, 0, 2.199),
        (-1.47, 0, 2.154),
        (-1.23, 0, 2.111),
    ]
    line("trachea", "Windpipe", trachea, [0.034, 0.047, 0.045, 0.045, 0.044, 0.041])
    airway = sample(trachea, 6)
    for j in range(1, len(airway) - 1):
        c = V(airway[j])
        t, s, b = frame(airway[j + 1] - airway[j - 1])
        pts = [
            c + 0.044 * (s * math.cos(a) + b * math.sin(a))
            for a in np.linspace(1.93, 7.44, 17)
        ]
        line("trachea", "Bronchial cream", pts, 0.005, 1, 7)
    # Broad cardiac base points craniodorsally, and the apex points caudoventrally.
    import heart

    heart.build()
    line(
        "aorta",
        "Arterial red",
        [
            (-0.98, -0.012, 1.955),
            (-1.05, -0.037, 2.095),
            (-0.95, -0.040, 2.194),
            (-0.73, -0.046, 2.228),
            (-0.26, -0.034, 2.278),
            (0.40, -0.023, 2.29),
            (1.01, 0, 2.29),
        ],
        [0.053, 0.050, 0.046, 0.035, 0.030, 0.024, 0.017],
        6,
        18,
    )
    for s in (-1, 1):
        line(
            "aorta",
            "Arterial red",
            [
                (-0.960, -0.026, 2.17),
                (-1.05, s * 0.064, 2.235),
                (-1.37, s * 0.084, 2.30),
                head_turn((-2.16, s * 0.072, 2.306)),
            ],
            [0.023, 0.022, 0.015, 0.008],
        )
        line(
            "great_veins",
            "Venous teal",
            [
                (0.992, s * 0.048, 2.26),
                (0.39, s * 0.052, 2.235),
                (-0.20, s * 0.060, 2.175),
                (-0.73, s * 0.063, 2.104),
                (-0.94, s * 0.075, 1.993),
            ],
            [0.012, 0.020, 0.027, 0.031, 0.034],
        )
        line(
            "pulmonary_vessels",
            "Pulmonary blue",
            [
                (-0.959, -0.067, 1.960),
                (-1.037, -0.08, 2.045),
                (-1.012, s * 0.089, 2.10),
                (-0.84, s * 0.170, 2.097),
                (-0.60, s * 0.20, 2.050),
            ],
            [0.039, 0.040, 0.026, 0.017, 0.009],
        )
        line(
            "aorta",
            "Arterial red",
            [(1.0, 0, 2.29), (1.075, s * 0.11, 2.20), (1.11, s * 0.20, 2.085)],
            [0.016, 0.014, 0.011],
        )
    # Muscular diaphragm, a domed sheet separating chest and abdomen.
    n = 52
    m = 18
    vs = []
    cols = []
    for i in range(m + 1):
        r = max(0.0001, i / m)
        for j in range(n):
            a = TAU * j / n
            vs.append(
                (
                    -0.20 + 0.34 * r * r + 0.10 * r * math.sin(a),
                    0.297 * r * math.cos(a),
                    2.028 + 0.406 * r * math.sin(a),
                )
            )
            pale = 1 - smoothstep(0.25, 0.72, r)
            cols.append(
                np.array([166, 73, 78])
                + pale * np.array([62, 90, 69])
                + 5 * math.cos(a * 25)
            )
    add("diaphragm", "Organ capsule", vs, rings_faces(m + 1, n), cols)
    for c, ax, dir in [
        ((0.048, 0.127, 1.99), (0.273, 0.166, 0.269), (0.86, 0, -0.28)),
        ((0.055, -0.125, 1.917), (0.207, 0.146, 0.225), (0.8, 0, -0.33)),
        ((0.198, 0.03, 2.065), (0.255, 0.164, 0.182), (0.86, 0.16, 0.20)),
    ]:
        lobe("liver", c, ax, dir, (142, 74, 76))
    lobe(
        "gallbladder",
        (0.166, 0.19, 1.817),
        (0.089, 0.048, 0.047),
        (1, 0, 0.24),
        (97, 148, 103),
    )
    line(
        "esophagus",
        "Gullet rose",
        [
            head_turn((-2.58, 0, 2.249)),
            head_turn((-2.11, 0.012, 2.281)),
            (-1.57, 0.023, 2.239),
            (-0.84, 0.026, 2.236),
            (-0.14, -0.033, 2.181),
            (0.262, -0.094, 2.123),
        ],
        [0.028, 0.027, 0.034, 0.036, 0.030, 0.036],
    )
    lobe(
        "stomach",
        (0.365, -0.092, 2.052),
        (0.282, 0.152, 0.185),
        (0.85, 0, -0.39),
        (213, 152, 130),
    )
    line(
        "stomach",
        "Gullet rose",
        [
            (0.32, -0.111, 1.976),
            (0.29, -0.055, 1.884),
            (0.339, 0.096, 1.864),
            (0.407, 0.15, 1.913),
        ],
        [0.074, 0.066, 0.053, 0.040],
    )
    lobe(
        "spleen",
        (0.486, -0.172, 1.985),
        (0.219, 0.061, 0.064),
        (1, 0, -0.23),
        (141, 79, 109),
    )
    lobe(
        "pancreas",
        (0.416, 0.099, 1.933),
        (0.197, 0.056, 0.042),
        (1, 0, 0.23),
        (224, 180, 112),
    )
    for s, p, x in [(-1, "left_kidney", 0.817), (1, "right_kidney", 0.644)]:
        lobe(
            p,
            (x, s * 0.139, 2.243),
            (0.160, 0.086, 0.089),
            (1, 0, -0.06),
            (157, 78, 85),
        )
        line(
            "ureters",
            "Ureter cream",
            [
                (x, s * 0.087, 2.217),
                (x + 0.080, s * 0.073, 2.14),
                (1.00, s * 0.081, 2.053),
                (1.212, s * 0.044, 2.020),
            ],
            [0.012, 0.010, 0.008, 0.008],
        )
    gut = []
    for i in range(197):
        u = i / 196
        gut.append(
            (
                0.381 + 0.622 * u + 0.066 * math.sin(TAU * 5.5 * u),
                0.128 * math.cos(TAU * 4.55 * u + 0.2),
                1.932 + 0.094 * math.sin(TAU * 4.55 * u + 0.2) + 0.046 * u,
            )
        )
    line("small_intestine", "Intestinal peach", gut, 0.039, 2, 14)
    line(
        "colon",
        "Colon rose",
        [
            gut[-1],
            (0.99, 0.146, 2.075),
            (0.76, 0.152, 2.126),
            (0.65, 0.06, 2.153),
            (0.756, -0.095, 2.134),
            (1.09, -0.106, 2.083),
            (1.36, -0.044, 2.101),
            (1.53, 0, 2.107),
        ],
        [0.046, 0.052, 0.055, 0.051, 0.047, 0.045, 0.041, 0.031],
        5,
        16,
    )
    lobe(
        "bladder",
        (1.18, 0, 2.001),
        (0.128, 0.084, 0.079),
        (1, 0, 0.15),
        (219, 180, 125),
    )


def nerves():
    spine = spine_points()
    # Paired cerebral surfaces have a medial fissure and rounded gyri separated by sulci.
    for s in (-1, 1):
        vertices = []
        pigment = []
        count = 104
        for i in range(77):
            u = (i + 0.01) / 76.02
            r = math.sin(math.pi * u)
            for j in range(count):
                a = j * TAU / count
                course = (
                    32 * u
                    + 1.7 * math.sin(2 * a + u * 5)
                    + 1.6 * math.cos(3 * a - 3 * u)
                )
                sulcus = (0.5 + 0.5 * math.cos(course)) ** 8
                fissure = (0.5 + 0.5 * math.cos(5 * a + 0.8 * math.sin(8 * u))) ** 18
                relief = 1 - 0.092 * sulcus - 0.045 * fissure
                p = (
                    -2.379 - 0.157 * math.cos(math.pi * u),
                    s * (0.067 + 0.083 * r * relief * math.cos(a)),
                    2.421 + 0.097 * r * relief * math.sin(a),
                )
                vertices.append(head_turn(p))
                pigment.append(
                    np.array([211, 160, 146])
                    - sulcus * np.array([22, 26, 20])
                    - fissure * 8
                )
        faces = rings_faces(77, count)
        add(
            "brain",
            "Organ capsule",
            vertices,
            faces if s > 0 else [f[::-1] for f in faces],
            pigment,
        )
        ovoid(
            "cerebellum",
            "Cerebellar rose",
            (-2.219, s * 0.040, 2.395),
            (0.075, 0.060, 0.065),
            warp=head_turn,
        )
        for i in range(6):
            x = -2.266 + i * 0.017
            line(
                "cerebellum",
                "Gyri",
                [
                    head_turn((x, s * 0.073, 2.40)),
                    head_turn((x, s * 0.058, 2.441)),
                    head_turn((x, s * 0.013, 2.451)),
                ],
                0.004,
                2,
                7,
            )
        line(
            "optic_nerves",
            "Neural gold",
            [
                head_turn(local_point(-s * 169, 320, proud=-0.046)),
                head_turn((-2.536, s * 0.078, 2.388)),
                head_turn((-2.491, -s * 0.016, 2.365)),
                head_turn((-2.419, -s * 0.056, 2.39)),
            ],
            [0.015, 0.013, 0.012, 0.011],
        )
        for j in range(3):
            line(
                "facial_nerves",
                "Neural lemon",
                [
                    head_turn((-2.35, s * 0.11, 2.38)),
                    head_turn((-2.45, s * 0.172, 2.319)),
                    head_turn((-2.61, s * 0.165, 2.286 + j * 0.024)),
                    head_turn((-2.78, s * 0.159, 2.213 + j * 0.024)),
                ],
                [0.011, 0.008, 0.005, 0.0016],
            )
    path = [head_turn((-2.284, 0, 2.382))] + [p + V((0, 0, 0.047)) for p in spine]
    line(
        "spinal_cord",
        "Neural gold",
        path,
        [0.032 * (1 - i / (len(path) * 1.40)) for i in range(len(path))],
        3,
        14,
    )
    for i, p in enumerate(spine[2:]):
        for s in (-1, 1):
            limit = 0.176 if i < 4 else 0.25
            q = p + V((0.04, s * 0.075, 0.04))
            line(
                "spinal_nerves",
                "Neural lemon",
                [
                    p + V((0, 0, 0.047)),
                    q,
                    q + V((0.048, s * 0.064, -0.047)),
                    p + V((0.16, s * limit, -0.22)),
                ],
                [0.010, 0.011, 0.007, 0.003],
            )
            if 5 <= i <= 16:
                x = p.x
                lo, hi, w = profile(x + 0.12)
                line(
                    "intercostal",
                    "Neural gold",
                    [
                        q,
                        q + V((0.049, s * 0.101, -0.035)),
                        (x + 0.12, s * w * 0.80, 2.21),
                        (x + 0.18, s * w * 0.86, 2.016),
                        (x + 0.22, s * w * 0.69, lo + 0.19),
                    ],
                    [0.007, 0.006, 0.005, 0.004, 0.002],
                )
    for name, leg in LEGS.items():
        a, b, c, d, e = map(V, leg)
        fore = name.startswith("fore")
        s = -1 if a.y < 0 else 1
        k = "brachial" if fore else "sciatic"
        origin = V((-1.46 if fore else 0.91, 0, 2.413))
        for j in range(3):
            line(
                k,
                "Neural lemon",
                [
                    origin + V((j * 0.086, 0, 0.033)),
                    origin + V((0.06, s * 0.136, -0.08)),
                    a + V((0.02, -s * 0.053, 0.07)),
                    a.lerp(b, 0.35),
                ],
                [0.010, 0.009, 0.014, 0.010],
            )
        line(
            k,
            "Neural gold",
            [a.lerp(b, 0.23), a.lerp(b, 0.67) + V((0.022, 0, 0)), b, c.lerp(b, 0.62)],
            [0.017, 0.014, 0.015, 0.010],
        )
        for j in range(2):
            off = V((0, s * (j - 0.5) * 0.057, 0))
            line(
                "distal_nerves",
                "Neural lemon",
                [
                    b + off * 0.3,
                    b.lerp(c, 0.55) + off,
                    c + off * 0.6,
                    d + off * 0.5,
                    e + off,
                ],
                [0.009, 0.007, 0.005, 0.004, 0.002],
                4,
                8,
            )
    rows = [(*p[:3], p[3] * 0.13, p[3] * 0.13) for p in TAIL]
    sweep("caudal_nerves", "Neural gold", rows, 5, 10)
