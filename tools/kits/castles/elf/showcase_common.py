"""Shared helpers for the elf showcase scenes: import the exported FBX (castle exterior, castle interior, elf kit) as separate pieces,
paint them with the preview materials by slot name, and write the layout file (piece name + transform)."""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "elf")))
import bpy  # noqa: E402
import bmesh  # noqa: E402
import elf_kit as E  # noqa: E402
import common as C  # noqa: E402

INT_NAMES = ["M_ElfCastleInt_Wall", "M_ElfCastleInt_Floor", "M_ElfCastleInt_Timber", "M_ElfCastleInt_Metal", "M_ElfCastleInt_Foliage", "M_ElfCastleInt_Fabric", "M_ElfCastleInt_Glow"]


class Scene:
    def __init__(self, castle_dir, interior_dir, kit_dir):
        self.dirs = (castle_dir, interior_dir, kit_dir)
        E.reset_scene()
        E.make_materials()
        self.mats = {m.name: m for m in bpy.data.materials}
        for o, n in zip(list(E.MATS), INT_NAMES):   # the interior slot names get their own copies (Floor and Fabric are re-made)
            m = self.mats[o].copy()
            m.name = n
            self.mats[n] = m
        for nm, stops, sc, r, b, kw in (
                ("M_ElfCastleInt_Floor", [(0.30, (0.55, 0.52, 0.47)), (0.60, (0.78, 0.75, 0.69)), (0.85, (0.92, 0.90, 0.85))], 3.0, 0.32, 0.4, dict(stretch=(1, 1, 1), detail=11, wear=0.2)),
                ("M_ElfCastleInt_Fabric", [(0.30, (0.30, 0.05, 0.10)), (0.55, (0.56, 0.12, 0.20)), (0.80, (0.80, 0.55, 0.42))], 9.0, 0.95, 0.4, dict(detail=10, wear=0.1))):
            bpy.data.materials.remove(self.mats[nm])
            self.mats[nm] = E.material(nm, stops, sc, r, b, **kw)
        E.PIECES.clear()
        self.cache = {}
        self.placed = []
        self.items = []     # (name, x, y, z, yaw, mirror)

    def path(self, name):
        if name.startswith("SM_Elf_Grove_"):
            return os.path.join(os.environ.get("ELF_GROVE_KIT", "/mnt/project-files/elf-kit/grove"), name + ".fbx")
        if name.startswith("SM_Elf_Int_"):
            return os.path.join(os.environ.get("ELF_INT_KIT", "/mnt/project-files/interiors/elf/fbx"), name + ".fbx")
        if name.startswith("SM_ElfCastleInt_"):
            return os.path.join(self.dirs[1], name + ".fbx")
        if name.startswith("SM_ElfCastle_"):
            return os.path.join(self.dirs[0], name + ".fbx")
        return os.path.join(self.dirs[2], name + ".fbx")

    def piece(self, name):
        if name in self.cache:
            return self.cache[name]
        p = self.path(name)
        if not os.path.exists(p):
            print("NO FBX", name)
            self.cache[name] = None
            return None
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=p, axis_forward="-Y", axis_up="Z", global_scale=1.0, use_custom_normals=True)
        keep = None
        for o in [o for o in bpy.data.objects if o not in before]:
            if o.name.startswith("UCX_") or o.type != "MESH":
                bpy.data.objects.remove(o)
            else:
                keep = o
        for sl in keep.material_slots:
            base = sl.material.name.split(".")[0] if sl.material else ""
            base = base.replace("M_ElfInt_", "M_ElfCastleInt_")
            if base in self.mats:
                sl.material = self.mats[base]
        keep.name = name
        E.PIECES.append(("Showcase", name, keep, 400))
        self.cache[name] = keep
        return keep

    def add(self, name, x, y, z=0.0, yaw=0.0, mirror=False):
        self.items.append((name, x, y, z, yaw, mirror))

    def plane(self, name, pts, z, mat):
        me = bpy.data.meshes.new(name)
        bm = bmesh.new()
        bm.faces.new([bm.verts.new((x, y, z)) for x, y in pts])
        lay = bm.loops.layers.color.new("Shade")
        for fc in bm.faces:
            for lp in fc.loops:
                lp[lay] = (1.0, 0.0, 0.0, 1.0)
        bm.to_mesh(me)
        me.materials.append(mat)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        E.PIECES.append(("Showcase", name, ob, 1))
        self.placed.append((name, 0, 0, 0, 0, False))

    def web_roof(self, x, y, z, yaw, w, d, spire=True):
        """Grove web-vault roof over a w x d plan (multiples of 400): glass-web tiles plus a lattice spire in the middle."""
        c, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        nx, ny = max(1, round(w / 400)), max(1, round(d / 400))
        for i in range(nx):
            for j in range(ny):
                lx, ly = (i - (nx - 1) / 2) * 400, (j - (ny - 1) / 2) * 400
                self.add("SM_Elf_Grove_Roof_Web_400", x + lx * c - ly * sn, y + lx * sn + ly * c, z, yaw)
        if spire:
            self.add("SM_Elf_Grove_Spire_Web_400", x, y, z + 200, yaw)

    def resolve(self):
        """Import what is used; returns the placement list for render_scene."""
        pl = []
        for it in self.items:
            if self.piece(it[0]) is not None:
                pl.append(it)
        return pl + self.placed

    def write_layout(self, path, note):
        pl = [{"piece": n, "location_cm": [round(x, 1), round(y, 1), round(z, 1)], "yaw_deg": round(yaw, 2), "mirror_x": bool(m)} for n, x, y, z, yaw, m in self.items if self.cache.get(n) is not None]
        with open(path, "w") as f:
            json.dump({"units": "cm", "axes": "Blender: X east, Y north, Z up; yaw about Z in degrees, counter-clockwise", "note": note, "pieces": pl}, f, indent=1)

    def clear_render_objects(self):
        orig = {o for _c, _n, o, _h in E.PIECES}
        for ob in list(bpy.context.scene.collection.objects):
            if ob not in orig:
                bpy.data.objects.remove(ob)
