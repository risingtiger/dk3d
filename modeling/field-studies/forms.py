"""Surface lofts, eye optics, and features following centerlines in specimen coordinates."""

from math import sin, cos
from mathutils import Vector as V
from anatomy_mesh import batches, patch, spline, sweep, line, TAU, UP


def loft(part, mat, keys, steps=80, sides=64, deform=None):
    """A continuous ring surface with local width, height and optional part boundaries."""
    rows = []
    for i in range(steps + 1):
        t = i / steps
        x, y, z, w, h = spline(keys, t)
        row = []
        for j in range(sides + 1):
            a = TAU * j / sides
            dy, dz = max(0.001, w) * cos(a), max(0.001, h) * sin(a)
            if deform:
                dy, dz = deform(t, a, dy, dz)
            row.append((x, y + dy, z + dz))
        rows.append(row)
    for i in range(steps):
        key = part((i + 0.5) / steps) if callable(part) else part
        patch(
            key,
            mat,
            rows[i : i + 2],
            [[(k / steps, j / sides) for j in range(sides + 1)] for k in (i, i + 1)],
            True,
        )

    for end, t in ((0, 0), (-1, 1)):
        key = part(t) if callable(part) else part
        ring = rows[end][:-1]
        center = sum((V(v) for v in ring), V()) / sides
        faces = [(sides, j, (j + 1) % sides) for j in range(sides)]
        batches[key, mat].add(
            ring + [center],
            [(t, j / sides) for j in range(sides)] + [(t, 0.5)],
            faces if t else [f[::-1] for f in faces],
        )


def strand(part, mat, pts, radii, steps=25, sides=14):
    sweep(part, mat, [(*p, r, r) for p, r in zip(pts, radii)], steps, sides)


def lens(part, mat, center, normal, w, h, depth):
    """Iris photograph coordinates on a convex cornea; the pupil lies within the paint."""
    n = V(normal).normalized()
    b = (UP - n * UP.dot(n)).normalized()
    a = b.cross(n).normalized()
    rows, uv = [], []
    for i in range(20):
        r = i / 19
        row, tex = [], []
        for j in range(65):
            ca, sa = cos(TAU * j / 64), sin(TAU * j / 64)
            row.append(
                V(center)
                + n * depth * (1 - r * r) ** 0.62
                + a * w * r * ca
                + b * h * r * sa
            )
            tex.append((0.5 + 0.5 * r * ca, 0.5 + 0.5 * r * sa))
        rows.append(row)
        uv.append(tex)
    patch(part, mat, rows, uv)
    return a, b, n


def rim(part, mat, c, a, b, w, h, rad, arc=(0, TAU)):
    pts = [
        V(c)
        + a * (w * cos(arc[0] + (arc[1] - arc[0]) * i / 36))
        + b * (h * sin(arc[0] + (arc[1] - arc[0]) * i / 36))
        for i in range(37)
    ]
    line(part, mat, pts, rad, 54, 10, 1)
