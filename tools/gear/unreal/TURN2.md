# Weapons and shields: second, short Raider turn (new versions)

Same rules as README.md. All 36 pieces were rebuilt: shield straps for the left arm (no mirroring any more), wood, iron, bluing, leather
and runes redone. Names, sizes and attach points are the same, except Grip and Arm on shields 2 to 4.

1. Update the clone outside the project, check SHA256SUMS, unzip over `SourceArt/Gear/WeaponSet1` (these are our own files; the old ones are in git).
2. Run `2_import.py` for all 36. It replaces its own assets in place, so definitions and `L_GearCheck` keep working. It must end with 0 faults.
   If a texture or model keeps its old look, say so; do not delete and re-create assets the definitions point at.
3. `6_hand_check.py`: all four shields, plus LongSword_T1_Common, HandAxe_T2_Magical, BattleAxe_T4_Mythical. The shield offset is new and
   untested: her fist should be in the narrow strap, her forearm through the wide one, elbow behind the board, no sleeve through the front.
   Tune the numbers in `left_offset` if it is a few centimetres out; report if the MODEL is wrong.
4. New pictures of each type, tiers 1 to 4, same views as before, with exposure low enough that the pale steel does not wash out.
5. Send back `result/weapon-set1-result2.zip`, commit our paths by name, close Unreal, report.
