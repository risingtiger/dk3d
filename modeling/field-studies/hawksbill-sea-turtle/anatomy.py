"""Teaching reconstruction following Wyneken's sea turtle anatomy plates."""

from math import pi, sin

from anatomy_mesh import batches, line, oval, spline, sweep
from forms import strand
from mathutils import Vector as V
from studio import pigment

from exterior import SIDES, blade
from shell import outline, point


def bone(part, a, b, r, bow=(0, 0, 0)):
    """Shaft with expanded epiphyses and a pair of articular condyles."""
    p, q = V(a), V(b)
    keys = []
    for t, k in [
        (0, 0.67),
        (0.085, 1),
        (0.31, 0.69),
        (0.63, 0.6),
        (0.905, 0.93),
        (1, 0.68),
    ]:
        c = p.lerp(q, t) + V(bow) * sin(t * pi)
        keys.append((*c, k * r, k * r * 0.83))
    sweep(part, "Bone", keys, 13, 12)
    if r > 0.033:
        for end in (p, q):
            oval(part, "Bone", end, (r * 0.79, r * 0.83, r * 0.68), lat=8, lon=14)


def skull():
    sweep(
        "skull",
        "Bone",
        [
            (-3.092, 0, 0.113, 0.05, 0.041),
            (-3.011, 0, 0.142, 0.104, 0.083),
            (-2.921, 0, 0.163, 0.081, 0.095),
            (-2.8, 0, 0.164, 0.101, 0.109),
            (-2.68, 0, 0.162, 0.174, 0.128),
            (-2.576, 0, 0.128, 0.155, 0.127),
            (-2.49, 0, 0.114, 0.082, 0.074),
            (-2.411, 0, 0.125, 0.036, 0.043),
        ],
        54,
        32,
    )
    for s in SIDES:
        # V-shaped lower jaw, beak, orbit and temporal arch.
        strand(
            "jawbone",
            "Bone",
            [
                (-2.983, 0, 0.027),
                (-2.944, s * 0.061, 0.008),
                (-2.813, s * 0.114, -0.041),
                (-2.684, s * 0.15, -0.029),
                (-2.56, s * 0.176, 0.056),
            ],
            [0.023, 0.029, 0.045, 0.049, 0.044],
        )
        strand(
            "skull",
            "Bone",
            [
                (-3.087, 0, 0.069),
                (-3.076, s * 0.06, 0.105),
                (-2.97, s * 0.132, 0.102),
                (-2.829, s * 0.164, 0.089),
                (-2.686, s * 0.181, 0.117),
                (-2.56, s * 0.17, 0.083),
            ],
            [0.008, 0.047, 0.048, 0.033, 0.036, 0.05],
        )
        strand(
            "skull",
            "Bone",
            [
                (-2.977, s * 0.126, 0.119),
                (-2.978, s * 0.118, 0.208),
                (-2.898, s * 0.108, 0.267),
                (-2.79, s * 0.126, 0.286),
                (-2.729, s * 0.177, 0.209),
                (-2.733, s * 0.181, 0.106),
            ],
            [0.032, 0.035, 0.027, 0.035, 0.044, 0.029],
        )
        line(
            "skull",
            "Bone",
            [
                (-2.77, s * 0.088, 0.259),
                (-2.627, s * 0.088, 0.27),
                (-2.52, s * 0.019, 0.222),
                (-2.4, 0, 0.168),
            ],
            0.032,
        )
        for j in range(3):
            strand(
                "jaw_muscles",
                "Muscle",
                [
                    (-2.664 + j * 0.052, s * 0.114, 0.246),
                    (-2.663 + j * 0.046, s * 0.173, 0.165),
                    (-2.696 + j * 0.049, s * 0.16, 0.051),
                    (-2.748 + j * 0.052, s * 0.145, -0.04),
                ],
                [0.029, 0.056, 0.049, 0.023],
            )


def cord(x):
    if x < -1.45:
        t = (x + 2.48) / 1.03
        return 0.12 - 0.055 * sin(t * pi) + 0.168 * t**4
    if x < 1.32:
        return point(x, 0).z - 0.125
    return -0.223 + 0.415 * max(0, (1.8 - x) / 0.48) ** 1.86


def axial():
    for part, lo, hi, n, r in [
        ("cervicals", -2.49, -1.45, 8, 0.065),
        ("backbone", -1.45, 1.32, 10, 0.091),
        ("caudals", 1.32, 2.033, 15, 0.059),
    ]:
        for i in range(n):
            x = lo + (hi - lo) * (i + 0.5) / n
            length = (hi - lo) / n
            z = cord(x)
            w = r * (1 - 0.765 * i / n if part == "caudals" else 1)
            oval(
                part,
                "Bone",
                (x, 0, z - w * 0.4),
                (length * 0.6, w, w * 0.71),
                lat=11,
                lon=20,
            )
            oval(
                part,
                "Bone",
                (x, 0, z + w * 0.52),
                (length * 0.54, w * 1.31, w * 0.63),
                lat=11,
                lon=18,
            )
            for s in SIDES:
                bone(part, (x, 0, z), (x + 0.012, s * w * 1.55, z + w * 0.2), w * 0.45)
            if part == "cervicals":
                bone(part, (x, 0, z + w * 0.56), (x + 0.052, 0, z + w * 1.78), 0.029)
    for s in SIDES:
        # Eight pairs of expanded pleurals under the keratin shields.
        for i in range(8):
            x = -1.168 + i * 0.277
            keys = []
            for j in range(12):
                t = j / 11
                edge = outline(0.788 + i * 0.225, 0.923)
                p = point(x * (1 - t) + edge[0] * t, s * t * edge[1])
                w = (0.128 + 0.025 * sin(pi * t)) * (1 - 0.63 * t**5)
                keys.append((p.x, p.y, p.z - 0.071, w, 0.039 + 0.014 * (1 - t)))
            sweep("ribs", "Bone", keys, 34, 18)
        for i in range(11):
            start = (i + 0.03) * pi / 11
            keys = []
            for j in range(7):
                a = start + 0.94 * j / 6 * pi / 11
                p = point(*outline(a * s, 0.901))
                keys.append(
                    (p.x, p.y, p.z - 0.077, 0.065 + 0.012 * sin(j * pi / 6), 0.044)
                )
            sweep("peripherals", "Bone", keys, 13, 14)
        # Epiplastron, hyo-, hypo- and xiphiplastra around the central opening.
        for xa, xb, y, w in [
            (-1.57, -1.12, 0.46, 0.116),
            (-1.16, -0.14, 0.742, 0.14),
            (-0.14, 0.776, 0.667, 0.101),
            (0.81, 1.364, 0.352, 0.068),
        ]:
            sweep(
                "belly_bones",
                "Bone",
                [
                    (xa, s * 0.074, -0.334, 0.052, 0.027),
                    (xa + 0.11, s * y * 0.54, -0.34, w, 0.045),
                    ((xa + xb) * 0.5, s * y * 0.91, -0.279, w, 0.055),
                    (xb - 0.094, s * y * 0.94, -0.266, w * 0.86, 0.048),
                    (xb, s * y * 0.57, -0.35, w * 0.59, 0.031),
                ],
                28,
                14,
            )
        for i in range(4):
            x = -0.652 + 0.348 * i
            bone(
                "belly_bones",
                (x, s * 0.68, -0.245),
                (x - 0.04, s * 1.026, -0.018),
                0.065,
            )
    oval("belly_bones", "Bone", (-1.184, 0, -0.342), (0.242, 0.132, 0.044))


def limb(fore, s):
    """Positions shared by the bones, flexors, extensor tendons and nerves."""

    def at(t, q=0, h=0):
        return blade(fore, s, t, q, h)

    def pair(f, b):
        return f if fore else b

    start, elbow, wrist = pair(0.061, 0.075), pair(0.207, 0.215), pair(0.35, 0.391)
    root = at(start)
    hinge = at(elbow, 0.24)
    if fore:
        # Three rays of the shoulder girdle inside the ribcage.
        bone("shoulder", root, (-1.07, s * 0.43, 0.329), 0.089)
        bone("shoulder", root, (-1.237, s * 0.087, -0.306), 0.062)
        sweep(
            "shoulder",
            "Bone",
            [
                (*root, 0.07, 0.058),
                (-1.04, s * 0.41, -0.234, 0.056, 0.051),
                (-0.734, s * 0.419, -0.282, 0.122, 0.039),
                (-0.49, s * 0.474, -0.284, 0.154, 0.027),
            ],
            22,
            16,
        )
        crest = root.lerp(hinge, 0.37)
        bone("upper_arm", crest, crest + V((0.107, 0, 0.082)), 0.061)
    else:
        bone("pelvis", root, (1.205, s * 0.128, 0.183), 0.082)
        bone("pelvis", root, (0.902, s * 0.074, -0.244), 0.096)
        bone("pelvis", root, (1.324, s * 0.078, -0.294), 0.083)
        bone("pelvis", (1.3, s * 0.11, -0.282), (0.923, 0, -0.271), 0.063)
    bone(
        pair("upper_arm", "thigh_bones"),
        root,
        hinge,
        pair(0.104, 0.081),
        (0.014, 0, 0.024),
    )
    for q in (-1, 1):
        bone(
            pair("forearm", "shins"),
            hinge + V((0.043 * q, 0, 0)),
            at(wrist, 0.245 * q),
            pair(0.051, 0.039),
            (0.024 * q, 0, 0.011),
        )
    for i in range(2):
        for j in range(4 + i):
            c = at(wrist + 0.032 * i, (j - 1.5 - 0.5 * i) * 0.298)
            oval(
                pair("wrists", "ankles"),
                "Bone",
                c,
                (0.052, 0.047, 0.037),
                lat=10,
                lon=16,
            )
    # Metapodials and linked phalanges. The central ray is longest.
    for j, tip in enumerate(
        pair([0.489, 0.637, 0.927, 0.844, 0.69], [0.66, 0.797, 0.936, 0.906, 0.81])
    ):
        q0 = (j - 2) * 0.29
        end = pair(
            [-0.846, -0.805, -0.177, 0.34, 0.73], [-0.81, -0.726, -0.224, 0.275, 0.659]
        )[j]
        t0 = wrist + 0.043

        def ray(k, height=0, t0=t0, tip=tip, q0=q0, end=end):
            return at(t0 + (tip - t0) * k, q0 + (end - q0) * k**0.78, height)

        n = [3, 4, 4, 4, 3][j]
        for m in range(n):
            t = m / n
            a, b = ray(t + 0.007), ray((m + 1) / n - 0.007)
            r = pair(0.034, 0.026) * (1 - 0.51 * t)
            bone(pair("fingers", "toes"), a, b, r)
            oval(
                pair("fingers", "toes"),
                "Joint",
                b,
                (r * 0.82, r * 0.86, r * 0.71),
                lat=7,
                lon=12,
            )
        pts = [at(elbow, 0.09 + j * 0.07, 0.42), at(wrist, q0, 0.59)] + [
            ray(k / 9, 0.53) for k in range(10)
        ]
        strand(
            "tendons",
            "Tendon",
            pts,
            [0.025, 0.021] + [0.018 - 0.00135 * k for k in range(10)],
            32,
            9,
        )
        line(
            "digital",
            "Axon",
            [at(wrist, 0, -0.29)] + [ray(k / 9, -0.35) for k in range(10)],
            0.009 if fore else 0.007,
            30,
            8,
        )
    muscle = pair("arm_muscles", "thighs")
    for j in range(4):
        q = (j - 1.5) * 0.345
        for h in (-0.38, 0.425):
            pts = [
                at(t, q, h)
                for t in (
                    start,
                    0.142,
                    0.192,
                    elbow + 0.02,
                    0.286,
                    wrist,
                    wrist + 0.066,
                )
            ]
            size = pair(0.077, 0.055) * (1 - 0.07 * abs(j - 1.5))
            strand(
                muscle,
                "Muscle",
                pts,
                [size * k for k in (0.46, 1, 0.92, 0.81, 0.68, 0.5, 0.17)],
                27,
                12,
            )
    if fore:
        for j in range(6):
            x = -1.308 + 0.155 * j
            sweep(
                "pectorals",
                "Muscle",
                [
                    (x, s * 0.027, -0.339, 0.066, 0.026),
                    (x + 0.046, s * 0.298, -0.285, 0.103, 0.07),
                    (x - 0.074, s * 0.495, -0.231, 0.116, 0.079),
                    (*at(0.122, 0.41 - 0.148 * j, -0.53), 0.039, 0.046),
                ],
                24,
                16,
            )
        for j in range(4):
            strand(
                "rotators",
                "Muscle",
                [
                    (-0.969 - 0.089 * j, s * 0.471, 0.219 - 0.041 * j),
                    (-1.012 - 0.121 * j, s * 0.554, 0.084),
                    (-1.13 - 0.113 * j, s * 0.626, -0.022),
                    at(0.181, 0.45 - 0.21 * j, 0.42),
                ],
                [0.032, 0.094, 0.098, 0.046],
            )
    else:
        for j in range(4):
            strand(
                "hips",
                "Muscle",
                [
                    (0.549 + 0.135 * j, s * 0.392, 0.029),
                    (0.838 + 0.091 * j, s * 0.521, -0.039),
                    (1.11 + 0.068 * j, s * 0.555, -0.154),
                    at(0.21, 0.37 - 0.26 * j, 0.48),
                ],
                [0.049, 0.09, 0.09, 0.034],
            )
    origin = -1.473 if fore else 1.195
    for k in (-1, 0, 1):
        strand(
            pair("brachial", "sciatic"),
            "Nerve",
            [
                (origin + k * 0.125, 0, cord(origin + k * 0.125)),
                (origin, s * 0.243, cord(origin) - 0.086),
                root,
                at(0.174, 0.17 * k, -0.058),
                at(0.279, 0.27 * k, -0.173),
                at(wrist, 0, -0.29),
            ],
            [0.014, 0.021, 0.027, 0.019, 0.015, 0.011],
            38,
            12,
        )


def trunk():
    for s in SIDES:
        for j in range(4):
            f = j / 3
            strand(
                "neck_muscles",
                "Muscle",
                [
                    (-2.564, s * 0.1, 0.143 - 0.139 * f),
                    (-2.301, s * (0.112 + 0.024 * f), 0.092 - 0.164 * f),
                    (-2.012, s * 0.129, 0.026 - 0.143 * f),
                    (-1.738, s * 0.213, 0.061 - 0.265 * f),
                    (-1.312, s * 0.319, 0.22 - 0.467 * f),
                ],
                [0.032, 0.051, 0.052, 0.067, 0.056],
                35,
                14,
            )
        for j in range(7):
            x = -0.56 + 0.195 * j
            breadth = 1 - 0.32 * max(0, x) ** 2
            sweep(
                "abdominal",
                "Muscle",
                [
                    (x - 0.151, s * 0.836 * breadth, 0.167, 0.018, 0.014),
                    (x - 0.098, s * 0.926 * breadth, 0.072, 0.107, 0.043),
                    (x, s * 0.889 * breadth, -0.091, 0.112, 0.048),
                    (x + 0.088, s * 0.635, -0.24, 0.103, 0.058),
                    (x + 0.18, s * 0.349, -0.329, 0.117, 0.043),
                    (x + 0.2, s * 0.035, -0.384, 0.082, 0.02),
                ],
                24,
                16,
            )
        strand(
            "tail_muscles",
            "Muscle",
            [
                (1.16, s * 0.214, -0.158),
                (1.399, s * 0.105, -0.167),
                (1.603, s * 0.054, -0.216),
                (1.814, s * 0.031 - 0.02, -0.229),
                (1.98, -0.04, -0.217),
            ],
            [0.083, 0.095, 0.071, 0.044, 0.011],
        )


def nerves():
    for s in SIDES:
        for x, y, z, r in [
            (-2.858, 0.017, 0.169, 0.028),
            (-2.732, 0.035, 0.19, 0.063),
            (-2.622, 0.029, 0.168, 0.049),
            (-2.544, 0.02, 0.153, 0.038),
        ]:
            oval(
                "brain", "Brain", (x, s * y, z), (r * 1.38, r, r * 0.94), lat=15, lon=24
            )
        line(
            "optic",
            "Nerve",
            [
                (-2.63, s * 0.022, 0.164),
                (-2.723, s * 0.053, 0.143),
                (-2.799, s * 0.134, 0.181),
                (-2.842, s * 0.184, 0.206),
            ],
            0.017,
        )
        for j in range(11):
            x = -1.31 + 0.235 * j
            y = 1.045 - 0.32 * x * x
            pts = [
                (x, 0, cord(x)),
                (x + 0.013, s * 0.23, cord(x) - 0.022),
                (x + 0.09, s * y * 0.72, cord(x) * 0.59),
                (x + 0.164, s * y, 0.032),
                (x + 0.179, s * y * 0.94, -0.183),
            ]
            line("spinal_nerves", "Nerve", pts, 0.014, 22, 9)
            for d in (-1, 1):
                line(
                    "spinal_nerves",
                    "Axon",
                    [
                        pts[2],
                        (x + d * 0.102, s * y * 0.831, 0.136),
                        (x + d * 0.182, s * y * 0.968, 0.067),
                    ],
                    0.007,
                    12,
                    7,
                )
    path = []
    for i in range(60):
        x = -2.546 + 4.517 * i / 59
        path.append((x, 0, cord(x)))
    strand(
        "spinal_cord", "Nerve", path, [0.027 - i * 0.00023 for i in range(60)], 144, 14
    )


def heart():
    # The ventricle points caudally between paired atria.
    sweep(
        "heart",
        "Heart",
        [
            (-1.004, 0, -0.176, 0.108, 0.096),
            (-0.918, 0, -0.177, 0.191, 0.128),
            (-0.798, 0, -0.194, 0.17, 0.137),
            (-0.694, 0.01, -0.191, 0.084, 0.082),
            (-0.617, 0.036, -0.157, 0.006, 0.012),
        ],
        42,
        36,
    )
    oval("heart", "Sinus", (-0.852, 0.047, -0.039), (0.123, 0.163, 0.088))
    for s in SIDES:
        oval("heart", "Atria", (-0.995, s * 0.158, -0.093), (0.136, 0.129, 0.111))
        for j in range(4):
            d = j * 0.042
            line(
                "heart",
                "Artery",
                [
                    (-1 + d, s * 0.179, -0.203),
                    (-0.94 + d, s * 0.156, -0.244 + d * 0.2),
                    (-0.905 + d, s * 0.082, -0.294),
                    (-0.83 + d, s * 0.051, -0.315 + d * 0.31),
                ],
                0.0054,
                19,
                7,
            )
        # Paired systemic arches, branches to the head and pulmonary vessels.
        strand(
            "vessels",
            "Artery",
            [
                (-0.919, s * 0.051, -0.198),
                (-1.123, s * 0.059, -0.153),
                (-1.209, s * 0.16, 0.024),
                (-1.081, s * 0.242, 0.157),
                (-0.704, s * 0.17, 0.204),
                (-0.383, s * 0.033, 0.218),
                (-0.174, 0, 0.214),
            ],
            [0.049, 0.046, 0.037, 0.033, 0.031, 0.025, 0.022],
            45,
        )
        line(
            "vessels",
            "Artery",
            [
                (-1.193, s * 0.128, 0.014),
                (-1.572, s * 0.097, 0.019),
                (-2.123, s * 0.062, 0.026),
                (-2.539, s * 0.038, 0.099),
            ],
            0.016,
            32,
            9,
        )
        line(
            "vessels",
            "Sinus",
            [
                (-0.859, s * 0.096, -0.083),
                (-0.759, s * 0.202, 0.017),
                (-0.674, s * 0.365, 0.152),
                (-0.642, s * 0.52, 0.276),
            ],
            0.034,
        )
        line(
            "vessels",
            "Artery",
            [
                (-1.142, s * 0.056, -0.108),
                (-1.281, s * 0.282, -0.032),
                (-1.319, s * 0.477, -0.061),
                (-1.421, s * 0.808, -0.085),
            ],
            0.024,
        )
    strand(
        "vessels",
        "Artery",
        [
            (-0.19, 0, 0.214),
            (0.096, 0, 0.246),
            (0.597, 0, 0.237),
            (1.098, 0, 0.132),
            (1.499, 0, -0.113),
        ],
        [0.031, 0.031, 0.027, 0.021, 0.009],
    )


def lungs():
    # A ringed trachea divides in front of the heart.
    air = [
        (-2.685, 0, 0.025),
        (-2.429, -0.024, -0.036),
        (-2.134, -0.07, -0.092),
        (-1.852, -0.078, -0.12),
        (-1.609, -0.045, -0.099),
        (-1.434, 0, -0.059),
    ]
    line("trachea", "Cartilage", air, 0.043, 47, 20, 1)
    for i in range(33):
        p = V(spline(air, i / 33))
        oval("trachea", "Joint", p, (0.012, 0.048, 0.048), lat=9, lon=16)
    for s, tag in [(-1, "left_lung"), (1, "right_lung")]:
        line(
            "trachea",
            "Cartilage",
            [
                air[-1],
                (-1.361, s * 0.163, -0.026),
                (-1.191, s * 0.348, 0.104),
                (-0.968, s * 0.488, 0.212),
            ],
            0.038,
            24,
            16,
            1,
        )
        sweep(
            tag,
            "Lung",
            [
                (-1.206, s * 0.452, 0.188, 0.041, 0.041),
                (-0.964, s * 0.522, 0.249, 0.209, 0.121),
                (-0.64, s * 0.531, 0.329, 0.31, 0.168),
                (-0.214, s * 0.516, 0.363, 0.365, 0.182),
                (0.195, s * 0.474, 0.34, 0.346, 0.184),
                (0.594, s * 0.438, 0.266, 0.293, 0.154),
                (0.924, s * 0.369, 0.188, 0.243, 0.123),
                (1.219, s * 0.297, 0.119, 0.095, 0.078),
                (1.29, s * 0.268, 0.076, 0.009, 0.009),
            ],
            72,
            44,
        )
        # Index the same rings used by the lung loft so that each
        # branching vessel hugs the surface, including at the tapered ends.
        tissue = batches[tag, "Lung"].verts
        for row in range(10, 59, 7):
            main, twig = [], []
            for k in range(16):
                col = 11 + s * (9 - k)
                main.append(tissue[(row + k // 4) * 45 + col])
                if k >= 6:
                    twig.append(tissue[(row + 1 - (k - 6) // 3) * 45 + col])
            strand(
                tag,
                "Pulmonary vein",
                main,
                [0.011 - 0.00054 * k for k in range(len(main))],
                30,
                9,
            )
            strand(
                tag,
                "Pulmonary vein",
                twig,
                [0.006 - 0.00045 * k for k in range(len(twig))],
                21,
                8,
            )
        # Slope each lung inwards to follow the rib vault.
        for mat in ("Lung", "Pulmonary vein"):
            verts = batches[tag, mat].verts
            for p in verts:
                p.z -= 0.042 + 0.31 * max(0, abs(p.y) - 0.405) + 0.031 * p.x
                p.y *= 0.886
    line(
        "esophagus",
        "Gut",
        [
            (-2.682, 0, 0.073),
            (-2.295, 0.048, 0.036),
            (-1.957, 0.048, -0.014),
            (-1.578, 0.066, 0.031),
            (-1.204, 0.013, 0.13),
            (-0.892, -0.243, 0.119),
            (-0.74, -0.494, 0.053),
        ],
        0.073,
        49,
        22,
    )


def viscera():
    oval("tongue", "Atria", (-2.836, 0, 0.026), (0.198, 0.121, 0.039))
    for s in SIDES:
        oval("salt_glands", "Gland", (-2.709, s * 0.135, 0.204), (0.091, 0.053, 0.062))
        line(
            "salt_glands",
            "Gland",
            [
                (-2.726, s * 0.145, 0.233),
                (-2.793, s * 0.159, 0.244),
                (-2.846, s * 0.151, 0.201),
            ],
            0.013,
        )
        sweep(
            "liver",
            "Liver",
            [
                (-0.907, s * 0.372, -0.148, 0.084, 0.072),
                (-0.734, s * 0.459, -0.129, 0.217, 0.151),
                (-0.454, s * 0.413, -0.133, 0.298, 0.202),
                (-0.183, s * 0.345, -0.134, 0.307, 0.213),
                (0.039, s * 0.297, -0.149, 0.229, 0.152),
                (0.216, s * 0.26, -0.157, 0.042, 0.049),
            ],
            42,
            30,
        )
        sweep(
            "kidneys",
            "Renal",
            [
                (0.719, s * 0.251, 0.106, 0.057, 0.047),
                (0.878, s * 0.248, 0.071, 0.129, 0.091),
                (1.044, s * 0.268, 0.038, 0.135, 0.103),
                (1.213, s * 0.201, -0.01, 0.105, 0.064),
                (1.301, s * 0.163, -0.047, 0.018, 0.032),
            ],
            29,
            19,
        )
        line(
            "bladder",
            "Gland",
            [
                (1.038, s * 0.243, -0.018),
                (1.255, s * 0.149, -0.143),
                (1.422, s * 0.052, -0.228),
            ],
            0.015,
        )
        oval("bladder", "Gland", (1.173, s * 0.086, -0.248), (0.261, 0.123, 0.102))
    oval("liver", "Liver", (-0.415, 0, -0.218), (0.184, 0.305, 0.098))
    oval("gallbladder", "Bile", (-0.286, 0.411, -0.308), (0.118, 0.081, 0.052))
    line(
        "gallbladder",
        "Bile",
        [(-0.302, 0.465, -0.284), (-0.122, 0.561, -0.163), (0.058, 0.581, -0.107)],
        0.018,
    )
    sweep(
        "stomach",
        "Gut",
        [
            (-0.747, -0.481, 0.067, 0.091, 0.084),
            (-0.619, -0.576, 0.047, 0.128, 0.122),
            (-0.338, -0.649, 0.021, 0.167, 0.145),
            (-0.005, -0.659, 0.015, 0.161, 0.152),
            (0.171, -0.601, 0.011, 0.132, 0.114),
            (0.111, -0.497, 0.046, 0.118, 0.113),
            (-0.015, -0.29, 0.075, 0.09, 0.094),
            (-0.044, 0.035, 0.071, 0.076, 0.076),
        ],
        58,
        28,
    )
    oval("spleen", "Renal", (0.121, -0.096, 0.05), (0.085, 0.071, 0.087))
    sweep(
        "pancreas",
        "Yolk",
        [
            (-0.027, -0.333, 0.135, 0.027, 0.025),
            (0.046, -0.136, 0.122, 0.068, 0.049),
            (0.031, 0.159, 0.116, 0.065, 0.053),
            (0.082, 0.377, 0.071, 0.061, 0.033),
            (0.13, 0.567, 0.024, 0.019, 0.019),
        ],
        29,
        16,
    )
    coils = [
        (-0.041, 0.027, 0.073),
        (-0.096, 0.338, 0.104),
        (-0.126, 0.679, 0.041),
        (0.065, 0.764, -0.086),
        (0.26, 0.645, -0.101),
        (0.341, 0.287, -0.139),
        (0.241, -0.053, -0.197),
        (0.353, -0.527, -0.161),
        (0.491, -0.571, -0.124),
        (0.517, -0.187, -0.171),
        (0.519, 0.406, -0.17),
        (0.647, 0.529, -0.117),
        (0.711, 0.213, -0.142),
        (0.707, -0.223, -0.211),
        (0.787, -0.416, -0.117),
        (0.916, -0.349, -0.117),
        (0.907, 0.098, -0.146),
        (0.851, 0.402, -0.107),
        (0.958, 0.498, -0.076),
    ]
    line("intestine", "Bowel", coils, 0.082, 148, 21, 1)
    sweep(
        "colon",
        "Gut",
        [
            (0.96, 0.484, -0.083, 0.083, 0.076),
            (0.673, 0.649, -0.054, 0.136, 0.123),
            (0.405, 0.544, 0.026, 0.121, 0.11),
            (0.335, 0.14, 0.049, 0.114, 0.105),
            (0.398, -0.318, 0.044, 0.112, 0.116),
            (0.577, -0.591, -0.031, 0.128, 0.131),
            (0.876, -0.509, -0.072, 0.124, 0.114),
            (1.16, -0.227, -0.121, 0.106, 0.094),
            (1.392, 0, -0.163, 0.084, 0.067),
            (1.678, 0, -0.198, 0.047, 0.045),
        ],
        80,
        24,
    )


def build():
    for name, hexcolor in [
        ("Joint", "e3daba"),
        ("Cartilage", "bea689"),
        ("Axon", "ffde7a"),
        ("Atria", "a34052"),
        ("Sinus", "594b82"),
        ("Artery", "b23035"),
        ("Pulmonary vein", "9e4854"),
        ("Gland", "e6c094"),
        ("Renal", "89334b"),
        ("Bile", "71904a"),
        ("Yolk", "d2984f"),
        ("Bowel", "d58261"),
    ]:
        pigment(name, hexcolor, 0.43, relief="pores.png", strength=0.15)
    skull()
    axial()
    for s in SIDES:
        limb(True, s)
        limb(False, s)
    trunk()
    nerves()
    heart()
    lungs()
    viscera()
