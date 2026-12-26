# Turn 9: daggers in pairs, magic staffs, monk staffs (Raider, only after a new yes from Gabe)

Gabe, 2026-12-26 8:00 AM MT: "Not crazy about the daggers cross guard. I'd rather it simple straight outward. Otherwise everything is good." Before that:
"Daggers can be dual wielded too so make pairs". Picture of all tiers: gear/_previews/Daggers_and_staffs_all_tiers.jpg.

Files: `set2_1.zip` to `set2_N.zip` (18 pieces) unpack into `SourceArt/Gear/WeaponSet1/pieces`, `set2_scripts.zip` into `SourceArt/Gear/WeaponSet1/unreal`. Check SHA256SUMS_set2 first.
The usual rules hold: nothing of Gabe's animations, montages, input or ABPs changes. Never hair. Never open or save Gabe's levels; test in L_GearCheck.
Commit by path, never `git add -A`. Back up BP_UmbriaPlayer first and note its sha256.

## A. Bring them in (no Blueprint change; may be done alone)
1. `GEAR_ONLY=<the 18 names in set2_names.txt>` then `2_import.py`. Every line must end in ok. The older 36 pieces are not touched.
2. `20_orb.py`: the glass ball's material (one Custom node, orb.hlsl). Expected: three times "slot 0" or "slot 1", 0 faults. LOOK at each ball from two sides against the picture:
   the light must sit INSIDE the ball and shift when the camera moves, the sign must read the right way round, and it drifts slowly (parameter Speed, 0 stops it).
   If the material does not compile, read the first error; the sum itself was run in the cloud with the same code (translated to GLSL). If the glow is too strong in her world, lower Glow Strength, not the colours.
3. `GEAR_ONLY=<the 12 weapons>` then `3_defs.py`, then `21_back_defs_staffs.py`.
4. Speed: one staff filling a third of the screen, `stat gpu` with and without it. Above 0.3 ms: tell us, we cut the 12 depths to 8.

## B. Staffs on her back (data only)
EquipWeapon with each `DA_Back_MagicStaff_*` and `DA_Back_MonkStaff_*`. Harness = the spear's (Haft). Both clips must hold the leather or the smooth shaft.
Check draw and put-away with the real key G, standing and running. Known risk: the foot of the staff hangs at shin height behind her left leg and may meet her heel in a run, like the spear's.
If it does, raise it along the shaft (`UP` in the script, at most +10 for the monk staff). Cast effects start at the staff's own socket `Cast`.

## C. A pair of daggers (Blueprint)
Places: `dagger_places.json`, body space of her rest pose, cm. `_L` hangs on her LEFT hip and is drawn by the RIGHT hand. `_R` is the second dagger, on her right hip, for the left hand.
Turn them into places relative to the bone `pelvis`: place x inverse(pelvis in component space, reference pose), the way turn 4 did it for spine_04. Do NOT hang them on Sheath_L: that socket was set by hand for the old sword.
1. Child class `DA_WeaponDef_Pair` of DA_WeaponDef: `StowOffset`, `StowOffset2`, `ScabbardOffset`, `ScabbardOffset2` (all relative to pelvis), `Hanger`, `Hanger2` (SM_DaggerHanger_L / _R, on the sheath's place), `bPair` (default true).
   Draw and put-away: the same montages the short sword uses now. Damage per hit is one dagger's.
2. New parts under Body1: `Weapon2Comp`, `Scabbard2Comp`, `Hanger1Comp`, `Hanger2Comp`, hidden by default, absolute scale on (the old belt once stretched a sword).
3. `EquipWeapon` / `PlacePieces` / `SettlePieces`: a pair definition places dagger, sheath and hanger on both sides. Stowed: pelvis with the offsets. Drawn: first in Weapon_R, second in Weapon_L, sheaths stay.
   The second one changes hands at the same moment as the first, with HoldPiece and glide 0.1. SwordBelt stays hidden (the hangers hold on to the outfit's own belt).
4. `bPair` false: only the left hip's set shows. That is a single dagger.
5. The left hand: check the grip in the fist from two sides. Weapon_L is a mirrored socket, so the second dagger may need a half turn round its own Z, as Shield and Bow have a HandOffset. Put it in `HandOffset2`, not in the socket.
6. Menu (thread "Design player menu and on-screen display"): call `EquipWeapon` with a pair definition; `EquipSecond(bool)` shows or hides the second one in its left-hand slot. A shield and a second dagger never show together; the last one chosen wins.

## Tests
- All 12 definitions one after the other, mixed with long sword, short sword and shield: nothing doubled, floating or left behind; scale 1,1,1.
- G ten times with each kind, five of them running. Two enlarged frames of the worst moment for each: sheath against thigh, sheath against hanging hand, staff against heel and hair.
- In the cloud, on her rest pose with thighs swung 52 degrees forward and 28 back, sheaths and daggers touched nothing. Her arms and her real run were not tested there.
- Restart, then look at one of each again.

Result zip under 45 MB to `transfer/weapon-set1/result/turn9` with LOG.md: what changed, what was not tested, how to undo.
