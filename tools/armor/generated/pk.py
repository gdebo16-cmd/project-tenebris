import sys,numpy as np,trimesh,glob
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
B=np.load('/home/user/w/body.npz');bv=B['body_v'].astype('f8');bt=B['body_t'];n=trimesh.Trimesh(bv,bt,process=False).vertex_normals
H=np.load(sys.argv[1]);lab=H['lab'];v=H['v'].astype('f8');f=H['f'].astype('i8')
r=RR(trimesh.Trimesh(v,f,process=False));out=r.intersects_any(bv+n*1e-4,n)
loc,ri,ti=r.intersects_location(bv,-n,multiple_hits=False);d=np.full(len(bv),9.);d[ri]=np.linalg.norm(loc-bv[ri],axis=1);tl=np.full(len(bv),-1);tl[ri]=lab[f[ti,0]]
bad=~out&(d<.06)
Z=(bv[:,2]<1.45)&(bv[:,2]>.12)
for z0 in np.arange(1.45,.1,-.07):
    for s,x in (('+',bv[:,0]>0),('-',bv[:,0]<0)):
      for q,y in (('fr',bv[:,1]<-.02),('bk',bv[:,1]>=-.02)):
        k=(bv[:,2]<z0)&(bv[:,2]>z0-.07)&x&y&(np.abs(bv[:,0])<.25); b=k&bad
        if b.sum()>3: print(round(z0,2),s,q,'share',round(b.sum()/k.sum(),2),'depth mm med/95',(np.percentile(d[b],[50,95])*1000).round(1),'label',np.bincount(tl[b]).argmax())
k=(~out)&(d>=.06)&Z;print('uncovered',k.sum())
