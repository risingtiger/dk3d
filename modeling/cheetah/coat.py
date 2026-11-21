"""Paint a 4096-square coat and short-hair relief on the unwrapped 3D surface."""

from pathlib import Path
from itertools import product
import numpy as np
from PIL import Image
from form import head_local, profile, smoothstep

CACHE = Path(__file__).resolve().parents[1] / "maps/cheetah"
size = 4096
surface = np.load(CACHE / "surface.npz")
verts, tri, uv = (surface[n] for n in ("verts", "tri", "uv"))
rng = np.random.default_rng(73809)


def rasterize():
    # Work in batches of similarly sized triangle boxes, at texel centers.
    coords = uv * np.array([size, -size], dtype="f") + np.array(
        [-0.5, size - 0.5], dtype="f"
    )
    low = np.maximum(0, np.floor(coords.min(axis=1)).astype(int))
    high = np.minimum(size - 1, np.ceil(coords.max(axis=1)).astype(int))
    wh = high - low + 1
    wh = np.maximum(wh, 1)
    atlas = np.zeros((size, size, 3), "f")
    mask = np.zeros((size, size), bool)
    buckets = np.ceil(np.log2(wh)).astype(int)
    for bw, bh in np.unique(buckets, axis=0):
        inds = np.flatnonzero(np.all(buckets == [bw, bh], axis=1))
        w, h = 2**bw, 2**bh
        y, x = np.mgrid[:h, :w]
        count = max(1, min(1024, 160000 // (w * h)))
        for start in range(0, len(inds), count):
            k = inds[start : start + count]
            px = low[k, 0, None] + x.ravel()
            py = low[k, 1, None] + y.ravel()
            a, b, c = np.moveaxis(coords[k], 1, 0)
            delta_x = px - a[:, 0, None]
            delta_y = py - a[:, 1, None]
            b = b - a
            c = c - a
            det = b[:, 0] * c[:, 1] - b[:, 1] * c[:, 0]
            det = np.where(abs(det) > 1e-10, det, 1e-10)[:, None]
            u = (delta_x * c[:, 1, None] - delta_y * c[:, 0, None]) / det
            v = (delta_y * b[:, 0, None] - delta_x * b[:, 1, None]) / det
            row, col = np.nonzero(
                (u >= 0) & (v >= 0) & (u + v <= 1) & (px < size) & (py < size)
            )
            xx = px[row, col]
            yy = py[row, col]
            t = verts[tri[k[row]]]
            atlas[yy, xx] = (
                t[:, 0]
                + u[row, col, None] * (t[:, 1] - t[:, 0])
                + v[row, col, None] * (t[:, 2] - t[:, 0])
            )
            mask[yy, xx] = True
    return atlas, mask


def hash3(x, y, z):
    with np.errstate(over="ignore"):
        h = (
            x.astype(np.uint32) * 1597334677
            ^ y.astype(np.uint32) * 3812015801
            ^ z.astype(np.uint32) * 2798796415
        )
        h = (h ^ (h >> 16)) * np.uint32(2246822519)
        return (h ^ (h >> 13)).astype("f") / 4294967295.0


def noise(x, y, z):
    ix, iy, iz = [np.floor(k).astype("i") for k in (x, y, z)]
    fx, fy, fz = [smoothstep(0, 1, k - ik) for k, ik in zip((x, y, z), (ix, iy, iz))]
    a = np.zeros(x.shape, dtype="f")
    for dx, dy, dz in product((0, 1), repeat=3):
        a += (
            hash3(ix + dx, iy + dy, iz + dz)
            * (fx if dx else 1 - fx)
            * (fy if dy else 1 - fy)
            * (fz if dz else 1 - fz)
        )
    return a


def spot_field():
    # Dart throwing on the actual skin keeps the spots continuous across UV seams.
    t = verts[tri]
    area = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
    p = t[rng.choice(len(t), 90000, p=area.astype("d") / area.sum(dtype="d"))]
    uv = rng.random((len(p), 2))
    uv = np.where(uv.sum(axis=1)[:, None] > 1, 1 - uv, uv)
    pts = p[:, 0] + (p[:, 1] - p[:, 0]) * uv[:, :1] + (p[:, 2] - p[:, 0]) * uv[:, 1:]
    lx, ly = head_local(pts[:, 0], pts[:, 1])
    z = pts[:, 2]
    scale = (0.65 + 0.35 * smoothstep(0.6, 1.85, z)) * (
        0.49 + 0.51 * smoothstep(-2.46, -1.93, lx)
    )
    rad = (0.036 + 0.039 * rng.random(len(p))) * scale
    grid = {}
    centers = []
    radii = []
    for pt, r in zip(pts, rad):
        key = tuple(np.floor(pt / 0.16).astype(int))
        good = True
        for dx, dy, dz in neighbors:
            for idx in grid.get((key[0] + dx, key[1] + dy, key[2] + dz), ()):
                delta = centers[idx] - pt
                if delta @ delta < (1.03 * (radii[idx] + r)) ** 2:
                    good = False
                    break
            if not good:
                break
        if good:
            grid.setdefault(key, []).append(len(centers))
            centers.append(pt)
            radii.append(r)
    centers = np.asarray(centers)
    radii = np.asarray(radii)
    origin = np.floor(verts.min(axis=0) / 0.16).astype(int) - 2
    dims = np.ceil(verts.max(axis=0) / 0.16).astype(int) - origin + 3
    table = np.full((*dims, max(map(len, grid.values()))), len(centers), dtype="i")
    for key, inds in grid.items():
        cell = tuple(np.array(key) - origin)
        table[cell][: len(inds)] = inds
    return table, origin, np.vstack((centers, [99, 99, 99])), np.r_[radii, 0.001]


def pigment(p):
    x, y, z = p.T
    hx, hy = head_local(x, y)
    ay = abs(hy)
    lo, hi, wide = profile(hx)
    h = (z - lo) / np.maximum(0.06, hi - lo)
    face_z = 2.355 + (z - 2.355) / (1 + 0.16 * smoothstep(-1.58, -2.12, hx))
    on_face = smoothstep(1.86, 2.04, z) * smoothstep(-2.13, -2.43, hx)
    big = noise(x * 1.9, y * 3.2, z * 2.2)
    drift = noise(x * 5, y * 7, z * 6)
    fluff = noise(x * 31, y * 58, z * 55)
    # The coat grows rearward on the flank, and down toward the digits on the legs.
    slope = 0.16 * np.sin(x * 2) - 0.12 + 0.12 * np.sin(z * 3 + y * 2)
    upright = smoothstep(1.6, 0.85, z)
    ax = x * (1 - upright) + z * upright
    cross = (
        z * (1 - upright) - x * upright - ax * slope + 0.011 * np.sin(x * 23 + z * 13)
    )
    grain = noise(ax * 91, y * 287, cross * 299)
    hairs = noise(ax * 41 + fluff * 0.7, y * 162, cross * 191 + fluff * 1.4)
    velvet = (grain - 0.5) * 14 + (hairs - 0.5) * 19 + (fluff - 0.5) * 10
    back = smoothstep(0.30, 1.05, h)
    body = (
        np.array([231, 173, 89])
        + (np.array([178, 112, 54]) - np.array([231, 173, 89])) * back[:, None]
    )
    body += (big[:, None] - 0.5) * np.array([30, 30, 26])
    leg_boundary = np.where(
        x < 0,
        np.interp(
            x, [-3.2, -1.65, -1.30, -0.98, -0.56], [1.92, 1.85, 1.79, 1.58, 1.34]
        ),
        np.interp(
            x, [0.35, 0.74, 1.22, 1.63, 2, 3.2], [1.55, 1.75, 1.84, 1.97, 1.88, 1.85]
        ),
    )
    leg = smoothstep(leg_boundary + 0.15, leg_boundary - 0.06, z)
    underside = smoothstep(0.25, -0.02, h + 0.038 * (drift - 0.5)) * (1 - leg)
    inner_leg = leg * (
        0.15 + 0.66 * smoothstep(0.35, 0.22, abs(y))
    ) + 0.26 * leg * smoothstep(1.55, 0.50, z)
    chin = on_face * smoothstep(2.27, 2.13, face_z)
    muzzle = on_face * smoothstep(-2.69, -2.83, hx) * smoothstep(2.37, 2.235, face_z)
    tail = smoothstep(1.63, 1.91, x) * smoothstep(1.65, 1.93, z)
    underside = np.maximum.reduce([underside * (1 - tail), inner_leg, chin, muzzle])
    warm = np.array([243, 230, 197])
    base = body + (warm - body) * underside[:, None]
    # Tail lightens toward its contrasting terminal rings.
    end = smoothstep(2.80, 4.54, x) * tail
    base += (np.array([244, 228, 192]) - base) * end[:, None] * 0.87
    cell = np.floor(p / 0.16).astype("i") - origin
    dist = np.full(len(x), 3.0)
    for dx, dy, dz in neighbors:
        candidates = table[cell[:, 0] + dx, cell[:, 1] + dy, cell[:, 2] + dz]
        for i in range(candidates.shape[1]):
            ind = candidates[:, i]
            valid = ind < len(centers) - 1
            if not valid.any():
                continue
            delta = p[valid] - centers[ind[valid]]
            d = (
                np.sqrt(
                    (delta[:, 0] * 0.91) ** 2
                    + (delta[:, 1] * 1.02) ** 2
                    + (delta[:, 2] * 1.04) ** 2
                )
                / radii[ind[valid]]
            )
            dist[valid] = np.minimum(dist[valid], d)
    shape = (
        dist
        + 0.37 * (noise(x * 27, y * 27, z * 25) - 0.5)
        + 0.24 * (fluff - 0.5)
        + 0.29 * (hairs - 0.5)
    )
    spot = smoothstep(1.06, 0.84, shape) * (1 - smoothstep(0.51, 0.96, underside))
    spot *= 1 - end * smoothstep(3.30, 3.71, x)
    for mid, width in [
        (3.62, 0.071),
        (3.86, 0.079),
        (4.10, 0.074),
        (4.32, 0.069),
        (4.51, 0.069),
    ]:
        ring = (
            smoothstep(
                width + 0.012,
                width - 0.010,
                abs(x - mid + 0.012 * np.sin(y * 22 + z * 17) + 0.008 * (hairs - 0.5)),
            )
            * tail
        )
        spot = np.maximum(spot, ring)
    # Buff spectacle and a clean white arc just above each eye.
    face = smoothstep(0.095, 0.18, ay) * smoothstep(-2.24, -2.42, hx)
    orbit = ((hx + 2.60) / 0.124) ** 2 + ((face_z - 2.397) / 0.074) ** 2
    buff = smoothstep(1.45, 0.68, orbit) * face
    base += (np.array([228, 192, 131]) - base) * buff[:, None] * 0.78
    spot *= 1 - buff * 0.98
    # A warm nasal bridge bordered by the black inner-canthus to lip stripe.
    clean = smoothstep(-2.62, -2.79, hx) * on_face
    spot *= 1 - clean * 0.96
    bridge = (
        on_face
        * smoothstep(2.28, 2.36, face_z)
        * smoothstep(0.18, 0.095, ay)
        * smoothstep(-2.53, -2.73, hx)
    )
    base += (np.array([181, 124, 64]) - base) * bridge[:, None] * 0.64
    poly = [
        (-2.646, 2.388, 0.023),
        (-2.675, 2.350, 0.029),
        (-2.694, 2.304, 0.028),
        (-2.707, 2.253, 0.028),
        (-2.738, 2.203, 0.022),
        (-2.786, 2.157, 0.014),
    ]
    tear = np.zeros_like(x)
    for (ax, az, ra), (bx, bz, rb) in zip(poly, poly[1:]):
        vx, vz = bx - ax, bz - az
        u = np.clip(((hx - ax) * vx + (face_z - az) * vz) / (vx * vx + vz * vz), 0, 1)
        d = np.hypot(hx - ax - u * vx, face_z - az - u * vz)
        r = ra + (rb - ra) * u
        tear = np.maximum(
            tear, smoothstep(r + 0.006, r - 0.003, d + 0.003 * (hairs - 0.5))
        )
    spot = np.maximum(spot, tear * face)
    ink = (
        np.array([39, 32, 29])
        + (drift[:, None] - 0.5) * 14
        + (hairs[:, None] - 0.5) * 11
    )
    color = (
        base
        + (ink - base) * spot[:, None]
        + velvet[:, None] * (1 - spot[:, None] * 0.58)
    )
    return np.clip(color, 0, 255).astype("B"), (
        (hairs * 0.54 + grain * 0.46) * 255
    ).astype("B")


neighbors = list(product((-1, 0, 1), repeat=3))
table, origin, centers, radii = spot_field()
print("Pigment centers:", len(centers) - 1, flush=True)
atlas, mask = rasterize()
color = np.zeros((size, size, 3), "B")
height = np.zeros((size, size), "B")
row, col = np.nonzero(mask)
for start in range(0, len(row), 60000):
    yy = row[start : start + 60000]
    xx = col[start : start + 60000]
    color[yy, xx], height[yy, xx] = pigment(atlas[yy, xx])
del atlas
# Extend chart borders before mipmapping, including the short-hair normal field.
for i in range(10):
    old = mask.copy()
    for dy, dx in (
        (1, 0),
        (-1, 0),
        (0, 1),
        (0, -1),
        (1, 1),
        (-1, -1),
        (1, -1),
        (-1, 1),
    ):
        edge = np.roll(old, (dy, dx), (0, 1)) & ~mask
        yy, xx = np.nonzero(edge)
        color[yy, xx] = color[(yy - dy) % size, (xx - dx) % size]
        height[yy, xx] = height[(yy - dy) % size, (xx - dx) % size]
        mask |= edge
Image.fromarray(color).save(CACHE / "Savanna coat.jpg", quality=96, subsampling=0)
dv, du = np.gradient(height.astype("f") / 255)
normal = np.stack((-du * 0.72, dv * 0.72, np.ones_like(du)), axis=-1)
normal /= np.linalg.norm(normal, axis=2, keepdims=True)
Image.fromarray(((normal * 0.5 + 0.5) * 255).astype("B")).save(
    CACHE / "Hair relief.jpg", quality=94, subsampling=0
)
print("Coat and relief painted", flush=True)
