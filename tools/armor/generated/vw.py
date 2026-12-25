# vw.py mesh.npz texprefix|labels.npy out.jpg az cx,cz,half N : straight view in Umbria's metres with a ruler grid
import sys,numpy as np,trimesh,cv2
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
A=sys.argv[1:];z=np.load(A[0]);v=z['v'].astype('f8');f=z['f'];m=trimesh.Trimesh(v,f,process=False);r=RR(m);vn=m.vertex_normals
lab=np.load(A[1]) if A[1].endswith('.npy') else None;T=None if lab is not None else cv2.imread(A[1]+'_0.png');PAL=np.random.RandomState(4).randint(50,255,(40,3))
o=[];N=int(A[5]) if len(A)>5 else 900;c=[float(x) for x in A[4].split(',')]
for a in A[3].split(','):
    q=np.radians(float(a));d=np.array([np.sin(q),-np.cos(q),0]);R=np.array([np.cos(q),np.sin(q),0]);y,x=np.mgrid[0:N,0:N];X=((x+.5)/N*2-1).ravel()*c[2]+c[0];Z=(1-(y+.5)/N*2).ravel()*c[2]+c[1]
    P=X[:,None]*R+Z[:,None]*np.array([0,0,1.])+d*3;t,ri,l=r.intersects_id(P,np.tile(-d,(len(P),1)),multiple_hits=False,return_locations=True)
    b=trimesh.triangles.points_to_barycentric(m.triangles[t],l);n=(vn[f[t]]*b[:,:,None]).sum(1);s=.45+.65*(n@(d*.75+np.array([0,0,.55])-R*.35)).clip(0,1);g=np.full((N*N,3),30.)
    if lab is None: u=(z['uv'][f[t]]*b[:,:,None]).sum(1);h,w=T.shape[:2];C=T[(u[:,1]*h).astype(int)%h,(u[:,0]*w).astype(int)%w].astype('f4');C=255*(C/255)**.7
    else: C=PAL[lab[f[t][np.arange(len(t)),b.argmax(1)]]]
    g[ri]=C*s[:,None];g=g.reshape(N,N,3).clip(0,255).astype('u1').copy()
    for k in np.arange(-2,3,.05):
        i=int((k-c[0]+c[2])/(2*c[2])*N);j=int((c[1]+c[2]-k)/(2*c[2])*N);w=abs(k*10-round(k*10))<1e-6
        if 0<=i<N: cv2.line(g,(i,0),(i,N),(90,90,90) if w else (60,60,60),1) if w else 0;cv2.putText(g,f'{k:.1f}',(i+2,12),0,.4,(0,255,255),1) if w else 0
        if 0<=j<N: cv2.line(g,(0,j),(N,j),(90,90,90),1) if w else 0;cv2.putText(g,f'{k:.1f}',(2,j-2),0,.4,(0,255,255),1) if w else 0
    o.append(g)
cv2.imwrite(A[2],np.hstack(o))
