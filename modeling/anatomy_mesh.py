"""UV-mapped surface patches for the layered animal atlases, batched by part and paint."""

from collections import defaultdict
from math import pi, sin, cos
from mathutils import Vector as V

UP = V((0, 0, 1))
TAU = 2 * pi


class Batch:
    def __init__(self):
        self.verts = []
        self.uv = []
        self.faces = []

    def add(self, pts, uv, faces):
        start = len(self.verts)
        self.verts.extend(pts)
        self.uv.extend(uv)
        self.faces.extend(tuple(start + i for i in face) for face in faces)


batches = defaultdict(Batch)


def patch(part, mat, rows, uvrows, flip=False):
    width = len(rows[0])
    faces = []
    for i in range(len(rows) - 1):
        for j in range(width - 1):
            n = i * width + j
            face = (n, n + width, n + width + 1, n + 1)
            faces.append(face[::-1] if flip else face)
    batches[part, mat].add(
        [p for row in rows for p in row], [p for row in uvrows for p in row], faces
    )


def spline(keys, t):
    """Cardinal interpolation through every anatomical landmark."""
    x = max(0, min(1, t)) * (len(keys) - 1)
    i = min(len(keys) - 2, int(x))
    f = x - i
    a = keys[max(0, i - 1)]
    b = keys[i]
    c = keys[i + 1]
    d = keys[min(len(keys) - 1, i + 2)]
    return tuple(
        0.5
        * (
            2 * y
            + (-x0 + z) * f
            + (2 * x0 - 5 * y + 4 * z - w) * f * f
            + (-x0 + 3 * y - 3 * z + w) * f * f * f
        )
        for x0, y, z, w in zip(a, b, c, d)
    )


def sweep(part, mat, keys, steps=30, sides=20):
    # keys contain center XYZ, horizontal radius and vertical radius.
    rows = []
    uv = []
    prev = None
    for i in range(steps + 1):
        t = i / steps
        x, y, z, r, h = spline(keys, t)
        tangent = V(spline(keys, min(1, t + 0.0002))[:3]) - V(
            spline(keys, max(0, t - 0.0002))[:3]
        )
        tangent.normalize()
        across = UP.cross(tangent)
        if across.length < 0.025:
            across = prev.copy() if prev is not None else V((1, 0, 0))
            across -= tangent * across.dot(tangent)
        across.normalize()
        if prev is not None and across.dot(prev) < 0:
            across.negate()
        prev = across
        normal = tangent.cross(across).normalized()
        rows.append(
            [
                V((x, y, z))
                + across * (max(0.0001, r) * cos(TAU * j / sides))
                + normal * (max(0.0001, h) * sin(TAU * j / sides))
                for j in range(sides + 1)
            ]
        )
        uv.append([(t, j / sides) for j in range(sides + 1)])
    patch(part, mat, rows, uv, True)
    # End caps keep exposed details solid at the ends.
    g = batches[part, mat]
    for row, t, rev in [(rows[0], 0, True), (rows[-1], 1, False)]:
        ring = row[:-1]
        center = sum(ring, V()) / len(ring)
        faces = [
            (sides, (j + 1) % sides, j) if rev else (sides, j, (j + 1) % sides)
            for j in range(sides)
        ]
        g.add(
            ring + [center], [(t, j / sides) for j in range(sides)] + [(t, 0.5)], faces
        )


def line(part, mat, points, r, steps=18, sides=10, ends=0.65):
    keys = []
    for i, p in enumerate(points):
        size = r * (ends if i in (0, len(points) - 1) else 1)
        keys.append((*p, size, size))
    sweep(part, mat, keys, steps, sides)


def oval(part, mat, center, scale, axes=None, lat=24, lon=40):
    a, b, c = axes or (V((1, 0, 0)), V((0, 1, 0)), UP)
    rows = []
    uv = []
    for i in range(lat + 1):
        t = i / lat
        ph = pi * (t - 0.5)
        rows.append(
            [
                V(center)
                + a * (scale[0] * cos(ph) * cos(TAU * j / lon))
                + b * (scale[1] * cos(ph) * sin(TAU * j / lon))
                + c * (scale[2] * sin(ph))
                for j in range(lon + 1)
            ]
        )
        uv.append([(j / lon, t) for j in range(lon + 1)])
    patch(part, mat, rows, uv, a.cross(b).dot(c) > 0)
