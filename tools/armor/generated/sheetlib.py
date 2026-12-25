import numpy as np
def closed_ring(R,TH,ZZ,cen,edge_hem=.352,half=1.5):
    """a cloth ring (full circle) from radii R[z,theta]; returns vertices, triangles, distance to the hem"""
    nz,nt=R.shape;T,Z=np.meshgrid(TH,ZZ);P=np.stack([R*np.sin(T)+cen[0],R*np.cos(T)+cen[1],Z],-1)
    du=np.roll(P,-1,1)-np.roll(P,1,1);dv=np.gradient(P,axis=0);N=np.cross(du,dv);N/=np.linalg.norm(N,axis=2)[...,None];N*=np.sign((N*np.stack([np.sin(T),np.cos(T),0*T],-1)).sum(2))[...,None]
    h=half*np.sqrt(np.clip(1-(1-np.clip((Z-ZZ[0])*1000/2.5,0,1))**2,0,1))+.02;O=P+N*(h/1000)[...,None];I=P-N*(h/1000)[...,None]
    i=np.arange(nz*nt).reshape(nz,nt);j=np.roll(i,-1,1);q=np.stack([i[:-1],j[:-1],j[1:],i[1:]],-1).reshape(-1,4);F=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]];V=O.reshape(-1,3);fn=np.cross(V[F[0,1]]-V[F[0,0]],V[F[0,2]]-V[F[0,0]])
    if (fn*N.reshape(-1,3)[F[0,0]]).sum()<0:F=F[:,::-1]
    n=nz*nt;rim=np.r_[np.c_[i[0],j[0],j[0]+n],np.c_[i[0],j[0]+n,i[0]+n]];return np.r_[V,I.reshape(-1,3)],np.r_[F,F[:,::-1]+n,rim],np.tile((Z-ZZ[0]).ravel(),2)
def tube(p,n,w,h,k=12,power=2.,closed=False,taper=None):
    p=np.asarray(p,float);n=np.asarray(n,float);T=(np.roll(p,-1,0)-np.roll(p,1,0)) if closed else np.gradient(p,axis=0);T/=np.linalg.norm(T,axis=1)[:,None];S=np.cross(T,n);S/=np.linalg.norm(S,axis=1)[:,None];N=np.cross(S,T)
    a=np.arange(k)*2*np.pi/k+np.pi/k;e=2/power;cx=np.sign(np.cos(a))*np.abs(np.cos(a))**e;cy=np.sign(np.sin(a))*np.abs(np.sin(a))**e;q=np.ones(len(p)) if taper is None else taper
    V=p[:,None]+S[:,None]*(cx*w)[None,:,None]*q[:,None,None]+N[:,None]*(cy*h)[None,:,None]*q[:,None,None];m=len(p);i=np.arange(m*k).reshape(m,k);r=np.roll(i,-1,1);A=i if closed else i[:-1];B=r if closed else r[:-1];C=np.roll(r,-1,0) if closed else r[1:];D=np.roll(i,-1,0) if closed else i[1:]
    F=np.r_[np.stack([A,B,C],-1).reshape(-1,3),np.stack([A,C,D],-1).reshape(-1,3)];V=V.reshape(-1,3)
    if not closed:
        V=np.r_[V,p[[0,-1]]];F=np.r_[F,np.c_[np.full(k,m*k),r[0],i[0]],np.c_[np.full(k,m*k+1),i[-1],r[-1]]]
    return V,out(V,F)
def out(V,F):
    t=V[F]-V.mean(0);v=np.einsum('ij,ij->i',t[:,0],np.cross(t[:,1],t[:,2])).sum();return F if v>0 else F[:,::-1]
def dome(p,n,r,h,k=28):
    n=n/np.linalg.norm(n);t=np.cross(n,[.3,.2,1.]);t/=np.linalg.norm(t);b=np.cross(n,t);a=np.arange(k)*2*np.pi/k
    prof=[(1,-1.2),(1.,.18),(.95,.3),(.84,.34),(.80,.42),(.70,.66),(.5,.88),(.25,.98)];V=[p+(t*np.cos(a)[:,None]+b*np.sin(a)[:,None])*x*r+n*z*h for x,z in prof];V=np.r_[np.concatenate(V),[p+n*h]];F=[]
    for j in range(len(prof)-1):
        for i in range(k):
            q=(i+1)%k;F+=[(j*k+i,j*k+q,(j+1)*k+q),(j*k+i,(j+1)*k+q,(j+1)*k+i)]
    j=(len(prof)-1)*k;F+=[(j+i,j+(i+1)%k,len(V)-1) for i in range(k)];return V,np.array(F)
