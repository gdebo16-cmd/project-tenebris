# lv.py h.npz out x0,x1,z0,z1 : which part is where, seen from the front
import sys,numpy as np,trimesh,cv2
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
z=np.load(sys.argv[1]);x0,x1,z0,z1=map(float,sys.argv[3].split(','));n=800;s=float(sys.argv[4]) if len(sys.argv)>4 else 1;m=trimesh.Trimesh(z['v'],z['f'],process=False);X,Z=np.meshgrid(np.linspace(x0,x1,n),np.linspace(z1,z0,int(n*(z1-z0)/(x1-x0))));o=np.c_[X.ravel(),np.full(X.size,-s),Z.ravel()];l,r,t=RR(m).intersects_location(o,np.tile([0.,s,0],(len(o),1)),multiple_hits=False)
P=np.array([[200]*3,[60,60,160],[90,90,90],[0,160,255],[0,255,255],[0,0,0],[0,200,0],[255,80,0],[200,0,200],[40,120,200],[160,160,60],[0,80,80],[230,230,120]],'u1');I=np.full((X.size,3),255,'u1');q=np.abs(m.face_normals[t,1]);I[r]=(P[z['lab'][z['f'][t,0]]]*(.35+.65*q[:,None])).astype('u1');cv2.imwrite(sys.argv[2],I.reshape(X.shape+(3,)))
