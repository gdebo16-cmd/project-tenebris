# game2.py folder outroot name... : game meshes with 4 levels of detail on Umbria's bones, tangent normal maps, FBX and .blend
import sys,os,ctypes,time;ARG=sys.argv[1:];sys.argv=['x'];sys.path.insert(0,'/home/user/w/gsrc');os.chdir('/home/user/w')
import build as BU;from lib import *;import numpy as np;from PIL import Image;from fit import BONES,mirror;from clean_normals import clean_normals
L=ctypes.CDLL('/tmp/cf/ras.so');SRC,ROOT=ARG[0],ARG[1]
def png16(p,a): Image.fromarray(a).save(p,compress_level=3)
for nm in ARG[2:]:
    t0=time.time();sc=reset() or bpy.context.scene;z=np.load(f'{SRC}/{nm}.npz');out=f'{ROOT}/{nm}';os.makedirs(out,exist_ok=True);v,f,uv,n,W=z['v'],z['f'],z['uv'],z['n'],z['W']
    ob=new_obj('full',v,f.tolist());me=ob.data;u=me.uv_layers.new(name='UVMap');q=uv[f.ravel()].copy();q[:,1]=1-q[:,1];u.data.foreach_set('uv',q.astype('f4').ravel());me.polygons.foreach_set('use_smooth',np.ones(len(f),bool));me.normals_split_custom_set((n[f.ravel()]/(np.linalg.norm(n[f.ravel()],axis=1)[:,None]+1e-9)).tolist())
    keep=np.argsort(-W,1)[:,:5];ww=np.take_along_axis(W,keep,1);ww[ww<.01]=0;ww/=ww.sum(1)[:,None]
    for b in np.unique(keep[ww>0]):
        g=ob.vertex_groups.new(name=BONES[b]);r,c=np.where((keep==b)&(ww>0))
        for i,x in zip(r.tolist(),ww[r,c].tolist()): g.add([i],x,'REPLACE')
    # tangent space
    me.calc_tangents(uvmap='UVMap');nl=len(me.loops);T=np.zeros(nl*3,'f4');me.loops.foreach_get('tangent',T);T=T.reshape(-1,3);S=np.zeros(nl,'f4');me.loops.foreach_get('bitangent_sign',S);Nn=np.zeros(nl*3,'f4');me.corner_normals.foreach_get('vector',Nn);Nn=Nn.reshape(-1,3)
    on=np.load(f'{SRC}/{nm}_objn.npy').astype('f4');R=on.shape[0];on=on.reshape(-1,3);ID=np.full(R*R,-1,'i4');BB=np.zeros((R*R,3),'f4');U=uv[f].astype('f4').copy(order='C');qp=lambda x:x.ctypes.data_as(ctypes.c_void_p);L.ras(R,len(f),qp(U),qp(ID),qp(BB));i=np.where(ID>=0)[0];O=np.tile(np.array([128,128,255],'u1'),(R*R,1))
    for c in range(0,len(i),3000000):
        k=i[c:c+3000000];t=ID[k];b=BB[k];w=np.stack([1-b[:,0]-b[:,1],b[:,0],b[:,1]],1)[...,None];lp=t[:,None]*3+np.arange(3);nn=(Nn[lp]*w).sum(1);tt=(T[lp]*w).sum(1);nn/=np.linalg.norm(nn,axis=1)[:,None];tt/=np.linalg.norm(tt,axis=1)[:,None]+1e-9;bb=np.cross(nn,tt)*S[t*3][:,None];d=on[k];x=np.stack([(d*tt).sum(1),-(d*bb).sum(1),np.maximum((d*nn).sum(1),.15)],1);x/=np.linalg.norm(x,axis=1)[:,None];O[k]=np.clip((x*.5+.5)*255+.5,0,255).astype('u1')
    O=O.reshape(R,R,3)
    import scipy.ndimage as nd;cov=(ID>=0).reshape(R,R);idx=nd.distance_transform_edt(~cov,return_distances=False,return_indices=True);O=O[tuple(idx)];Image.fromarray(O).save(f'{out}/T_{nm}_N.png',compress_level=6)
    P={'N':f'{out}/T_{nm}_N.png'}
    for k in ('BC','ORM','Mask'): os.replace(f'{SRC}/T_{nm}_{k}.png',f'{out}/T_{nm}_{k}.png') if os.path.exists(f'{SRC}/T_{nm}_{k}.png') else 0;P[k]=f'{out}/T_{nm}_{k}.png'
    mat=baked_material(nm,P,0);set_mat(ob,mat)
    if bool(z['mirrored']): # one half may carry no weight of the other side's bones, or the mirrored names would clash
        side,other='_l','_r';vg=ob.vertex_groups;have=[g_.name for g_ in vg if g_.name.endswith(other)]
        for g1 in have:
            t_=g1[:-2]+side;a_=vg[g1];b_=vg.get(t_) or vg.new(name=t_);ix=a_.index
            for p in ob.data.vertices:
                for w_ in p.groups:
                    if w_.group==ix: b_.add([p.index],w_.weight,'ADD');break
            vg.remove(a_)
        if have: print('other side weights moved',have)
        ob=join([ob,mirror(ob)],'full')
    n0=tri_count(ob);lods=[]
    for i,k in enumerate((1.,.5,.24,.07)):
        o=dup(ob,f'SK_{nm}_LOD0') if i==0 else BU.decimated(ob,n0*k,f'SK_{nm}_LOD{i}',ob)
        if i>=2: BU.remap(o,BU.SMALL['2'])
        if i==3: BU.remap(o,lambda b:'spine_04' if b=='spine_05' else b)
        lods.append(o)
    D.objects.remove(ob);print('LODS',nm,[tri_count(o) for o in lods]);arm=BU.skeleton();grp=D.objects.new('SK_'+nm,None);link(grp);grp['fbx_type']='LodGroup';grp.scale=(.01,)*3
    for o in lods:
        o.data.transform(Matrix.Scale(100,4));o.parent=grp;m=o.modifiers.new('Armature','ARMATURE');m.object=arm
    for o in bpy.context.scene.objects:o.select_set(True)
    bpy.context.view_layer.objects.active=arm
    bpy.ops.export_scene.fbx(filepath=f'{out}/SK_{nm}.fbx',use_selection=True,object_types={'ARMATURE','MESH','EMPTY'},axis_forward='Y',axis_up='Z',use_custom_props=True,mesh_smooth_type='FACE',add_leaf_bones=False,armature_nodetype='ROOT',use_tspace=False,path_mode='STRIP',bake_anim=False)
    for im in D.images:
        if im.source=='FILE':im.filepath='//'+os.path.basename(im.filepath)
    bpy.ops.wm.save_as_mainfile(filepath=f'{out}/{nm}.blend',compress=True,relative_remap=False);print('DONE',nm,round(time.time()-t0));sys.stdout.flush()
