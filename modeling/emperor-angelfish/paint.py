"""Generate the specimen's 4K pigment and scale relief maps using NumPy and Pillow.

UVs are a bilateral orthographic projection in modelling units. This keeps the
head markings continuous across separate cheek plates and into the dorsal fin.
"""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

X0, X1, Z0, Z1 = -4.0, 4.32, -2.4, 2.4
W, H = 4096, 2368


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = np.asarray(t)[..., None]
    return np.asarray(a) * (1 - t) + np.asarray(b) * t


def paint(directory):
    directory.mkdir(parents=True, exist_ok=True)
    x = np.linspace(X0, X1, W, dtype="f")[None, :]
    rows = np.linspace(Z1, Z0, H, dtype="f")
    pigment = np.empty((H, W, 3), np.uint8)
    relief = np.empty((H, W), dtype="f")
    rng = np.random.default_rng(1787)
    for start in range(0, H, 64):
        z = rows[start : start + 64, None]
        grain = rng.normal(0, 1, (len(z), W))
        cloud = (
            np.sin(3.2 * x + 1.1 * z)
            + np.sin(4.1 * z - 1.4 * x)
            + np.cos(7 * z + 2 * x)
        ) / 3
        # Narrow, sweeping butter-yellow bars on a violet/cobalt field.
        sweep = (
            z
            - 0.235 * x
            + 0.046 * (x - 0.7) ** 2
            + 0.032 * np.sin(x * 1.9 + z * 1.5)
            + 0.019 * np.sin(3 * z + x)
        )
        phase = (
            sweep / 0.222
            + 0.024 * np.sin(9 * x + 14 * z)
            + 0.008 * np.sin(22 * x - 19 * z)
        )
        dist = np.abs((phase + 0.5) % 1 - 0.5)
        color = mix([39, 40, 123], [39, 93, 173], smooth(-1.8, 1.2, z + cloud * 0.2))
        color = mix(color, [20, 144, 188], (1 - smooth(0.19, 0.45, dist)) * 0.67)
        color = mix(color, [247, 160, 28], 1 - smooth(0.125, 0.175, dist))
        color = mix(color, [255, 218, 58], 1 - smooth(0.075, 0.128, dist))
        # A dark breast bib broadens ventrally, outlined in electric blue.
        aft = -1.70 + 0.17 * z - 0.32 * z * z + 0.035 * np.sin(3 * z)
        fore = -2.26 + 0.20 * z - 0.15 * z * z
        bib = np.minimum(x - fore, aft - x)
        bib = np.minimum(bib, (0.67 + 0.46 * (x + 2) - 0.52 * (x + 2) ** 2) - z)
        head = 1 - smooth(-0.04, 0.04, x - (aft - 0.02)) * smooth(-0.04, 0.04, z - 0.68)
        head *= 1 - smooth(-0.07, 0.04, x - aft)
        face = mix(
            [197, 208, 194], [110, 156, 171], smooth(-0.85, 0.88, z + 0.10 * cloud)
        )
        # A soft wash follows the convex cheek; sea-green, pearl and apricot
        # pigments shift independently of the dark mask.
        cheek_wash = np.exp(-(((x + 2.56) / 0.37) ** 2) - ((z + 0.14) / 0.73) ** 2)
        face = mix(face, [164, 194, 194], cheek_wash * 0.55)
        crown = smooth(0.25, 1.35, z) * smooth(-3.6, -2.05, x)
        face = mix(face, [205, 186, 99], crown)
        color = mix(color, face, head)
        color = mix(
            color,
            [137, 166, 149],
            head * crown * 0.23 * (0.5 + 0.5 * np.sin(16 * x + 6 * z)),
        )
        color = mix(color, [31, 125, 221], smooth(-0.09, -0.03, bib))
        color = mix(color, [32, 43, 72], smooth(-0.03, 0.027, bib))
        # The orbital mask curves under the eye toward the preopercular angle.
        center = -2.94 - 0.20 * z + 0.38 * (z - 0.43) ** 2
        mask = np.abs(x - center) - (0.245 + 0.034 * np.cos(2 * z))
        mask = np.maximum(mask, -0.90 - z + 0.12 * (x + 2.36) ** 2)
        color = mix(color, [82, 204, 240], 1 - smooth(0.046, 0.092, mask))
        color = mix(color, [28, 97, 172], 1 - smooth(0.014, 0.051, mask))
        color = mix(color, [25, 36, 56], 1 - smooth(-0.018, 0.018, mask))
        color = mix(
            color, [53, 60, 72], (1 - smooth(-0.05, 0.02, mask)) * (0.17 + 0.07 * cloud)
        )
        # Staggered ctenoid scale pockets, posterior crescents and fine circuli.
        row = (z + 0.045 * np.sin(1.6 * x) + 0.026 * x * x) / 0.081
        r = np.floor(row)
        v = row - r - 0.5
        u = ((x / 0.095 + 0.5 * (r % 2) + 0.12 * np.sin(r * 0.68 + x * 1.5)) % 1) - 0.5
        arc = u - (0.34 - 1.38 * v * v)
        rim = np.exp(-((arc / 0.073) ** 2))
        shadow = np.exp(-(((arc - 0.10) / 0.095) ** 2))
        quill = np.cos((arc + v * v * 0.4) * 55) * np.exp(-(((arc + 0.12) / 0.21) ** 2))
        scale_amt = 0.40 + 0.60 * smooth(-2.7, -1.55, x)
        tissue = (
            rim * 12 - shadow * 15 + quill * 2.4 + u * 6 + grain * 1.55
        ) * scale_amt
        # Along the cheek, minute vermiculated chromatophores break up the pigment.
        freckles = smooth(
            0.87,
            0.995,
            np.sin(92 * x + 4 * np.sin(19 * z)) * np.sin(99 * z + 3 * np.sin(16 * x)),
        )
        pepper = smooth(
            0.67,
            0.95,
            np.cos(83 * x + 6 * np.sin(17 * z)) * np.sin(95 * z + 3 * np.sin(23 * x)),
        )
        tissue += cloud * 5.6 - 14 * freckles - 13 * head * pepper
        # Fine radiating dashes on the snout and gold flecks along blue bars.
        snout = np.exp(-(((x + 3.36) / 0.32) ** 2) - ((z + 0.10) / 0.28) ** 2)
        tissue -= snout * (8 + 22 * pepper)
        tissue += (1 - head) * 6 * freckles
        pigment[start : start + len(z)] = np.uint8(
            np.clip(color + tissue[..., None], 0, 255)
        )
        relief[start : start + len(z)] = (
            rim * 0.42 - shadow * 0.12 + quill * 0.035 + u * 0.2
        ) * scale_amt + grain * 0.017
    Image.fromarray(pigment).save(
        directory / "chromatophores.jpg", quality=95, subsampling=0
    )
    dz, dx = np.gradient(relief)
    normals = np.stack([-dx * 1.8, dz * 1.8, np.ones_like(dx)], axis=-1)
    normals /= np.linalg.norm(normals, axis=-1, keepdims=True)
    Image.fromarray(np.uint8(127.5 * (normals + 1))).save(
        directory / "scale-relief.png"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    paint(parser.parse_args().directory)
