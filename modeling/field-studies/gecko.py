"""Phelsuma grandis. A single snout-to-tip loft carries the dorsal pigment and ventral scales."""

from math import sin, cos, pi, exp
from mathutils import Vector as V
from forms import loft, strand, lens, rim
from anatomy_mesh import sweep, spline, line, oval, patch, UP, TAU
from studio import pigment

ENVELOPE = {"head", "back", "tail", "front_legs", "hind_legs", "toes"}
SLUG = "giant-day-gecko"
SKIN_MATERIALS = {"Dorsal scales", "Limb scales"}
# Snout, orbits, jaw angles, neck, rib cage, pelvis, and tapering tail.
BODY = [
    (-3.16, 0.03, 1.01, 0.009, 0.012),
    (-3.10, 0.02, 1.015, 0.155, 0.105),
    (-2.94, 0.01, 1.04, 0.275, 0.16),
    (-2.70, 0.00, 1.09, 0.36, 0.213),
    (-2.43, 0, 1.12, 0.416, 0.272),
    (-2.18, 0.01, 1.08, 0.445, 0.266),
    (-1.94, 0.04, 1.01, 0.385, 0.224),
    (-1.65, 0.08, 0.92, 0.344, 0.236),
    (-1.36, 0.105, 0.87, 0.41, 0.315),
    (-1.02, 0.14, 0.84, 0.459, 0.355),
    (-0.58, 0.14, 0.79, 0.493, 0.365),
    (-0.15, 0.095, 0.74, 0.457, 0.331),
    (0.24, 0.015, 0.69, 0.393, 0.290),
    (0.62, -0.06, 0.66, 0.358, 0.242),
    (0.92, -0.11, 0.64, 0.304, 0.217),
    (1.24, -0.12, 0.59, 0.236, 0.19),
    (1.65, -0.04, 0.51, 0.20, 0.159),
    (2.05, 0.14, 0.426, 0.155, 0.126),
    (2.45, 0.43, 0.35, 0.123, 0.099),
    (2.80, 0.77, 0.32, 0.085, 0.077),
    (3.15, 1.05, 0.35, 0.051, 0.05),
    (3.47, 1.14, 0.42, 0.024, 0.026),
    (3.67, 1.09, 0.48, 0.003, 0.004),
]


def section(x, y, z):
    return (min(1, max(0, (x + 3.16) / 6.83)), (z - 0.53) / 0.44, abs(y))


def at(x):
    lo, hi = 0, 1
    for _ in range(17):
        t = (lo + hi) / 2
        if spline(BODY, t)[0] < x:
            lo = t
        else:
            hi = t
    return spline(BODY, (lo + hi) / 2)


def surface(x, s, zfrac):
    _, y, z, w, h = at(x)
    return V((x, y + s * w * max(0.001, 1 - zfrac * zfrac) ** 0.5, z + h * zfrac))


def adhesive_toe(pts):
    """A narrow bent digit broadens into a pad with ridges confined to its sole."""
    base, mid, pad, tip = pts
    keys = [
        (*p, w, h)
        for p, w, h in [
            (base, 0.027, 0.021),
            (mid, 0.033, 0.022),
            (pad, 0.057, 0.026),
            (pad.lerp(tip, 0.62), 0.047, 0.020),
            (pad.lerp(tip, 0.90), 0.025, 0.014),
            (tip, 0.004, 0.004),
        ]
    ]
    rows, uv = [], []
    steps, sides = 64, 22
    for i in range(steps + 1):
        t = i / steps
        x, y, z, width, depth = spline(keys, t)
        tangent = (
            V(spline(keys, min(1, t + 0.001))[:3])
            - V(spline(keys, max(0, t - 0.001))[:3])
        ).normalized()
        across = UP.cross(tangent).normalized()
        up = tangent.cross(across)
        row = []
        for j in range(sides + 1):
            a = TAU * j / sides
            sole = max(0, -sin(a))
            # The ridges form a shallow fan across the plantar surface.
            ridge = (0.5 + 0.5 * cos(TAU * (16 * t - 0.32 * cos(a) ** 2))) ** 2
            pad = min(1, max(0, (t - 0.32) * 9), max(0, (1 - t) * 11))
            h = depth * (1 + 0.35 * ridge * pad * sole**3)
            row.append(V((x, y, z)) + width * cos(a) * across + h * sin(a) * up)
        rows.append(row)
        uv.append([(t, j / sides) for j in range(sides + 1)])
    patch("toes", "Toe scales", rows, uv, True)
    for k, t in ((0, 0), (-1, 1)):
        cap = [V(pts[k])] * (sides + 1)
        patch(
            "toes",
            "Toe scales",
            [rows[k], cap],
            [uv[k], [(t, 0.5)] * (sides + 1)],
            k == 0,
        )


def legs():
    for s in (-1, 1):
        for rear in (False, True):
            # Alternating footfalls give the far limbs their own silhouette.
            shift = (-0.42 if rear else -0.48) if s == 1 else -0.04
            if rear:
                root = V((0.56, -0.06 + s * 0.23, 0.71))
                knee = V((0.28 + shift, s * 0.77, 0.49))
                ankle = V((0.90 + shift, s * 1.02, 0.19))
                palm = V((0.72 + shift, s * 1.25, 0.133))
                widths = (0.216, 0.135, 0.12, 0.066, 0.104)
            else:
                root = V((-1.45, 0.10 + s * 0.27, 0.87))
                knee = V((-1.06 + shift, s * 0.76, 0.51))
                ankle = V((-1.56 + shift, s * 0.94, 0.24))
                palm = V((-1.69 + shift, s * 1.15, 0.161))
                widths = (0.163, 0.12, 0.099, 0.060, 0.086)
            elbow = root.lerp(knee, 0.42)
            calf = knee.lerp(ankle, 0.38)
            p = [root, elbow, knee, calf, ankle, palm]
            rr = [
                widths[0] * 0.77,
                widths[0],
                widths[1],
                widths[2],
                widths[3],
                widths[4],
            ]
            key = "hind_legs" if rear else "front_legs"
            sweep(
                key,
                "Limb scales",
                [
                    (*v, r, r * (0.41 if j == 5 else 0.94))
                    for j, (v, r) in enumerate(zip(p, rr))
                ],
                54,
                28,
            )
            muscle = "thighs" if rear else "shoulders"
            strand(muscle, "Muscle", p[:3], [rr[0] * 0.76, rr[1] * 0.82, rr[2] * 0.7])
            strand(
                "calves" if rear else "forearms",
                "Muscle",
                p[2:5],
                [rr[2] * 0.71, rr[3] * 0.85, rr[4] * 0.57],
            )
            _, cy, cz, _, ch = at(root.x)
            line(
                "leg_cords",
                "Nerve",
                [
                    (root.x, cy, cz + ch * 0.68),
                    root.lerp(V((root.x, cy, cz)), 0.45),
                    *p,
                ],
                0.025,
                46,
            )
            for j, (a, b) in enumerate([(root, knee), (knee, ankle)]):
                bone = (
                    ("thigh_bones" if rear else "arm_bones")
                    if j == 0
                    else ("shin_bones" if rear else "arm_bones")
                )
                strand(
                    bone,
                    "Bone",
                    [a, a.lerp(b, 0.16), a.lerp(b, 0.53), a.lerp(b, 0.87), b],
                    [0.053, 0.042, 0.032, 0.040, 0.050],
                    25,
                )
                if j == 1:
                    d = V((0.043, s * 0.031, 0.012))
                    strand(
                        bone,
                        "Bone",
                        [a + d * 0.4, a.lerp(b, 0.5) + d, b + d * 0.5],
                        [0.031, 0.023, 0.028],
                    )
            strand("tendons", "Tendon", [calf, ankle, palm], [0.027, 0.034, 0.025])
            for j in range(5):
                # Fan the toes around the axis of the palm, from a common wrist.
                angle = (-0.84 + 0.43 * j) + (0.94 if rear else 0.74)
                direction = V((-cos(angle), s * sin(angle), 0))
                sideways = V((sin(angle), s * cos(angle), 0))
                length = (0.27, 0.36, 0.45, 0.43, 0.31)[j] * (1.10 if rear else 1)
                start = palm + V((0.04, s * -0.025, 0)) + sideways * ((j - 2) * 0.021)
                mid = start + direction * length * 0.49
                mid.z -= 0.029
                tip = start + direction * length
                tip.z -= 0.071
                pad = mid.lerp(tip, 0.58)
                pts = [start, mid, pad, tip]
                adhesive_toe(pts)
                strand("toe_bones", "Bone", pts, [0.017, 0.013, 0.011, 0.005], 12, 8)
                strand(
                    "tendons", "Tendon", [palm, mid, pad], [0.013, 0.010, 0.005], 12, 7
                )


def skeleton():
    for j in range(49):
        t = j / 48
        x = -2.16 + 5.57 * t
        _, y, z, w, h = at(x)
        size = min(0.115, w * 0.43)
        spine = V((x, y, z + h * 0.45))
        oval(
            "backbone",
            "Bone",
            spine,
            (min(0.083, w * 0.38), size * 0.57, size * 0.65),
            lat=9,
            lon=12,
        )
        for s in (-1, 1):
            line(
                "backbone",
                "Bone",
                [
                    spine,
                    spine + V((0.045, s * size, 0.012)),
                    spine + V((0.06, s * size * 1.24, 0.021)),
                ],
                size * 0.20,
                6,
                7,
            )
        if j in range(6, 21):
            for s in (-1, 1):
                pts = [
                    spine,
                    (x + 0.02, y + s * w * 0.52, z + h * 0.56),
                    (x + 0.06, y + s * w * 0.78, z + h * 0.08),
                    (x + 0.10, y + s * w * 0.69, z - h * 0.48),
                    (x + 0.12, y + s * w * 0.43, z - h * 0.65),
                ]
                strand("ribs", "Bone", pts, [0.022, 0.024, 0.021, 0.016, 0.009], 20, 9)
    for s in (-1, 1):
        # Open orbit bounded by the frontal roof and cheek arch.
        roof = [
            (-3.07, 0.02 + s * 0.08, 1.05),
            (-2.83, s * 0.18, 1.15),
            (-2.6, s * 0.19, 1.23),
            (-2.37, s * 0.19, 1.28),
            (-2.16, s * 0.18, 1.18),
        ]
        strand("skull", "Bone", roof, [0.051, 0.082, 0.064, 0.060, 0.075])
        line(
            "skull",
            "Bone",
            [roof[1], (-2.67, s * 0.28, 1.07), (-2.35, s * 0.30, 1.05), roof[-1]],
            0.037,
        )
        strand(
            "jawbone",
            "Bone",
            [
                (-3.07, 0.02 + s * 0.045, 0.986),
                (-2.84, s * 0.18, 0.975),
                (-2.55, s * 0.25, 0.956),
                (-2.27, s * 0.28, 0.98),
                (-2.15, s * 0.24, 1.04),
            ],
            [0.028, 0.035, 0.039, 0.058, 0.045],
        )
        for x in [-1.42, 0.56]:
            _, y, z, w, h = at(x)
            line(
                "girdles",
                "Bone",
                [
                    (x - 0.13, y, z - h * 0.42),
                    (x - 0.06, y + s * w * 0.64, z - h * 0.24),
                    (x, y + s * w * 0.70, z + 0.04),
                    (x + 0.13, y, z + h * 0.26),
                ],
                0.046,
            )
    oval("skull", "Bone", (-2.34, 0, 1.14), (0.24, 0.21, 0.13))


def inside():
    skeleton()
    for s in (-1, 1):
        muscle = []
        nerves = []
        for x, y, z, w, h in BODY[5:]:
            muscle.append((x, y + s * w * 0.34, z + h * 0.41, w * 0.34, h * 0.39))
            nerves.append((x, y, z + h * 0.68))
        sweep("back_pull", "Muscle", muscle[:10], 50, 20)
        sweep("tail_pull", "Muscle", muscle[8:], 40, 18)
        strand(
            "spine_cord",
            "Nerve",
            nerves,
            [max(0.007, min(0.037, at(p[0])[3] * 0.18)) for p in nerves],
            68,
        )
        strand(
            "jaw_pull",
            "Muscle",
            [(-2.16, s * 0.28, 1.13), (-2.26, s * 0.33, 1.08), (-2.45, s * 0.27, 1.01)],
            [0.064, 0.1, 0.048],
        )
        for j in range(11):
            x = -1.33 + 0.17 * j
            _, y, z, w, h = at(x)
            strand(
                "side_nerves",
                "Nerve",
                [
                    (x, y, z + h * 0.65),
                    (x + 0.04, y + s * w * 0.39, z + h * 0.37),
                    (x + 0.09, y + s * w * 0.7, z),
                    (x + 0.14, y + s * w * 0.57, z - h * 0.50),
                ],
                [0.018, 0.017, 0.013, 0.007],
                16,
                8,
            )
        oval("lungs", "Lung", (-0.91, 0.13 + s * 0.202, 0.85), (0.35, 0.121, 0.169))
        strand(
            "eye_cords",
            "Nerve",
            [(-2.47, 0, 1.15), (-2.52, s * 0.17, 1.17), (-2.50, s * 0.35, 1.20)],
            [0.039, 0.033, 0.036],
        )
    oval("brain", "Brain", (-2.39, 0, 1.17), (0.245, 0.144, 0.10))
    line(
        "spine_cord",
        "Nerve",
        [(-2.39, 0, 1.17), (-2.22, 0, 1.21), (-2.17, 0.01, 1.26)],
        0.035,
    )
    oval("heart", "Heart", (-1.18, 0.095, 0.82), (0.135, 0.118, 0.148))
    for s in (-1, 1):
        oval("heart", "Heart", (-1.24, 0.095 + s * 0.055, 0.91), (0.075, 0.064, 0.061))
    strand(
        "blood",
        "Vessel",
        [
            (-1.24, 0.09, 0.91),
            (-1.18, 0.14, 1.02),
            (-0.86, 0.16, 1.04),
            (-0.35, 0.16, 0.93),
            (0.34, 0, 0.80),
        ],
        [0.033, 0.043, 0.036, 0.026, 0.015],
    )
    # The esophagus runs from the back of the mouth past the heart to the
    # stomach. A separate windpipe forks toward the two lungs.
    strand(
        "food_pipe",
        "Gut",
        [
            (-2.34, 0.02, 1.045),
            (-2.07, 0.055, 1.022),
            (-1.65, 0.12, 0.952),
            (-1.29, 0.175, 0.91),
            (-1.05, 0.20, 0.87),
            (-0.90, 0.20, 0.83),
        ],
        [0.048, 0.053, 0.047, 0.049, 0.046, 0.045],
        46,
        15,
    )
    airway = [
        (-2.47, -0.013, 1.005),
        (-2.19, -0.012, 0.972),
        (-1.89, 0.015, 0.915),
        (-1.65, 0.031, 0.864),
        (-1.43, 0.078, 0.832),
    ]
    line("air_pipe", "Airway", airway, 0.034, 36, 14)
    for side in (-1, 1):
        line(
            "air_pipe",
            "Airway",
            [
                airway[-1],
                (-1.31, 0.095 + side * 0.065, 0.83),
                (-1.18, 0.13 + side * 0.14, 0.845),
                (-1.06, 0.13 + side * 0.20, 0.85),
            ],
            0.026,
            16,
            12,
        )
    for j in range(13):
        p = V(spline(airway, 0.08 + j * 0.067))
        rim(
            "air_pipe",
            "Tendon",
            p,
            V((0, 1, 0)),
            UP,
            0.034,
            0.033,
            0.004,
            (-0.2, pi * 1.2),
        )
    oval("liver", "Liver", (-0.52, 0.08, 0.73), (0.29, 0.195, 0.13))
    sweep(
        "stomach",
        "Gut",
        [
            (-0.90, 0.20, 0.83, 0.045, 0.043),
            (-0.59, 0.27, 0.83, 0.08, 0.07),
            (-0.28, 0.25, 0.79, 0.136, 0.105),
            (-0.10, 0.18, 0.74, 0.086, 0.07),
            (-0.02, 0.12, 0.72, 0.048, 0.045),
        ],
    )
    intestine = [
        (
            -0.04 + 0.68 * t,
            0.006 + 0.176 * sin(t * TAU * 2.32),
            0.67 + 0.057 * cos(t * TAU * 2.32),
        )
        for t in [i / 54 for i in range(55)]
    ]
    line("gut", "Gut", intestine, 0.047, 76, 12)
    sweep(
        "tongue",
        "Gut",
        [
            (-3.05, 0.02, 1.005, 0.056, 0.020),
            (-2.88, 0.02, 1.012, 0.126, 0.032),
            (-2.55, 0, 1.02, 0.122, 0.034),
            (-2.29, 0, 1.028, 0.048, 0.029),
        ],
    )


def build():
    pigment("Airway", "d2bd9e", 0.45)
    pigment("Dorsal scales", "63a449", 0.42, "gecko-body", "gecko-body-normal", 0.90)
    pigment("Limb scales", "64a64a", 0.44, "gecko-limb", "gecko-limb-normal", 0.84)
    pigment("Toe scales", "a29d4c", 0.43, "gecko-toe", "gecko-toe-normal", 0.72)
    pigment("Eye ring", "699957", 0.39, relief="pores.png", strength=0.18)
    pigment("Amber iris", "ac8642", 0.18, "gecko-iris")
    pigment("Lip crease", "5d6c48", 0.46)
    pigment("Ear opening", "5e6750", 0.53)

    def owner(t):
        if t < 0.276:
            return "head"
        if t > 0.648:
            return "tail"
        return "back"

    def hide(t, a, dy, dz):
        height = sin(a)
        flank = abs(cos(a))
        crest = exp(-(((t - 0.174) / 0.05) ** 2) - ((height - 0.65) / 0.26) ** 2)
        # Loose hide bunches behind the jaw and where the limbs meet the trunk.
        # Stagger the folds across the two sides to follow the asymmetric stance.
        bias = 0.006 * cos(a)
        fold = 0
        for station, width, depth, slope in [
            (0.273, 0.014, 0.066, 0.025),
            (0.304, 0.010, 0.041, 0.027),
            (0.350, 0.012, 0.052, -0.033),
            (0.385, 0.013, 0.037, -0.028),
            (0.557, 0.018, 0.044, 0.031),
            (0.594, 0.014, 0.066, 0.037),
        ]:
            along = t - station - slope * height - bias
            fold += depth * (
                exp(-(((along + width) / width) ** 2))
                - 0.85 * exp(-((along / width) ** 2))
            )
        barrel = exp(-(((t - 0.464) / 0.156) ** 4))
        flank_pressure = (
            0.044 * barrel * exp(-(((height + 0.22 + 0.09 * sin(27 * t)) / 0.20) ** 2))
        )
        dorsal = (
            0.041
            * barrel
            * (
                exp(-(((abs(cos(a)) - 0.43) / 0.22) ** 2))
                - 0.47 * exp(-((cos(a) / 0.19) ** 2))
            )
            * max(0, height)
        )
        tail = max(0, min(1, (t - 0.65) * 14))
        annuli = 0.019 * tail * cos(268 * t + 1.1 * height + 0.5 * sin(31 * t))
        throat = 0.072 * exp(-(((t - 0.265) / 0.067) ** 2)) * max(0, -height)
        relief = (
            1
            + 1.42 * flank**1.5 * fold
            + flank_pressure
            + 1.20 * dorsal
            + annuli
            + throat
        )
        return dy * (relief + 0.14 * crest), dz * relief + 0.048 * crest

    loft(owner, "Dorsal scales", BODY, 330, 112, hide)
    for s in (-1, 1):
        n = V((-0.16, s * 0.92, 0.35)).normalized()
        c = surface(-2.48, s, 0.37) + n * 0.009
        a, b, n = lens("eyes", "Amber iris", c, n, 0.145, 0.143, 0.049)
        rim("eyes", "Eye ring", c, a, b, 0.152, 0.147, 0.008)
        # A sloping eye socket joins the ridge to the cheek behind the exposed iris.
        axes = (a, b, n)
        oval("head", "Limb scales", c - n * 0.056, (0.195, 0.177, 0.074), axes)
        rim(
            "head",
            "Limb scales",
            c - n * 0.007,
            a,
            b,
            0.162,
            0.155,
            0.026,
            (0.10, pi - 0.08),
        )
        e = surface(-2.075, s, -0.10)
        a, b, n = lens(
            "ears", "Ear opening", e, V((0.12, s, -0.01)), 0.061, 0.074, 0.009
        )
        rim("ears", "Limb scales", e, a, b, 0.064, 0.077, 0.011)
        nostril = surface(-2.984, s, 0.42)
        a, b, n = lens(
            "nose", "Ear opening", nostril, V((-0.57, s, 0.47)), 0.034, 0.021, 0.008
        )
        rim("nose", "Limb scales", nostril, a, b, 0.038, 0.025, 0.007)
        pts = [
            surface(x, s, f)
            for x, f in [
                (-3.13, -0.22),
                (-3.05, -0.25),
                (-2.89, -0.27),
                (-2.69, -0.32),
                (-2.49, -0.39),
                (-2.29, -0.41),
                (-2.14, -0.32),
            ]
        ]
        line("mouth", "Lip crease", pts, 0.011, 52, 10)
    legs()
    inside()
