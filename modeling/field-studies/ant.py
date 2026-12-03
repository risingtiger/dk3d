"""Australian green tree ant major worker. The waist has one node, legs meet the middle body."""

from math import sin, cos, pi, exp
from random import Random
from mathutils import Vector as V
from forms import loft, strand, lens
from anatomy_mesh import sweep, spline, line, oval, UP, TAU
from studio import pigment

ENVELOPE = {
    "head",
    "chest",
    "waist",
    "belly",
    "jaws",
    "feelers",
    "front_pair",
    "middle_pair",
    "rear_pair",
    "feet",
}
SLUG = "green-tree-ant"
GASTER = [
    (0.79, 0, 1.03, 0.07, 0.08),
    (0.87, 0, 1.05, 0.242, 0.236),
    (1.05, 0, 1.11, 0.381, 0.356),
    (1.36, 0.02, 1.18, 0.461, 0.427),
    (1.69, 0.043, 1.20, 0.44, 0.419),
    (1.93, 0.069, 1.21, 0.344, 0.34),
    (2.14, 0.09, 1.20, 0.204, 0.225),
    (2.29, 0.106, 1.17, 0.08, 0.095),
    (2.34, 0.11, 1.14, 0.006, 0.006),
]
HEAD = [
    (-2.01, 0, 1.05, 0.024, 0.054),
    (-1.95, 0, 1.10, 0.22, 0.153),
    (-1.80, 0, 1.17, 0.324, 0.243),
    (-1.58, 0, 1.22, 0.374, 0.284),
    (-1.35, 0, 1.24, 0.384, 0.269),
    (-1.20, 0, 1.23, 0.295, 0.207),
    (-1.12, 0, 1.20, 0.15, 0.12),
    (-1.06, 0, 1.18, 0.04, 0.057),
]
THORAX = [
    (-1.19, 0, 1.15, 0.065, 0.071),
    (-1.05, 0, 1.14, 0.097, 0.11),
    (-0.91, 0, 1.12, 0.188, 0.225),
    (-0.74, 0, 1.11, 0.237, 0.252),
    (-0.49, 0, 1.07, 0.205, 0.194),
    (-0.24, 0, 0.996, 0.144, 0.168),
    (-0.05, 0, 0.943, 0.148, 0.152),
    (0.115, 0, 0.953, 0.168, 0.182),
    (0.276, 0, 0.926, 0.160, 0.183),
    (0.38, 0, 0.881, 0.123, 0.143),
    (0.425, 0, 0.855, 0.057, 0.078),
]
WAIST = [
    (0.36, 0, 0.846, 0.075, 0.080),
    (0.43, 0, 0.85, 0.066, 0.074),
    (0.58, 0, 0.914, 0.096, 0.105),
    (0.66, 0, 0.977, 0.113, 0.131),
    (0.735, 0, 0.979, 0.098, 0.111),
    (0.84, 0, 1.014, 0.068, 0.070),
    (0.91, 0, 1.04, 0.078, 0.074),
]


def section(x, y, z):
    return (min(1, max(0, (x + 2.26) / 4.60)), (z - 0.95) / 0.48, abs(y))


def feet():
    for s in (-1, 1):
        for j, (base, knee, ankle, tip) in enumerate(
            [
                (
                    (-0.78, 0.14, 1.01),
                    (-1.17, 0.59, 0.91),
                    (-1.30, 0.94, 0.27),
                    (-1.69, 1.14, 0.13),
                ),
                (
                    (-0.25, 0.12, 0.96),
                    (-0.14, 0.81, 1.04),
                    (-0.22, 1.49, 0.235),
                    (-0.49, 1.76, 0.10),
                ),
                (
                    (0.12, 0.12, 0.87),
                    (0.82, 0.84, 0.96),
                    (1.41, 1.40, 0.242),
                    (1.72, 1.65, 0.118),
                ),
            ]
        ):

            def side(p):
                return V((p[0] + (0.18 * (j - 1) if s > 0 else 0), s * p[1], p[2]))

            hip, knee, ankle, end = map(side, [base, knee, ankle, tip])
            trochanter = hip.lerp(knee, 0.25) - UP * 0.11
            part = ["front_pair", "middle_pair", "rear_pair"][j]
            strand(
                part,
                "Chestnut",
                [hip, hip.lerp(trochanter, 0.50), trochanter],
                [0.086, 0.076, 0.048],
            )
            strand(
                part,
                "Amber leg",
                [
                    trochanter,
                    trochanter.lerp(knee, 0.24),
                    trochanter.lerp(knee, 0.61),
                    knee,
                ],
                [0.044, 0.065, 0.068, 0.037],
                30,
                18,
            )
            strand(
                part,
                "Amber leg",
                [knee, knee.lerp(ankle, 0.12), knee.lerp(ankle, 0.71), ankle],
                [0.042, 0.043, 0.035, 0.026],
                25,
            )
            for h in (knee, ankle):
                oval(part, "Chestnut", h, (0.040, 0.037, 0.041), lat=10, lon=14)
            p = ankle
            for k, t in enumerate([0.40, 0.63, 0.79, 0.91, 1]):
                q = ankle.lerp(end, t) - UP * (0.025 * sin(pi * t))
                r = 0.025 * (1 - 0.085 * k)
                strand(
                    "feet",
                    "Honey",
                    [p, p.lerp(q, 0.25), q],
                    [r * 0.78, r, r * 0.70],
                    9,
                    10,
                )
                p = q
            for f in (-1, 1):
                forward = (end - ankle).normalized()
                claw = end + forward * 0.055 + V((f * 0.017, 0, -0.021))
                strand(
                    "feet",
                    "Jaw horn",
                    [end, claw, claw + UP * 0.013],
                    [0.014, 0.009, 0.002],
                    7,
                    7,
                )
            strand(
                "hip_pull",
                "Muscle",
                [hip, trochanter, hip.lerp(trochanter, 0.50) - UP * 0.01],
                [0.052, 0.026, 0.034],
            )
            strand(
                "leg_pull",
                "Muscle",
                [trochanter, trochanter.lerp(knee, 0.36), knee],
                [0.026, 0.051, 0.021],
            )
            strand(
                "shin_pull",
                "Muscle",
                [knee, knee.lerp(ankle, 0.33), ankle],
                [0.025, 0.031, 0.012],
            )
            line(
                "leg_nerves",
                "Nerve",
                [(base[0], 0, base[2]), hip, trochanter, knee, ankle, end],
                0.014,
                30,
                8,
            )
            line(
                "leg_air",
                "Air tube",
                [(base[0], s * 0.09, base[2] + 0.11), hip, trochanter, knee, ankle],
                0.017,
                30,
                8,
            )


def face():
    for s in (-1, 1):
        # A curved, toothed cutting edge opposes the second jaw.
        keys = [
            (-1.91, s * 0.22, 1.05, 0.093, 0.071),
            (-2.025, s * 0.247, 1.00, 0.088, 0.062),
            (-2.16, s * 0.203, 0.955, 0.080, 0.053),
            (-2.25, s * 0.126, 0.934, 0.055, 0.034),
            (-2.30, s * 0.045, 0.947, 0.008, 0.009),
        ]
        sweep("jaws", "Jaw horn", keys, 40, 20)
        for j in range(6):
            t = 0.21 + 0.116 * j
            x, y, z, w, h = spline(keys, t)
            strand(
                "jaws",
                "Jaw horn",
                [
                    (x, y, z),
                    (x + 0.026, y - s * w * 0.68, z),
                    (x + 0.023, y - s * (w + 0.031), z + 0.012),
                ],
                [0.025, 0.022, 0.0025],
                7,
                8,
            )
        c = V((-1.565, s * 0.344, 1.295))
        n = V((-0.08, s * 0.94, 0.32)).normalized()
        a, b, n = lens("eyes", "Eye facets", c, n, 0.139, 0.124, 0.062)
        # Individual facets across the cornea, with a fine reticulum between lenses.
        for row in range(-7, 8):
            for col in range(-8, 9):
                x = (col + 0.5 * (row % 2)) * 0.117
                y = row * 0.125
                r = x * x + y * y
                if r > 0.88:
                    continue
                h = 0.062 * (1 - r) ** 0.62
                point = c + n * h + a * x * 0.139 + b * y * 0.124
                norm = (n + a * x * 0.37 + b * y * 0.41).normalized()
                horiz = (a - norm * norm.dot(a)).normalized()
                vert = norm.cross(horiz)
                oval(
                    "eyes",
                    "Lens caps",
                    point,
                    (0.008, 0.0077, 0.0027),
                    (horiz, vert, norm),
                    lat=5,
                    lon=6,
                )
        socket = V((-1.884, s * 0.135, 1.306))
        elbow = V((-2.28, s * 0.57, 1.71))
        far = V((-2.94 + 0.11 * s, s * 0.92, 1.44 + 0.13 * s))
        oval("feelers", "Chestnut", socket, (0.057, 0.058, 0.047))
        strand(
            "feelers",
            "Wax amber",
            [socket, socket.lerp(elbow, 0.16), socket.lerp(elbow, 0.80), elbow],
            [0.036, 0.028, 0.032, 0.040],
        )

        def flag(t):
            return elbow.lerp(far, t) + V(
                (0, 0.04 * s * sin(pi * t), 0.085 * sin(pi * t))
            )

        for j in range(36):
            t = (j + 0.5) / 36
            center = flag(t)
            tangent = (flag(min(1, t + 0.005)) - flag(max(0, t - 0.005))).normalized()
            across = UP.cross(tangent).normalized()
            radial = across * cos(j * 2.4) + tangent.cross(across) * sin(j * 2.4)
            root = center + radial * (0.027 * (1 - 0.39 * t))
            strand(
                "feelers",
                "Fine hair",
                [
                    root,
                    root + radial * 0.012 + tangent * 0.008,
                    root + radial * 0.019 + tangent * 0.016,
                ],
                [0.0017, 0.0010, 0.0002],
                3,
                5,
            )
        for j in range(11):
            p, q = flag(j / 11), flag((j + 1) / 11)
            r = 0.034 * (1 - 0.43 * j / 11)
            strand(
                "feelers",
                "Honey",
                [p, p.lerp(q, 0.33), p.lerp(q, 0.78), q],
                [r * 0.75, r, r * 0.95, r * 0.74],
                10,
                10,
            )
        line(
            "feeler_nerves",
            "Nerve",
            [(-1.56, s * 0.06, 1.29), socket, elbow, flag(0.48), far],
            0.012,
            38,
            8,
        )
        line(
            "eye_nerves",
            "Nerve",
            [(-1.52, s * 0.04, 1.26), (-1.50, s * 0.18, 1.29), c],
            0.037,
        )
        for j in range(6):
            t = j / 5
            strand(
                "jaw_pull",
                "Muscle",
                [
                    (-1.28 - 0.13 * t, s * (0.13 + 0.11 * t), 1.22 + 0.07 * t),
                    (-1.53, s * (0.14 + 0.105 * t), 1.20 + 0.08 * t),
                    (-1.84, s * 0.20, 1.10),
                    (-1.93, s * 0.19, 1.044),
                ],
                [0.04, 0.061, 0.033, 0.017],
                24,
                12,
            )


def inside():
    oval("brain", "Brain", (-1.54, 0, 1.285), (0.164, 0.177, 0.094))
    cord = [
        (-1.57, 0, 1.27),
        (-1.57, 0.032, 1.12),
        (-1.33, 0, 1.09),
        (-1.08, 0, 1.14),
        (-0.80, 0, 1.00),
        (-0.33, 0, 0.91),
        (0.18, 0, 0.84),
        (0.40, 0, 0.85),
        (0.65, 0, 0.94),
        (0.91, 0, 1.00),
        (1.45, 0, 0.93),
        (2.10, 0.08, 1.12),
    ]
    line("nerve_cord", "Nerve", cord, 0.024, 75)
    for x, z, r in [
        (-0.80, 1, 0.077),
        (-0.32, 0.91, 0.064),
        (0.15, 0.85, 0.065),
        (1.2, 0.93, 0.059),
        (1.58, 0.97, 0.053),
        (1.91, 1.02, 0.043),
    ]:
        oval("nerve_knots", "Brain", (x, 0, z), (r * 1.15, r, r * 0.72))
    gut = [
        (-1.94, 0, 1.06),
        (-1.57, 0, 1.17),
        (-1.08, 0, 1.16),
        (-0.72, 0, 1.13),
        (-0.18, 0, 0.98),
        (0.38, 0, 0.87),
        (0.65, 0, 0.96),
        (0.91, 0, 1.05),
        (1.25, 0.01, 1.16),
    ]
    line("food_tube", "Gut", gut, 0.034, 64)
    oval("crop", "Gut", (1.28, -0.035, 1.16), (0.32, 0.228, 0.222))
    sweep(
        "stomach",
        "Liver",
        [
            (1.52, 0, 1.17, 0.060, 0.062),
            (1.61, 0.04, 1.18, 0.122, 0.126),
            (1.76, 0.079, 1.21, 0.157, 0.148),
            (1.89, 0.10, 1.24, 0.069, 0.067),
        ],
    )
    line(
        "gut",
        "Gut",
        [
            (1.88, 0.10, 1.24),
            (1.94, -0.04, 1.16),
            (1.86, -0.12, 1.09),
            (1.82, 0.015, 1.06),
            (1.98, 0.135, 1.12),
            (2.18, 0.10, 1.16),
        ],
        0.041,
        44,
    )
    heart = [
        (1.0, 0, 1.34),
        (1.24, 0, 1.49),
        (1.55, 0.03, 1.54),
        (1.87, 0.06, 1.48),
        (2.12, 0.09, 1.36),
    ]
    line("heart", "Heart", heart, 0.041, 38)
    for t in (0.14, 0.37, 0.60, 0.83):
        x, y, z = spline(heart, t)
        oval("heart", "Heart", (x, y, z), (0.075, 0.061, 0.044), lat=10, lon=14)
    for s in (-1, 1):
        strand(
            "body_pull",
            "Muscle",
            [
                (-0.94, s * 0.055, 1.16),
                (-0.71, s * 0.103, 1.20),
                (-0.31, s * 0.071, 1.04),
                (0.18, s * 0.064, 0.99),
                (0.40, s * 0.035, 0.88),
            ],
            [0.045, 0.088, 0.056, 0.065, 0.025],
            40,
            15,
        )
        for j in range(6):
            t = 0.20 + j * 0.095
            x, y, z, w, h = spline(GASTER, t)
            strand(
                "belly_pull",
                "Muscle",
                [
                    (x, y + s * w * 0.48, z + h * 0.70),
                    (x + 0.06, y + s * w * 0.75, z + h * 0.13),
                    (x + 0.11, y + s * w * 0.61, z - h * 0.47),
                ],
                [0.029, 0.041, 0.019],
                14,
                9,
            )
        trachea = [
            (-1.76, s * 0.13, 1.23),
            (-1.42, s * 0.20, 1.22),
            (-1.10, s * 0.036, 1.17),
            (-0.83, s * 0.11, 1.15),
            (-0.40, s * 0.11, 1.04),
            (0.11, s * 0.09, 0.96),
            (0.39, s * 0.036, 0.88),
            (0.69, s * 0.060, 0.99),
            (0.91, s * 0.13, 1.07),
            (1.22, s * 0.26, 1.18),
            (1.60, s * 0.32, 1.20),
            (1.93, s * 0.26, 1.23),
            (2.18, s * 0.13, 1.21),
        ]
        strand(
            "air_trunks",
            "Air tube",
            trachea,
            [
                0.018,
                0.031,
                0.021,
                0.036,
                0.038,
                0.031,
                0.018,
                0.021,
                0.028,
                0.046,
                0.048,
                0.036,
                0.016,
            ],
            74,
            12,
        )
        for j in range(1, 29):
            t = j / 30
            p = V(spline(trachea, t))
            h = 0.09 if t < 0.64 else 0.17
            side = 1 if j % 2 else -1
            q = p + V((0.05, -s * h * 0.36, h * side))
            line(
                "air_twigs",
                "Air twig",
                [p, p.lerp(q, 0.45) + V((-0.015, 0, 0)), q],
                0.013,
                8,
                7,
            )
            for f in (-1, 1):
                strand(
                    "air_twigs",
                    "Air twig",
                    [q, q + V((0.035 * f, -s * 0.038, 0.021 * side))],
                    [0.008, 0.003],
                    5,
                    6,
                )
        for x in [-0.40, 0.19, 1.03, 1.33, 1.63, 1.88, 2.05]:
            keys = THORAX if x < 0.5 else GASTER
            lo, hi = 0, 1
            for _ in range(14):
                t = (lo + hi) / 2
                if spline(keys, t)[0] < x:
                    lo = t
                else:
                    hi = t
            x, y, z, w, h = spline(keys, t)
            p = V((x, y + s * w * 0.974, z - h * 0.17))
            oval("air_doors", "Chestnut", p, (0.028, 0.009, 0.014), lat=9, lon=14)
            line(
                "air_ports",
                "Air tube",
                [p, (x, y + s * w * 0.77, z), (x, y + s * w * 0.65, z + 0.014)],
                0.026,
                10,
                9,
            )


def build():
    pigment(
        "Wax amber",
        "b65a31",
        0.32,
        "amber",
        "amber-normal",
        0.40,
        rough_map="amber-rough",
    )
    pigment(
        "Head cuticle",
        "a45132",
        0.30,
        "red-capsule",
        "red-capsule-normal",
        0.46,
        rough_map="red-capsule-rough",
    )
    pigment(
        "Amber leg",
        "c47c3b",
        0.30,
        "amber-leg",
        "amber-leg-normal",
        0.30,
        rough_map="amber-leg-rough",
    )
    pigment(
        "Green cuticle",
        "a3bd60",
        0.33,
        "green-shell",
        "green-shell-normal",
        0.43,
        rough_map="green-shell-rough",
    )
    pigment("Chestnut", "8a412c", 0.32)
    pigment("Honey", "c99a59", 0.32)
    pigment("Jaw horn", "874524", 0.30, relief="pores.png", strength=0.22)
    pigment("Eye facets", "2b201e", 0.29)
    pigment("Lens caps", "433a2e", 0.22)
    pigment("Fine hair", "d9bf83", 0.48)
    pigment("Air tube", "c6cfd1", 0.38, relief="fibers.png", strength=0.18)
    pigment("Air twig", "adc4c9", 0.40)

    def cheek(t, a, y, z):
        # Broad, gently flattened cheeks of a worker with strong closing muscles.
        height = sin(a)
        # Frontal carinae flank the antennal sockets; a shallow midline divides them.
        front = exp(-(((t - 0.28) / 0.235) ** 4)) * max(0, height)
        carina = 0.085 * exp(-(((abs(cos(a)) - 0.44 + 0.13 * t) / 0.12) ** 2))
        sulcus = 0.038 * exp(-((cos(a) / 0.18) ** 2))
        return y * (1 + 0.17 * sin(2 * a) ** 2), z * (
            1 + 0.12 * sin(2 * a) ** 2 + front * (carina - sulcus)
        )

    loft("head", "Head cuticle", HEAD, deform=cheek)
    loft("chest", "Wax amber", THORAX)
    loft("waist", "Wax amber", WAIST, 50, 44)

    def plates(t, a, y, z):
        groove = sum(
            0.023 * exp(-(((t - edge - 0.014 * cos(a)) / 0.011) ** 2))
            for edge in (0.27, 0.50, 0.69, 0.84)
        )
        return y * (1 - groove), z * (1 - groove)

    loft("belly", "Green cuticle", GASTER, 160, 72, plates)
    rand = Random(52)
    for k in range(132):
        t = rand.uniform(0.13, 0.93)
        a = rand.uniform(0, TAU)
        x, y, z, w, h = spline(GASTER, t)
        d = V((0.27, cos(a), sin(a))).normalized()
        p = V((x, y + w * cos(a), z + h * sin(a)))
        length = rand.uniform(0.016, 0.037)
        strand(
            "belly",
            "Fine hair",
            [p, p + d * length * 0.68, p + d * length + V((0.009, 0, 0))],
            [0.002, 0.0014, 0.0003],
            4,
            5,
        )
    for k in range(85):
        t = rand.uniform(0.19, 0.78)
        a = rand.uniform(0, TAU)
        x, y, z, w, h = spline(HEAD, t)
        dy, dz = cheek(t, a, w * cos(a), h * sin(a))
        radial = V((-0.15, cos(a), sin(a))).normalized()
        base = V((x, y + dy, z + dz))
        lean = V((0.019, 0, 0.003))
        strand(
            "head",
            "Fine hair",
            [base, base + radial * 0.012 + lean * 0.40, base + radial * 0.015 + lean],
            [0.0016, 0.0010, 0.0003],
            3,
            5,
        )
    feet()
    face()
    inside()
