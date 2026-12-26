# Turn 11: longer dagger straps (Raider, short, data only)

What turn 10 found: the curved pair's strap floated off her belt, and the straight pair's left hilt sits in her puffy sleeve, but could not move back because its strap did not reach. Both are solved with new straps.
The usual rules hold (TURN10.md). BP_UmbriaPlayer does not change.

1. SHA256SUMS_set4, then `set4_1.zip` (4 hangers, same names, new shape) into `pieces`, `set4_scripts.zip` into `unreal` (dagger_places.json, gear.json, gear_scabbards.json).
2. `GEAR_ONLY=DaggerHanger_L,DaggerHanger_R,CurvedDaggerHanger_L,CurvedDaggerHanger_R`, `2_import.py` (replaces the four). Then `51_t9_pair_defs.py` for BOTH kinds, `RAISE` stays 2.6 cm: the straps are fitted with it.
   The straight pair now hangs at the curved pair's place. The curved places are the same as in turn 10. Keep the turned left blade of the curved pair (HandOffset2 of turn 10) and the straight pair's own HandOffset2.
3. Look, both kinds, tier 2: the leather tab lies ON the belt, 3 cm behind the side of her hip, from the side, from behind and in the run. The cloud body's belt runs from z 111 to 117 cm there; if hers sits higher, the tab may be moved up as a whole by at most 3 cm (hanger only).
   Straight pair: hilt out of the left sleeve while she stands.
4. G twice with each kind, one running; restart; one of each again. Result: LOG.md and four pictures (side and back, each kind) in `transfer/weapon-set1/result/turn11/turn11.zip`.
