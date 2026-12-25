# mv.py out.png cx,cy,cz size az... -- file : dense set in material colors
import sys,numpy as np,trimesh,cv2
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
A=sys.argv[1:];c=np.array(list(map(float,A[1].split(','))));s=float(A[2]);i=A.index('--');az=list(map(float,A[3:i]));rows=[];C=np.array([[60,90,150],[170,170,120],[230,230,230],[40,180,230],[90,90,90],[150,170,230],[255,255,255]])
for q in A[i+1:]:
    z=np.load(q);f=z['f'];r=RR(trimesh.Trimesh(z['v'],f,process=False));fn=r.mesh.face_normals;row=[];n=640
    for a in az:
        a=np.radians(a);d=np.array([np.sin(a),-np.cos(a),0]);x=np.array([np.cos(a),np.sin(a),0]);U,Z=np.meshgrid(np.linspace(-s,s,n),np.linspace(s,-s,n));o=c+U.ravel()[:,None]*x+Z.ravel()[:,None]*[0,0,1]+d*2;l,ri,ti=r.intersects_location(o,np.tile(-d,(len(o),1)),multiple_hits=False);im=np.full((n*n,3),40,'u1');h=.35+.65*np.clip((fn[ti]*(d*.7+x*-.3+np.array([0,0,.5]))).sum(1),0,1);im[ri]=(C[z['mat'][f[ti,0]]]*h[:,None]).clip(0,255);row.append(im.reshape(n,n,3))
    rows.append(np.hstack(row))
cv2.imwrite(A[0],np.vstack(rows))
