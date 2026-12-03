"""blender -b --factory-startup -P modeling/field-studies/build.py -- <octopus|gecko|ant>"""

import importlib
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
from studio import prepare, finish

animal = importlib.import_module(sys.argv[sys.argv.index("--") + 1])
spec = json.loads((here / animal.SLUG / "study.json").read_text())
prepare()
animal.build()
finish(spec, animal.section, animal.ENVELOPE, getattr(animal, "SKIN_MATERIALS", ()))
