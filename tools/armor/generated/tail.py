# tail.py : the coat tail as one clean leather sheet, laid on the generated tail's own (smoothed) course; writes t1m.npz (mesh) and t1a.npz (what each point is)
import numpy as np,trimesh
from scipy.ndimage import gaussian_filter as G,distance_transform_edt as E_,gaussian_filter1d as G1
z=np.load('w4w.npz');lab=np.load('lab4.npy');v=z['v'].astype('f8');f=z['f'];f=f[(lab[f]==9).all(1)];m=trimesh.Trimesh(v,f,process=False)
c=.02;TH=np.radians(np.arange(-116,117,1.));ZZ=np.arange(.352,1.135,.006);T,Z=np.meshgrid(TH,ZZ);o=np.c_[1.0*np.sin(T).ravel(),1.0*np.cos(T).ravel()-c,Z.ravel()];d=np.c_[-np.sin(T).ravel(),-np.cos(T).ravel(),0*T.ravel()]
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
loc,ri,_=RR(m).intersects_location(o,d,multiple_hits=False);R=np.full(T.size,np.nan);R[ri]=np.hypot(loc[:,0],loc[:,1]+c);R=R.reshape(T.shape);bad=np.isnan(R)
lo=np.array([TH[~b].min() if (~b).any() else np.nan for b in bad]);hi=np.array([TH[~b].max() if (~b).any() else np.nan for b in bad]);zt=[.36,.42,.48,.54,.6,.66,.72,.78,.84];lo=np.radians(G1(np.interp(ZZ,zt,[-53,-57.5,-63.5,-69.5,-76.5,-84.5,-93,-102,-109]),4));hi=np.radians(G1(np.interp(ZZ,zt,[77,79,81.5,84.5,87.5,91,95,99.5,103]),4))
k=np.clip((ZZ-.86)/.05,0,1);k=k*k*(3-2*k);lo=lo*(1-k)+np.radians(-34)*k;hi=hi*(1-k)+np.radians(52)*k
R=R[tuple(E_(bad,return_distances=False,return_indices=True))];from scipy.ndimage import median_filter as MF;R=MF(R,(25,9),mode='nearest');low=G(R,(12,6));wide=G(R,(16,16));R=wide+(low-wide)*.8
# stay clear of the cloth and trousers under it
from scipy.ndimage import maximum_filter as XF
def outer(l):
    wv=v[lab==l];tw=np.degrees(np.arctan2(wv[:,0],wv[:,1]+c));rw=np.hypot(wv[:,0],wv[:,1]+c);Q=np.zeros(R.shape);a_=np.round(tw+116).astype(int);b_=np.round((wv[:,2]-ZZ[0])/.006).astype(int);ok=(a_>=0)&(a_<R.shape[1])&(b_>=0)&(b_<R.shape[0]);np.maximum.at(Q,(b_[ok],a_[ok]),rw[ok]);return Q
q=outer(10);need=np.where((ZZ[:,None]<.785)&(q>0),q+.009-R,0);need=np.clip(XF(need,(7,7)),0,.02);R=R+G(need,(5,4));print('widened mm',need.max()*1000)
q=outer(12);q=np.where(q>.05,q,9);from scipy.ndimage import minimum_filter as NF
deg=np.degrees(TH)[None];side=np.clip(np.maximum(-30-deg,deg-48)/6,0,1)*(ZZ[:,None]>.80);cut=np.clip(R-(NF(q,(3,5))-.016),0,.05)*side;cut=XF(cut,(9,7))*np.clip(np.maximum(-30-deg,deg-48)/6,0,1);print('tucked mm',cut.max()*1000)
q=outer(6);w=np.array([np.median(q[i][(np.abs(TH)<.7)&(q[i]>.05)]) if ((np.abs(TH)<.7)&(q[i]>.05)).sum()>5 else np.nan for i in range(len(ZZ))]);print('belt radius',[(round(float(a),3),round(float(b),3)) for a,b in zip(ZZ,w) if b==b][:8])
qb=np.where(q>.05,q,np.nan);bz=np.nanmedian(np.where((ZZ[:,None]>1.10)&(ZZ[:,None]<1.13),qb,np.nan),0);bz=np.where(np.isnan(bz),np.nanmedian(bz),bz);k=np.clip((ZZ-1.04)/.055,0,1)[:,None];k=k*k*(3-2*k);R=R*(1-k)+(G(bz,4)[None]-.006)*k
# grid
nu,nz=600,420;U=np.linspace(0,1,nu);zz=np.linspace(.352,1.128,nz);L=np.interp(zz,ZZ,lo);H_=np.interp(zz,ZZ,hi);th=L[:,None]+(H_-L)[:,None]*U;zg=np.repeat(zz[:,None],nu,1)
from scipy.ndimage import map_coordinates as mc
r=mc(R,[(zg-ZZ[0])/.006,(np.degrees(th)+116)],order=1,mode='nearest');P=np.stack([r*np.sin(th),r*np.cos(th)-c,zg],-1)
du=np.linalg.norm(np.gradient(P,axis=1),axis=2);arc=np.cumsum(du,1)-du;tot=arc[:,-1:]
N=np.cross(np.gradient(P,axis=1),np.gradient(P,axis=0));N/=np.linalg.norm(N,axis=2)[...,None];N*=np.sign((N*np.stack([np.sin(th),np.cos(th),0*th],-1)).sum(2))[...,None]
def pipe(a0,a1):
    t=np.radians(np.interp(zz,[.36,.9],[a0,a1]));return np.abs(arc-np.array([np.interp(t[i],th[i],arc[i]) for i in range(nz)])[:,None])
ds=np.stack([arc-.009,tot-arc-.009,zg-.352-.010,pipe(41,37)-.0045,pipe(-25,-30)-.0045])*1000;w=ds.argmin(0);ed=ds.min(0);al=np.where(w==2,arc,zg)*1000
hw=np.where(w<3,4.6,4.5);t=np.clip(1+ed/hw,-1,1);cord=np.where(ed<0,np.sqrt(np.clip(1-t*t,0,1)),0)*2.4;edge=np.minimum(np.minimum(arc,tot-arc),zg-.352)*1000;half=2.0*np.sqrt(np.clip(1-(1-np.clip(edge/3.,0,1))**2,0,1))+.02
O=P+N*((half+cord)/1000)[...,None];I_=P-N*((half+cord*.8)/1000)[...,None]
idx=np.arange(nu*nz).reshape(nz,nu);q=np.stack([idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]],-1).reshape(-1,4);F=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]
fn=np.cross(O.reshape(-1,3)[F[0,1]]-O.reshape(-1,3)[F[0,0]],O.reshape(-1,3)[F[0,2]]-O.reshape(-1,3)[F[0,0]])
if (fn*N.reshape(-1,3)[F[0,0]]).sum()<0:F=F[:,::-1]
n=nu*nz;V=np.r_[O.reshape(-1,3),I_.reshape(-1,3)];Fa=np.r_[F,F[:,::-1]+n]
rim=np.r_[idx[0],idx[1:,-1],idx[-1,::-1][1:],idx[::-1,0][1:]];a,b=rim[:-1],rim[1:];S=np.r_[np.c_[a,b,b+n],np.c_[a,b+n,a+n]];Fa=np.r_[Fa,S]
uu=(arc/tot.max())[...,None];uv=np.concatenate([.005+uu*.49,.005+.99*(1-(zg[...,None]-.352)/.776)],-1).reshape(-1,2);uv=np.r_[uv,uv+[.5,0]]
# the rim's thin strips cross the atlas, so give them their own points
s0=len(V);V=np.r_[V,V[S].reshape(-1,3)];su=np.tile(uv[S[:,[0]]],(1,3,1)).reshape(-1,2)+np.tile([[0,0],[2e-4,0],[0,2e-4]],(len(S),1));Fa=np.r_[Fa[:-len(S)],np.arange(len(S)*3).reshape(-1,3)+s0];uv=np.r_[uv,su];src=np.r_[np.arange(2*n),S.ravel()]
np.savez('t1m.npz',v=V.astype('f4'),f=Fa.astype('i4'),uv=uv.astype('f4'));two=lambda x:np.r_[x.ravel(),x.ravel()]
z0=np.zeros(2*n,'f4');np.savez('t1a.npz',map=src.astype('i4'),v=V[:2*n].astype('f4'),cl=(two(ed)<0).astype('i4'),lab=np.full(2*n,9),brass=z0>1,ed=two(np.where(ed<11.9,ed,50)).astype('f4'),al=two(al).astype('f4'),dp=(z0+.0042).astype('f4'),wp=z0,wpic=z0+1,own=z0+1);print(len(V),len(Fa),tot.max())
