# patch.py look [mat] : closes torn places in the skirt with a sheet behind them, and makes the buckle on a leather belt steel. Works on hw.npz before clean.py
import os,sys,numpy as np,trimesh
from scipy.spatial import cKDTree
from scipy.ndimage import median_filter,label,maximum_filter,minimum_filter,gaussian_filter
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
L=f'/tmp/cf/looks/{sys.argv[1]}/hw.npz';H=dict(np.load(L));v,f,lab,mat=H['v'].astype(float),H['f'],H['lab'],H['mat'].copy()
F=f[(lab[f]==1).all(1)&(v[f][:,:,2].min(1)<1.08)];zb=np.percentile(v[lab==1][:,2],.5);Z=np.arange(max(zb,float(os.environ.get('ZLO',0))),1.02,.0025);T=np.arange(-np.pi,np.pi,2*np.pi/600);t,z=np.meshgrid(T,Z);d=np.stack([np.sin(t),-np.cos(t),0*t],-1).reshape(-1,3);o=np.c_[d[:,:2]*.8,z.ravel()]
l,ri,ti=RR(trimesh.Trimesh(v,F,process=False)).intersects_location(o,-d,multiple_hits=False);r=np.zeros(len(o));r[ri]=np.linalg.norm(l[:,:2],axis=1);r=r.reshape(t.shape)
W=lambda a,fn,**k:fn(a,mode=('nearest','wrap'),**k);s=(23,17);c=W(W(r,maximum_filter,size=s),minimum_filter,size=s);hole=(c-r)>float(os.environ.get('TH',.012));g,n=label(hole);keep=np.zeros_like(hole)
for i in range(1,n+1):
    q=g==i;zz,tt=z[q],t[q];front=(np.abs(tt)<1.0).all();bottom=zz.min()<zb+.02
    if q.sum()>=3 and not(front and bottom) and zz.max()-zz.min()<float(os.environ.get('HI',.14)) and np.ptp(tt)<.6: keep|=q;print('hole',np.round([zz.min(),zz.max(),np.degrees(tt).min(),np.degrees(tt).max()],2))
if keep.any():
    k=W(keep.astype(int),maximum_filter,size=(5,5))>0;R=c-.0012;i=np.arange(k.size).reshape(k.shape);j=np.roll(i,-1,1);q=np.stack([i[:-1],j[:-1],j[1:],i[1:]],-1)[k[:-1]&k[1:]&np.roll(k,-1,1)[:-1]].reshape(-1,4);Q=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]];p=np.c_[d[:,:2]*R.ravel()[:,None],z.ravel()];u=np.unique(Q);m=np.full(len(p),-1);m[u]=np.arange(len(u));p=p[u];Q=m[Q]
    nn=np.cross(p[Q[:,1]]-p[Q[:,0]],p[Q[:,2]]-p[Q[:,0]]);Q=Q if (nn[:,:2]*p[Q[:,0]][:,:2]).sum()>0 else Q[:,::-1];sk=np.where((lab==1)&(np.isin(mat,(0,1)))&(v[:,2]<1.1))[0];nr=sk[cKDTree(v[sk]).query(p)[1]];N=len(v)
    for a in list(H):
        if H[a].ndim and len(H[a])==N and a not in('v','f'): H[a]=np.concatenate([H[a],H[a][nr]])
    H['v']=np.r_[v,p].astype(H['v'].dtype);H['f']=np.r_[f,Q+N].astype(H['f'].dtype);v,lab,mat=H['v'].astype(float),H['lab'],H['mat'].copy()
b=(lab==1)&(mat==4)&(np.abs(v[:,0])<.05)&(v[:,1]<0)&(v[:,2]>1.103)&(v[:,2]<1.142)
if len(sys.argv)>2: mat[b]=2;H['mat']=mat;print('buckle',b.sum())
np.savez(L,**H)
