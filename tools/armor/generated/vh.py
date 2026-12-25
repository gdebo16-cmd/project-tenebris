# vh.py high.npz out.jpg az cx,cz,half N : quick look at classes and stitch lines
import sys,numpy as np,trimesh,cv2
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
A=sys.argv[1:];z=np.load(A[0]);v=z['v'].astype('f8');f=z['f'];m=trimesh.Trimesh(v,f,process=False);r=RR(m);vn=m.vertex_normals;c=[float(x) for x in A[3].split(',')];N=int(A[4]);o=[];PC=np.array([[45,55,110],[60,110,170],[90,80,75],[60,190,220],[40,40,40]],float)
for a in A[2].split(','):
    q=np.radians(float(a));d=np.array([np.sin(q),-np.cos(q),0]);R=np.array([np.cos(q),np.sin(q),0]);y,x=np.mgrid[0:N,0:N];X=((x+.5)/N*2-1).ravel()*c[2]+c[0];Z=(1-(y+.5)/N*2).ravel()*c[2]+c[1];P=X[:,None]*R+Z[:,None]*np.array([0,0,1.])+d*3
    t,ri,l=r.intersects_id(P,np.tile(-d,(len(P),1)),multiple_hits=False,return_locations=True);b=trimesh.triangles.points_to_barycentric(m.triangles[t],l);n=(vn[f[t]]*b[:,:,None]).sum(1);n/=np.linalg.norm(n,axis=1)[:,None];s=.35+.7*(n@(d*.6+np.array([0,0,.6])-R*.45)).clip(0,1)+.3*(n@np.array(d*.8+[0,0,.4]-R*.4)).clip(0,1)**20;C=PC[z['cl'][f[t][np.arange(len(t)),b.argmax(1)]]].copy()
    ed=(z['ed'][f[t]]*b).sum(1)*1000;al=(z['al'][f[t]]*b).sum(1);st=(np.abs(ed-1.5)<.6)&(np.mod(al,5.2)<3.3);C[st]=[150,190,220];g=np.full((N*N,3),30.);g[ri]=C*s[:,None];o.append(g.reshape(N,N,3).clip(0,255).astype('u1'))
cv2.imwrite(A[1],np.hstack(o))
