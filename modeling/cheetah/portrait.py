"""Closed cranial volume, fitted nasal leather, wet eyes, lip opening and pinnae."""

import math
import random

import numpy as np
from facial_form import (
    EYE_OUTLINES,
    NOSE_OUTLINE,
    PIXELS,
    depth,
    front_pixel,
    lip_level,
    local_point,
    section,
)
from form import head_turn
from geometry import TAU, V, add, line, ovoid
from mathutils import Matrix

# Per-vertex UVs on the small, independently selectable photographic surfaces.
detail_uv = {}


def head_shell():
    n = 172
    angles = np.arange(n) * TAU / n
    v = np.linspace(65, 870, 118)[:, None]
    width, _, side, back = section(v)
    u = width * np.sin(angles)
    x = np.where(
        np.cos(angles) >= 0, depth(u, v), side + (side - back) * np.cos(angles)
    )
    z = np.broadcast_to(2.426 + (320 - v) / PIXELS, x.shape)
    verts = [
        head_turn(p) for p in np.stack((x, -u / PIXELS, z), axis=-1).reshape(-1, 3)
    ]
    faces = []
    for i in range(len(v) - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            faces.append((a, a + n, b + n, b))
    faces += [tuple(range(n)), tuple(reversed(range((len(v) - 1) * n, len(v) * n)))]
    add("coat", "Pelage", verts, faces)


def photo_uv(u, v):
    x, y = front_pixel(u, v)
    return x / 1040, 1 - y / 968


def oval(
    part,
    mat,
    perimeter,
    center,
    position,
    *,
    color=None,
    uv=None,
    rings=32,
    segments=128,
    outward=1,
):
    """A radial patch bounded by the lid margins, nasal wings or vermilion."""
    vertices, faces, colors, mapping = [], [], [], []
    c = np.array(center)
    outer = np.array([perimeter(TAU * j / segments) for j in range(segments)])
    for i in range(rings + 1):
        r = max(0.00004, i / rings)
        for j in range(1 if i == 0 else segments):
            u, v = c + (outer[j] - c) * r
            vertices.append(position(u, v, r))
            if color:
                colors.append(color(u, v, r))
            if uv:
                mapping.append(uv(u, v))
    for j in range(segments):
        k = (j + 1) % segments
        faces.append((0, 1 + k, 1 + j))
        for i in range(rings - 1):
            a, b = 1 + i * segments + j, 1 + i * segments + k
            faces.append((a, b, b + segments, a + segments))
    # Both sides of the animal face forward. Check a patch normal in world space.
    a, b, d = (V(vertices[k]) for k in faces[segments // 2 * rings])
    if outward * (b - a).cross(d - a).dot(V((-0.925, -0.380, 0))) < 0:
        faces = [tuple(reversed(f)) for f in faces]
    add(part, mat, vertices, faces, colors if color else None)
    if uv:
        detail_uv.setdefault((part, mat), []).extend(mapping)


def outline(points):
    # The controls run clockwise in the photographic elevation.
    pts = np.array(points, dtype=float)

    def at(angle):
        t = (angle / TAU * len(pts)) % len(pts)
        i, f = math.floor(t), t % 1
        a, b, c, d = pts[[(i + j) % len(pts) for j in (-1, 0, 1, 2)]]
        return 0.5 * (
            (2 * b)
            + (-a + c) * f
            + (2 * a - 5 * b + 4 * c - d) * f * f
            + (-a + 3 * b - 3 * c + d) * f**3
        )

    return at


def face(shell):
    def skin_x(u, v):
        # Ray along the head axis. The fused shell includes small remesh offsets.
        x, y, z = local_point(u, v)
        start = V(head_turn((-3.4, y, z)))
        direction = V((math.cos(0.39), math.sin(0.39), 0))
        hit, _, _, distance = shell.ray_cast(start, direction, 1.4)
        return -3.4 + distance if hit is not None else x

    # Sample the remeshed skin once; interpolate its submillimetre offsets.
    uu = np.linspace(-300, 300, 101)
    vv = np.linspace(208, 812, 102)
    correction = np.array([[skin_x(u, v) - depth(u, v) for u in uu] for v in vv])

    def attached(u, v, proud):
        i = np.clip((u - uu[0]) / (uu[1] - uu[0]), 0, len(uu) - 1.001)
        j = np.clip((v - vv[0]) / (vv[1] - vv[0]), 0, len(vv) - 1.001)
        a, b = int(i), int(j)
        f, g = i - a, j - b
        dx = (1 - g) * ((1 - f) * correction[b, a] + f * correction[b, a + 1]) + g * (
            (1 - f) * correction[b + 1, a] + f * correction[b + 1, a + 1]
        )
        return head_turn(local_point(u, v, proud - dx))

    nose = outline(NOSE_OUTLINE)

    def leather(u, v, r):
        d = 0.014 * (1 - r * r) + 0.006 * math.exp(-(((v - 501) / 17) ** 2)) * (1 - r)
        d -= 0.020 * math.exp(
            -(((abs(u) - 56) / 19) ** 2) - ((v - 537 + 0.25 * (abs(u) - 54)) / 12) ** 2
        )
        return attached(u, v, max(0.0006, d + 0.004))

    oval("nose", "Nasal grain", nose, (0, 526), leather, uv=photo_uv, rings=43)
    for s in (-1, 1):
        # A recessed lip seam curls around the muzzle, growing heavier at the
        # mouth corner. The small pale strip directly below it belongs to the chin.
        path, widths = [], []
        for t in np.linspace(0, 1, 47):
            u = s * t * 178
            path.append(attached(u, lip_level(u) + 0.6, 0.0007))
            widths.append(0.00045 + 0.0014 * math.sin(math.pi * t) ** 1.25)
        line("muzzle", "Lip sepia", path, widths, 2, 8)

        landmarks = EYE_OUTLINES[s]

        def rectify(pt):
            px, py = pt
            u = px - front_pixel(0, py)[0]
            v = py + 0.063 * u
            return px - front_pixel(0, v)[0], v

        controls = [rectify(p) for p in landmarks]
        eye_edge = outline(controls)
        center = np.mean(controls, axis=0)
        # Fit a single optical surface to the lid margins. A cornea has smooth
        # curvature independent of the hollows of the underlying orbital mesh.
        xy = (np.asarray(controls) - center) / PIXELS
        quadratic = (xy * xy).sum(axis=1) / (2 * 0.053)
        design = np.column_stack((np.ones(len(xy)), xy))
        margins = np.array([skin_x(u, v) for u, v in controls]) - quadratic
        plane = np.linalg.lstsq(design, margins, rcond=None)[0]
        plane[0] += min(margins - design @ plane) - 0.0014

        def globe(u, v, r, center=center, plane=plane):
            a, b = (np.array([u, v]) - center) / PIXELS
            x = plane[0] + plane[1] * a + plane[2] * b + (a * a + b * b) / (2 * 0.053)
            _, y, z = local_point(u, v)
            if r > 0.90:
                t = (r - 0.90) / 0.10
                t = t * t * (3 - 2 * t)
                x += t * (skin_x(u, v) - 0.0014 - x)
            return head_turn((x, y, z))

        oval("eyes", "Amber iris", eye_edge, center, globe, uv=photo_uv, rings=36)
        # A raised, wet meniscus along the inferior palpebral margin.
        pts = []
        for t in np.linspace(0.54, 0.91, 24):
            u, v = eye_edge(TAU * t)
            pts.append(attached(u, v, 0.0017))
        line("eyes", "Wet lid", pts, [0.00022] + [0.00075] * 22 + [0.00022], 2, 7)
        ear(s)
        whiskers(s, attached)


def whiskers(side, attached):
    rng = random.Random(829 + side)
    for row in range(3):
        for j in range(5):
            u = side * (87 + 17 * j + 5 * row)
            v = 610 + 17 * row - 5.8 * j + rng.uniform(-4, 4)
            p = V(attached(u, v, 0.0008))
            normal = (
                (V(attached(u + 1, v, 0.0008)) - p)
                .cross(V(attached(u, v + 1, 0.0008)) - p)
                .normalized()
            )
            ovoid(
                "muzzle", "Follicle", p, (0.0007, 0.0021, 0.0015), normal, res=12, lat=8
            )
            # Follicles fan out from the two mystacial pads. Tips bend caudally.
            length = rng.uniform(0.112, 0.197) * (0.86 + 0.055 * j)
            delta = V(
                (
                    0.12 + rng.uniform(-0.035, 0.04),
                    -side * length,
                    0.026 - 0.021 * row + rng.uniform(-0.035, 0.023),
                )
            )
            delta.rotate(Matrix.Rotation(0.39, 3, "Z"))
            arc = V((-0.026, 0, 0.016))
            line(
                "whiskers",
                "Whisker ivory",
                [p, p + 0.31 * delta + arc, p + 0.70 * delta + 0.8 * arc, p + delta],
                [0.00065, 0.00056, 0.00035, 0.00007],
                5,
                6,
            )


def ear(s):
    # The recurved helix rises above the bowl and folds back at its outer edge.
    c = V((-2.31, s * 0.211, 2.533))
    w = V((0.55, s * 0.80, -0.20)).normalized()
    up = V((0.46, s * 0.34, 0.82)).normalized()
    normal = V((-0.73, s * 0.63, 0.16)).normalized()

    def point(u, v, r, front=True):
        lateral = (0.084 if u > 0 else 0.090) * u * (1 - 0.20 * v)
        rise = 0.100 * v
        d = (
            (
                0.019 * math.exp(-(((r - 0.84) / 0.14) ** 2))
                - 0.028 * (1 - r * r)
                + 0.014
                * math.exp(-(((u + 0.40) / 0.18) ** 2) - ((v + 0.26) / 0.53) ** 2)
            )
            if front
            else -0.0008 - 0.050 * (1 - r * r)
        )
        return head_turn(c + w * lateral + up * rise + normal * d)

    def tex(u, v):
        # The ear crops retain their own asymmetric tufts and dark central folds.
        x, y = (
            (137 - 76 * u - 16 * v, 180 - 83 * v + 14 * u)
            if s > 0
            else (844 + 67 * u + 28 * v, 170 - 72 * v - 11 * u)
        )
        return x / 1040, 1 - y / 968

    circle = lambda a: (math.cos(a), math.sin(a))
    oval("ears", "Auricular fur", circle, (0, 0), point, uv=tex, rings=29, segments=100)

    def back_color(u, v, r):
        patch = math.exp(-(((u + 0.02) / 0.79) ** 4) - ((v - 0.23) / 0.32) ** 4)
        edge = min(1, max(0, (r - 0.84) * 7))
        base = np.array([40, 34, 30]) + np.array([177, 171, 153]) * patch
        return base * (1 - edge) + np.array([167, 148, 123]) * edge

    oval(
        "ears",
        "Ear velvet",
        circle,
        (0, 0),
        lambda u, v, r: point(u, v, r, False),
        color=back_color,
        rings=26,
        segments=100,
        outward=-1,
    )
    # Close the thin outer edge between the anterior and posterior skins.
    vs, fs, rim_uv = [], [], []
    for j in range(100):
        u, v = circle(TAU * j / 100)
        vs.extend([point(u, v, 1), point(u, v, 1, False)])
        rim_uv.extend([tex(u, v), tex(0.97 * u, 0.97 * v)])
        k = (j + 1) % 100
        fs.append((2 * j, 2 * j + 1, 2 * k + 1, 2 * k))
    add("ears", "Auricular fur", vs, fs)
    detail_uv["ears", "Auricular fur"].extend(rim_uv)
    rng = random.Random(945 + s)
    for _ in range(340):
        a = rng.uniform(0, TAU)
        r = rng.uniform(0.73, 1.02)
        u, v = circle(a)
        reach = rng.uniform(0.025, 0.095)
        p = V(point(r * u, r * v, r))
        if r > 0.93:
            q = V(point((r + reach) * u, (r + reach) * v, r + reach))
            lift = 0.002
        else:
            q = V(point((r - reach) * u, (r - reach) * v, r - reach))
            lift = 0.0038
        line(
            "ears",
            "Pinna down",
            [p, p.lerp(q, 0.46) + V((0, 0, lift)), q],
            [0.00037, 0.00026, 0.00007],
            3,
            5,
        )
