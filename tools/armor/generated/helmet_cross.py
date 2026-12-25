import numpy as np,trimesh,cv2,sys
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
from concurrent.futures import ProcessPoolExecutor as PE
SETS=['scout','oxblood','longcoat','feathers','iron','red','black','goldmail','plate'];H=['Closed','Open','Crown','Mail','Hood']
def edges(f): return np.unique(np.sort(np.r_[f[:,:2],f[:,1:],f[:,[2,0]]],1),axis=0)
def hits(a,fa,B,R):
    e=edges(fa);p,q=a[e[:,0]],a[e[:,1]];d=q-p;L=np.linalg.norm(d,axis=1);k=L>1e-7;p,d,L=p[k],d[k]/L[k][:,None],L[k]
    l,ri,ti=R.intersects_location(p,d,multiple_hits=False);t=((l-p[ri])*d[ri]).sum(1);return l[t<L[ri]]
def one(x):
    s,po=x;b=np.load(f'/tmp/hc/body_{po}.npz');Z=np.load(f'/tmp/hc/{s}_{po}.npz');sv,sf=Z['v'],Z['f'];res=[];ims=[]
    for h in H:
        z=np.load(f'/tmp/hc/H_{h}_{po}.npz');hv,hf=z['v'],z['f'];lo,hi=hv.min(0)-.02,hv.max(0)+.02;k=((sv[sf]>lo)&(sv[sf]<hi)).all(2).any(1);F=sf[k]
        P=np.zeros((0,3))
        if len(F): P=np.r_[hits(hv,hf,None,RR(trimesh.Trimesh(sv,F,process=False))),hits(sv,F,None,RR(trimesh.Trimesh(hv,hf,process=False)))]
        cells=len(np.unique(np.round(P/.004),axis=0)) if len(P) else 0;res.append((s,h,po,cells,P.min(0).round(3).tolist() if len(P) else '',P.max(0).round(3).tolist() if len(P) else ''))
        V=np.r_[b['v'],sv,hv];FF=np.r_[b['f'],sf+len(b['v']),hf+len(b['v'])+len(sv)];col=np.r_[np.tile([.55,.6,.75],(len(b['f']),1)),np.tile([.75,.5,.25],(len(sf),1)),np.tile([.3,.75,.35],(len(hf),1))];m=trimesh.Trimesh(V,FF,process=False);r=RR(m);N=m.face_normals;c=hv.mean(0);c[2]-=.07
        for a in (-25,200):
            a=np.radians(a);d=np.array([np.sin(a),-np.cos(a),.12]);d/=np.linalg.norm(d);x=np.array([np.cos(a),np.sin(a),0]);up=np.cross(d,x);up*=np.sign(up[2]);U,Y=np.meshgrid(np.linspace(-.2,.2,300),np.linspace(.22,-.22,330));o=c+U.ravel()[:,None]*x+Y.ravel()[:,None]*up+d*2;l,ri,ti=r.intersects_location(o,np.tile(-d,(len(o),1)),multiple_hits=False);sh=.25+.75*np.clip(np.abs(N[ti]@(d*.6-x*.5+up*.6)),0,1);q=np.full((len(o),3),.35);q[ri]=col[ti]*sh[:,None];q=(np.clip(q,0,1)**.7*255).astype('u1').reshape(330,300,3).copy()
            if len(P):
                w=P-c;pu=((w@x)+.2)/.4*300;pv=(.22-(w@up))/.44*330;dist=np.full(330*300,-1e9);dist[ri]=(l-c)@d;dist=dist.reshape(330,300)
                for A,B_,D_ in zip(pu,pv,w@d):
                    A,B_=int(A),int(B_)
                    if 0<=A<300 and 0<=B_<330 and D_>dist[B_,A]-.004: q[B_,A]=(0,0,255)
            ims.append(q)
    return res,np.hstack(ims)
if __name__=='__main__':
    J=[(s,p) for s in SETS for p in ('stand','run')]
    with PE(3) as ex: O=list(ex.map(one,J))
    for r,_ in O:
        for x in r: print(*x)
    for p,i in (('stand',0),('run',1)): cv2.imwrite(f'/tmp/hc/{p}.png',np.vstack([O[2*k+i][1] for k in range(len(SETS))]))
