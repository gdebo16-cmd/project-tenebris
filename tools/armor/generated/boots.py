# boots.py looks... : widens a boot softly wherever her bare foot would show through it. Works on hw.npz
import sys,numpy as np,trimesh
from scipy.spatial import cKDTree
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
B=np.load('/home/user/w/body.npz');bv=B['body_v'].astype(float);bn=np.array(trimesh.Trimesh(bv,B['body_t'],process=False).vertex_normals);k=(bv[:,2]<.2)&(bv[:,2]>.004)&(bn[:,2]>-.55);p,n=bv[k],bn[k]
for N in sys.argv[1:]:
    L=f'/tmp/cf/looks/{N}/hw.npz';z=dict(np.load(L));v=z['v'].astype(float);lab=z['lab'];F=z['f'][lab[z['f'][:,0]]==11];b=np.where(lab==11)[0];b=b[v[b,2]<.26];s=[]
    for it in range(12):
        r=RR(trimesh.Trimesh(v,F,process=False));q=p+n*.0025;bad=~r.intersects_any(q,n);s.append(int(bad.sum()))
        if bad.sum()<3: break
        l,ri,ti=r.intersects_location(p[bad]+n[bad]*.003,-n[bad],multiple_hits=False);dep=np.full(bad.sum(),.004);dep[ri]=np.minimum(np.linalg.norm(l-p[bad][ri],axis=1)+.004,.009);t=cKDTree(p[bad]);d,i=t.query(v[b],k=min(12,int(bad.sum())),distance_upper_bound=.04)
        d=d.reshape(len(b),-1);i=i.reshape(len(b),-1);ok=np.isfinite(d);i=np.where(ok,i,0);w=np.where(ok,np.exp(-(d/.012)**2),0);D=(n[bad][i]*(dep[i]*w)[...,None]).sum(1)/np.maximum(w.sum(1),1e-9)[:,None]*np.clip(w.max(1),0,1)[:,None];v[b]+=D
    print(N,'bare points per round',s);z['v']=v.astype(z['v'].dtype);np.savez(L,**z)
