# Turn 10: four curved dagger pairs (Raider, after the menu thread's turn)

Gabe, 2026-12-26 8:46 AM MT: "can we make 4 more curved dagger sets too?" Picture: gear/_previews/Curved_daggers_all_tiers.jpg.
Data only. Everything the Blueprint needs came with turn 9 (LOG.md there); BP_UmbriaPlayer is not changed.
The usual rules hold: nothing of Gabe's animations, montages, input or ABPs, never hair, never open or save Gabe's levels, test in L_GearCheck, commit by path.

1. Check SHA256SUMS_set3. `set3_1.zip` to `set3_3.zip` unpack into `SourceArt/Gear/WeaponSet1/pieces`, `set3_scripts.zip` into `SourceArt/Gear/WeaponSet1/unreal`
   (gear.json, gear_scabbards.json, dagger_places.json, 3_defs.py; the old entries are unchanged, only new ones added).
2. `GEAR_ONLY=<the 10 names in set3_names.txt>`, then `2_import.py`. Then `GEAR_ONLY=<the 4 CurvedDagger names>`, then `3_defs.py`.
3. `51_t9_pair_defs.py`: add `CurvedDagger` to `KINDS`. Its hangers are its own two, `SM_CurvedDaggerHanger_L` / `_R` (the straight ones do not fit its rings). Keep `RAISE` at 2.6 cm: checked for these too.
   Result: `/Game/Tenebris/Gear/WeaponSet1/CurvedDagger/DA_Back_CurvedDagger_<tier>`.
4. Which way they curve: the point of the sheath bends BACK and up, away from the leg. In the fist the blade's outer, sharp edge looks forward, away from her arm.
   The model's outer edge is +X, its inner edge -X. If a blade is the wrong way round in the hand, turn it half round its own Z in HandOffset, never by changing the socket.
5. Tests: all four with G standing; one of them walking and running; mixed with long sword, spear, shield and a straight pair; restart, then one again. These hang 9 cm further back than the straight pair:
   look whether her hand clears them better in the run and whether the hilt stays out of the puffy sleeve. If they do, tell us: we would move the straight pair to the same place.
6. Pictures: waist front, waist side, in both hands, running. Result zip under 45 MB to `transfer/weapon-set1/result/turn10` with LOG.md.

Checked in the cloud: each blade slides out along its own curve without touching its sheath; sheaths, daggers and hangers touch neither body nor blouse standing, or with thighs swung as in a walk and run. Not checked: arms, real motion.

Added by the coordinator, 2026-12-26: one try, for both kinds of dagger, at a slightly lower or further-back hang that keeps the hilt out of her sleeve. One try only; if it does not help, put the places back and note it for the final pass.
Start from the curved place (mouth 4 cm behind, z 98): try the straight pair there too. Moving 4 cm back alone did not help the running hand in turn 9.
