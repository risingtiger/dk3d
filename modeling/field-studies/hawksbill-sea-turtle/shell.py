"""The dermal shell, the bridge and individually bevelled keratin scutes."""

from itertools import pairwise
from math import atan2, cos, exp, hypot, pi, sin

from anatomy_mesh import TAU, patch
from mathutils import Vector as V

WIDTH = 1.27


def radius(x, y):
    return hypot(x / 2, y / WIDTH)


def outline(a, r=1):
    return -2 * r * cos(a), WIDTH * r * sin(a)


def point(x, y, lower=False):
    """Planar shell chart. Narrow the aft end and arch the nuchal over the neck."""
    r = radius(x, y)
    yy = y * (1 - 0.137 * x - 0.04 * x * x)
    margin = -0.06 - 0.052 * x + 0.205 * exp(-(((x + 2) / 0.36) ** 2) - (y / 0.65) ** 2)
    if lower:
        # Broad bridge at the waist, scoops for the shoulder and pelvic sockets.
        inset = 1 - 0.235 * min(1, abs(x) ** 1.7)
        return V(
            (x * 0.91, yy * inset, -0.51 + 0.065 * r * r + 0.286 * r**6 - 0.035 * x)
        )
    z = (
        margin
        + 0.804 * max(0, 1 - r * r) ** 1.12
        + 0.045 * exp(-((y / 0.102) ** 2)) * max(0, 1 - r * r)
        + 0.005 * sin(11 * x + 7 * y) * sin(12 * y - 3 * x)
    )
    return V((x, yy, z))


def rounded(poly, fraction, steps):
    path = []
    poly = list(map(V, poly))
    for i, p in enumerate(poly):
        a = p.lerp(poly[i - 1], fraction)
        b = p.lerp(poly[(i + 1) % len(poly)], fraction)
        end = poly[(i + 1) % len(poly)].lerp(p, fraction)
        for j in range(5):
            t = j / 5
            path.append(a.lerp(p, t).lerp(p.lerp(b, t), t))
        for j in range(steps):
            path.append(b.lerp(end, j / steps))
    path.append(path[0])
    return path


def shield(poly, tile, part="carapace"):
    """Concentric rings run past the trailing neighbour then roll under the lip."""
    lower = part == "plastron"
    small = part == "rim"
    outer = rounded(poly, 0.165 if small else 0.135, 8 if small else 14)
    cen = sum(map(V, poly), V((0, 0))) / len(poly)
    dx = max(abs(p.x - cen.x) for p in outer)
    dy = max(abs(p.y - cen.y) for p in outer)
    clockwise = (outer[0] - cen).cross(outer[4] - cen) < 0
    n = 11 if small else 19
    rows, tex = [], []
    for t, bevel in [(j / n * 0.96, 1) for j in range(n + 1)] + [
        (0.985, 0.96),
        (0.998, 0.69),
        (1, 0.34),
        (0.983, -0.14),
        (0.948, -0.31),
    ]:
        row, uv = [], []
        for p in outer:
            a = atan2((p.y - cen.y) / dy, (p.x - cen.x) / dx)
            extent = 1.012 if lower else 1.053 + 0.039 * cos(a)
            x, y = cen.lerp(p, extent * t)
            loc = point(x, y, lower)
            if lower:
                loc.z -= 0.017 * bevel + 0.005 * (1 - t * t)
            else:
                lift = 0.019 if small else 0.029
                loc.z += lift * bevel * (1 + 0.50 * t * cos(a)) + 0.01 * (1 - t * t)
                loc.z += 0.007 * sin(7 * a + tile) * t**3
            row.append(loc)
            if lower:
                a += 2.9 * cen.x + 5 * cen.y
            u, v = 0.5 + 0.46 * t * cos(a), 0.5 + 0.46 * t * sin(a)
            uv.append((u, v) if lower else ((tile % 4 + u) / 4, (tile // 4 + v) / 4))
        rows.append(row)
        tex.append(uv)
    patch(part, "Honey" if lower else "Tortoiseshell", rows, tex, clockwise != lower)


def deck():
    # Stations shared by vertebrals and the pairs of costals on either side.
    apex = [
        outline(0.68, 0.887),
        (-0.78, 0.54),
        (0.03, 0.51),
        (0.76, 0.477),
        outline(2.65, 0.887),
    ]
    joint = [(-1.198, 0.229), (-0.385, 0.235), (0.407, 0.226), (1.108, 0.19)]
    start, end = (-1.803, 0.271), (1.799, 0.168)

    def sym(chain):
        return chain + [(x, -y) for x, y in reversed(chain)]

    shield(sym([start, apex[0], joint[0]]), 0)
    for i in range(1, 4):
        shield(sym([joint[i - 1], apex[i], joint[i]]), i)
    shield(sym([joint[3], apex[4], end]), 4)
    # Costal seams intersect the rim between, rather than on, marginal seams.
    angles = [0.68, 1.16, 1.65, 2.105, 2.65]
    joins = [outline(a, 0.887) for a in angles]
    for k, s in enumerate((-1, 1)):
        for i in range(4):
            a, b = angles[i : i + 2]
            arc = [outline(a + (b - a) * j / 4, 0.887) for j in range(1, 4)]
            path = [
                apex[i],
                joint[i],
                apex[i + 1],
                joins[i + 1],
                *reversed(arc),
                joins[i],
            ]
            if i == 3:
                path.pop(3)
            if i == 0:
                path.pop()
            shield([(x, y * s) for x, y in path], 5 + 4 * k + i)
        # Twelve marginal scutes per side including the paired supracaudals.
        marks = [
            0.197,
            0.438,
            0.698,
            0.95,
            1.192,
            1.441,
            1.694,
            1.945,
            2.202,
            2.455,
            2.70,
            2.93,
            pi,
        ]
        for i, (a, b) in enumerate(pairwise(marks)):
            tooth = max(0, min(1, (i - 4) / 5))
            edge = [
                outline(a, 0.987),
                outline((a + b) / 2, 1),
                outline(b - 0.016 * tooth if i != 11 else b - 0.091, 1 + 0.037 * tooth),
                outline(b, 0.978 - 0.012 * tooth),
            ]
            path = [
                outline(a, 0.866),
                *edge,
                outline(b, 0.866),
                outline((a + b) / 2, 0.866),
            ]
            shield([(x, s * y) for x, y in path], 13 + (i + k) % 3, "rim")
    shield(
        sym([(-1.99, 0.006), outline(0.197), (-1.77, 0.33), (-1.758, 0.002)]), 13, "rim"
    )


def base():
    # A complete, shaded shell beneath the overlapping panels. The lower
    # lip doubles back toward the plastron on both sides of the bridge.
    rows, uv = [], []
    for i in range(101):
        r = i / 100 * 0.977
        rows.append([point(*outline(TAU * j / 240, r)) for j in range(241)])
        uv.append([(r, j / 240) for j in range(241)])
    patch("carapace", "Sutures", rows, uv, True)
    rows, uv = [], []
    for i in range(75):
        r = i / 74 * 0.99
        rows.append([point(*outline(TAU * j / 240, r), True) for j in range(241)])
        uv.append([(r, j / 240) for j in range(241)])
    patch("plastron", "Bridge", rows, uv)
    rows, uv = [], []
    for i in range(23):
        t = i / 22
        row = []
        for j in range(241):
            a = TAU * j / 240
            p = point(*outline(a, 0.99), True).lerp(point(*outline(a, 0.977)), t)
            p.z -= 0.041 * sin(t * pi)
            row.append(p)
        rows.append(row)
        uv.append([(j / 40, t * 0.31) for j in range(241)])
    patch("plastron", "Bridge", rows, uv)
    # Paired plastral scutes, with separate inframarginals along the bridge.
    xmid = [-1.97, -1.62, -1.15, -0.49, 0.389, 1.09, 1.82]
    joins = [
        (-1.91, 0.21),
        (-1.566, 0.61),
        (-1.174, 0.819),
        (-0.54, 0.94),
        (0.38, 0.96),
        (1.17, 0.82),
        (1.73, 0.43),
    ]
    for s in (-1, 1):
        for i, (a, b) in enumerate(pairwise(xmid)):
            path = [(a, 0.002), joins[i], joins[i + 1], (b, 0.002)]
            shield([(x, y * s) for x, y in path], 0, "plastron")
        for i in range(4):
            jl = [joins[1], joins[2], joins[3], joins[4], joins[5]]
            a, b = jl[i : i + 2]
            angles = [0.632, 0.942, 1.302, 1.775, 2.198]
            path = [a, b, outline(angles[i + 1], 0.99), outline(angles[i], 0.99)]
            shield([(x, y * s) for x, y in path], 0, "plastron")
