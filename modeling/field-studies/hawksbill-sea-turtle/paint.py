"""Paint UV maps for Eretmochelys. Run with Python, NumPy, Pillow and SciPy."""

import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree

OUT = Path(__file__).resolve().parents[2] / "maps/hawksbill"
OUT.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(7401)


def grid(w, h):
    y, x = np.mgrid[:h, :w].astype("f")
    return (x + 0.5) / w, 1 - (y + 0.5) / h


def noise(u, v, w, h=None):
    f = rng.standard_normal((h or w, w), dtype="f")
    return map_coordinates(f, [v * len(f), u * w], order=1, mode="grid-wrap")


def ramp(x, a, b):
    f = np.clip((x - a) / (b - a), 0, 1)
    return f * f * (3 - 2 * f)


def mix(a, b, k):
    f = k[..., None]
    return (1 - f) * np.asarray(a, dtype="f") + f * np.asarray(b, dtype="f")


def save(key, c, quality=94):
    image = Image.fromarray(np.clip(c, 0, 255).astype("uint8"))
    # Roughness changes much more slowly than pigment and surface relief.
    if key.endswith("_r"):
        image = image.resize(
            (image.width // 2, image.height // 2), Image.Resampling.LANCZOS
        )
    image.save(OUT / (key + ".jpg"), quality=quality, subsampling=0)


def normal(z):
    y, x = np.gradient(z)
    n = np.stack([-x, y, np.ones_like(y)], axis=-1)
    return 127.5 + n * (127.5 / np.linalg.norm(n, axis=-1, keepdims=True))


def maps(key, c, z, rough):
    save(key, c)
    save(key + "_n", normal(z), 95)
    save(key + "_r", 255 * np.clip(rough, 0.15, 0.9), 87)


def cells(u, v, seeds, scale=1):
    # Distances to the two nearest centres give a continuous margin even
    # around the small, tightly packed scales on the elbow and eyelid.
    kd = cKDTree(seeds)
    d, i = kd.query(np.stack((u, v), axis=-1), k=2, workers=4)
    return (d[..., 1] - d[..., 0]).astype("f") * scale, i[..., 0]


def shell():
    """One square per shield. Growth lines wrap around the caudal areola."""
    size = 1024
    u, v = grid(size, size)
    x, y = (u - 0.5) / 0.46, (v - 0.5) / 0.46
    r = np.hypot(x, y)
    sheets = [np.empty((4 * size, 4 * size, n), "uint8") for n in (3, 3, 1)]
    for i in range(16):
        # Spokes change direction across a shield. Cloudy and crisp
        # deposits of pigment sit at different depths in translucent horn.
        grain = noise(u, v, 792)
        dust = noise(u, v, 288)
        fleck = noise(u, v, 100)
        tarnish = noise(u, v, 23)
        field = noise(u, v, 6)
        warp = 0.019 * noise(u, v, 9) + 0.007 * tarnish + 0.002 * fleck
        dx, dy = 1.45 - x, y + warp + rng.uniform(-0.4, 0.4)
        a = np.arctan2(dy, dx) / 3
        d = np.hypot(dx, dy)
        streaks = (
            noise(a, d, 22, 4)
            + 0.64 * noise(a, d, 58, 7)
            + 0.31 * noise(a, d, 144, 20)
            + 0.18 * noise(a, d, 370, 50)
        )
        pigment = (
            1.13 * streaks
            + 0.37 * field
            + 0.28 * tarnish
            + 0.17 * fleck
            + 0.062 * dust
            + rng.uniform(-0.34, 0.05)
            - x * 0.24
        )
        umber = mix([32, 24, 21], [99, 48, 22], ramp(pigment, -1.2, 0.39))
        gold = mix([150, 79, 29], [238, 185, 90], ramp(pigment, 0.15, 1.6))
        c = mix(umber, gold, ramp(pigment, 0.01, 0.29))
        # Weathering, fine growth increments and intermittent pale abrasions.
        ring = r + 0.12 * x + 0.003 * tarnish + 0.001 * fleck
        growth = np.sin(210 * ring + 1.7 * np.sin(51 * ring)) ** 7
        scuff = ramp(
            0.51 * field + tarnish * 0.4 + fleck * 0.36 + dust * 0.2, 0.65, 1.45
        )
        c = mix(c, [169, 154, 104], scuff * 0.61)
        c = mix(c, [38, 20, 13], ramp(r, 0.886, 0.982) * 0.72)
        lip = ramp(r + 0.006 * fleck, 0.93, 0.993)
        c = mix(c, [255, 221, 159], lip * 0.92)
        c += (8 * tarnish + 8 * fleck + 8 * dust + 7 * grain + 8 * growth)[..., None]
        z = (
            0.18 * grain
            + 0.46 * dust
            + 0.98 * fleck
            + 1.2 * tarnish
            + 0.49 * growth
            + 0.74 * streaks
        )
        rough = 0.47 + 0.035 * tarnish + 0.02 * dust + 0.09 * scuff + 0.08 * lip
        row, col = divmod(i, 4)
        for sheet, values in zip(sheets, (c, normal(z), 255 * rough[..., None])):
            sheet[
                (3 - row) * size : (4 - row) * size, col * size : (col + 1) * size
            ] = np.clip(values, 0, 255)
    for name, sheet, quality in zip(
        ("shell", "shell_n", "shell_r"), sheets, (94, 94, 84)
    ):
        save(name, sheet.squeeze(), quality)


def leather():
    u, v = grid(1536, 1536)
    cloud = noise(u, v, 12)
    fine = noise(u, v, 137)
    pores = noise(u, v, 643)
    field = noise(u, v, 47)
    x = u + 0.006 * noise(u, v, 10) + 0.001 * fine
    y = v + 0.006 * noise(u, v, 13) + 0.001 * field
    points = [
        (i + rng.uniform(-0.36, 0.36), j + rng.uniform(-0.35, 0.35))
        for i in range(32)
        for j in range(45)
    ]
    points = np.concatenate(
        [np.array(points) + [32 * i, 45 * j] for i in (-1, 0, 1) for j in (-1, 0, 1)]
    )
    edge, idx = cells(x * 32, y * 45, points)
    spot = rng.random(len(points), dtype="f")[idx] + 0.075 * field + 0.064 * cloud
    base = mix([155, 127, 85], [241, 219, 168], ramp(edge + 0.09 * cloud, -0.25, 0.49))
    c = mix(
        base,
        [58, 43, 32],
        ramp(spot, 0.80, 1.06) * ramp(edge + 0.082 * fine, 0.09, 0.44),
    )
    c += (13 * cloud + 9 * fine + 7 * pores + 8 * field)[..., None]
    z = 3 * ramp(edge, 0, 0.46) + 0.91 * field + 0.47 * fine + 0.21 * pores
    maps("leather", c, z, 0.51 + 0.038 * field + 0.032 * fine)
    # Honey-coloured belly shields are smoother and paler than the skin.
    r = np.hypot((u - 0.5) / 0.46, (v - 0.5) / 0.46)
    ochre = mix([247, 211, 137], [188, 114, 40], ramp(r + 0.06 * cloud, 0.59, 1.12))
    soot = ramp(cloud + 0.39 * field + 0.17 * fine + r, 1.6, 2.2) * ramp(r, 0.55, 1)
    ochre = mix(ochre, [76, 39, 23], soot)
    maps(
        "belly",
        ochre + (cloud * 8 + pores * 4 + fine * 6)[..., None],
        0.42 * fine + 0.17 * pores + 0.78 * field + 0.33 * np.sin(150 * r),
        0.45 + 0.032 * field,
    )


def flipper(key, fore):
    u, v = grid(2560 if fore else 1792, 1536)
    cloud = noise(u, v, 12, 8)
    wash = noise(u, v, 51, 38)
    fine = noise(u, v, 159, 106)
    grain = noise(u, v, 752, 602)
    # Elongated shields at the leading and trailing edges give way to
    # smaller, more regular scales over the phalanges. Compress near tip.
    dist = np.minimum(v, 1 - v)
    x = (
        u
        + 0.018 * np.sin(v * 6.283 * 2 + u * 8)
        + 0.006 * noise(u, v, 10, 8)
        + 0.0023 * wash
        + 0.0008 * fine
    )
    y = v + 0.007 * noise(u, v, 11, 9) + 0.002 * wash + 0.0007 * fine
    x *= 16 if fore else 9.5
    y *= 10
    seeds = []
    for j in range(-1, 12):
        step = (1.29 if j % 5 in (0, 4) else 1) if fore else 0.91
        for i in range(-1, 20):
            seeds.append(
                (
                    (i + 0.31 * (j % 2) + rng.uniform(-0.18, 0.18)) * step,
                    j + rng.uniform(-0.21, 0.21),
                )
            )
    # Work in a periodic strip with the seam along the leading edge.
    seeds = np.asarray(seeds, dtype="f")
    seeds = seeds[(seeds[:, 1] >= 0) & (seeds[:, 1] < 10)]
    seeds = np.concatenate([seeds - [0, 10], seeds, seeds + [0, 10]])
    crimp = ramp(u, 0.68, 1)
    edge, idx = cells(x, y + 0.28 * crimp * np.sin(6.283 * v * 2), seeds)
    small, sub = cells(
        43 * u + 0.065 * wash, v * 24 + 0.11 * wash, rng.random((1570, 2)) * [43, 24]
    )
    blade = ramp(u + 0.012 * wash + 0.028 * cloud, 0.199, 0.337)
    small_blot = ramp(small + 0.032 * fine, 0.103, 0.272)
    large_blot = ramp(edge + 0.02 * wash + 0.012 * fine, 0.052, 0.138)
    age = rng.random(len(seeds) // 3, dtype="f")[idx % (len(seeds) // 3)]
    edge = edge * blade + small * (1 - blade)
    ridge = ramp(edge, 0, 0.065)
    blot = small_blot * (1 - blade) + large_blot * blade
    underside = ramp(v, 0.53, 0.64) * ramp(v, 0.98, 0.89)
    fade = blade * (1 - underside * (0.16 + 0.74 * ramp(u, 0.79, 0.24))) + (
        1 - blade
    ) * ramp(rng.random(1570, dtype="f")[sub] + 0.105 * cloud, 0.73, 0.989)
    cream = mix([199, 153, 99], [255, 234, 185], ridge)
    cream -= (1 - blade)[..., None] * np.array([14, 10, 15], dtype="f")
    cream = mix(cream, [233, 171, 82], ramp(dist, 0.14, 0) * 0.53)
    ink = mix(
        [17, 16, 21], [61, 37, 26], ramp(age + 0.16 * cloud + 0.17 * wash, 0.1, 1.35)
    )
    c = mix(cream, ink, blot * fade)
    c += (5 * noise(u, v, 318, 248))[..., None]
    c += (8 * wash + 6 * cloud + 7 * fine + 6 * grain)[..., None]
    z = (
        2.8 * ramp(edge, 0, 0.24)
        + 1.65 * ramp(edge, 0, 0.72)
        + 0.16 * grain
        + 0.52 * fine
        + 0.88 * wash
    )
    maps(key, c, z, 0.48 - 0.085 * blot + 0.043 * wash + 0.027 * fine)


def face():
    u, v = grid(2048, 1536)
    grain = noise(u, v, 818, 625)
    fine = noise(u, v, 224, 162)
    wash = noise(u, v, 65, 48)
    cloud = noise(u, v, 15, 12)
    # The edge of the UV island is the sagittal plane. Two prefrontals
    # per side, a median frontal and enlarged temporal and cheek plates.
    seeds = np.array(
        [
            (0.07, 0.61),
            (0.15, 0.92),
            (0.303, 0.884),
            (0.477, 1),
            (0.61, 0.816),
            (0.78, 1),
            (0.893, 0.806),
            (0.44, 0.691),
            (0.57, 0.495),
            (0.748, 0.59),
            (0.904, 0.508),
            (0.555, 0.252),
            (0.724, 0.298),
            (0.88, 0.202),
            (0.669, 0.04),
            (0.504, 0.028),
            (0.347, 0.072),
            (0.39, 0.346),
            (0.198, 0.278),
            (0.024, 0.16),
        ]
    )
    x = u + 0.011 * cloud + 0.002 * wash + 0.0007 * fine
    y = v + 0.018 * noise(u, v, 15, 12) + 0.004 * wash + 0.001 * fine
    edge, _ = cells(x, 0.68 * y, seeds * [1, 0.68], 6)
    mask = ramp(
        edge + 0.027 * wash + 0.017 * fine + 0.03 * cloud + 0.094 * v, 0.17, 0.265
    )
    c = mix([222, 178, 103], [255, 239, 191], ramp(edge, 0, 0.28))
    c = mix(c, [25, 19, 20], mask)
    c = mix(c, [70, 42, 22], ramp(v, 0.42, 0.94) * 0.34)
    z = 3.4 * ramp(edge, 0, 0.20) + 0.6 * ramp(edge, 0, 0.63)
    # Short, ragged dark streaks follow the keratin of the upper bill.
    streak = noise(u + 0.008 * cloud, v, 47, 5) + 0.59 * noise(u, v, 190, 8)
    horn = mix(
        [248, 218, 143],
        [52, 32, 26],
        ramp(
            0.65 * cloud + 0.29 * wash + 0.17 * fine + 0.36 * streak + 1.56 * v,
            -0.12,
            0.27,
        )
        * ramp(v, 0.03, 0.19)
        * ramp(u, 0.062, 0.105),
    )
    bill = ramp(u + 0.39 * v, 0.53, 0.505) * ramp(v, 0.66, 0.62)
    c = mix(c, horn, bill)
    c = mix(
        c, [249, 221, 163], ramp(u, 0.109, 0.058) * (0.78 + 0.15 * cloud + 0.08 * wash)
    )
    z = z * (1 - bill) + 0.75 * streak * bill
    c = mix(c, [248, 229, 184], ramp(v, 0.036, 0.009) * 0.77)
    c += (7 * grain + 7 * fine + 7 * wash + 8 * cloud)[..., None]
    maps(
        "face",
        c,
        z + 0.23 * grain + 0.61 * fine + 1.1 * wash,
        0.42 + 0.037 * wash + 0.025 * fine,
    )
    c = mix(
        [245, 206, 129], [63, 36, 20], mask * ramp(x, 0.14, 0.32) * ramp(v, 0.71, 0.26)
    )
    maps(
        "chin",
        c + (7 * grain + 8 * fine + 7 * cloud)[..., None],
        2 * ramp(edge, 0, 0.18) + 0.19 * grain + 0.59 * fine + wash,
        0.44 + 0.035 * wash,
    )


def eye():
    u, v = grid(768, 768)
    x, y = u * 2 - 1, v * 2 - 1
    r, a = np.hypot(x, y), np.arctan2(y, x) / 6.283
    grain = noise(u, v, 380)
    fibres = noise(a, r, 145, 8) + 0.6 * noise(a, r, 320, 21)
    iris = mix(
        [21, 18, 20],
        [101, 77, 49],
        ramp(fibres + grain * 0.48 + 0.87 * np.sin(r * 17), -1.1, 2),
    )
    c = mix([7, 9, 12], iris, ramp(r, 0.278, 0.316) * ramp(r, 0.62, 0.46))
    save("eye", c, 97)
    edge, _ = cells(27 * u, 6 * v, rng.random((195, 2)) * [27, 6])
    speckle = ramp(edge + 0.072 * grain, 0.07, 0.32)
    maps(
        "lids",
        mix(
            [194, 161, 107],
            [42, 31, 28],
            0.51 + 0.47 * speckle - 0.3 * ramp(v, 0.48, 0.89),
        )
        + (grain * 10)[..., None],
        1.8 * ramp(edge, 0, 0.26) + 0.23 * grain,
        0.44 + 0.04 * grain,
    )


if __name__ == "__main__":
    for i, fn in enumerate([eye, face, leather, flipper, shell]):
        if len(sys.argv) == 1 or fn.__name__ in sys.argv:
            print(fn.__name__, flush=True)
            rng = np.random.default_rng(9880 + i)
            if fn == flipper:
                flipper("front", True)
                flipper("rear", False)
            else:
                fn()
