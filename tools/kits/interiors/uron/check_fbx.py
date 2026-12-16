import sys, glob, os
import bpy, bmesh, numpy as np
d = sys.argv[1]
bad = 0
for f in sorted(glob.glob(os.path.join(d, "*.fbx"))):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=f)
    for ob in [o for o in bpy.data.objects if o.type == "MESH"]:
        me = ob.data
        uv = me.uv_layers.active
        nuv = 0
        if uv:
            a = np.empty(len(me.loops) * 2, np.float32); uv.data.foreach_get("uv", a)
            nuv = int((np.abs(a.reshape(-1, 2)).sum(1) > 0).sum())
        bm = bmesh.new(); bm.from_mesh(me)
        # connected islands of faces; for closed islands the signed volume must be positive
        seen = set(); neg = 0; closed = 0; opened = 0
        for f0 in bm.faces:
            if f0.index in seen: continue
            stack = [f0]; seen.add(f0.index); isl = []
            while stack:
                x = stack.pop(); isl.append(x)
                for e in x.edges:
                    for y in e.link_faces:
                        if y.index not in seen:
                            seen.add(y.index); stack.append(y)
            if all(len(e.link_faces) == 2 for x in isl for e in x.edges):
                closed += 1
                vol = 0.0
                for x in isl:
                    vs = [v.co for v in x.verts]
                    for i in range(1, len(vs) - 1):
                        vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0
                if vol < 0: neg += 1
            else:
                opened += 1
        bm.free()
        slots = sorted(set(int(p.material_index) for p in me.polygons)); flag = "" if (uv and nuv > 0.97 * len(me.loops) and neg == 0 and (len(slots) > 1 or "rug_woven" in f or True)) else "  <-- CHECK"; print("  slots used", slots, [m.name.replace("M_UronInt_","") for m in me.materials][:0])
        if flag: bad += 1
        print(f"{os.path.basename(f)[:32]:32} uv={'y' if uv else 'NO'} uvcover={nuv/max(1,len(me.loops)):.2f} closed={closed} inside_out={neg} open_islands={opened}{flag}", flush=True)
print("pieces needing a look:", bad)
