"""Builds the human house, castle and city pieces from the read-only reference scripts in ref/ (unchanged), in one Blender session.
Defines: kitH, kitC, kitX (name -> object), scene, material(), MATS, bmesh helpers. Used by human_town.py."""
import os, sys
_here = os.environ.get("SHOWCASE_DIR", os.path.dirname(os.path.abspath(__file__)))
OUTDIR = os.environ.get("KIT_OUT", "/tmp/hk_fbx")
sys.argv = [sys.argv[0], "--", OUTDIR, "/tmp/hk_shots"]
_house = open(os.path.join(_here, "ref", "house_kit.py")).read().split("kit = {name: build")[0]
if os.environ.get("KEEP_SCENE"):
    _house = _house.replace("bpy.ops.wm.read_factory_settings(use_empty=True)", "pass", 1)
exec(_house)
_HB = dict(BUILDERS)
kitH = {}
for _n, _f in _HB.items():
    kitH[_n] = build(_n, _f)
    scene.collection.objects.unlink(kitH[_n])
_castle = open(os.path.join(_here, "ref", "castle_kit.py")).read()
_castle = _castle.split("# ---- an example castle")[0].split("H, T = 3.0, 1.0", 1)[1]
exec("H, T = 3.0, 1.0" + _castle)
kitC = dict(kit)
_city = open(os.path.join(_here, "ref", "city_kit.py")).read().split("exec(open(os.path.join(_here, \"castle_kit.py\")).read().split(\"# ---- an example castle\")[0])", 1)[1]
kit = {}
exec(_city)
kitX = dict(kit)
for _o in kitX.values():
    if _o.name in scene.collection.objects:
        scene.collection.objects.unlink(_o)
