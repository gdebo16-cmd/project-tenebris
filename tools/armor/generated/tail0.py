import numpy as np,trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
z=np.load('w4w.npz');lab=np.load('lab4.npy');v=z['v'].astype('f8');f=z['f'];f=f[(lab[f]==9).all(1)];p=v[np.unique(f)];print('bounds',p.min(0).round(3),p.max(0).round(3))
m=trimesh.Trimesh(v,f,process=False);r=RR(m)
for zz in np.arange(.36,1.10,.06):
    s=p[np.abs(p[:,2]-zz)<.006];
    if len(s)==0: print(zz,'none');continue
    th=np.degrees(np.arctan2(s[:,0],s[:,1]+.02));rr=np.hypot(s[:,0],s[:,1]+.02);print(round(zz,2),'x',s[:,0].min().round(3),s[:,0].max().round(3),'y',s[:,1].min().round(3),s[:,1].max().round(3),'ang',np.percentile(th,[0,1,99,100]).round(0),'r by ang',[ (round(float(rr[np.abs(th-a)<6].max()),3) if (np.abs(th-a)<6).any() else None) for a in range(-100,101,20)])
