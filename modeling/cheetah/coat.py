"""Paint a 4096-square coat and short-hair relief on the unwrapped 3D surface."""

from itertools import product
from pathlib import Path

import numpy as np
from facial_form import (
    EYE_OUTLINES,
    NOSE_OUTLINE,
    elevation,
    front_pixel,
    lip_level,
    section,
)
from form import LEGS, head_local, neck_drop, on_tail, profile, smoothstep
from PIL import Image, ImageDraw, ImageFilter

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
    picked = rng.choice(len(t), 90000, p=area.astype("d") / area.sum(dtype="d"))
    p = t[picked]
    uv = rng.random((len(p), 2))
    uv = np.where(uv.sum(axis=1)[:, None] > 1, 1 - uv, uv)
    pts = p[:, 0] + (p[:, 1] - p[:, 0]) * uv[:, :1] + (p[:, 2] - p[:, 0]) * uv[:, 1:]
    lx, _ = head_local(pts[:, 0], pts[:, 1])
    z = pts[:, 2]
    scale = (0.65 + 0.35 * smoothstep(0.6, 1.85, z)) * (
        0.48 + 0.52 * smoothstep(-2.22, -1.21, lx)
    )
    rad = (0.033 + 0.039 * rng.random(len(p))) * scale
    grid = {}
    centers = []
    radii = []
    faces = []
    for pt, r, face in zip(pts, rad, picked):
        key = tuple(np.floor(pt / 0.16).astype(int))
        good = True
        for dx, dy, dz in neighbors:
            for idx in grid.get((key[0] + dx, key[1] + dy, key[2] + dz), ()):
                delta = centers[idx] - pt
                if delta @ delta < (0.98 * (radii[idx] + r)) ** 2:
                    good = False
                    break
            if not good:
                break
        if good:
            grid.setdefault(key, []).append(len(centers))
            faces.append(face)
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
    normals = np.cross(t[faces, 1] - t[faces, 0], t[faces, 2] - t[faces, 0])
    normals /= np.maximum(1e-12, np.linalg.norm(normals, axis=1, keepdims=True))
    flow = np.tile([1.0, 0.0, -0.08], (len(centers), 1))
    distance = np.full(len(centers), 0.235)
    for joints in LEGS.values():
        for a, b in zip(np.asarray(joints)[:-1], np.asarray(joints)[1:]):
            direction = b - a
            fraction = np.clip(
                (centers - a) @ direction / (direction @ direction), 0, 1
            )
            d = np.linalg.norm(centers - a - fraction[:, None] * direction, axis=1)
            use = d < distance
            flow[use], distance[use] = direction, d[use]
    flow -= normals * (flow * normals).sum(axis=1, keepdims=True)
    flow /= np.maximum(1e-8, np.linalg.norm(flow, axis=1, keepdims=True))
    cross = np.cross(normals, flow)
    return (
        table,
        origin,
        np.vstack((centers, [99, 99, 99])),
        np.r_[radii, 0.001],
        np.vstack((flow, [1, 0, 0])),
        np.vstack((cross, [0, 0, 1])),
    )


PIGMENT = Path(__file__).resolve().parent / "pigment"


# The iris and rhinarium have their own geometry. Keep their imprints out of
# the underlying fur so hiding a part also removes its image in the atlas.
def facial_pigment():
    image = Image.open(PIGMENT / "Zimanga.jpg").convert("RGB")
    nose = [front_pixel(u, v) for u, v in NOSE_OUTLINE]
    for boundary, tint in [
        *((p, (33, 28, 25)) for p in EYE_OUTLINES.values()),
        (nose, (84, 69, 56)),
    ]:
        mask = Image.new("L", image.size)
        ImageDraw.Draw(mask).polygon(
            [(round(2 * x), round(2 * y)) for x, y in boundary], fill=255
        )
        image.paste(
            tint, (0, 0, *image.size), mask.filter(ImageFilter.GaussianBlur(1.4))
        )
    return np.asarray(image)


frontal = facial_pigment()
shoulder = np.asarray(Image.open(PIGMENT / "Zimanga shoulder.jpg").convert("RGB"))
cheek = np.asarray(Image.open(PIGMENT / "Monarto cheek.jpg").convert("RGB"))

# Separate the fine filaments and small locks of the shoulder photograph from
# its spotting and lighting; use them on the golden ground between markings.
shoulder_gray = Image.fromarray(shoulder).convert("L")
fine = np.asarray(shoulder_gray, dtype="f")
soft = np.asarray(shoulder_gray.filter(ImageFilter.GaussianBlur(4.5)), dtype="f")
broad = np.asarray(shoulder_gray.filter(ImageFilter.GaussianBlur(15)), dtype="f")
fur_detail = np.clip((fine - soft) + 0.46 * (soft - broad), -43, 37)


# Estimate the illumination on the light fur between markings. Working at low
# frequency preserves the follicles, dark spots and whisker-pad texture.
def local_ground(image):
    source = Image.fromarray(image).convert("L")
    small = source.resize(
        (source.width // 12, source.height // 12), Image.Resampling.BOX
    )
    return np.asarray(
        small.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(3))
    )


front_ground = local_ground(frontal)
side_ground = local_ground(cheek)
luma = np.array([0.299, 0.587, 0.114])
flank_gold = np.array([212, 162, 101])
dorsal_gold = np.array([175, 125, 72])


def photo(image, col, row):
    x = np.clip(col, 0, image.shape[1] - 1.001)
    y = np.clip(row, 0, image.shape[0] - 1.001)
    i, j = x.astype(int), y.astype(int)
    f, g = x - i, y - j
    if image.ndim == 3:
        f, g = f[:, None], g[:, None]
    return (1 - g) * ((1 - f) * image[j, i] + f * image[j, i + 1]) + g * (
        (1 - f) * image[j + 1, i] + f * image[j + 1, i + 1]
    )


def fur_sample(along, across):
    # Reflect at swatch edges and warp the coordinates across the large surface.
    height, width = fur_detail.shape
    u = along * 554 + 184 * np.sin(across * 2.8) + 3170
    v = across * 751 - along * 117 + 89 * np.sin(along * 2.1) + 1430
    u = (width - 1) - np.abs(np.mod(u, 2 * (width - 1)) - (width - 1))
    v = (height - 1) - np.abs(np.mod(v, 2 * (height - 1)) - (height - 1))
    return photo(fur_detail, u, v)


def portrait_color(x, y, z):
    u, v = elevation(y, z)
    w, _, temple, _ = section(v)
    px, py = front_pixel(u, v)
    face = photo(frontal, 2 * px, 2 * py)
    # The reference was made in open shade. Remove its cool cast from the fur.
    # Wrap the lateral study over the vault and under the mandible. These
    # coordinates keep changing on surfaces tangent to the frontal projection.
    angle = np.arctan2((z - 2.35) / 0.28, np.abs(y) / 0.26 + 0.0001)
    profile_x = 322 + (x + 2.61) * 690 + 20 * np.sin(angle + 0.20)
    profile_y = 287 - 129 * angle + 0.12 * (v - 400)
    # At the nape, sample lower on the reference to pass below the folded ear.
    profile_y += smoothstep(480, 630, profile_x) * smoothstep(370, 100, profile_y) * 151
    flank = photo(cheek, 2 * profile_x - 230, 2 * profile_y - 65)
    forward = smoothstep(0.025, 0.14, temple - x)
    weight = (
        forward
        * smoothstep(0.94, 0.59, abs(u) / w)
        * smoothstep(70, 118, v)
        * smoothstep(865, 810, v)
    )
    color = flank + (face - flank) * weight[:, None]
    side_light = photo(
        side_ground, (2 * profile_x - 230) / 12, (2 * profile_y - 65) / 12
    )
    front_light = photo(front_ground, px / 6, py / 6)
    light = side_light + (front_light - side_light) * weight
    value = color @ luma
    # A warm ivory mandibular fringe sweeps up toward the angle of the jaw.
    # The bridge, brow and spotted cheeks carry the same ochre as the shoulder.
    pale = smoothstep(540, 745, v + 65 * smoothstep(100, 300, abs(u)))
    gold = (
        flank_gold
        + (dorsal_gold - flank_gold) * (0.34 * smoothstep(390, 80, v))[:, None]
    )
    pigment = gold + (np.array([232, 215, 188]) - gold) * pale[:, None]
    daylight = np.clip((pigment @ luma) / np.maximum(65, light), 0.88, 1.53)
    value *= 0.20 + 0.80 * daylight
    graded = value[:, None] * pigment / (pigment @ luma)[:, None]
    warm = (0.73 + 0.18 * smoothstep(-2.58, -2.08, x)) * smoothstep(18, 76, value)
    color += (graded - color) * warm[:, None]
    # Carry the dark canthal stripe around the nasal wall where the two
    # projections overlap. The stripe broadens as it reaches the whisker pads.
    levels = [323, 353, 391, 429, 471, 515, 561, 603, 634, 657, 677]
    stripe_u = np.interp(
        v, levels, [122, 122, 118, 120, 131, 147, 165, 177, 172, 157, 146]
    )
    breadth = np.interp(v, levels, [3, 6, 7, 8, 9, 10, 12, 13, 13, 10, 4])
    fibre = noise(u * 0.29, v * 0.041, x * 120)
    ink = np.exp(-(((abs(u) - stripe_u + 2 * (fibre - 0.5)) / breadth) ** 2))
    ink *= smoothstep(322, 342, v) * smoothstep(679, 661, v) * forward
    color += (
        (np.array([42, 35, 29]) + 12 * (fibre[:, None] - 0.5) - color)
        * ink[:, None]
        * 0.86
    )
    # The commissure passes around the corner of the muzzle in profile.
    outer_lip = smoothstep(90, 149, abs(u)) * smoothstep(264, 234, abs(u)) * forward
    edge = lip_level(u)
    width = 4.5 + 5.5 * np.exp(-(((abs(u) - 184) / 39) ** 2))
    slit = np.exp(-(((v - edge) / width) ** 2)) * outer_lip
    color += (np.array([53, 44, 36]) - color) * slit[:, None] * 0.93
    return color


def pigment(p):
    x, y, z = p.T
    hx, hy = head_local(x, y)
    lo, hi, _ = profile(hx)
    h = (z + neck_drop(hx) - lo) / np.maximum(0.06, hi - lo)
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
    filament = fur_sample(
        x + upright * (0.35 * z - 0.15 * x),
        z * 0.88 + y * 0.62 + 0.048 * np.sin(4.1 * x),
    )
    velvet += 0.94 * filament
    back = smoothstep(0.30, 1.05, h)
    body = flank_gold + (dorsal_gold - flank_gold) * back[:, None]
    body += (big[:, None] - 0.5) * np.array([34, 31, 25])
    dorsal = smoothstep(0.66, 1.02, h) * (1 - smoothstep(0.08, 0.31, abs(y)))
    body -= dorsal[:, None] * np.array([12, 13, 12])
    # Golden shoulders shade into cooler flanks and the pale belly.
    shoulder_heat = np.exp(-(((x + 1.04) / 0.64) ** 2) - ((h - 0.62) / 0.43) ** 2)
    body += shoulder_heat[:, None] * np.array([6, -1, -9])
    body += (drift[:, None] - 0.5) * np.array([10, 10, 9])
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
    # Medial leg fur is buff. Find the actual back of each arm so that the
    # ventral chest pigment cannot wash across a raised, forward-reaching limb.
    inner = smoothstep(0.35, 0.22, abs(y))
    for joints in LEGS.values():
        a, elbow = np.array(joints[:2])
        axis = elbow - a
        u = np.clip((p - a) @ axis / (axis @ axis), 0, 1)
        center = a + u[:, None] * axis
        dist_to_joint = np.linalg.norm(p - center, axis=1)
        arm = smoothstep(0.25, 0.16, dist_to_joint) * smoothstep(
            a[2] + 0.08, a[2] - 0.11, z
        )
        side = smoothstep(0.045, -0.063, (y - center[:, 1]) * np.sign(a[1]))
        inner += (side - inner) * arm
        leg = np.maximum(leg, arm)
    underside = smoothstep(0.25, -0.02, h + 0.038 * (drift - 0.5)) * (1 - leg)
    inner_leg = leg * (0.08 + 0.37 * inner + 0.21 * smoothstep(1.55, 0.50, z))
    tail = smoothstep(1.70, 1.92, x) * on_tail(x, y, z)
    underside = np.maximum.reduce([underside * (1 - tail), inner_leg])
    warm = np.array([236, 228, 207])
    base = body + (warm - body) * underside[:, None]
    # Tail lightens toward its contrasting terminal rings.
    end = smoothstep(2.80, 4.54, x) * tail
    base += (np.array([244, 228, 192]) - base) * end[:, None] * 0.72
    cell = np.floor(p / 0.16).astype("i") - origin
    dist = np.full(len(x), 3.0)
    nearest = np.full(len(x), len(centers) - 1)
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
            changed = np.flatnonzero(valid)[d < dist[valid]]
            nearest[changed] = ind[changed]
            dist[valid] = np.minimum(dist[valid], d)
    # Reproject individual shoulder spots in each seed's local tangent plane.
    # Their irregular, feathered boundaries and hair direction survive the bake.
    delta = p - centers[nearest]
    u = (delta * flow_axis[nearest]).sum(axis=1) / radii[nearest]
    v = (delta * cross_axis[nearest]).sum(axis=1) / radii[nearest]
    rot = 0.55 * np.sin(nearest * 1.73)
    a = (u * np.cos(rot) - v * np.sin(rot)) / 0.77
    b = (u * np.sin(rot) + v * np.cos(rot)) / 0.83
    swatch = SPOTS[nearest % len(SPOTS)]
    px = (swatch[:, 0] - 510 + a * swatch[:, 2]) * 4.941
    py = (swatch[:, 1] - 446 + b * swatch[:, 3]) * 4.941
    sample = photo(shoulder, px, py)
    luminance = sample @ np.array([0.299, 0.587, 0.114])
    spot = smoothstep(163, 28, luminance) * smoothstep(1.30, 0.80, dist)
    spot = np.maximum(spot, 0.98 * smoothstep(0.77, 0.43, dist + 0.22 * (fluff - 0.5)))
    spot *= 1 - smoothstep(0.57, 1.02, underside)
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
                abs(x - mid + 0.027 * np.sin(y * 19 + z * 14) + 0.016 * (hairs - 0.5)),
            )
            * tail
        )
        spot = np.maximum(spot, ring)
    ink = (
        np.array([39, 32, 29])
        + (drift[:, None] - 0.5) * 14
        + (hairs[:, None] - 0.5) * 11
    )
    # The pale throat continues from the mandible and narrows over the sternum.
    throat = (
        smoothstep(-1.29, -1.98, hx)
        * smoothstep(0.43, 0.05, h)
        * smoothstep(1.71, 1.90, z)
    )
    base += (np.array([231, 214, 186]) - base) * throat[:, None] * 0.91
    color = base + velvet[:, None]
    jaw = hx + 0.075 * (np.clip(h, 0, 1) - 0.5) + 0.045 * (drift - 0.5)
    head = smoothstep(-1.88, -2.23, jaw) * smoothstep(1.67, 1.82, z)
    sel = head > 0
    if np.any(sel):
        head_color = portrait_color(hx[sel], hy[sel], z[sel] + neck_drop(hx[sel]))
        color[sel] += (head_color - color[sel]) * head[sel, None]
    # Grow discrete spots out of the temple markings instead of fading every
    # marking at once at the margin of the photographic projection.
    frontier = -2.15 + 0.085 * np.sin(nearest * 2.43)
    placed = np.maximum(
        smoothstep(frontier - 0.055, frontier + 0.055, hx),
        leg * smoothstep(1.82, 1.68, z),
    )
    spot *= placed * (1 - 0.83 * throat)
    color += (ink + velvet[:, None] * 0.32 - color) * spot[:, None]
    return np.clip(color, 0, 255).astype("B"), (
        np.clip((hairs * 0.54 + grain * 0.46) * 255 + 1.25 * filament, 0, 255)
    ).astype("B")


neighbors = list(product((-1, 0, 1), repeat=3))
SPOTS = np.array(
    [
        (768, 549, 20, 16),
        (704, 567, 21, 12),
        (654, 532, 16, 11),
        (581, 546, 11, 14),
        (614, 546, 10, 12),
        (663, 621, 15, 18),
        (720, 603, 18, 15),
        (779, 612, 16, 21),
        (829, 591, 17, 12),
        (884, 585, 18, 14),
        (872, 628, 19, 14),
        (549, 575, 10, 12),
    ]
)
table, origin, centers, radii, flow_axis, cross_axis = spot_field()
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
