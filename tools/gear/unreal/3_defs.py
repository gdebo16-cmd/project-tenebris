"""One weapon definition per piece, copied from DA_Longsword so it works with EquipWeapon as it stands.
DA_WeaponDef, EquipWeapon, BP_UmbriaPlayer and DA_Longsword are only read.
FIELDS and GRIP were filled in from probe.txt on 2026-12-24."""
import os, sys
import unreal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gear_common import *

TEMPLATE = "/Game/Tenebris/Gear/Weapons/DA_Longsword"
FIELDS = {"mesh": "SwordMesh", "scabbard": "ScabbardMesh", "damage": "Damage", "grip": "GripOffset", "sheathed": "SheathedSwordOffset"}
# Our pieces follow the weapon standard in tenebris_weapons.py (grip centre at zero, blade along +Z, guard along X), so in the
# Weapon_R socket the offset in the hand is zero. Do NOT copy GripOffset from DA_Longsword: its 8 cm shift puts the grip
# through her wrist (seen 2026-12-24, with her current sword too). Turns per type, if ever needed, go in GRIP: type -> Transform.
GRIP = {}

# Starting numbers of ours, relative to her current sword (1.0). Gabe has not set any balance yet.
BY_TYPE = {"ShortSword": .8, "LongSword": 1, "GreatSword": 1.5, "HandAxe": .9, "BattleAxe": 1.45, "Hammer": 1.2,
           "Spear": 1.1, "Bow": 1, "Shield": .3, "Dagger": .6, "CurvedDagger": .6, "MagicStaff": .7, "MonkStaff": 1}
BY_TIER = {1: 1, 2: 1.25, 3: 1.6, 4: 2}

WORDS = {"ShortSword": "Short Sword", "LongSword": "Longsword", "GreatSword": "Great Sword", "HandAxe": "Hand Axe",
         "BattleAxe": "Battle Axe", "MagicStaff": "Magic Staff", "MonkStaff": "Monk Staff"}

base = unreal.load_asset(TEMPLATE)
base_damage = base.get_editor_property(FIELDS["damage"])
only = [n for n in os.environ.get("GEAR_ONLY", "").split(",") if n]      # leave finished definitions alone
made = 0
for name, d in sorted(PIECES.items()):
    if only and name not in only: continue
    p = path("DA", name)
    da = unreal.load_asset(p) if EAL.does_asset_exist(p) else EAL.duplicate_asset(TEMPLATE, p)
    da.modify()
    da.set_editor_property(FIELDS["mesh"], unreal.load_asset(path("SM", name)))
    scab = "Scabbard_" + name                         # short and long swords have one; the sword sits in it with the guard on its mouth
    da.set_editor_property(FIELDS["scabbard"], unreal.load_asset(path("SM", scab)) if scab in SCABBARDS else None)
    da.set_editor_property(FIELDS["sheathed"], unreal.Transform(
        location=unreal.Vector(0, 0, SCABBARDS[scab]["sheathed_z_cm"]) if scab in SCABBARDS else unreal.Vector(0, 0, 0)))
    da.set_editor_property(FIELDS["damage"], type(base_damage)(round(base_damage * BY_TYPE[d["type"]] * BY_TIER[d["tier"]])))
    da.set_editor_property(FIELDS["grip"], GRIP.get(d["type"], unreal.Transform()))
    da.set_editor_property("DisplayName", unreal.Text("%s, %s" % (WORDS.get(d["type"], d["type"]), d["rarity"])))
    save(da)
    assert da.get_editor_property(FIELDS["mesh"]), name
    made += 1
unreal.log("GEAR DEFS: %d" % made)
