"""Umbria starts with the tier 2 long sword: DefaultWeapon on BP_UmbriaPlayer, plus the two component meshes so the editor view matches.
Nothing else on her Blueprint is touched; the report lists every component value that differs before and after."""
import unreal

BP = "/Game/Tenebris/Characters/Player/BP_UmbriaPlayer"
R = "/Game/Tenebris/Gear/WeaponSet1/"
DA = R + "LongSword/DA_LongSword_T2_Magical"
MESH = {"SM_Longsword_GEN_VARIABLE": R + "LongSword/SM_LongSword_T2_Magical",
        "SM_Longsword_Scabbard_GEN_VARIABLE": R + "Scabbard/SM_Scabbard_LongSword_T2_Magical"}
sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
lib = unreal.SubobjectDataBlueprintFunctionLibrary


def look(bp):
    out = {}
    for h in sub.k2_gather_subobject_data_for_blueprint(bp):
        o = lib.get_associated_object(sub.k2_find_subobject_data_from_handle(h))
        if not o:
            continue
        v = [o.get_class().get_name()]
        if isinstance(o, unreal.SceneComponent):
            v += [str(o.get_editor_property(p)) for p in ("relative_location", "relative_rotation", "relative_scale3d", "visible", "hidden_in_game")]
            v = [x.split(")")[-1] if "0x" in x else x for x in v]
        for p in ("static_mesh", "skeletal_mesh_asset"):
            try:
                m = o.get_editor_property(p); v.append(m.get_path_name() if m else None)
            except Exception:
                pass
        out[o.get_name()] = v
    return out


bp = unreal.load_asset(BP)
before = look(bp)
bp.modify()
cdo = unreal.get_default_object(bp.generated_class())
print("FIRST WEAPON was", cdo.get_editor_property("DefaultWeapon").get_path_name())
cdo.set_editor_property("DefaultWeapon", unreal.load_asset(DA))
for h in sub.k2_gather_subobject_data_for_blueprint(bp):
    o = lib.get_associated_object(sub.k2_find_subobject_data_from_handle(h))
    if o and o.get_name() in MESH:
        o.modify(); o.set_editor_property("static_mesh", unreal.load_asset(MESH[o.get_name()]))
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
now = unreal.get_default_object(bp.generated_class()).get_editor_property("DefaultWeapon").get_path_name()
print("FIRST WEAPON now", now)
after = look(bp)
diff = [k for k in set(before) | set(after) if before.get(k) != after.get(k)]
print("COMPONENTS", len(before), len(after), "changed:", sorted(diff))
for k in diff:
    print("  ", k, before.get(k), "->", after.get(k))
if DA in now and set(diff) == set(MESH):
    print("SAVED", unreal.EditorAssetLibrary.save_asset(BP, only_if_is_dirty=False))
else:
    print("NOT SAVED: something else changed")
for n in ("BP_VellariPlayer",):
    for a in unreal.AssetRegistryHelpers.get_asset_registry().get_assets_by_path("/Game/Tenebris/Characters", True):
        if str(a.asset_name) == n:
            print("CHILD", n, unreal.get_default_object(a.get_asset().generated_class()).get_editor_property("DefaultWeapon").get_name())
