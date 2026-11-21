"""Bake pigment and tangent relief for the blue racer. Requires Pillow and NumPy."""

from pathlib import Path
import sys
import numpy as np
from PIL import Image

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "maps"
OUT.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(2510)


def smooth(a, b, x):
    z = np.clip((x - a) / (b - a), 0, 1)
    return z * z * (3 - 2 * z)


def mix(a, b, t):
    return np.asarray(a) * (1 - t[..., None]) + np.asarray(b) * t[..., None]


def save(name, color, height, strength):
    Image.fromarray(np.uint8(np.clip(color, 0, 255))).save(
        OUT / (name + "-color.jpg"), quality=95, subsampling=0
    )
    dy, dx = np.gradient(height.astype("float32"))
    n = np.stack([-dx * strength, dy * strength, np.ones_like(dx)], axis=-1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    Image.fromarray(np.uint8((n * 0.5 + 0.5) * 255)).save(
        OUT / (name + "-normal.png"), compress_level=6
    )


def grid(w, h):
    yy, xx = np.mgrid[0:h, 0:w].astype("float32")
    return (xx + 0.5) / w, 1 - (yy + 0.5) / h


def field(shape, w, h):
    small = rng.normal(0, 1, (h, w)).astype("float32")
    # Mirror the edges of a periodic lattice before bicubic reconstruction.
    small = np.pad(small, ((1, 1), (1, 1)), mode="wrap")
    H, W = shape
    return np.asarray(
        Image.fromarray(small).resize(
            (W, H), Image.Resampling.BICUBIC, box=(1, 1, w + 1, h + 1)
        )
    )


def coat():
    u, v = grid(2048, 2048)
    x, y = u * 14, v * 26
    latitude = np.abs(v - 0.5) * 2
    xi = (
        x
        + 0.034 * np.sin(y * 2 * np.pi)
        + 0.028 * np.sin(2 * np.pi * u) * np.sin(10 * np.pi * v)
    )
    yi = y + 0.045 * np.sin(x * 2 * np.pi / 3)
    best = np.full_like(u, 1e4)
    edge = np.ones_like(u)
    idx = np.zeros_like(u)
    row = np.zeros_like(u)
    phase = np.zeros_like(u)
    for dj in (-1, 0, 1):
        j = np.floor(yi) + dj
        ay = (yi - j - 0.5) / 0.84
        offset = (j % 2) * 0.5
        for di in (-1, 0, 1):
            i = np.floor(xi - offset) + di
            ax = xi - (i + offset + 0.5)
            profile = np.clip(1 - ay * ay, 0, 1) ** 0.68
            front = -0.58 * profile - 0.06
            back = 0.85 * profile + 0.06
            dist = np.minimum(np.minimum(ax - front, back - ax), (1 - np.abs(ay)) * 0.6)
            choose = (dist >= 0) & (i + offset < best)
            best = np.where(choose, i + offset, best)
            edge = np.where(choose, dist, edge)
            idx = np.where(choose, i, idx)
            row = np.where(choose, j, row)
            phase = np.where(
                choose, (ax - front) / np.maximum(back - front, 0.001), phase
            )
    seed = np.sin((idx % 14) * 126.81 + (row % 26) * 52.21) * 4375.85
    rnd = seed % 1
    pigment = mix([44, 70, 81], [38, 121, 145], smooth(0.04, 0.55, latitude))
    pigment = mix(pigment, [124, 169, 173], smooth(0.46, 0.71, latitude))
    pigment = mix(pigment, [216, 214, 181], smooth(0.69, 0.82, latitude))
    speck = rng.normal(0, 2.1, u.shape)
    # Pigment cells cluster irregularly toward scale tips. Multiple frequencies
    # keep both the full coat and an individual scale legible at different zooms.
    mottling = field(u.shape, 70, 36) * 2.8 + field(u.shape, 260, 130) * 2.3
    pepper = np.maximum(0, field(u.shape, 560, 320) - 1.05) ** 1.5 * (5 + 9 * phase)
    speck += mottling - pepper
    cloud = 2.7 * np.sin(u * 12 * np.pi + v * 8 * np.pi) + 1.8 * np.sin(
        x * 4.7 + y * 2.9
    )
    pigment += ((rnd - 0.5) * 18 + cloud + speck + (phase - 0.45) * 9)[..., None]
    pigment += np.array([13, 5, -9])[None, None, :] * smooth(0.62, 0.98, rnd)[..., None]
    seam = np.exp(-np.maximum(edge, 0) * 68)
    lip = np.exp(-(((edge - 0.052) / 0.031) ** 2))
    pigment *= 1 - 0.47 * seam[..., None]
    pigment += lip[..., None] * np.array([18, 18, 14])
    fine = np.sin(phase * 74 + 2 * np.sin(y * 6)) * 1.4
    pigment += fine[..., None]
    crown = 0.3 * smooth(0, 0.19, edge) + 0.31 * phase + 0.06 * np.sin(phase * np.pi)
    save("scales", pigment, crown + speck * 0.0003, 25)


def head():
    u, v = grid(2048, 1536)
    a = np.abs(v - 0.5) * 2
    # Paired parietals, frontal, supraoculars, prefrontals, internasals and rostral.
    seeds = [
        (-0.03, 0),
        (0.07, 0.11),
        (0.18, 0.13),
        (0.31, 0.13),
        (0.48, 0),
        (0.72, 0.13),
        (0.93, 0.10),
        (0.10, 0.31),
        (0.23, 0.30),
        (0.40, 0.30),
        (0.56, 0.26),
        (0.77, 0.31),
        (0.93, 0.28),
        (0.06, 0.48),
        (0.17, 0.49),
        (0.31, 0.48),
        (0.49, 0.47),
        (0.68, 0.48),
        (0.86, 0.46),
        (1.0, 0.48),
    ]
    seeds += [(k / 8, 0.66 + 0.018 * np.sin(k * 2.5)) for k in range(9)]
    seeds += [((k + 0.5) / 8, 0.83 + 0.025 * np.cos(k)) for k in range(8)] + [
        (k / 7, 1) for k in range(8)
    ]
    first = np.full_like(u, 50)
    second = first.copy()
    cell = first.copy()
    ux = u + 0.009 * np.sin(a * 27 + u * 4)
    ay = a + 0.009 * np.sin(u * 20 + a * 6)
    for k, (su, sa) in enumerate(seeds):
        d = (ux - su) ** 2 + ((ay - sa) * 0.74) ** 2
        choose = d < first
        second = np.where(choose, first, np.minimum(d, second))
        first = np.minimum(first, d)
        cell = np.where(choose, k, cell)
    gap = np.sqrt(second) - np.sqrt(first)
    gap = np.minimum(
        gap,
        np.where(((u > 0.56) & (u < 0.86)) | ((u > 0.04) & (u < 0.39)), a * 0.9, 10),
    )
    rim = np.exp(-gap * 270)
    col = mix([60, 84, 94], [49, 112, 124], smooth(0.08, 0.45, a))
    mask = (
        smooth(0.28, 0.40, a)
        * (1 - smooth(0.52, 0.64, a))
        * smooth(0.18, 0.36, u)
        * (1 - smooth(0.82, 1.02, u))
    )
    col = mix(col, [32, 53, 57], mask * 0.92)
    col = mix(col, [213, 214, 184], smooth(0.48, 0.60, a))
    col = mix(col, [232, 227, 195], smooth(0.7, 1, a))
    col = mix(col, [155, 127, 96], (1 - smooth(0.035, 0.24, u)) * 0.75)
    noise = rng.normal(0, 1.7, u.shape)
    ink = 4 * np.sin(cell * 34.5) + noise + 2 * np.sin(u * 83 + a * 29)
    col += ink[..., None]
    col *= 1 - rim[..., None] * 0.62
    col += np.exp(-(((gap - 0.011) / 0.005) ** 2))[..., None] * 10
    col += (field(u.shape, 85, 55) * 3 + field(u.shape, 250, 150) * 1.6)[..., None]
    save("shields", col, smooth(0, 0.021, gap) * 0.31 + noise * 0.0005, 24)


def tissues():
    u, v = grid(1024, 1024)
    grain = rng.normal(0, 1.6, u.shape)
    # Ventral scutes overlap across the belly in single transverse plates.
    phase = (u * 12 + 0.085 * np.cos(2 * np.pi * v)) % 1
    edge = np.minimum(phase, 1 - phase)
    h = smooth(0, 0.09, edge) * 0.32 + phase * 0.2
    color = np.zeros((*u.shape, 3)) + [217, 215, 186]
    color += (grain + 3 * np.sin(v * 12 * np.pi) + 4 * np.sin(u * 24 * np.pi))[
        ..., None
    ]
    color -= np.exp(-edge * 35)[..., None] * 45
    save("scutes", color, h + grain * 0.001, 34)
    threads = np.sin(
        2
        * np.pi
        * (
            v * 60
            + 0.14 * np.sin(u * 4 * np.pi)
            + 0.11 * np.sin(v * 20 * np.pi - u * 2 * np.pi)
        )
    )
    h = 0.08 * threads + 0.04 * np.sin(v * 270 + u * 12) + grain * 0.006
    color = np.zeros((*u.shape, 3)) + [207, 103, 86]
    color += (threads * 13 + 4 * np.sin(4 * np.pi * u + 26 * np.pi * v) + grain)[
        ..., None
    ]
    save("fascicles", color, h, 9)
    # Interconnecting ridges on the vascular lung surface.
    x = u * 20
    y = v * 14
    best = np.full_like(u, 100)
    second = best.copy()
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            i = np.floor(x) + dx
            j = np.floor(y) + dy
            sx = np.sin((i % 20) * 74 + (j % 14) * 19) * 0.38
            sy = np.cos((i % 20) * 36 + (j % 14) * 81) * 0.38
            d = (x - i - 0.5 - sx) ** 2 + (y - j - 0.5 - sy) ** 2
            second = np.where(d < best, best, np.minimum(second, d))
            best = np.minimum(best, d)
    ridge = np.exp(-(np.sqrt(second) - np.sqrt(best)) * 12)
    color = mix([175, 100, 112], [235, 163, 151], ridge)
    save("faveoli", color + grain[..., None], ridge * 0.43 + grain * 0.002, 16)


def viscera():
    u, v = grid(1024, 1024)
    for name, base, kind in [
        ("myocardium", [165, 66, 65], "heart"),
        ("auricle", [146, 68, 84], "heart"),
        ("liver", [121, 65, 81], "gland"),
        ("kidney", [157, 83, 73], "gland"),
        ("stomach", [216, 155, 132], "wall"),
    ]:
        broad = field(u.shape, 12, 9)
        fine = field(u.shape, 105, 90)
        pores = field(u.shape, 320, 250)
        whorl = (
            v
            + 0.13 * np.sin(u * 2 * np.pi + 0.35 * np.sin(v * 2 * np.pi))
            + 0.025 * broad
        )
        fibril = np.sin(2 * np.pi * (whorl * 56 + u * 3)) * 0.5 + 0.5
        if kind == "heart":
            relief = 0.022 * fibril + 0.027 * fine + 0.06 * broad
            shade = broad * 6 + fine * 2 + pores * 1.8 + fibril * 5
        elif kind == "gland":
            relief = 0.035 * fine + 0.055 * broad
            shade = broad * 7 + fine * 3 + pores * 1.5
        else:
            relief = 0.04 * fibril + 0.055 * broad
            shade = broad * 5 + fine * 2 + fibril * 4
        color = np.array(base) + shade[..., None] * [1, 0.86, 0.72]
        save(name, color, relief, 8)


def racer_eye():
    # Globe UVs run from the back pole (u=0) to the front pole (u=1).
    # Keep the spectacle optically smooth. Only the pigment beneath it varies.
    u, v = grid(1024, 1024)
    angle = 2 * np.pi * v
    r = np.sin(np.pi * u)
    pupil_edge = 0.725 + 0.002 * np.sin(11 * angle) + 0.001 * np.cos(17 * angle)
    iris = smooth(pupil_edge - 0.004, pupil_edge + 0.006, r)
    limb = smooth(0.875, 0.965, r)
    drift = 0.013 * np.sin(9 * angle + 8 * r) + 0.008 * np.cos(17 * angle - 6 * r)
    fibres = np.sin(143 * (angle + drift)) * np.cos(31 * angle - 5 * r)
    flecks = np.maximum(0, np.cos(57 * angle + 14 * r)) ** 6
    density = 3.2 * fibres + 2.5 * np.sin(13 * angle + 17 * r) + 4.0 * flecks
    pigment = np.array([40, 33, 28]) + density[..., None] * [1, 0.84, 0.73]
    front = mix([5, 7, 8], pigment, iris)
    front = mix(front, [15, 18, 18], limb)
    color = mix([15, 18, 18], front, smooth(0.49, 0.53, u))
    Image.fromarray(np.uint8(np.clip(color, 0, 255))).save(
        OUT / "racer-eye-color.jpg", quality=98, subsampling=0
    )


coat()
head()
tissues()
viscera()
racer_eye()
