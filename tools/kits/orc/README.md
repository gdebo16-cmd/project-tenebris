# Orc building kit (TenebrisUE)

Modular pieces, 4 m grid (400 Unreal units), 1 Blender unit = 1 m. Pivot at the footprint centre on the ground
(gate doors: at the hinge line). Every piece is its own mesh/FBX, so each can be placed and moved on its own.

Rebuild: `pip install bpy` then `python tools/kits/orc/orc_kit.py <fbx dir> <render dir>`.

Material slots per mesh (map to material instances; tint with Custom Primitive Data, same layout as the human kit):
`MI_Orc_Stone` (0-2), `MI_Orc_Roof` (3-5), `MI_Orc_Timber` (6-8), `MI_Orc_Hide`, `MI_Orc_Iron`.
Primitive data is set in Unreal, not in the FBX. UVs are world-aligned (1 UV unit = 1 m) for tiling materials.

Pieces: walls (straight, corner, end, hoarded, gatehouse 8x4, gate doors), stairs (2 m rise) and landing, square
towers (base, door base, mid, top, hip roof), houses (small 8x4, long 12x4, great hall 16x8 shells, plus separate gable
roofs that sit on the wall top at z = 4, hall timber arch, floor slab), clutter (barrel, crate, hide rack, weapon rack,
fire pit, fence, bench, firewood). Wall tops (merlons) reach about 4.05 m; roofs overhang their footprint.
Look: battered-free rough ashlar, corbelled arches, heavy timber frames, shingle roofs with gently upswept ridge ends.
