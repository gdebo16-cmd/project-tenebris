"""Umbria's body + head as plain arrays in metres (rest pose, faces -Y) with skin weights and bones."""
import bpy, numpy as np, os
P=os.environ.get('UMBRIA','/mnt/project-files/')
bpy.ops.wm.read_factory_settings(use_empty=True)
out={}
for tag,f in (('body','Umbria_Body.fbx'),('face','Umbria_Face_eared_v2.fbx')):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=P+f)
    arm=next(o for o in bpy.data.objects if o.type=='ARMATURE')
    if tag=='body':
        names=[b.name for b in arm.data.bones]; idx={n:i for i,n in enumerate(names)}
        out['bones']=np.array(names); out['parent']=np.array([idx[b.parent.name] if b.parent else -1 for b in arm.data.bones])
        out['rest']=np.array([np.array(arm.matrix_world@b.matrix_local) for b in arm.data.bones])
        for o in bpy.data.objects:
            if 'LOD3' in o.name: out['lod3groups']=np.array([g.name for g in o.vertex_groups])
            if o.type=='EMPTY': print(o.name,dict(o.items()),o.parent)
    o=next(o for o in bpy.data.objects if o.type=='MESH' and 'LOD0' in o.name)
    print(o.name,o.parent,o.matrix_world,arm.matrix_world,arm.scale)
    me=o.data; M=np.array(o.matrix_world)
    v=np.zeros(len(me.vertices)*3); me.vertices.foreach_get('co',v); v=v.reshape(-1,3)@M[:3,:3].T+M[:3,3]
    me.calc_loop_triangles(); t=np.zeros(len(me.loop_triangles)*3,int); me.loop_triangles.foreach_get('vertices',t); t=t.reshape(-1,3)
    mi=np.zeros(len(me.loop_triangles),int); me.loop_triangles.foreach_get('material_index',mi)
    gi=[idx.get(g.name,idx['head']) for g in o.vertex_groups]
    W=np.zeros((len(v),6)); J=np.zeros((len(v),6),int)
    for k,vv in enumerate(me.vertices):
        gs=sorted(((g.weight,gi[g.group]) for g in vv.groups),reverse=True)[:6]
        for q,(w,j) in enumerate(gs): W[k,q]=w; J[k,q]=j
    W/=W.sum(1,keepdims=True)
    out.update({tag+'_v':v,tag+'_t':t,tag+'_mi':mi,tag+'_w':W,tag+'_j':J,tag+'_mats':np.array([m.name for m in me.materials])})
    print(tag,v.min(0),v.max(0))
np.savez('body.npz',**out)
print(sorted(out['lod3groups']))
