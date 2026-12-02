"""Fit a wall panel or a post to exact sizes so the pieces connect on a hex board.

Run through blender_run with script "custom". Options (job["options"]):
  piece      "panel" or "post"
  length     panel only: finished length, end to end (both ends are cut flat here)
  height     finished height
  thickness  panel: front to back.  post: width (the post is made as deep as it is wide)
  decimate   optional, 0..1: how much of the shape's detail to keep
  preview_size, samples, engine: as in the other scripts

The result stands on the floor with its origin at the centre of its base. A panel runs along X.
The cut ends of a panel are plain filled faces: they are meant to be hidden inside a post.
"""
from __future__ import annotations

import math
import os
import sys


def find_kit():
    """The shared helpers live in <repo>/tools/blender/scripts; walk up from this file to find them."""
    folder = os.path.dirname(os.path.abspath(__file__))
    for _ in range(12):
        candidate = os.path.join(folder, "tools", "blender", "scripts")
        if os.path.isfile(os.path.join(candidate, "_kit.py")):
            return candidate
        folder = os.path.dirname(folder)
    raise RuntimeError("Could not find tools/blender/scripts/_kit.py above " + __file__)


sys.path.insert(0, os.environ.get("BLENDER_KIT_DIR") or find_kit())
from _kit import (  # noqa: E402
    export_glb, finish, frame_object, load_glb, log, merge_by_distance, render_preview, run,
    select_only, shade_auto_smooth, triangle_count,
)

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402


def apply_transforms(obj):
    select_only([obj])
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def true_bounds(obj):
    """Lowest and highest corner, measured from the points themselves (Blender's stored box can be out of date)."""
    points = [obj.matrix_world @ v.co for v in obj.data.vertices]
    lo = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
    hi = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
    return lo, hi


def size_of(obj):
    lo, hi = true_bounds(obj)
    return hi - lo


def centre_on_base(obj):
    """Move the mesh so the middle of its base sits on the world origin, and put the origin there."""
    lo, hi = true_bounds(obj)
    shift = Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))
    obj.data.transform(shift @ obj.matrix_world)
    obj.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()


def cut_flat(obj, x, keep_below):
    """Cut the mesh with a flat plane at X = x, throw away one side and fill the hole."""
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    cut = bmesh.ops.bisect_plane(
        bm, geom=geom, plane_co=(x, 0, 0), plane_no=(1, 0, 0),
        clear_outer=keep_below, clear_inner=not keep_below,
    )
    rim = [e for e in cut["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    if rim:
        try:
            bmesh.ops.holes_fill(bm, edges=rim, sides=0)
        except Exception as err:  # an open, messy rim: leave the end open (it is hidden in a post)
            log("could not fill the cut at x =", x, err)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def main(job):
    options = job.get("options") or {}
    piece = str(options.get("piece") or "panel").lower()
    if piece not in {"panel", "post"}:
        raise RuntimeError('options.piece must be "panel" or "post"')
    height = float(options.get("height") or 1.0)
    thickness = float(options.get("thickness") or (0.3 if piece == "panel" else 0.5))
    length = float(options.get("length") or 1.33)

    obj = load_glb(job.get("input"))
    before = triangle_count(obj)
    merge_by_distance(obj)
    # simplify first, so the sizes and the flat ends made below stay exact
    ratio = options.get("decimate")
    if ratio is not None and 0 < float(ratio) < 1:
        select_only([obj])
        mod = obj.modifiers.new("FitDecimate", "DECIMATE")
        mod.ratio = float(ratio)
        bpy.ops.object.modifier_apply(modifier=mod.name)
    centre_on_base(obj)

    if piece == "panel":
        # 1. the long side runs along X
        size = size_of(obj)
        if size.y > size.x:
            obj.rotation_euler.z = math.radians(90)
            apply_transforms(obj)
            centre_on_base(obj)
        # 2. exact height and thickness; a little too long, so both ends can be cut
        size = size_of(obj)
        spare = length * 1.06
        grow = height / size.z
        along = grow if size.x * grow >= spare else spare / size.x   # stretch only when it would be too short
        obj.scale = (along, thickness / size.y, grow)
        apply_transforms(obj)
        centre_on_base(obj)
        # 3. both ends cut flat, exactly `length` apart
        cut_flat(obj, length / 2, keep_below=True)
        cut_flat(obj, -length / 2, keep_below=False)
        # 4. the tallest or thickest part may have been in the cut-off ends: set height and thickness again
        size = size_of(obj)
        obj.scale = (1, thickness / size.y, height / size.z)
        apply_transforms(obj)
    else:
        # a post: exact height, and as wide as it is deep
        size = size_of(obj)
        obj.scale = (thickness / size.x, thickness / size.y, height / size.z)
        apply_transforms(obj)

    centre_on_base(obj)

    shade_auto_smooth(obj)
    export_glb(obj, job["output"])
    if job.get("preview"):
        try:
            frame_object(obj)
            render_preview(
                job["preview"],
                engine=options.get("engine") or "CYCLES",
                size=int(options.get("preview_size") or 512),
                samples=int(options.get("samples") or 16),
            )
        except Exception as err:
            log("no preview:", err)
    size = size_of(obj)
    return finish(job, {
        "script": "fit_piece", "piece": piece, "triangles_before": before,
        "fitted": {"length_x": round(size.x, 4), "thickness_y": round(size.y, 4), "height_z": round(size.z, 4)},
    }, obj)


if __name__ == "__main__":
    run(main)
