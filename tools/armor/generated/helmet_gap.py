# gap between bare head (no ears) and helmet, by band; negative/small = touching
import numpy as np,trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
b=np.load('/tmp/hc/body_stand.npz');B=RR(trimesh.Trimesh(b['v'],b['f'],process=False))
for n in('h1b_slit','h2b_barbute','h3_diadem','h5b_coif'):
  for tag,p in(('old',f'/tmp/hold/{n}/hh.npz'),('new',f'/tmp/cf/looks/{n}/hh.npz')):
    z=np.load(p);H=RR(trimesh.Trimesh(z['v'],z['f'],process=False));out=[]
    for zz in(1.53,1.55,1.58,1.62,1.66,1.70,1.74):
      th=np.radians(np.arange(0,360,3));o=np.tile([0,-.03 if zz>1.56 else -.004,zz],(120,1));d=np.c_[np.sin(th),-np.cos(th),0*th];R=[]
      for q,mult in((B,1),(H,0)):
        l,ri,_=q.intersects_location(o,d,multiple_hits=True);r=np.full(120,np.nan)
        L=np.linalg.norm(l-o[ri],axis=1)
        for i in range(120):
          if (ri==i).any(): r[i]=L[ri==i].max() if mult else L[ri==i].min()
        R.append(r)
      g=(R[1]-R[0])*1000;g=g[np.isfinite(g)];g=g[g>-25];out.append(f'{zz}:{np.min(g):.0f}/{np.median(g):.0f}' if len(g) else f'{zz}:-')
    print(n,tag,'min/median mm ',*out)
