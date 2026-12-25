# dv.py out.jpg cx,cy,cz size az... -- file[:lab,..] ... : plain grey close views of dense sets, one row per file
import sys,numpy as np,trimesh,cv2
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
A=sys.argv[1:];c=np.array(list(map(float,A[1].split(','))));s=float(A[2]);i=A.index('--');az=list(map(float,A[3:i]));rows=[]
for q in A[i+1:]:
    p,_,L=q.partition(':');z=np.load(p);f=z['f'];f=f[np.isin(z['lab'][f[:,0]],list(map(int,L.split(','))))] if L else f;m=trimesh.Trimesh(z['v'],f,process=False);r=RR(m);row=[];n=460
    for a in az:
        a=np.radians(a);d=np.array([np.sin(a),-np.cos(a),0]);x=np.array([np.cos(a),np.sin(a),0]);U,Z=np.meshgrid(np.linspace(-s,s,n),np.linspace(s,-s,n));o=c+U.ravel()[:,None]*x+Z.ravel()[:,None]*[0,0,1]+d*2;l,ri,ti=r.intersects_location(o,np.tile(-d,(len(o),1)),multiple_hits=False);im=np.full((n*n,3),90,'u1');nn=m.face_normals[ti];li=d*.6+x*-.4+np.array([0,0,.65]);sh=np.clip((nn*li).sum(1),0,1);g=(40+200*sh);im[ri]=np.stack([g,g,g],1).astype('u1');bk=(nn*d).sum(1)<0;im[ri[bk]]=[60,60,220];row.append(im.reshape(n,n,3))
    rows.append(np.hstack(row))
cv2.imwrite(A[0],np.vstack(rows))
