# Tenebris weapons and shields, set 1

36 pieces: 9 types, each in 4 tiers named after the game's own rarities (Common, Magical, Arcane, Mythical).
Folder name = type, tier number, tier name, for example `LongSword_T3_Arcane`.

| File | What it is |
|---|---|
| `SM_<name>.fbx` | The model, real size, one material slot |
| `T_<name>_BC.png` | Colour (sRGB on) |
| `T_<name>_N.png` | Normal, DirectX (Unreal) style |
| `T_<name>_ORM.png` | Red = contact shading, green = roughness, blue = metal (sRGB off) |
| `T_<name>_Mask.png` | Red = worn edges, green = hollows, blue = glow (sRGB off). For wear sliders in a Gear Metal material |
| `T_<name>_E.png` | Glow colour, tiers 2 to 4 except the Magical bow and shield, which do not glow (sRGB on). Start the strength near 1; high values wash the stones out to white |
| `<name>.blend` | The Blender file |

**How they sit:** weapons stand along Z with the middle of the grip at zero. Shields face -Y (Blender) with the centre at zero.
**Attach points** come in with the model: Grip, Base, Tip, Pommel on weapons (Base to Tip is the hit line); Grip, Arm, Face on shields; Grip, StringTop, StringBottom, Nock, ArrowRest on bows.
**Nanite:** use it on these when held; triangle counts run from about 17,000 to 138,000.
**Not done yet:** not imported to Unreal, not tested in a hand or in motion, no scabbards. The bows are still: a bow that draws needs bones.
Everything here is made by us in Blender. No outside models or textures. Rebuild one with `python3 sword.py long 3 <folder>`.
Build everything with `build_all.sh`, then `verify.py out` checks the files and `sheets.py out` makes the preview sheets.

**Set 2 (2026-12-26):** daggers (`sword.py dagger`, straight crossguard) with sheaths, magic staffs and monk staffs (`staff.py`), four tiers each. The lit glass balls keep a
material of their own (slot `orb`), rebuilt in Unreal from `unreal/orb.hlsl`. `waist_fit.py` finds the place of a pair of daggers on her hips, then `hanger.py` makes the leather that holds them.
