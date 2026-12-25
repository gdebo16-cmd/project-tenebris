# flat.py in.npz lab out.npz : stiffen the apron: take silk folds (3 to 15 cm wide) out of it, keep trims, front and back shift together
import sys,numpy as np
from scipy.ndimage import gaussian_filter as G,map_coordinates as mc
A=sys.argv[1:];z=dict(np.load(A[0]));v=z['v'].astype('f8');lab=np.load(A[1]) if A[1]!='-' else z['lab']
for k,amt in ((7,.95),):
    s=np.where(lab==k)[0];p=v[s];st=.002;x0,z0=p[:,0].min()-.04,p[:,2].min()-.04;W=int((p[:,0].max()+.04-x0)/st);H=int((p[:,2].max()+.04-z0)/st)
    i=((p[:,0]-x0)/st).astype(int);j=((p[:,2]-z0)/st).astype(int);g=np.full((H,W),9.);np.minimum.at(g,(j,i),p[:,1]);M=(g<5).astype(float);g[g>5]=0
    lp=lambda a,b:G(g*M,(a/st,b/st))/np.maximum(G(M,(a/st,b/st)),1e-4)
    d=(lp(.10,.06)-lp(.004,.004));d=G(d*M,2)/np.maximum(G(M,2),1e-3)
    q=mc(d,[(p[:,2]-z0)/st,(p[:,0]-x0)/st],order=1);top=np.clip((p[:,2].max()-.015-p[:,2])/.06,0,1);v[s,1]+=amt*q*top;print(k,'shift mm',np.percentile(q*1000,[1,50,99]).round(1))

from scipy.ndimage import median_filter as MF
s=np.where(lab==9)[0];p=v[s];st=.002;x0,z0=p[:,0].min()-.04,p[:,2].min()-.04;W=int((p[:,0].max()+.04-x0)/st);H=int((p[:,2].max()+.04-z0)/st)
i=((p[:,0]-x0)/st).astype(int);j=((p[:,2]-z0)/st).astype(int);g=np.full((H,W),-9.);np.maximum.at(g,(j,i),p[:,1]);M=(g>-5)
from scipy.ndimage import distance_transform_edt as E_
g=g[tuple(E_(~M,return_distances=False,return_indices=True))];m=G(MF(MF(g[::2,::2],31),15),(14,5));import cv2;m=cv2.resize(m,(W,H),interpolation=1)
from scipy.ndimage import binary_closing as BC
Mc=BC(M,iterations=4);d=G(m-g,3);gx=np.hypot(*np.gradient(G(m,3),st));wt=G(np.clip((1.6-gx)/.5,0,1)*np.clip((E_(Mc)-8)/6,0,1),3)
_,ix,inv=np.unique(np.round(v*2e4).astype('i8'),axis=0,return_index=True,return_inverse=True);inv=inv.ravel();F=inv[z['f']];t=v[ix][F];fn=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);N=np.zeros((len(ix),3))
for k in range(3):np.add.at(N,F[:,k],fn)
N/=np.linalg.norm(N,axis=1)[:,None]+1e-12
nb=np.zeros(len(ix));np.add.at(nb,F.ravel(),N[np.roll(F,1,1).ravel(),1]);nb/=np.bincount(F.ravel(),minlength=len(ix))+1e-9;ny=nb[inv][s]
at=lambda q:mc(q,[(p[:,2]-z0)/st,(p[:,0]-x0)/st],order=1)
w=at(wt);rel=p[:,1]-at(m);back=(ny>-.1)&(np.abs(rel)<.03);dy=np.where(back,-.88*rel,at(np.clip(d,-.02,.02))*.9)*w
lim=at(m)-.0045-.12*np.clip(-rel,0,.03);inn=(~back)&(np.abs(rel)<.045)&(w>.05);dy=np.where(inn,np.minimum(dy,(lim-p[:,1])*np.minimum(w*1.5,1)+(1-np.minimum(w*1.5,1))*dy),dy);v[s,1]+=dy;print('tail mm',np.percentile(dy*1000,[1,50,99]).round(1),'share',(w>.5).mean().round(2))
z['v']=v.astype('f4');np.savez(A[2],**z)
