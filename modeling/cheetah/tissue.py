"""Tileable pleural pigment and subtly raised interlobular septa."""

from pathlib import Path
import numpy as np
from PIL import Image

out = Path(__file__).resolve().parents[1] / "maps/cheetah"
out.mkdir(parents=True, exist_ok=True)
n = 1024
y, x = np.mgrid[0:n, 0:n] / n
x = x + 0.003 * np.sin(12 * np.pi * y) + 0.0018 * np.sin(40 * np.pi * y)
y = y + 0.004 * np.sin(10 * np.pi * x) + 0.002 * np.sin(32 * np.pi * x)


def cells(x, y, count, seed):
    rng = np.random.default_rng(seed)
    points = rng.uniform(0.12, 0.88, (count, count, 2))
    gx = np.floor(x * count).astype(int)
    gy = np.floor(y * count).astype(int)
    a = np.full(x.shape, 9.0)
    b = a.copy()
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            cx = gx + dx
            cy = gy + dy
            shift = points[cy % count, cx % count]
            d = np.hypot(
                x * count - cx - shift[:, :, 0], y * count - cy - shift[:, :, 1]
            )
            b = np.minimum(b, np.maximum(a, d))
            a = np.minimum(a, d)
    return a, b - a


r, edge = cells(x, y, 19, 66)
rr, septa = cells(x, y, 86, 94)
pale = np.exp(-((edge / 0.036) ** 2))
fine = np.exp(-((septa / 0.068) ** 2))
grain = np.random.default_rng(438).normal(0, 0.9, x.shape)
pigment = (
    np.array([202, 124, 139])
    + pale[:, :, None] * np.array([22, 22, 16])
    + fine[:, :, None] * np.array([4, 5, 4])
)
pigment += (2.2 * np.cos(2 * np.pi * (2 * x + np.sin(4 * np.pi * y))) + 4 * r + grain)[
    :, :, None
]
Image.fromarray(np.uint8(np.clip(pigment, 0, 255))).save(
    out / "Pulmonary lobules.jpg", quality=95
)
