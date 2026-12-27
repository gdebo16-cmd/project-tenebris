"""Back definitions for the eight staffs, copied from the spear's, so they use the spear's harness and its draw and put-away.
Both hang on the same clips, so a staff's place is the spear's place moved along the shaft: no bone maths needed."""
import os, sys
import unreal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gear_common import *

UP = {"MagicStaff": 39.0 - 20.5, "MonkStaff": 39.0 - 42.0}      # cm along the shaft, from stow_poses() in src/harness.py
TIER = {1: "T1_Common", 2: "T2_Magical", 3: "T3_Arcane", 4: "T4_Mythical"}
for name, d in sorted(PIECES.items()):
    if d["type"] not in UP: continue
    src, dst = "%s/Spear/DA_Back_Spear_%s" % (ROOT, TIER[d["tier"]]), path("DA_Back", name)
    da = unreal.load_asset(dst) if EAL.does_asset_exist(dst) else EAL.duplicate_asset(src, dst)
    plain, spear = unreal.load_asset(path("DA", name)), unreal.load_asset(src)
    da.modify()
    for f in ("SwordMesh", "Damage", "DisplayName"):
        da.set_editor_property(f, plain.get_editor_property(f))
    move = unreal.Transform(location=unreal.Vector(0, 0, UP[d["type"]]))
    da.set_editor_property("StowOffset", unreal.MathLibrary.compose_transforms(move, spear.get_editor_property("StowOffset")))
    save(da); unreal.log("GEAR BACK %s %s" % (name, da.get_editor_property("StowOffset")))
