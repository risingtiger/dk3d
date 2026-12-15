"""Keep all five systems nested, including the flippers in their sockets."""

from anatomy_mesh import batches
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree


def hull(keys):
    verts, faces = [], []
    for key in keys:
        data = batches[key]
        start = len(verts)
        verts.extend(data.verts)
        faces.extend(tuple(start + i for i in f) for f in data.faces)
    corners = [(min(v) - 0.16, max(v) + 0.16) for v in zip(*verts)]
    return corners, BVHTree.FromPolygons(verts, faces)


def contain(skin):
    # Only the continuous substrate bounds the body. The scutes overlap
    # one another and their rolled undersides face into the shell.
    regions = [
        hull([("carapace", "Sutures"), ("plastron", "Bridge")]),
        hull(
            [
                (part, mat)
                for part in ("head", "beak")
                for mat in ("Crown", "Ivory mandible")
            ]
        ),
        hull([("neck", "Neck folds")]),
        hull([("front", "Fore scales")]),
        hull([("rear", "Hind scales")]),
        hull([("tail", "Neck folds")]),
    ]
    for (part, mat), data in batches.items():
        if part in skin:
            continue
        for i, vertex in enumerate(data.verts):
            p = V(vertex)
            closest = None
            # Take the union of the regions. E.g. an arm bone beneath the
            # shell may be outside the flipper without leaving the animal.
            for bounds, tree in regions:
                if any(x < a or x > b for x, (a, b) in zip(p, bounds)):
                    continue
                # Oblique probes avoid running exactly along the sagittal UV seam.
                up = tree.ray_cast(p, (0.00071, 0.00033, 1))[1]
                down = tree.ray_cast(p, (-0.00071, -0.00033, -1))[1]
                inside = up and down and up.z > 0 and down.z < 0
                margin = (
                    0.006
                    if part in ("fingers", "toes", "digital", "tendons")
                    else 0.018
                )
                q, n, _, dist = tree.find_nearest(p, margin if inside else 0.22)
                if inside and q is None:
                    closest = None
                    break
                if q is not None:
                    score = -dist if inside else dist
                    if closest is None or score < closest[0]:
                        closest = score, q - n * margin
            if closest:
                data.verts[i] = closest[1]
