# Umbria's new sword, scabbards and back harness: third Raider turn

Gabe asked for this on 2026-12-24: Umbria's long sword becomes the new Magical long sword (tier 2), because the pommel on the old one is too big,
with matching scabbards for the short and long swords and a back harness for the great swords.

Rules as in README.md, with ONE change: Umbria's own Blueprint may be changed, only so that she starts with DA_LongSword_T2_Magical.
The old sword, its scabbard and DA_Longsword stay in the project unchanged (Gabe no longer wants the grip number on it changed).

1. Update the clone outside the project, check SHA256SUMS, unzip `scabbards_*.zip` and `unreal_scripts.zip` over `SourceArt/Gear/WeaponSet1`.
2. `GEAR_ONLY=` the nine names in `gear_scabbards.json`, run `2_import.py`. 0 faults expected.
3. `3_defs.py`: gives the eight sword definitions their scabbard and SheathedSwordOffset. Check that the offset is in the scabbard's own space:
   the guard must rest on the scabbard's mouth. If the old scabbard mesh is read from somewhere else, say so.
4. On the TEST COPY first: equip DA_LongSword_T2_Magical; look at start, drawn and stowed (`8_draw_check.py`, WHO=ours). Look for: fist on the grip,
   guard on the mouth, blade inside the scabbard, scabbard against the belt's hangers and not through her leg or boot (it is about 5 cm longer
   than the old one), stand, walk, run.
5. Find what decides her first weapon (a default value on BP_UmbriaPlayer, or a mesh set by hand on the components). Back the Blueprint up first
   (copy of the .uasset outside Content). Change that ONE thing. If the components' own meshes are visible in the editor, set them to match,
   so she looks the same in the editor and in play. Compile, save, check draw and stow with the G key's functions on the real one, in play.
   If it needs any rewiring beyond that, stop and report instead.
6. Back harness, on the test copy only: import `SK_BackHarness_GreatSword.fbx` as a skeletal mesh on her body's skeleton into
   /Game/Tenebris/Gear/WeaponSet1/BackHarness, material MI_BackHarness_GreatSword, and let it follow her body. Place a great sword with
   `sword_matrix_body_space_m` from `gear_scabbards.json` (metres in Blender's axes, body in rest pose; to Unreal: x, -y, z, times 100), hung on
   spine_04. Pictures from the back, front and right shoulder, standing and walking. The strap was fitted 2 cm outside the bare body, without
   the blouse: note where cloth comes through. Export the blouse mesh as FBX into the results, so the strap can be fitted to it.
7. Results: `result/weapon-set1-result3.zip` with pictures and a short film of draw, walk, stow. Commit our paths and BP_UmbriaPlayer by name.
   Close Unreal, report.
