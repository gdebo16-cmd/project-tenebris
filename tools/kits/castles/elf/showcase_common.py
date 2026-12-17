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


def marble_real(name, warm=0.5):
    """Better preview marble/stone: ivory base with large soft clouds, thin grey-green veins, rain streaks running down, grime in crevices (baked
    Shade B), worn pale edges (Shade G), a per-piece tint so identical pieces do not read as copies, varied roughness, subsurface, two-scale bump."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, L = m.node_tree.nodes, m.node_tree.links.new
    bsdf = n["Principled BSDF"]

    def node(t, **kw):
        o = n.new(t)
        for k, v in kw.items():
            setattr(o, k, v)
        return o

    def ramp(stops):
        r = node("ShaderNodeValToRGB")
        while len(r.color_ramp.elements) < len(stops):
            r.color_ramp.elements.new(0.5)
        for el, (p, c) in zip(r.color_ramp.elements, stops):
            el.position, el.color = p, (*c, 1) if len(c) == 3 else c
        return r

    geo = node("ShaderNodeNewGeometry")
    mp = node("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.01, 0.01, 0.01)
    L(geo.outputs["Position"], mp.inputs["Vector"])
    mps = node("ShaderNodeMapping")            # streaks: stretched along z
    mps.inputs["Scale"].default_value = (0.012, 0.012, 0.0018)
    L(geo.outputs["Position"], mps.inputs["Vector"])
    cloud = node("ShaderNodeTexNoise")
    cloud.inputs["Scale"].default_value, cloud.inputs["Detail"].default_value = 1.4, 9.0
    L(mp.outputs[0], cloud.inputs["Vector"])
    base = ramp([(0.25, (0.78, 0.75, 0.69)), (0.5, (0.90, 0.88, 0.82)), (0.78, (0.96, 0.95, 0.91))])
    L(cloud.outputs["Fac"], base.inputs["Fac"])
    vw = node("ShaderNodeTexWave", wave_type="BANDS", bands_direction="DIAGONAL")
    vw.inputs["Scale"].default_value, vw.inputs["Distortion"].default_value, vw.inputs["Detail"].default_value = 1.6, 11.0, 6.0
    L(mp.outputs[0], vw.inputs["Vector"])
    vr = ramp([(0.0, (1, 1, 1)), (0.46, (1, 1, 1)), (0.5, (0, 0, 0)), (0.54, (1, 1, 1)), (1.0, (1, 1, 1))])
    L(vw.outputs["Fac"], vr.inputs["Fac"])
    vbreak = node("ShaderNodeTexNoise")
    vbreak.inputs["Scale"].default_value, vbreak.inputs["Detail"].default_value = 2.3, 5.0
    L(mp.outputs[0], vbreak.inputs["Vector"])
    vbr = ramp([(0.4, (1, 1, 1)), (0.6, (0, 0, 0))])
    L(vbreak.outputs["Fac"], vbr.inputs["Fac"])
    vmul = node("ShaderNodeMath", operation="MULTIPLY")      # vein strength = (1 - band) * breakup
    vinv = node("ShaderNodeMath", operation="SUBTRACT")
    vinv.inputs[0].default_value = 1.0
    L(vr.outputs["Color"], vinv.inputs[1])
    L(vinv.outputs[0], vmul.inputs[0])
    L(vbr.outputs["Color"], vmul.inputs[1])
    vmix = node("ShaderNodeMix", data_type="RGBA")
    vmix.inputs[7].default_value = (0.36, 0.40, 0.39, 1)
    vscale = node("ShaderNodeMath", operation="MULTIPLY")
    vscale.inputs[1].default_value = 0.65
    L(vmul.outputs[0], vscale.inputs[0])
    L(vscale.outputs[0], vmix.inputs["Factor"])
    L(base.outputs["Color"], vmix.inputs[6])
    st = node("ShaderNodeTexNoise")
    st.inputs["Scale"].default_value, st.inputs["Detail"].default_value = 6.0, 7.0
    L(mps.outputs[0], st.inputs["Vector"])
    sr = ramp([(0.50, (0, 0, 0)), (0.72, (1, 1, 1))])
    L(st.outputs["Fac"], sr.inputs["Fac"])
    smix = node("ShaderNodeMix", data_type="RGBA")
    smix.inputs[7].default_value = (0.36, 0.31, 0.24, 1)
    sstr = node("ShaderNodeMath", operation="MULTIPLY")
    sstr.inputs[1].default_value = 0.55
    L(sr.outputs["Color"], sstr.inputs[0])
    L(sstr.outputs[0], smix.inputs["Factor"])
    L(vmix.outputs[2], smix.inputs[6])
    at = node("ShaderNodeAttribute")
    at.attribute_name = "Shade"
    sp = node("ShaderNodeSeparateColor")
    L(at.outputs["Color"], sp.inputs["Color"])
    gmix = node("ShaderNodeMix", data_type="RGBA")           # grime gathers where the baked mask is high
    gmix.inputs[7].default_value = (0.20, 0.19, 0.16, 1)
    gm = node("ShaderNodeMath", operation="MULTIPLY")
    gm.inputs[1].default_value = 1.4
    L(sp.outputs["Blue"], gm.inputs[0])
    L(gm.outputs[0], gmix.inputs["Factor"])
    L(smix.outputs[2], gmix.inputs[6])
    ao = node("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = 60.0
    occ = node("ShaderNodeMath", operation="MULTIPLY")
    L(sp.outputs["Red"], occ.inputs[0])
    L(ao.outputs["AO"], occ.inputs[1])
    lift = node("ShaderNodeMapRange")
    lift.inputs["To Min"].default_value = 0.35
    L(occ.outputs[0], lift.inputs["Value"])
    shade = node("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
    shade.inputs["Factor"].default_value = 1.0
    L(gmix.outputs[2], shade.inputs[6])
    L(lift.outputs["Result"], shade.inputs[7])
    wear = node("ShaderNodeMix", data_type="RGBA", blend_type="SCREEN")
    wf = node("ShaderNodeMath", operation="MULTIPLY")
    wf.inputs[1].default_value = 0.35
    L(sp.outputs["Green"], wf.inputs[0])
    L(wf.outputs[0], wear.inputs["Factor"])
    L(shade.outputs[2], wear.inputs[6])
    wear.inputs[7].default_value = (0.55, 0.53, 0.49, 1)
    oi = node("ShaderNodeObjectInfo")
    tint = node("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
    tint.inputs["Factor"].default_value = 0.9
    tc = node("ShaderNodeMix", data_type="RGBA")
    tc.inputs[6].default_value, tc.inputs[7].default_value = (0.95, 0.93, 0.87, 1), (1.0, 1.0, 1.03, 1)
    L(oi.outputs["Random"], tc.inputs["Factor"])
    L(wear.outputs[2], tint.inputs[6])
    L(tc.outputs[2], tint.inputs[7])
    L(tint.outputs[2], bsdf.inputs["Base Color"])
    rn = node("ShaderNodeTexNoise")
    rn.inputs["Scale"].default_value, rn.inputs["Detail"].default_value = 7.0, 6.0
    L(mp.outputs[0], rn.inputs["Vector"])
    rr = node("ShaderNodeMapRange")
    rr.inputs["To Min"].default_value, rr.inputs["To Max"].default_value = 0.26, 0.62
    L(rn.outputs["Fac"], rr.inputs["Value"])
    rs = node("ShaderNodeMath", operation="ADD")
    L(rr.outputs["Result"], rs.inputs[0])
    L(sstr.outputs[0], rs.inputs[1])
    L(rs.outputs[0], bsdf.inputs["Roughness"])
    for k, v in (("Subsurface Weight", 0.10), ("Subsurface Scale", 0.015)):
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v
    if "Subsurface Radius" in bsdf.inputs:
        bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.7, 0.5)
    b1 = node("ShaderNodeTexNoise")
    b1.inputs["Scale"].default_value, b1.inputs["Detail"].default_value = 18.0, 8.0
    L(mp.outputs[0], b1.inputs["Vector"])
    b2 = node("ShaderNodeTexNoise")
    b2.inputs["Scale"].default_value, b2.inputs["Detail"].default_value = 90.0, 4.0
    L(mp.outputs[0], b2.inputs["Vector"])
    bm = node("ShaderNodeMix", data_type="FLOAT")
    bm.inputs["Factor"].default_value = 0.3
    L(b1.outputs["Fac"], bm.inputs[2])
    L(b2.outputs["Fac"], bm.inputs[3])
    bp = node("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.6, 0.02
    L(bm.outputs[0], bp.inputs["Height"])
    L(bp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Metallic"].default_value = 0.0
    return m


def rock_real(name):
    """Cliff rock: horizontal strata colours, dark wet streaks on the faces, moss and thin turf where the surface faces up, rough two-scale bump."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, L = m.node_tree.nodes, m.node_tree.links.new
    bsdf = n["Principled BSDF"]
    geo = n.new("ShaderNodeNewGeometry")
    mp = n.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.004, 0.004, 0.004)
    L(geo.outputs["Position"], mp.inputs["Vector"])
    mq = n.new("ShaderNodeMapping")
    mq.inputs["Scale"].default_value = (0.006, 0.006, 0.05)
    L(geo.outputs["Position"], mq.inputs["Vector"])
    ns = n.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 3.0, 10.0
    L(mp.outputs[0], ns.inputs["Vector"])
    rr = n.new("ShaderNodeValToRGB")
    for el, (p, c) in zip(list(rr.color_ramp.elements) + [rr.color_ramp.elements.new(0.5), rr.color_ramp.elements.new(0.8)],
                          [(0.25, (0.17, 0.15, 0.13)), (0.5, (0.34, 0.30, 0.25)), (0.8, (0.52, 0.47, 0.40))]):
        pass
    els = rr.color_ramp.elements
    els[0].position, els[0].color = 0.25, (0.17, 0.15, 0.13, 1)
    els[1].position, els[1].color = 1.0, (0.55, 0.50, 0.43, 1)
    e2 = els.new(0.55)
    e2.color = (0.36, 0.32, 0.27, 1)
    wv = n.new("ShaderNodeTexNoise")          # strata: noise stretched along z (the old wave bands aliased into zigzags on steep faces)
    wv.inputs["Scale"].default_value, wv.inputs["Detail"].default_value = 4.0, 2.0
    L(mq.outputs[0], wv.inputs["Vector"])
    mix = n.new("ShaderNodeMix")
    mix.data_type = "FLOAT"
    mix.inputs["Factor"].default_value = 0.4
    L(ns.outputs["Fac"], mix.inputs[2])
    L(wv.outputs["Fac"], mix.inputs[3])
    L(mix.outputs[0], rr.inputs["Fac"])
    sn = n.new("ShaderNodeTexNoise")
    sn.inputs["Scale"].default_value, sn.inputs["Detail"].default_value = 5.0, 6.0
    L(mq.outputs[0], sn.inputs["Vector"])
    sr = n.new("ShaderNodeValToRGB")
    sr.color_ramp.elements[0].position, sr.color_ramp.elements[1].position = 0.5, 0.75
    L(sn.outputs["Fac"], sr.inputs["Fac"])
    stain = n.new("ShaderNodeMix")
    stain.data_type = "RGBA"
    stain.inputs[7].default_value = (0.07, 0.065, 0.06, 1)
    sm = n.new("ShaderNodeMath")
    sm.operation = "MULTIPLY"
    sm.inputs[1].default_value = 0.6
    L(sr.outputs["Color"], sm.inputs[0])
    L(sm.outputs[0], stain.inputs["Factor"])
    L(rr.outputs["Color"], stain.inputs[6])
    up = n.new("ShaderNodeMapRange")
    up.inputs["From Min"].default_value, up.inputs["From Max"].default_value = 0.72, 0.92
    sep = n.new("ShaderNodeSeparateXYZ")
    L(geo.outputs["Normal"], sep.inputs["Vector"])
    L(sep.outputs["Z"], up.inputs["Value"])
    tn = n.new("ShaderNodeTexNoise")
    tn.inputs["Scale"].default_value, tn.inputs["Detail"].default_value = 6.0, 8.0
    L(mp.outputs[0], tn.inputs["Vector"])
    tm = n.new("ShaderNodeMath")
    tm.operation = "MULTIPLY"
    L(up.outputs["Result"], tm.inputs[0])
    tr = n.new("ShaderNodeMapRange")
    tr.inputs["From Min"].default_value, tr.inputs["From Max"].default_value = 0.25, 0.55
    L(tn.outputs["Fac"], tr.inputs["Value"])
    L(tr.outputs["Result"], tm.inputs[1])
    turf = n.new("ShaderNodeMix")
    turf.data_type = "RGBA"
    turf.inputs[7].default_value = (0.09, 0.14, 0.04, 1)
    L(tm.outputs[0], turf.inputs["Factor"])
    L(stain.outputs[2], turf.inputs[6])
    L(turf.outputs[2], bsdf.inputs["Base Color"])
    b1 = n.new("ShaderNodeTexNoise")
    b1.inputs["Scale"].default_value, b1.inputs["Detail"].default_value = 12.0, 10.0
    L(mp.outputs[0], b1.inputs["Vector"])
    bp = n.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 1.0, 0.05
    L(b1.outputs["Fac"], bp.inputs["Height"])
    L(bp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.92
    return m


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
        for nm in ("M_Elf_Wall", "M_ElfCastleInt_Wall"):
            self.mats[nm] = marble_real(nm)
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
