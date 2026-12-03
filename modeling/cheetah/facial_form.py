"""Facial planes in a level frontal elevation. X increases toward the nape.

The photographic registration is in pixels of the 1040-wide Zimanga crop.
The depths run independently of that registration, from the profile study.
"""

import numpy as np

PIXELS = 1450.0
# Eye margins in the source crop and nose margin in the rectified elevation.
EYE_OUTLINES = {
    -1: [
        (284, 314),
        (307, 308),
        (338, 301),
        (367, 296),
        (389, 303),
        (400, 317),
        (398, 338),
        (383, 353),
        (359, 362),
        (335, 357),
        (309, 343),
        (295, 330),
    ],
    1: [
        (641, 312),
        (648, 295),
        (670, 285),
        (696, 280),
        (723, 281),
        (739, 291),
        (730, 306),
        (713, 326),
        (695, 337),
        (673, 343),
        (655, 336),
        (644, 325),
    ],
}
NOSE_OUTLINE = [
    (0, 471),
    (34, 470),
    (69, 481),
    (88, 498),
    (89, 518),
    (79, 541),
    (56, 554),
    (29, 565),
    (13, 585),
    (0, 599),
    (-14, 583),
    (-32, 567),
    (-58, 557),
    (-82, 548),
    (-92, 526),
    (-91, 505),
    (-75, 486),
    (-40, 474),
]
# Elevation, half breadth, anterior midline, zygomatic plane and nuchal contour.
SECTIONS = np.array(
    [
        (65, 4, -2.39, -2.38, -2.37),
        (76, 109, -2.465, -2.38, -2.275),
        (101, 192, -2.535, -2.37, -2.212),
        (145, 260, -2.589, -2.36, -2.158),
        (206, 315, -2.640, -2.35, -2.118),
        (266, 367, -2.661, -2.34, -2.096),
        (320, 390, -2.673, -2.34, -2.083),
        (395, 396, -2.721, -2.34, -2.081),
        (465, 393, -2.770, -2.35, -2.086),
        (505, 386, -2.806, -2.35, -2.097),
        (550, 377, -2.804, -2.36, -2.108),
        (600, 364, -2.783, -2.37, -2.131),
        (653, 346, -2.774, -2.39, -2.160),
        (700, 319, -2.756, -2.40, -2.155),
        (748, 274, -2.752, -2.43, -2.175),
        (803, 196, -2.734, -2.49, -2.226),
        (845, 106, -2.690, -2.56, -2.358),
        (865, 46, -2.659, -2.61, -2.525),
        (870, 2, -2.626, -2.622, -2.617),
    ],
    dtype=float,
)
# Monotone Hermite sections give continuous curvature at changes of station.
vkeys = SECTIONS[:, 0]
values = SECTIONS[:, 1:]
secants = np.diff(values, axis=0) / np.diff(vkeys)[:, None]
slopes = np.zeros_like(values)
slopes[0], slopes[-1] = secants[0], secants[-1]
same = secants[:-1] * secants[1:] > 0
slopes[1:-1][same] = (2 * secants[:-1] * secants[1:])[same] / (
    secants[:-1] + secants[1:]
)[same]


def section(v):
    i = np.clip(np.searchsorted(vkeys, v) - 1, 0, len(vkeys) - 2)
    step = vkeys[i + 1] - vkeys[i]
    t = np.expand_dims(np.clip((v - vkeys[i]) / step, 0, 1), -1)
    step = np.expand_dims(step, -1)
    pts = (1 + 2 * t) * (1 - t) ** 2 * values[i] + t * (1 - t) ** 2 * step * slopes[i]
    pts += t**2 * (3 - 2 * t) * values[i + 1] + t**2 * (t - 1) * step * slopes[i + 1]
    return np.moveaxis(pts, -1, 0)


def lip_level(u):
    return np.interp(
        np.abs(u),
        [0, 15, 40, 80, 115, 147, 178, 210, 242, 261],
        [646, 654, 671, 683, 686, 679, 666, 646, 624, 617],
    )


def front_pixel(u, v):
    # Bring the lower vermilion to the upper lip in the closed-mouth gallop.
    lip = lip_level(u)
    shift = np.interp(
        np.abs(u), [0, 35, 85, 117, 146, 165, 193], [94, 83, 75, 69, 50, 22, 0]
    )
    across_lip = np.clip((v - lip + 1) / 2, 0, 1)
    v = v + shift * across_lip * np.clip((862 - v) / (862 - lip), 0, 1)
    # Rectify the slight yaw and roll of the reference without mirroring its markings.
    axis = np.interp(
        v,
        [62, 200, 320, 460, 525, 650, 755, 855],
        [488, 501, 519, 535, 545, 546, 545, 537],
    )
    return axis + u, v - 0.063 * u


def elevation(y, z):
    return -y * PIXELS, 320 + (2.426 - z) * PIXELS


def depth(u, v):
    width, mid, side, _ = section(v)
    lateral = np.abs(u)
    r = np.minimum(1.0, lateral / width)
    # A broad anterior mask rolls away at the zygomatic arch.
    x = side + (mid - side) * np.sqrt(np.maximum(0, 1 - r * r)) ** 0.83

    def mound(c, h, w, d):
        return np.exp(-(((lateral - c) / w) ** 2) - ((v - h) / d) ** 2)

    # The medial orbital wall falls away from the bridge. Its slope is visible
    # in profile even though the distance between the pupils is set in front view.
    roll = np.clip((lateral - 44) / 205, 0, 1)
    roll = roll * roll * (3 - 2 * roll)
    fade = np.clip((1 - r) / 0.22, 0, 1)
    x += 0.071 * roll * fade * np.exp(-(((v - 411) / 217) ** 4))
    x += 0.029 * roll * fade * np.exp(-(((v - 631) / 103) ** 2))
    x += 0.021 * mound(169, 323, 62, 39)  # orbital hollow
    x -= 0.035 * mound(170, 258, 106, 48)  # supraorbital shelf
    x -= 0.027 * mound(230, 429, 88, 91)  # malar eminence
    x += 0.038 * mound(207, 620, 100, 160)  # cheek recedes beside the whisker pads
    x += 0.013 * mound(126, 489, 32, 74)  # nasomaxillary groove
    x -= 0.028 * mound(74, 615, 74, 69)  # independent whisker cushions
    x += 0.010 * mound(0, 621, 16, 39)  # philtrum
    x += 0.015 * np.exp(-(((v - lip_level(u)) / 14) ** 2) - (lateral / 155) ** 8)
    x -= 0.008 * mound(0, 707, 106, 35)  # lower lip closes against the upper
    x -= 0.018 * mound(0, 777, 100, 35)  # chin button
    return x


def local_point(u, v, proud=0.0):
    return (float(depth(u, v) - proud), -u / PIXELS, 2.426 + (320 - v) / PIXELS)
