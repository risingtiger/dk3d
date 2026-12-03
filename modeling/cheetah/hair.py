"""Lay short directional guard hairs across the continuous painted coat."""

import bpy
import numpy as np
from facial_form import elevation, lip_level
from form import LEGS, head_local, neck_drop, running_pose, smoothstep


def groom(xyz, tri, norm, posed_norm, uv, regions, parts, material, register):
    rng = np.random.default_rng(7681)
    t = xyz[tri]
    area = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
    density = area.astype("d") * np.where(regions == "face_fur", 3.2, 1)
    pick = rng.choice(len(tri), 82000, p=density / density.sum())
    a, b = rng.random((2, len(pick)))
    folded = a + b > 1
    a[folded] = 1 - a[folded]
    b[folded] = 1 - b[folded]
    bary = np.stack((1 - a - b, a, b), axis=1)[:, :, None]
    base = (t[pick] * bary).sum(axis=1)
    n = (norm[tri[pick]] * bary).sum(axis=1)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    tu = (uv[pick] * bary).sum(axis=1)
    x, y, z = base.T
    legs = np.isin(regions[pick], ["forelegs", "hindlegs"]).astype("f")
    flow = np.stack(
        (1 - legs * 0.82, 0.24 * y + 0.08 * np.sin(x * 3), -0.21 - 0.85 * legs), axis=1
    )
    hx, hy = head_local(x, y)
    facial = regions[pick] == "face_fur"
    throat = smoothstep(-1.45, -2.06, hx) * smoothstep(2.32, 2.07, z + neck_drop(hx))
    flow[facial, 1] = 0.25 + 1.6 * hy[facial]
    flow[:, 2] -= 0.73 * throat
    # Follow the long axis of each moving limb, including the forward-reaching
    # wrist. A vertical growth direction would cross the tendons in suspension.
    distance = np.full(len(x), np.inf)
    for joints in LEGS.values():
        points = np.array(joints)
        for start, end in zip(points[:-1], points[1:]):
            strand = end - start
            u = np.clip((base - start) @ strand / (strand @ strand), 0, 1)
            d = np.linalg.norm(base - start - u[:, None] * strand, axis=1)
            take = (legs > 0) & (d < distance)
            flow[take] = strand / np.linalg.norm(strand)
            distance[take] = d[take]
    flow += rng.uniform(-0.2, 0.2, flow.shape)
    flow -= n * (flow * n).sum(axis=1, keepdims=True)
    flow /= np.maximum(0.001, np.linalg.norm(flow, axis=1, keepdims=True))
    across = np.cross(n, flow)
    amp = rng.uniform(0.72, 1.36, len(x))
    fluff = (0.013 + 0.011 * smoothstep(2.55, 1.94, z) + 0.007 * (x > 1.74)) * amp
    fluff *= np.where(facial, 0.52, 1)
    fluff += (0.011 * throat + 0.005 * facial * smoothstep(0.14, 0.24, abs(hy))) * amp
    # Keep exposed cornea, leather and the vermilion free of guard hairs.
    u, v = elevation(hy, z + neck_drop(hx))
    naked = (
        facial
        & (hx < -2.55)
        & (
            (((abs(u) - 169) / 75) ** 2 + ((v - 320) / 46) ** 2 < 1)
            | ((u / 106) ** 2 + ((v - 532) / 76) ** 2 < 1)
            | ((abs(u) < 160) & (abs(v - lip_level(u)) < 13))
        )
    )
    stem = base - n * 0.001
    shoulder = (
        base + (flow * 0.40 + n * (0.22 + 0.20 * throat[:, None])) * fluff[:, None]
    )
    tip = base + (flow + n * (0.21 + 0.26 * throat[:, None])) * fluff[:, None]
    span = (0.00088 * amp)[:, None] * across
    samples = np.stack(
        (stem - span, stem + span, shoulder + span * 0.64, shoulder - span * 0.64, tip),
        axis=1,
    )
    root_norm = (posed_norm[tri[pick]] * bary).sum(axis=1)
    root_norm /= np.maximum(1e-8, np.linalg.norm(root_norm, axis=1, keepdims=True))
    for part in np.unique(regions):
        sel = (regions[pick] == part) & ~naked
        vs = samples[sel].reshape(-1, 3)
        idx = np.arange(sel.sum())[:, None] * 5
        faces = np.concatenate((idx + [0, 2, 1], idx + [0, 3, 2], idx + [3, 4, 2]))
        mesh = bpy.data.meshes.new("Guard hairs · " + part)
        mesh.from_pydata(running_pose(vs).tolist(), [], faces.tolist())
        mesh.update()
        # Keep lighting consistent with the pelt, including along the silhouette.
        mesh.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
        mesh.normals_split_custom_set_from_vertices(
            np.repeat(root_norm[sel], 5, axis=0).tolist()
        )
        tint = np.repeat(tu[sel], 5, axis=0)
        mesh.uv_layers.new(name="Root pigment").data.foreach_set(
            "uv", tint[faces.ravel()].astype("f").ravel()
        )
        parent, col = parts[part]
        obj = bpy.data.objects.new(mesh.name, mesh)
        col.objects.link(obj)
        obj.parent = parent
        mesh.materials.append(material)
        register(obj, vs, part)
