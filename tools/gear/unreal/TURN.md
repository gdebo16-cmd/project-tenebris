# Weapons and shields: the Unreal turn on the Raider

Start only when the coordinator says it is our turn. Raider only (WIN-HKHJ2K848VL), `C:\Users\gdebo\Projects\TenebrisUE 5.9`.

**Goal:** all 36 pieces in the project as new assets, usable through the existing weapon setup, checked in Umbria's hand and in a swing.
Gabe has not judged the looks yet, so everything must be easy to replace.

## Rules
- New files only in `/Game/Tenebris/Gear/WeaponSet1` (and `SourceArt/Gear/WeaponSet1` on disk).
- Read only: `DA_WeaponDef`, `EquipWeapon`, `DA_Longsword`, `BP_UmbriaPlayer`, `ABP_metahuman_2`, her skeleton and its sockets.
  Test on a duplicate, `WeaponSet1/_Shared/BP_UmbriaPlayer_GearCheck`, and in `L_GearCheck`, never in Gabe's levels.
- Commit locally, our paths by name. Never push the game project. Never clean or stash untracked files.
- Drive C needs 15 GB free. Expect about 1 to 2 GB for this.
- Unhook every capture or tick script when done (leftover hooks once spammed Gabe with screenshots on Play).

## Steps
1. Fetch branch `claude/project-thread-tgtvtu` of the TenebrisUE GitHub repo into a folder OUTSIDE the project.
   Check `transfer/weapon-set1/SHA256SUMS`, then unzip all parts into `SourceArt/Gear/WeaponSet1`. That gives `pieces/` and `unreal/`.
2. `1_probe.py` (changes nothing). From `probe.txt` note: the field names and types of `DA_WeaponDef`, how her current sword's
   mesh sits (which way the blade points, where the origin is, which way the edge faces), and which swing animations exist on her skeleton.
3. `2_import.py` with `GEAR_ONLY=LongSword_T2_Magical,BattleAxe_T3_Arcane,Shield_T1_Common`. Look at all three: right way up, right
   size, normals not inverted, glow not blown out. Then the full run. It must end with `36 pieces, 0 with a fault`.
4. Fill in `FIELDS` and `GRIP` in `3_defs.py`, run it. Our pieces stand along +Z, grip centre at zero, edge or striking face to +X;
   shields face +Y; a bow's string is on its -X side. If the definition has no offset field, turn the MODEL instead
   (`import_offset_rotation` on the import pipeline, and turn the attach points and the size check with it).
   Do not add fields to `DA_WeaponDef`.
5. `4_lineup.py`, then pictures: the whole grid, and one close-up per type.
6. In the hand, on the Blueprint copy, one of each type through `EquipWeapon`: LongSword_T2, ShortSword_T1, GreatSword_T3,
   HandAxe_T1, BattleAxe_T4, Hammer_T2, Spear_T3. Close-up of the hand from two sides: fingers round the grip, no fingers inside
   metal, edge facing away from the palm. Shield and bow belong in the left hand: on the copy only, a plain mesh component on `Weapon_L`.
   The existing setup probably has no left-hand route. If so, say so and leave the setup alone.
7. Swing film: the best existing one-handed swing on her skeleton with the longsword, hand axe and hammer; a two-handed one for the
   great sword, battle axe and spear if there is one. Side and front, 30 frames a second, short. Watch it: no blade through her legs, body or
   the ground at rest, nothing lagging behind the hand. If no swing exists, use the draw (G) and say so. Do not make new animations.
8. Her current sword still draws and stows with G on the original Blueprint. `git status` shows only our paths.
9. Send back on the same branch in `transfer/weapon-set1/result/` as one zip (zip, so it does not go through paid file storage): pictures,
   film, `probe.txt`, any script that changed. Commit, close Unreal, report commit id, free disk space and what is wrong.

## Not in this turn
Scabbards, a bow that draws, balance numbers (the damage in the definitions is a placeholder), new animations.
