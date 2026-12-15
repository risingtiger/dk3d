"""Build and render the hawksbill in Blender after generating the pigment maps."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[1])]

import studio

import anatomy
import exterior
from fit import contain

study = json.loads((HERE / "study.json").read_text())
studio.PAINT = HERE.parents[1] / "maps/hawksbill"


def section(x, y, z):
    # Leave the floor of the plastron in place when opening a dorsal window.
    return min(1, max(0, (x + 3.152) / 5.244)), max(-1, min(1, z / 0.56)), abs(y)


studio.prepare()
exterior.build()
anatomy.build()
contain(study["layers"][0]["parts"])
studio.finish(study, section, None)
