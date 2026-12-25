# over.py : plain mail's skirt. Lays a smooth sheet over the tears the generator left, and gives the boot tops leather color. Reads /tmp/m3b_keep.npz
import numpy as np,trimesh
from scipy.spatial import cKDTree
from scipy.ndimage import maximum_filter,minimum_filter,gaussian_filter
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
H=dict(np.load('/tmp/m3b_keep.npz'));v,f,lab,mat=H['v'].astype(float),H['f'],H['lab'],H['mat']
F=f[(lab[f]==1).all(1)&(v[f][:,:,2].min(1)<1.08)];Z=np.arange(.58,1.05,.0015);T=np.arange(-np.pi,np.pi,2*np.pi/900);t,z=np.meshgrid(T,Z);d=np.stack([np.sin(t),-np.cos(t),0*t],-1).reshape(-1,3);o=np.c_[d[:,:2]*.8,z.ravel()]
l,ri,ti=RR(trimesh.Trimesh(v,F,process=False)).intersects_location(o,-d,multiple_hits=False);r=np.zeros(len(o));r[ri]=np.linalg.norm(l[:,:2],axis=1);r=r.reshape(t.shape)
W=lambda a,fn,*x,**k:fn(a,*x,mode=('nearest','wrap'),**k);s=(39,27);c=W(W(r,maximum_filter,size=s),minimum_filter,size=s);x=r*np.sin(t);B=np.abs(t)
c0=c
box=[((B>1.9)&(z>.80)&(z<1.0)&(((x>.018)&(x<.13)&(x<.018+(1.02-z)*.62))|((x<-.055)&(x>-.093)&(z<.90)&(z>.81))),.0022),((x>.10)&(x<.137)&(B<1.2)&(z>.70)&(z<.875),.0018)]
N=len(v);out=[];allk=np.zeros_like(r,bool)
for b,th in box:
    k=b&((c-r)>np.where((x<-.055)&(z>.81),.0009,th));k=W(k.astype(int),maximum_filter,size=(11,9))>0;k&=b;allk|=k;print('covered',k.sum())
# the sheet follows the cloth around the tear: filled from its surroundings, not from the ridges
R=np.where(allk,0,r);w=(~allk&(r>0)).astype(float);acc=np.zeros_like(r);got=np.zeros_like(r)
for sg in (4,8,16,32):
    a=W(R*w,gaussian_filter,sg);b=W(w,gaussian_filter,sg);g=(b>.12)&(got==0);acc[g]=(a/np.maximum(b,1e-9))[g];got[g]=1
S=np.where(allk,acc,r);
for _ in range(60): S=np.where(allk,W(S,gaussian_filter,2),r)
e=W(allk.astype(float),gaussian_filter,3);S=S+.0007*np.clip(e*2-.9,0,1)
low=allk&(S<r);S=np.where(allk,np.maximum(S,W(np.where(allk,np.minimum(r,S+.004),0),maximum_filter,size=(3,3))),S)
for _ in range(6): S=np.where(allk,np.maximum(W(S,gaussian_filter,1.5),np.minimum(r+.0004,S+.003)),r)
# the torn hem corner: one clean piece between the sound cloth on both sides
good=(Z>.589)&(Z<.684);hem=np.zeros_like(allk);h2=np.zeros_like(allk)
for i1,i2 in ((107,140),(174,193)):
    ee=[]
    for c_ in (i1,i2):
        a=np.median(r[:,c_-1:c_+2],1);q=good&(Z<.672)&(Z>.606);pf=np.polyfit(Z[q],a[q],1)
        for _ in range(3): q=good&(np.abs(a-np.polyval(pf,Z))<.006);pf=np.polyfit(Z[q],a[q],1)
        ee.append(np.polyval(pf,Z))
    w_=np.linspace(0,1,i2-i1+1);w_=w_*w_*(3-2*w_) if i1>150 else w_
    S[good,i1:i2+1]=ee[0][good][:,None]*(1-w_)+ee[1][good][:,None]*w_+.0006;hem[good,i1:i2+1]=1;h2[good,i1+2:i2-1]=1
allp=allk&~hem;allk=allk|hem
k=allk;i=np.arange(k.size).reshape(k.shape);j=np.roll(i,-1,1);q=np.stack([i[:-1],j[:-1],j[1:],i[1:]],-1)[k[:-1]&k[1:]&np.roll(k,-1,1)[:-1]&np.roll(k,-1,1)[1:]].reshape(-1,4);Q=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]];p=np.c_[d[:,:2]*S.ravel()[:,None],z.ravel()];u=np.unique(Q);m=np.full(len(p),-1);m[u]=np.arange(len(u));p=p[u];Q=m[Q]
nn=np.cross(p[Q[:,1]]-p[Q[:,0]],p[Q[:,2]]-p[Q[:,0]]);Q=Q if (nn[:,:2]*p[Q[:,0]][:,:2]).sum()>0 else Q[:,::-1]
# color and material come from sound cloth outside the covered part
col=np.round((np.arctan2(v[:,0],-v[:,1])+np.pi)/(2*np.pi/900)).astype(int)%900;row=np.round((v[:,2]-Z[0])/.0015).astype(int);ok=(row>=0)&(row<len(Z));ins=np.zeros(N,bool);ins[ok]=allk[row[ok],col[ok]];rr=np.hypot(v[:,0],v[:,1]);outer=np.zeros(N,bool);outer[ok]=np.abs(rr[ok]-r[row[ok],col[ok]])<.0015
sk=np.where((lab==1)&~ins&outer&np.isin(mat,(1,4)))[0];nr=sk[cKDTree(v[sk]).query(p)[1]]
fr=p[:,1]<0;m4=sk[mat[sk]==4];nr[fr]=m4[cKDTree(v[m4]).query(p[fr])[1]];c1=sk[mat[sk]==1];nr[~fr]=c1[cKDTree(v[c1]).query(p[~fr])[1]]
for a in list(H):
    if H[a].ndim and len(H[a])==N and a not in('v','f'): H[a]=np.concatenate([H[a],H[a][nr]])
mv=np.zeros(N,bool);mv[ok]=allp[row[ok],col[ok]]&(np.abs(rr[ok]-S[row[ok],col[ok]])<.020);vn=np.zeros_like(v);fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);[np.add.at(vn,f[:,a],fn) for a in range(3)];mv&=(lab==1)&((vn[:,:2]*v[:,:2]).sum(1)>-.2*np.linalg.norm(vn,axis=1)*rr);tgt=S[row[mv],col[mv]]-.0008;v[mv,:2]*=(tgt/rr[mv])[:,None];print('cloth pulled flat',mv.sum())
dead=np.zeros(N,bool);dead[ok]=h2[row[ok],col[ok]]&(np.abs(rr[ok]-S[row[ok],col[ok]])<.045);dead&=lab==1;f=f[~dead[f].any(1)];print('torn hem removed',dead.sum())
H['v']=np.r_[v,p].astype(H['v'].dtype);H['f']=np.r_[f,Q+N].astype(H['f'].dtype)
if 'wn' in H: pass
b=np.where((H['lab']==11)&(H['v'][:,2]>.265))[0];g=np.where((H['lab']==11)&(H['v'][:,2]>.20)&(H['v'][:,2]<.25))[0];y=H['v'][b].astype(float);y[:,2]=.25-(y[:,2]-.265)*.5;j=g[cKDTree(H['v'][g]).query(y)[1]]
for a in('uv','rat','wp','wn'): H[a][b]=H[a][j]
v=H['v'].astype(float);b=np.where((H['lab']==1)&(H['mat']==1)&(v[:,1]<-.06)&(v[:,0]>.108)&(v[:,0]<.134)&(v[:,2]>.708)&(v[:,2]<.85))[0];g=np.where((H['lab']==1)&(H['mat']==4)&(v[:,1]<-.06)&(v[:,2]<.9))[0];j=g[cKDTree(v[g]).query(v[b])[1]]
for a in('uv','rat','wp','wn','mat','tag'): H[a][b]=H[a][j]
print('boot tops',len(b),'z max',H['v'][b][:,2].max());np.savez('looks/m3b_plain/hw.npz',**H)
