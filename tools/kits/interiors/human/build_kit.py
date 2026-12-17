"""Build the human interior kit: python build_kit.py <fbx out dir> [--only A,B] [--no-shade]

Needs `pip install bpy`. Writes one FBX per piece (with UCX_ collision), vertex colour "Col"
(R grime, G worn edges, B AO + cavity, A per-part random), material slots named for the Unreal
instances (see README.md).
"""
import math
import zlib
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402

import interior_shade as shade  # noqa: E402
from interior_lib import SLOTS, Piece, box_pts, finalize, hull_object  # noqa: E402
import interior_lib  # noqa: E402


def make_materials():
    """Preview stand-ins. Unreal swaps by slot name, so only the names matter there."""
    shade.wood("M_HumanInt_Timber", (0.07, 0.035, 0.014, 1), (0.30, 0.17, 0.07, 1), rough=0.7)
    shade.stone("M_HumanInt_Stone", (0.17, 0.165, 0.15, 1), (0.42, 0.40, 0.35, 1))
    shade.flat("M_HumanInt_Wall", (0.76, 0.70, 0.57, 1), (0.90, 0.85, 0.72, 1), rough=0.92, scale=1.6,
               edge_col=(0.78, 0.70, 0.55, 1), edge_amt=0.3, var=(0.01, 0.1, 0.12))
    shade.stone("M_HumanInt_Floor", (0.13, 0.13, 0.135, 1), (0.36, 0.35, 0.33, 1))
    shade.flat("M_HumanInt_Metal", (0.025, 0.025, 0.028, 1), (0.09, 0.085, 0.085, 1), rough=0.5, metal=0.85, scale=0.25,
               edge_col=(0.45, 0.45, 0.47, 1), edge_amt=0.7)
    shade.flat("M_HumanInt_Fabric", (0.34, 0.12, 0.08, 1), (0.78, 0.70, 0.56, 1), rough=0.95, scale=0.35,
               edge_col=(0.6, 0.5, 0.35, 1), edge_amt=0.2, var=(0.06, 0.3, 0.35))
    shade.flat("M_HumanInt_Fur", (0.10, 0.06, 0.035, 1), (0.34, 0.22, 0.12, 1), rough=0.95, scale=3.0,
               edge_col=(0.5, 0.38, 0.22, 1), edge_amt=0.5, var=(0.03, 0.25, 0.3))
    shade.flat("M_HumanInt_Pottery", (0.42, 0.30, 0.20, 1), (0.74, 0.62, 0.46, 1), rough=0.35, scale=0.3,
               edge_col=(0.8, 0.72, 0.58, 1), edge_amt=0.4)
    f = shade.flat("M_HumanInt_Glow", (1.0, 0.45, 0.08, 1), (1.0, 0.8, 0.3, 1), rough=0.5, scale=0.5)
    b = f.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = (1.0, 0.5, 0.1, 1)
    b.inputs["Emission Strength"].default_value = 6.0
    shade.flat("M_HumanInt_Foliage", (0.06, 0.14, 0.03, 1), (0.22, 0.34, 0.08, 1), rough=0.8, scale=2.0, var=(0.05, 0.3, 0.3))
    shade.flat("M_HumanInt_Straw", (0.55, 0.42, 0.16, 1), (0.88, 0.74, 0.36, 1), rough=0.9, scale=3.0, var=(0.03, 0.2, 0.3))
    g = shade.flat("M_HumanInt_Trim", (0.30, 0.38, 0.42, 1), (0.55, 0.65, 0.68, 1), rough=0.1, scale=0.4)
    g.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.5
    for n in SLOTS:
        assert n in bpy.data.materials, n


def build(name, fn, out, do_shade=True):
    from interior_pieces import default_collision
    t0 = time.time()
    p = Piece(name)
    interior_lib.rnd.seed(zlib.crc32(name.encode()) % 1000)
    fn(p)
    if not p.boxes and not p.hulls:
        default_collision(p)
    ob = finalize(p, "SM_HI_" + name)
    stats = {"flipped": getattr(p, "flipped", 0)}
    assert ob.data.uv_layers.active is not None, name + " has no UVs"
    if do_shade:
        stats = shade.shade(ob.data, seed=zlib.crc32(name.encode()) % 97)
        stats["flipped"] = getattr(p, "flipped", 0)
    if out is None:
        return ob
    colliders = []
    for i, b in enumerate(p.boxes):
        colliders.append(hull_object("UCX_SM_HI_%s_%02d" % (name, i), box_pts(*b)))
    for i, h in enumerate(p.hulls):
        colliders.append(hull_object("UCX_SM_HI_%s_%02d" % (name, len(p.boxes) + i), h))
    bpy.ops.object.select_all(action="DESELECT")
    for o in [ob] + colliders:
        o.select_set(True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(out, ob.name + ".fbx"), use_selection=True, mesh_smooth_type="FACE")
    for c in colliders:
        bpy.data.objects.remove(c)
    print("PIECE %-18s %7d tris  %5.1fs  %s" % (ob.name, sum(len(f.vertices) - 2 for f in ob.data.polygons), time.time() - t0, stats), flush=True)
    return ob


def main():
    args = sys.argv[1:]
    out = args[0]
    only = None
    if "--only" in args:
        only = args[args.index("--only") + 1].split(",")
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    make_materials()
    from interior_pieces import PIECES
    kit = {}
    for name, fn in PIECES.items():
        if only and name not in only:
            continue
        kit[name] = build(name, fn, out, "--no-shade" not in args)
    import pickle
    return kit


if __name__ == "__main__":
    main()
