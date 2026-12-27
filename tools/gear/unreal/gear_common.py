"""Shared names for the weapon and shield import. Every other script here imports this one."""
import json, os
import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "..", "pieces")          # one folder per piece: SM_*.fbx and T_*.png
ROOT = "/Game/Tenebris/Gear/WeaponSet1"               # everything we make goes in here and nowhere else
MASTER = ROOT + "/_Shared/M_GearMetal"

with open(os.path.join(HERE, "gear.json")) as f:
    PIECES = json.load(f)                             # size and attach points, in Unreal centimetres
with open(os.path.join(HERE, "gear_scabbards.json")) as f:
    SCABBARDS = json.load(f)                          # the eight scabbards and the back harness
ALL = {**PIECES, **SCABBARDS}

EAL = unreal.EditorAssetLibrary


def folder(name):
    return "%s/%s" % (ROOT, ALL[name]["type"])


def path(prefix, name, suffix=""):
    return "%s/%s_%s%s" % (folder(name), prefix, name, suffix)


def save(asset):
    if not EAL.save_loaded_asset(asset, only_if_is_dirty=False):
        raise RuntimeError("could not save " + asset.get_path_name())
