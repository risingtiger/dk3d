"""Paint UV maps in sRGB and tangent-space normals. Run before build_frog.py."""

from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent / "maps"
OUT.mkdir(exist_ok=True)
rng = np.random.default_rng(817)
TAU = np.pi * 2


def grid(w, h):
    u = (np.arange(w, dtype="f") + 0.5) / w
    v = 1 - (np.arange(h, dtype="f")[:, None] + 0.5) / h
    return u, v


def wash(w, h, nx, ny):
    tile = Image.fromarray(rng.integers(0, 256, (ny, nx), dtype=np.uint8))
    return (
        np.asarray(tile.resize((w, h), Image.Resampling.BICUBIC), dtype="f") / 255 - 0.5
    )


def smooth(edge, x):
    t = np.clip(x / edge + 0.5, 0, 1)
    return t * t * (3 - 2 * t)


def blend(a, b, t):
    t = np.asarray(t)[..., None]
    return a * (1 - t) + np.asarray(b) * t


def save(key, pixels):
    im = Image.fromarray(np.clip(pixels, 0, 255).astype(np.uint8))
    if key.endswith("jpg"):
        im.save(OUT / key, quality=95, subsampling=0)
    else:
        im.save(OUT / key)


def epidermis():
    w, h = 4096, 2048
    u, v = grid(w, h)
    altitude = np.cos(TAU * (v - 0.5))
    macro = wash(w, h, 16, 12)
    medium = wash(w, h, 101, 61)
    micro = wash(w, h, 1040, 630)
    grain = rng.normal(0, 1.5, (h, w)).astype("f")
    pigment = macro * 22 + medium * 14 + micro * 18 + grain
    top = blend(
        np.array([28, 138, 45]),
        [139, 195, 32],
        np.clip(
            0.39 + 0.25 * np.sin(u * 9 - 1) + 0.23 * np.cos(TAU * v * 2) + macro * 0.57,
            0,
            1,
        ),
    )
    top += pigment[..., None]
    # Individual dark pigment clusters and small yellow-green iridophores.
    clusters = smooth(0.105, -micro - 0.23) * smooth(0.21, medium + 0.05)
    top = blend(top, [45, 99, 49], clusters * 0.21)
    top = blend(top, [193, 212, 93], smooth(0.10, micro - 0.27) * 0.13)
    belly = blend(np.array([189, 207, 155]), [239, 231, 177], 0.55 + macro * 0.50)
    flank = blend(
        np.array([14, 45, 117]),
        [11, 142, 181],
        np.clip(
            0.40 - altitude * 0.47 + macro * 0.36 + 0.20 * np.sin(u * 33 + v * 13), 0, 1
        ),
    )
    at = u + 0.055 * altitude + 0.011 * np.sin(altitude * 7 + u * 13) + 0.003 * medium
    bars = np.zeros((h, w), dtype="f")
    for i, (p, width) in enumerate(
        [
            (0.388, 0.013),
            (0.464, 0.017),
            (0.548, 0.018),
            (0.632, 0.016),
            (0.72, 0.022),
            (0.820, 0.016),
            (0.892, 0.011),
        ]
    ):
        breadth = width * (1.0 - 0.48 * altitude + 0.17 * np.sin(v * 29 + i))
        bars = np.maximum(bars, smooth(0.004, breadth - abs(at - p)))
    flank = blend(flank, [245, 224, 122], bars)
    flank += pigment[..., None] * 0.67
    mask = smooth(0.017, u - 0.325 + 0.015 * np.sin(v * 24)) * smooth(0.045, 0.908 - u)
    upper = (
        0.41
        - 0.31 * smooth(0.15, u - 0.81)
        + 0.08 * np.sin(13 * u + 1)
        + 0.049 * np.cos(u * 27)
        + medium * 0.025
    )
    lower = -0.60 + 0.36 * smooth(0.15, u - 0.81) + 0.055 * np.cos(u * 15 + 1)
    collar = smooth(0.026, upper - altitude) * smooth(0.055, altitude - lower) * mask
    chin_line = -0.17 - 0.39 * smooth(0.12, u - 0.30) + medium * 0.017
    base = blend(
        belly + pigment[..., None] * 0.40, top, smooth(0.065, altitude - chin_line)
    )
    base = blend(base, flank, collar)
    border = np.exp(-(((altitude - upper) / 0.058) ** 2)) * mask
    base = blend(base, [172, 194, 79], border * 0.44)
    # Warm raised lip margin follows the maxillary line round the snout.
    lip = (
        -0.16
        - 0.22 * np.sin(np.pi * np.clip(u / 0.335, 0, 1))
        - 0.12 * np.clip(u / 0.335, 0, 1)
    )
    lip_mask = np.exp(-(((altitude - lip) / 0.094) ** 2)) * smooth(0.035, 0.335 - u)
    base = blend(base, [210, 213, 121], lip_mask * 0.50)
    im = Image.fromarray(np.uint8(np.clip(base, 0, 255)))
    # Individually painted pale chromatophore islands on an otherwise smooth back.
    d = ImageDraw.Draw(im)
    for _ in range(100):
        x, y = rng.uniform(0.22, 0.94) * w, rng.uniform(0.37, 0.63) * h
        r = rng.choice(
            [0.65, 1, 1.8, 2, 3, 4, 7], p=[0.13, 0.15, 0.18, 0.19, 0.18, 0.13, 0.04]
        )
        d.ellipse(
            (x - r * 1.28, y - r * 0.83, x + r * 1.28, y + r * 0.83),
            fill=(129, 153, 79),
        )
        d.ellipse((x - r, y - r * 0.64, x + r, y + r * 0.64), fill=(218, 224, 155))
    im.save(OUT / "mantle.jpg", quality=95, subsampling=0)


def iris():
    size = 1536
    u, v = grid(size, size)
    x, y = (u - 0.5) * 2, (v - 0.5) * 2
    r = np.hypot(x, y)
    angle = np.arctan2(y, x)
    cloudy = wash(size, size, 36, 36)
    rad = angle + 0.024 * np.sin(r * 12 + angle * 5) + 0.045 * np.sin(r * 6 - angle * 7)
    fibers = (np.sin(rad * 171 + 2 * np.sin(rad * 23)) * 0.5 + 0.5) ** 5
    lace = (np.sin(rad * 303 + np.sin(r * 23 + angle * 11) * 1.3) * 0.5 + 0.5) ** 11
    hot = np.clip(0.60 - r * 0.26 + 0.18 * np.cos(rad * 9) + cloudy * 0.33, 0, 1)
    c = blend(np.array([133, 5, 21]), [236, 49, 21], hot)
    c += (fibers * 23 + lace * 17 + cloudy * 15)[..., None] * np.array([1, 0.63, 0.24])
    c = blend(c, [75, 21, 18], smooth(0.095, r - 0.88) * 0.77)
    # A vertical slit opens widest halfway up the iris and tapers at each tip.
    width = 0.142 * np.maximum(0, 1 - (abs(y) / 0.81) ** 1.67) ** 0.77
    edge = np.maximum(abs(x) - width, abs(y) - 0.81)
    c = blend(c, [246, 132, 38], (1 - smooth(0.022, edge - 0.020)) * 0.76)
    c = blend(c, [16, 14, 21], 1 - smooth(0.012, edge))
    save("iris.jpg", c)


def tiled_maps():
    w, h = 1024, 1024
    u, v = grid(w, h)
    lam = wash(w, h, 156, 156)
    grain = wash(w, h, 480, 480)
    cloud = wash(w, h, 16, 16)
    height = lam * 0.60 + grain * 0.17 + cloud * 0.22

    def normal(name, field, strength):
        dx = (np.roll(field, -1, 1) - np.roll(field, 1, 1)) * strength
        dy = (np.roll(field, -1, 0) - np.roll(field, 1, 0)) * strength
        vec = np.stack((-dx, dy, np.ones_like(dx)), axis=-1)
        vec /= np.linalg.norm(vec, axis=-1, keepdims=True)
        save(name, 127.5 + 127.5 * vec)

    normal("pores.png", height, 1.8)
    # Swept-limb UVs run from the body towards the digits, with dorsal at v=.25.
    alt = np.sin(TAU * v)
    c = blend(
        np.array([56, 133, 54]),
        [143, 192, 46],
        0.50 + 0.31 * cloud + 0.17 * np.sin(u * 9 + v * 9),
    )
    c = blend(c, [29, 126, 153], smooth(0.23, -0.13 - alt) * 0.93)
    c = blend(c, [246, 159, 49], smooth(0.19, -0.70 - alt) * 0.93)
    flex = np.zeros((h, w), dtype="f")
    for pos in (0.073, 0.107, 0.137, 0.806, 0.851, 0.889):
        arc = pos + 0.036 * np.cos(TAU * v) + 0.012 * np.sin(TAU * v * 2 + pos * 7)
        flex += np.exp(-(((u - arc) / 0.005) ** 2)) * (
            0.30 + 0.70 * np.maximum(0, -alt)
        )
    c += (cloud * 22 + lam * 15 + grain * 6 - flex * 18)[..., None]
    c = blend(c, [211, 213, 104], smooth(0.117, lam - 0.26) * 0.14)
    normal("limb-relief.png", height - 0.21 * flex, 2.3)
    save("limb.jpg", c)
    leaf = blend(np.array([70, 151, 47]), [138, 190, 51], 0.56 + cloud * 0.43)
    leaf += (cloud * 19 + lam * 12 + grain * 5)[..., None]
    save("joint.jpg", leaf)
    amber = np.array([241, 125, 31]) + (lam * 10 + grain * 4)[..., None]
    save("ankle.jpg", blend(c, amber, smooth(0.54, u - 0.56 + cloud * 0.08)))
    ex, ey = 2 * u - 1, 2 * v - 1
    er = np.hypot(ex, ey)
    ea = np.arctan2(ey, ex)
    tymp = blend(
        np.array([100, 133, 54]),
        [167, 174, 75],
        np.clip(0.29 + 0.33 * er + 0.17 * ey + cloud * 0.32, 0, 1),
    )
    tymp += (
        3 * np.cos(68 * ea + np.sin(er * 16)) * (1 - er)
        + 4 * np.sin(er * 39)
        + lam * 12
    )[..., None]
    save("tympanum.jpg", tymp)
    waves = np.sin(
        TAU * (v * 103 + 0.20 * np.sin(13 * u + v * 23) + 0.12 * np.sin(39 * u + v * 9))
    )
    bundles = np.sin(TAU * (v * 23 + 0.21 * np.sin(8 * u + v * 11)))
    tissue = waves * 0.26 + bundles * 0.53 + lam * 0.45 + cloud * 0.36
    save("muscle.jpg", np.array([175, 73, 69]) + tissue[..., None] * [34, 26, 21])
    normal("fibers.png", tissue, 1.2)
    # Offset cell centers make an irregular polygon network for the faveolar lung wall.
    n = 24
    ix = np.floor(u * n).astype(int)
    iy = np.floor(v * n).astype(int)
    xs = rng.uniform(0.20, 0.80, (n, n))
    ys = rng.uniform(0.20, 0.80, (n, n))
    first = np.full((h, w), 20.0)
    second = first.copy()
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            cx = (ix + dx) % n
            cy = (iy + dy) % n
            ds = (u * n - ix - dx - xs[cy, cx]) ** 2 + (
                v * n - iy - dy - ys[cy, cx]
            ) ** 2
            second = np.minimum(second, np.maximum(first, ds))
            first = np.minimum(first, ds)
    rim = np.exp(-7 * (second - first))
    color = blend(np.array([131, 63, 82]), [243, 165, 140], rim * 0.82 + 0.12)
    save("lung.jpg", color + (lam * 15 + cloud * 16)[..., None])
    normal("lung-relief.png", rim + 0.12 * lam, 4)
    normal("disc-cells.png", 0.27 * rim + 0.14 * lam, 2.4)
    # Organic colour washes with light reticulation. Keep surface markings
    # subtle enough for the larger organs to read by their silhouette.
    for name, base, accent in [
        ("liver.jpg", [142, 65, 45], [199, 112, 67]),
        ("atrium.jpg", [155, 80, 105], [215, 140, 145]),
        ("ventricle.jpg", [177, 51, 65], [222, 115, 111]),
        ("stomach.jpg", [218, 139, 119], [240, 184, 154]),
        ("kidney.jpg", [130, 55, 68], [191, 103, 84]),
        ("bone.jpg", [220, 198, 145], [181, 154, 116]),
    ]:
        lace = np.clip(rim * 0.25 + 0.11 + cloud * 0.21 + grain * 0.08, 0, 1)
        tissue = blend(np.array(base), accent, lace)
        save(name, tissue + (cloud * 19 + lam * 12 + grain * 6)[..., None])


if __name__ == "__main__":
    epidermis()
    iris()
    tiled_maps()
