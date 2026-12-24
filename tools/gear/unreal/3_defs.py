"""One weapon definition per piece, copied from DA_Longsword so it works with EquipWeapon as it stands.
DA_WeaponDef, EquipWeapon, BP_UmbriaPlayer and DA_Longsword are only read.
FIRST fill in FIELDS from probe.txt: the names on the right are guesses until then."""
import os, sys
import unreal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gear_common import *

TEMPLATE = "/Game/Tenebris/Gear/Weapons/DA_Longsword"
FIELDS = {"mesh": "SwordMesh", "scabbard": "ScabbardMesh", "damage": "Damage", "grip": None}
# "grip" is the field for the offset in the hand (a Transform). Our pieces stand along +Z with the grip centre at zero,
# edge or striking face towards +X; shields face +Y. If her current sword sits differently, put the turn here:
GRIP = unreal.Transform(unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0), unreal.Vector(1, 1, 1))

# Starting numbers of ours, relative to her current sword (1.0). Gabe has not set any balance yet.
BY_TYPE = {"ShortSword": .8, "LongSword": 1, "GreatSword": 1.5, "HandAxe": .9, "BattleAxe": 1.45, "Hammer": 1.2,
           "Spear": 1.1, "Bow": 1, "Shield": .3}
BY_TIER = {1: 1, 2: 1.25, 3: 1.6, 4: 2}

base = unreal.load_asset(TEMPLATE)
base_damage = base.get_editor_property(FIELDS["damage"])
made = 0
for name, d in sorted(PIECES.items()):
    p = path("DA", name)
    da = unreal.load_asset(p) if EAL.does_asset_exist(p) else EAL.duplicate_asset(TEMPLATE, p)
    da.modify()
    da.set_editor_property(FIELDS["mesh"], unreal.load_asset(path("SM", name)))
    da.set_editor_property(FIELDS["scabbard"], None)  # no scabbards made yet
    da.set_editor_property(FIELDS["damage"], type(base_damage)(round(base_damage * BY_TYPE[d["type"]] * BY_TIER[d["tier"]])))
    if FIELDS["grip"]:
        da.set_editor_property(FIELDS["grip"], GRIP)
    save(da)
    assert da.get_editor_property(FIELDS["mesh"]), name
    made += 1
unreal.log("GEAR DEFS: %d" % made)
