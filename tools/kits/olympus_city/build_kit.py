"""Loads white_marble/build.py under another name (ours is also called build.py)."""
import importlib.util, os
from common import WM
_spec = importlib.util.spec_from_file_location('wm_build', os.path.join(WM, 'build.py'))
_m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_m)
make, export = _m.make, _m.export
