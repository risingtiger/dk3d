"""Lay short directional guard hairs across the continuous painted coat."""

import bpy
import numpy as np
from form import smoothstep


def groom(xyz, tri, norm, uv, regions, parts, material, register):
    rng = np.random.default_rng(7681)
    t = xyz[tri]
    area = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
    pick = rng.choice(len(tri), 42000, p=area.astype("d") / area.sum(dtype="d"))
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
    flow += rng.uniform(-0.2, 0.2, flow.shape)
    flow -= n * (flow * n).sum(axis=1, keepdims=True)
    flow /= np.maximum(0.001, np.linalg.norm(flow, axis=1, keepdims=True))
    across = np.cross(n, flow)
    amp = rng.uniform(0.72, 1.36, len(x))
    fluff = (0.013 + 0.011 * smoothstep(2.55, 1.94, z) + 0.007 * (x > 1.74)) * amp
    fluff *= np.where(regions[pick] == "face_fur", 0.64, 1)
    stem = base - n * 0.001
    shoulder = base + (flow * 0.40 + n * 0.19) * fluff[:, None]
    tip = base + (flow + n * 0.18) * fluff[:, None]
    span = (0.00088 * amp)[:, None] * across
    samples = np.stack(
        (stem - span, stem + span, shoulder + span * 0.64, shoulder - span * 0.64, tip),
        axis=1,
    )
    for part in np.unique(regions):
        sel = regions[pick] == part
        vs = samples[sel].reshape(-1, 3)
        idx = np.arange(sel.sum())[:, None] * 5
        faces = np.concatenate((idx + [0, 2, 1], idx + [0, 3, 2], idx + [3, 4, 2]))
        mesh = bpy.data.meshes.new("Guard hairs · " + part)
        mesh.from_pydata(vs.tolist(), [], faces.tolist())
        mesh.update()
        # Keep lighting consistent with the pelt, including along the silhouette.
        mesh.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
        mesh.normals_split_custom_set_from_vertices(
            np.repeat(n[sel], 5, axis=0).tolist()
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
