"""Paint the UV maps for the three studies. Run with Python, NumPy and Pillow."""

from pathlib import Path
from tempfile import gettempdir
import numpy as np
from PIL import Image

OUT = Path(gettempdir()) / "dk3d-field-paint"
OUT.mkdir(exist_ok=True)
rng = np.random.default_rng(1492)
TAU = np.pi * 2


def grid(w, h):
    # Row zero in the JPEG is the top edge of Blender's UV square.
    return np.meshgrid(
        (np.arange(w, dtype="f") + 0.5) / w, 1 - (np.arange(h, dtype="f") + 0.5) / h
    )


def cloud(shape, nx, ny):
    # Neighbour rows beyond the edges make the paint continuous around a limb.
    lattice = rng.integers(0, 256, (ny, nx), dtype=np.uint8)
    noise = Image.fromarray(np.pad(lattice, ((2, 2), (0, 0)), mode="wrap"))
    enlarged = noise.resize(
        (shape[1], shape[0]), Image.Resampling.BICUBIC, box=(0, 2, nx, 2 + ny)
    )
    return np.asarray(enlarged, dtype="f") / 128 - 1


def mix(base, color, amount):
    weight = np.clip(amount, 0, 1)[..., None]
    return base * (1 - weight) + np.asarray(color) * weight


def save(name, rgb):
    Image.fromarray(np.uint8(np.clip(rgb, 0, 255))).save(
        OUT / (name + ".jpg"), quality=94, subsampling=0
    )


def relief(name, height, strength):
    dy, dx = np.gradient(height)
    n = np.stack((-dx * strength, dy * strength, np.ones_like(dx)), axis=-1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    save(name + "-normal", 127.5 * (1 + n))


def cells(u, v, nx, ny):
    """Staggered, jittered scales. Distance to the next cell defines the fine dark groove."""
    x, y = u * nx, v * ny
    i, j = np.floor(x), np.floor(y)
    first = np.full_like(u, 20)
    second = first.copy()
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            cx, cy = i + a, j + b
            seed = cx % nx * 12.9898 + (cy % ny) * 78.233
            dx = x - cx - 0.5 - 0.26 * np.sin(seed) - 0.17 * ((cy % 2) - 0.5)
            dy = y - cy - 0.5 - 0.23 * np.sin(seed * 2.7)
            d = dx * dx + dy * dy
            second = np.minimum(second, np.maximum(first, d))
            first = np.minimum(first, d)
    return np.tanh((second - first) * 5.3)


def gecko_scales(u, v, nx, ny, body=False):
    """Rounded individual crowns, with a dark flexible hinge between adjacent scales."""
    # The scale rows curve around the cheek, and grow larger over the flank.
    x = nx * (u + 0.0025 * np.sin(TAU * (v * 2 + u)) * np.sin(np.pi * u))
    y = ny * v + 0.40 * np.sin(14 * u + TAU * v) + 0.22 * np.sin(TAU * (3 * v + u))
    if body:
        y += 1.25 * np.exp(-(((u - 0.18) / 0.12) ** 2)) * np.sin(TAU * (2 * v + u))
    i, j = np.floor(x), np.floor(y)
    first = np.full_like(u, 10)
    second = first.copy()
    pigment = np.zeros_like(u)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            ix, iy = i + a, j + b
            seed = (ix % nx) * 127.1 + (iy % ny) * 311.7
            jitter = np.mod(np.sin(seed) * 43758.5453, 1)
            dx = x - ix - 0.5 - 0.40 * ((iy % 2) - 0.5) - 0.27 * (jitter - 0.5)
            dy = y - iy - 0.5 - 0.25 * np.sin(seed * 0.73)
            distance = dx * dx + dy * dy
            pigment = np.where(distance < first, jitter, pigment)
            second = np.minimum(second, np.maximum(first, distance))
            first = np.minimum(first, distance)
    hinge = np.clip((second - first) * 7.0, 0, 1)
    crown = np.sqrt(np.clip(1 - first * 2.25, 0, 1)) * (0.27 + 0.73 * hinge)
    return crown, hinge, pigment


def gecko(name, region):
    body = region == "body"
    toe = region == "toe"
    w, h = (4096, 2048) if body else (1024, 512) if toe else (1536, 768)
    u, v = grid(w, h)
    back = np.sin(TAU * v)
    broad = cloud(u.shape, 12, 8)
    mottle = cloud(u.shape, 47, 23)
    crown, hinge, grain = gecko_scales(
        u,
        v,
        144 if body else 22 if toe else 57,
        56 if body else 12 if toe else 30,
        body,
    )
    # Cool forest green in the hollows, warmer yellow-green on the upper flanks.
    tint = 0.44 + 0.22 * back + 0.27 * broad + 0.13 * mottle + 0.19 * (grain - 0.5)
    green = mix([7, 83, 54], [113, 183, 40], tint)
    green = mix(
        green,
        [188, 199, 119],
        np.clip((-back - 0.20) * 1.85, 0, 1) * (0.70 + 0.22 * grain),
    )
    if region == "limb":
        green = mix(
            green,
            [161, 177, 56],
            np.clip((u - 0.69) * 2.5, 0, 1) * (0.65 + 0.24 * mottle),
        )
    if toe:
        honey = 0.23 + 0.70 * u + 0.16 * broad + 0.16 * (grain - 0.5)
        green = mix([66, 122, 62], [191, 173, 80], honey)
        green = mix(green, [207, 191, 139], np.clip((-back - 0.12) * 1.8, 0, 1) * 0.84)
        green = mix(green, [110, 122, 63], 0.21 * np.exp(-(((u - 0.48) / 0.055) ** 2)))
    if body:
        # Pigment breaks at scale boundaries. Two staggered lateral rows extend
        # the irregular shoulder and back markings down both sides of the animal.
        eye_line = np.exp(-(((back - (0.29 + 0.09 * np.sin(16 * u))) / 0.16) ** 4))
        red = (
            eye_line
            * np.clip((0.168 - u) * 155, 0, 1)
            * np.clip((u - 0.027) * 110, 0, 1)
        )
        spots = [
            (0.255, 0.25, 0.014, 0.033),
            (0.33, 0.28, 0.019, 0.041),
            (0.39, 0.20, 0.023, 0.038),
            (0.43, 0.28, 0.024, 0.040),
            (0.48, 0.22, 0.020, 0.055),
            (0.54, 0.26, 0.018, 0.042),
            (0.595, 0.19, 0.018, 0.039),
            (0.64, 0.28, 0.013, 0.031),
            (0.70, 0.22, 0.012, 0.022),
        ]
        for side in (-1, 1):
            for idx, x in enumerate((0.31, 0.375, 0.444, 0.507, 0.572, 0.632, 0.688)):
                offset = 0.145 + 0.037 * np.sin(1.78 * idx + side)
                spots.append(
                    (
                        x + 0.008 * side,
                        0.25 + side * offset,
                        0.011 + 0.004 * (idx % 3),
                        0.021 + 0.007 * ((idx + 1) % 3),
                    )
                )
            for idx, x in enumerate((0.365, 0.458, 0.555, 0.611)):
                spots.append(
                    (
                        x + 0.007 * side,
                        0.25 + side * (0.222 + 0.015 * np.cos(idx + side)),
                        0.008 + 0.002 * (idx % 2),
                        0.012 + 0.005 * (idx % 3),
                    )
                )
        for x, y, rx, ry in spots:
            # Evaluate each marking in its own UV strip to keep 4K painting inexpensive.
            left = max(0, int((x - 2 * rx) * w))
            right = min(w, int((x + 2 * rx) * w) + 1)
            sl = np.s_[:, left:right]
            dx = (u[sl] - x + 0.0028 * np.sin(v[sl] * 98)) / rx
            dy = ((v[sl] - y + 0.5) % 1 - 0.5 + 0.005 * np.sin(143 * u[sl])) / ry
            field = 1 - dx * dx - dy * dy + 0.43 * mottle[sl] + 0.20 * (grain[sl] - 0.5)
            red[sl] = np.maximum(red[sl], np.clip(4 * field, 0, 1))
        scarlet = mix([137, 35, 25], [220, 69, 43], 0.46 + 0.35 * grain + 0.16 * mottle)
        green = mix(green, scarlet, red)
    if body:
        # The rim of a gecko's mouth carries much larger, tile-like labial scales.
        # Paint the upper and lower rows along the same mouth line used by the mesh.
        lip = -0.25 - 0.14 * np.clip((u - 0.04) / 0.13, 0, 1)
        muzzle = np.clip((u - 0.025) * 110, 0, 1) * np.clip((0.206 - u) * 75, 0, 1)
        for level, height, shift in ((0.155, 0.16, 0), (-0.155, 0.17, 0.46)):
            row = (back - lip - level) / height
            along = u * 54 + shift + 0.10 * row + 0.04 * np.sin(39 * u)
            edge = np.minimum(
                (0.5 - np.abs(along % 1 - 0.5)) * 7.2, (1 - np.abs(row)) * 4
            )
            plate = np.clip(edge, 0, 1)
            area = muzzle * np.clip((1.02 - np.abs(row)) * 12, 0, 1)
            crown = crown * (1 - area) + area * (0.27 + 0.70 * np.sqrt(plate))
            hinge = hinge * (1 - area) + plate * area
            labial = mix(
                [63, 104, 58], [148, 175, 85], 0.48 + 0.24 * back + 0.20 * broad
            )
            green = mix(green, labial, area * (0.65 + 0.25 * plate))
    # A small amount of pigment stays in the hinge even where a scale is red.
    green *= (0.64 + 0.19 * hinge + 0.17 * crown)[..., None]
    green += (8 * (grain - 0.5) + 5 * mottle + 2 * broad)[..., None]
    save(name, green)
    relief(name, crown * (0.81 + 0.24 * grain) + 0.07 * mottle, 8.3 if body else 5.0)


def octopus(name, arm=False, head=False):
    u, v = grid(2048, 1024)
    dorsal = np.sin(TAU * v)
    cloud1 = cloud(u.shape, 18, 11)
    fleck = cloud(u.shape, 610, 310)
    pebble = cells(u, v, 180, 90)
    skin = mix(
        np.array([116, 61, 30]), [239, 188, 85], 0.53 + 0.51 * cloud1 + 0.16 * dorsal
    )
    skin = mix(skin, [236, 206, 166], (-dorsal - 0.24) * 1.9)
    freckle = cloud(u.shape, 240, 120)
    skin = mix(skin, [111, 67, 37], 0.46 * np.clip((freckle - 0.27) * 2, 0, 1))
    skin = mix(skin, [249, 222, 152], 0.36 * np.clip((-freckle - 0.30) * 2, 0, 1))
    if head:
        save("ochre", skin + (fleck * 9)[..., None])
    # Dark chromatophore margins surround irregular vivid iridophore rings.
    for row, vc in enumerate(([0.05, 0.44] if arm else [0.02, 0.20, 0.37, 0.53, 0.88])):
        count = 7 if arm else (3 if head else 5)
        for col in range(count):
            x = (col + 0.46 + 0.34 * (row % 2) + rng.uniform(-0.12, 0.12)) / count
            y = vc + rng.uniform(-0.028, 0.028)
            dy = (v - y + 0.5) % 1 - 0.5
            w = (0.045 if arm else 0.063 if head else 0.058) * rng.uniform(0.79, 1.12)
            h = (0.105 if arm else 0.060) * rng.uniform(0.81, 1.19)
            dx = (u - x) / w
            dy = dy / h + 0.21 * dx
            angle = np.arctan2(dy, dx)
            radius = (
                np.hypot(dx, dy)
                + 0.115 * cloud1
                + 0.036 * fleck
                + 0.054 * np.sin(3 * angle + 0.6 * col)
                + 0.034 * np.sin(5 * angle + row)
            )
            if arm:
                radius += np.clip((u - 0.80) * 2.8, 0, 1)
            edge = np.abs(radius - 0.88)
            skin = mix(skin, [66, 48, 45], np.clip((0.41 - edge) * 6.0, 0, 1))
            skin = mix(skin, [21, 53, 115], np.clip((0.225 - edge) * 16, 0, 1))
            skin = mix(skin, [12, 131, 227], np.clip((0.138 - edge) * 20, 0, 1))
            skin = mix(skin, [75, 212, 248], np.clip((0.063 - edge) * 18, 0, 1))
    skin += (fleck * 4 + cloud1 * 8 + pebble * 2 + rng.normal(0, 1, u.shape))[..., None]
    save(name, skin)
    wrinkle = cloud(u.shape, 27 if arm else 43, 24 if arm else 36)
    folds = np.exp(-(((wrinkle + 0.24 * cloud1) / 0.23) ** 2))
    relief(name, 0.26 * pebble + 0.10 * fleck + 0.70 * wrinkle - 0.32 * folds, 1.62)


def funnel_skin():
    u, v = grid(1024, 512)
    mottle = cloud(u.shape, 34, 18)
    pepper = cloud(u.shape, 260, 140)
    skin = mix([152, 113, 77], [229, 198, 155], 0.48 + 0.36 * u + 0.26 * mottle)
    skin = mix(
        skin, [135, 95, 74], np.clip((pepper - 0.40) * 1.5, 0, 1) * (0.38 - 0.26 * u)
    )
    save("funnel-skin", skin)


def chitin(name, region):
    gaster = region == "gaster"
    u, v = grid(2048, 1024)
    m = cloud(u.shape, 22, 12)
    fine = cloud(u.shape, 720, 360)
    dorsum = np.sin(TAU * v)
    if gaster:
        base = mix(
            [48, 96, 46],
            [165, 194, 83],
            0.50 + 0.23 * dorsum + 0.20 * m + 0.11 * np.sin(3.8 * u),
        )
    else:
        # The cephalic capsule and hardened joints are deeper red. The shafts
        # and younger-looking cuticle grade into amber without a metallic tint.
        value = 0.39 + 0.20 * dorsum + 0.19 * m + 0.12 * cloud(u.shape, 7, 4)
        if region == "head":
            value += 0.17 * np.sin(np.pi * u) - 0.15 * np.exp(
                -(((u - 0.86) / 0.15) ** 2)
            )
        elif region == "leg":
            value += 0.27 * np.sin(np.pi * u) ** 0.7 - 0.09 * np.cos(TAU * u)
        else:
            value += 0.18 * np.sin(TAU * (u + 0.08)) - 0.10 * np.cos(10.8 * u)
        base = mix([86, 36, 24], [215, 135, 59], np.clip(value, 0, 1))
        base = mix(base, [154, 52, 27], 0.25 * np.clip(1 - dorsum, 0, 1))
    if gaster:
        for x in [0.27, 0.50, 0.69, 0.84]:
            edge = u - x - 0.014 * np.cos(v * TAU)
            base = mix(base, [84, 111, 50], 0.76 * np.exp(-((edge / 0.008) ** 2)))
            base = mix(
                base, [199, 205, 117], 0.65 * np.exp(-(((edge + 0.012) / 0.013) ** 2))
            )
    if region == "head":
        # Two low frontal ridges enclose a finely sculptured central field.
        face = np.exp(-(((u - 0.28) / 0.25) ** 4)) * np.clip(dorsum, 0, 1)
        margin = abs(np.cos(TAU * v)) - 0.46 + 0.17 * u
        base = mix(
            base, [93, 40, 27], face * 0.48 * np.exp(-(((margin + 0.055) / 0.052) ** 2))
        )
        base = mix(base, [207, 119, 55], face * 0.42 * np.exp(-((margin / 0.055) ** 2)))
    striae = np.sin(TAU * (v * 130 + 0.7 * m + u * 8))
    save(name, base + (1.1 * striae + fine * 8 + m * 10)[..., None])
    relief(name, 0.13 * striae + 0.55 * fine, 1.15)
    rough = 0.31 + 0.038 * m + 0.024 * fine - 0.060 * np.clip(dorsum, 0, 1)
    if gaster:
        rough += 0.043
    rough += 0.025 * np.cos(2 * np.pi * u)
    save(name + "-rough", np.repeat((255 * rough)[..., None], 3, axis=2))


def iris(name, slit):
    u, v = grid(1024, 1024)
    x, y = 2 * u - 1, 2 * v - 1
    r = np.hypot(x, y)
    a = np.arctan2(y, x)
    rays = (
        0.5 * np.sin(109 * a + 9 * r)
        + 0.3 * np.sin(171 * a - 17 * r)
        + 0.2 * np.sin(72 * a + 32 * r)
    )
    base = mix(
        np.array([106, 76, 42]),
        [228, 178, 65],
        0.48 + 0.29 * rays + 0.18 * np.cos(25 * r),
    )
    base = mix(base, [26, 95, 110] if not slit else [87, 65, 42], (r - 0.80) * 6)
    if slit:
        iris_fleck = cloud(u.shape, 156, 132)
        base = mix(
            [73, 63, 36],
            [178, 151, 77],
            0.49 + 0.37 * rays + 0.20 * iris_fleck + 0.17 * y,
        )
        base = mix(base, [67, 59, 35], np.clip((r - 0.82) * 5, 0, 1))
    if not slit:
        # A large round pupil leaves a narrow copper-brown iris under the spectacle.
        base = mix(
            [54, 31, 32], [145, 78, 54], 0.51 + 0.24 * rays + 0.12 * np.cos(23 * r)
        )
        base = mix(base, [38, 53, 45], np.clip((r - 0.89) * 14, 0, 1))
    pupil = np.sqrt(
        (x / (0.85 if slit else 0.72)) ** 2 + (y / (0.13 if slit else 0.72)) ** 2
    )
    base = mix(base, [13, 15, 15], (1 - pupil) * 65)
    save(name, base)


if __name__ == "__main__":
    gecko("gecko-body", "body")
    gecko("gecko-limb", "limb")
    gecko("gecko-toe", "toe")
    octopus("ringed-mantle")
    octopus("ringed-head", head=True)
    octopus("ringed-arm", arm=True)
    chitin("amber", "thorax")
    chitin("red-capsule", "head")
    chitin("amber-leg", "leg")
    chitin("green-shell", "gaster")
    iris("gecko-iris", False)
    iris("octopus-iris", True)
    funnel_skin()
