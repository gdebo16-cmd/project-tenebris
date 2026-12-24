# Weapons on her back: fourth Raider turn

Gabe, 2026-12-24: "set up long swords, great swords, shields, and larger weapons to sit on her back rather than her waist. Short swords, daggers and
smaller weapons can stay waist", and with a long sword and shield "the shield needs to sit on top like link in ocarina of time remake".

Back: LongSword (in its scabbard), GreatSword, BattleAxe, Hammer, Spear, Bow, Shield. Waist: ShortSword, HandAxe.

Work on the TEST COPY of Umbria only, in /Game/Tenebris/Gear/WeaponSet1. Her real Blueprint, EquipWeapon, DA_WeaponDef and the animation
blueprint are read only this turn, until Gabe has seen it work and the back draw exists (see "The draw").

## First: four smaller shields
Gabe, 2026-12-24 9:12 AM MT: "I think the shields need to be smaller and the non swords (Besides the bow) need to sit just a bit lower so the item
remains within the players shoulder length". `shields_1.zip` and `shields_2.zip` replace the four Shield pieces: same names and materials, reimport over the old ones the way
TURN2.md did. The straps kept their size and place, but the faces are flatter: run `6_hand_check.py` on all four again.

## Where things sit
`gear_stow.json` has one entry per piece: its axes and place in her body's own space, rest pose, already in Unreal centimetres
(made for MHC_Elf_Female_A). Offset for a bone or socket = inverse(rest transform of that bone in body space) * entry. Use spine_04 if
Weapon_Back does not hang on it, because the harness plate follows spine_04. The scabbard has its own entry; the sword sits in it.

## The harness
`SK_BackHarness_LongSword / _GreatSword / _Haft / _Bow.fbx`: skeletal meshes on her body's skeleton. Haft serves battle axe, hammer and spear. (harness_1.zip, harness_2.zip)
Textures by `2_import.py` rules. Attach to the body with Leader Pose. No harness for waist weapons. Fitted 2 cm outside the bare body and 3.5 cm
further out on the back for her long hair. Not fitted to the blouse or the armor set.

## How she equips (to try on the copy)
1. Weapon definition: three new fields. `StowSpot` (Waist or Back), `StowOffset` (Transform), `HarnessMesh`. Without them, everything stays as it is.
   On the copy, a child or duplicate of the definition is enough. Do not add fields to DA_WeaponDef yet.
2. Equip: hang the scabbard and the stowed weapon on Sheath_L or on the back, by StowSpot. Show the harness; hide the belt's hangers when nothing hangs there.
3. Shield: its own slot, separate from the weapon. Stowed on the back over the sword, in use on Weapon_L with `left_offset` from `6_hand_check.py`.
4. Report exactly which nodes in EquipWeapon and which notifies read Sheath_L, so the change to the real one is known in advance.

## The draw
The draw montage is a field on the definition (DrawMontage, SheathMontage), so a back draw needs new montages, not a new animation blueprint.
The present one reaches across to the left hip; with a back weapon the sword would jump from her back to her hand at the hip. Film that once to
confirm it. Do not change any animation.

## Look for
Pictures and film of standing, walking, running, crouching: hair (it moves by physics) through the plate, straps through the blouse, shield edge
against thighs, elbows and head, spear against the ground (its foot is only 16 to 27 cm up, so crouching and stairs matter). All four shields over the long sword.
