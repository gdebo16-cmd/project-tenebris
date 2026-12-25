# pack.py outdir look... : zips finished pieces for Unreal (ORM and Mask at half size) and writes their sizes into armor.json. Needs bpy.
import bpy,sys,os,json,zipfile,io,hashlib,numpy as np
from PIL import Image
OUT=sys.argv[1];os.makedirs(OUT,exist_ok=True);J=f'{OUT}/unreal/armor.json';D=json.load(open(J))
for look in sys.argv[2:]:
    R=f'/tmp/cf/g/{look}/p'
    for n in sorted(os.listdir(R)):
        bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=f'{R}/{n}/SK_{n}.fbx');T={};lo=hi=None;bones=0
        for o in bpy.data.objects:
            if o.type!='MESH': continue
            m=o.data;m.calc_loop_triangles();c=np.empty(len(m.vertices)*3);m.vertices.foreach_get('co',c);M=np.array(o.matrix_world);c=c.reshape(-1,3)@M[:3,:3].T+M[:3,3];T[o.name]=(len(m.loop_triangles),c.min(0),c.max(0));bones=max(bones,0)
        L=sorted(T.values(),key=lambda t:-t[0]);assert len(L)==4,(n,list(T));_,a,b=L[0];k=100.;mn=[round(float(x),2) for x in (a[0]*k,-b[1]*k,a[2]*k)];mx=[round(float(x),2) for x in (b[0]*k,-a[1]*k,b[2]*k)]
        ty,t,ra=n.split('_');old=D.get(n,{});D[n]=dict(type=ty,tier=int(t[1]),rarity=ra,min=mn,max=mx,tris=[x[0] for x in L],glow=os.path.exists(f'{R}/{n}/T_{n}_E.png'),bones_per_vertex=old.get('bones_per_vertex',5));print(n,mn,mx,D[n]['tris'],'was',old.get('min'),old.get('max'),flush=True)
        with zipfile.ZipFile(f'{OUT}/{n}.zip','w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
            z.write(f'{R}/{n}/SK_{n}.fbx',f'pieces/{n}/SK_{n}.fbx',compresslevel=6)
            for q in ('BC','N','ORM','Mask','E'):
                p=f'{R}/{n}/T_{n}_{q}.png'
                if not os.path.exists(p): continue
                if q in('ORM','Mask'):
                    im=Image.open(p);im=im.resize((im.width//2,)*2,Image.BOX);s=io.BytesIO();im.save(s,'PNG');z.writestr(f'pieces/{n}/T_{n}_{q}.png',s.getvalue())
                else: z.write(p,f'pieces/{n}/T_{n}_{q}.png',zipfile.ZIP_STORED)
json.dump(D,open(J,'w'),indent=0)
