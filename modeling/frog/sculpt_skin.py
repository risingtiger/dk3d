"""Prepare the frog surfaces for the shared anatomical skin sculpt."""

from skin_union import fuse_surfaces


def fuse_skin(scene, nose, vent):
    eligible = {
        "Rainforest mantle",
        "Limb flash colors",
        "Wrist transition",
        "Leaf green",
        "Apricot toes",
        "Persimmon pads",
    }
    surfaces = [
        o
        for o in scene.objects
        if o.type == "MESH"
        and o.get("partId", "").startswith("frog.skin.")
        and o["partId"] != "frog.skin.tympana"
        and o.data.materials[0].name in eligible
    ]
    inner_meshes = [
        obj
        for obj in scene.objects
        if obj.get("partId") and not obj["partId"].startswith("frog.skin.")
    ]

    def section(x, y, z):
        return (
            min(1, max(0, (x - nose) / (vent - nose))),
            max(-1, min(1, (z - 0.82) / 0.49)),
            abs(y),
        )

    fuse_surfaces(scene, surfaces, section, inner_meshes)
