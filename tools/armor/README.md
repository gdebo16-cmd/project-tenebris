# First armor set: 7 pieces in 4 tiers

Plate armor for TenebrisUE, made to match the weapons and shields in `gear/`. Everything here is our own modeling.
The finished models and textures are too large for git; they are in the project's shared files under `gear/armor/`.
Fitted to Umbria (MHC_Elf_Female_A), on her own skeleton. **Not in Unreal yet.**

| Tier | Metal | Leather | Stones |
|---|---|---|---|
| T1 Common | forge-black iron | brown | none |
| T2 Magical | bright steel, brass edges | burgundy | faint blue |
| T3 Arcane | blued steel, silver edges, fluted | black | violet |
| T4 Mythical | pale steel, etched gold borders | blue | warm gold |

| Piece | Triangles, near to far (4 levels) | Follows these bones | Suggested wardrobe slot |
|---|---|---|---|
| Helmet | 24k / 12k / 6k / 2k | head | Head |
| Chest (breastplate, back, collar, hip plates) | 42k / 21k / 10k / 3k | spine, pelvis, thighs | Mid or Outer |
| Shoulders (pair) | 28k / 14k / 7k / 2k | clavicle, upper arm | needs its own slot |
| Forearms (with elbow) | 26k / 13k / 6k / 2k | lower arm | needs its own slot |
| Gloves | 34k / 17k / 8k / 2k | hand, fingers, forearm twist | Hands |
| Legs (thigh, knee, shin) | 36k / 18k / 9k / 3k | thigh, calf | needs its own slot, over Bottom |
| Boots | 24k / 12k / 6k / 2k | foot, ball, calf | Feet |

## What is in a piece folder

`<Piece>_T<tier>_<Tier>/`

- `SK_*.fbx`: skeletal mesh, centimetres, faces the same way as Umbria's body export, all 342 of her bones, four levels of detail in one LOD group.
- `T_*_BC` color, `T_*_N` normal (DirectX), `T_*_ORM` ambient shade / roughness / metal, `T_*_Mask` (red edge wear, green hollows, blue glow), `T_*_E` glow (tiers 2 to 4).
  The Chest is 4096, the rest 2048. BC and E are sRGB, the others are not.
- `*.blend`: the finished piece with its materials.

## For the Unreal import (later, its own turn)

1. Import each FBX onto Umbria's existing skeleton. Do not let it make a new skeleton.
2. One material slot per piece. Use the gear metal master with BC, N, ORM; E times about 1 for the stones.
3. Bones that Umbria's body drops at its far levels are already folded away here (fingers and twist bones from level 2, spine_05 at level 3), so a far piece never needs a bone the body has removed.
4. There is about 1.3 to 1.7 cm between skin and metal. Close shirts and trousers fit. Thick clothes (gambeson, baggy trousers, coats) need trimming under the plates by the wardrobe system.
5. Gloves and boots replace the hands and feet of the body: hide that skin. The boot sole goes about 1.7 cm below the floor of her bare foot, so she needs to be lifted that much, or the heel shortened.
6. The helmet leaves her ears free and her face open. Long hair must be hidden or swapped for a tucked version.

## Checked, and not checked

Checked in Blender: standing, arms raised, sword wind-up and swing, reach, crouch and run as still test poses; files against her body export (`verify.py`); beside museum photos of real armor.
Known limits: with an arm straight overhead the shoulder plates fan apart and show the plate below, and the shoulder edge touches the back plate; when she twists hard at the waist the breastplate and the first waist plate cross a little at one side; in a very deep crouch the lowest waist plate goes into the belly at the front.
Not checked: moving animation, Unreal materials and lighting, the correcting bones Unreal adds at elbows and knees, male or other species' bodies, any of the 84 garments under the plates.

## Building again

    python3 body.py                 # reads Umbria's FBX files, writes body.npz
    BODY=body.npz python3 build.py Chest 3 out
    python3 verify.py Umbria_Body.fbx out/Chest_T3_Arcane
    python3 on_body.py out look.jpg 1,2,3,4 stand f whole

Needs Python 3.13 with `bpy` 5.3, numpy, scipy, pillow. Shapes are in `armor.py`, metals and leather in `armor_mats.py`.
Photos used to compare: Cleveland Museum of Art, open access. Nothing from them is in the models.
