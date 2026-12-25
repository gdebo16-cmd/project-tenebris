import sys;sys.path.insert(0,'/tmp/cf')
import numpy as np,cv2,trimesh
from place import *
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
z=np.load(sys.argv[1]);F=frame('/tmp/cf/nh.txt');v=to_world(z['v'].astype('f8'),F);f=z['f'];b=np.load('/home/user/w/body.npz');bv=np.r_[b['body_v'],b['face_v']];bt=np.r_[b['body_t'],b['face_t']+len(b['body_v'])]
print('sculpt',v.min(0).round(3),v.max(0).round(3),'body',bv.min(0).round(3),bv.max(0).round(3),'k',F['k'])
def view(m,az,N=760,c=(0,0,.9),s=.97):
    a=np.radians(az);d=np.array([np.sin(a),-np.cos(a),0]);R=np.array([np.cos(a),np.sin(a),0]);U=np.array([0,0,1.]);y,x=np.mgrid[0:N,0:N];x=((x+.5)/N*2-1)*s;y=(1-(y+.5)/N*2)*s
    P=np.array(c)+x.ravel()[:,None]*R+y.ravel()[:,None]*U+d*3;t,ri,_=RR(m).intersects_id(P,np.tile(-d,(len(P),1)),multiple_hits=False,return_locations=True);n=m.face_normals[t];n*=np.sign(n@d)[:,None];g=np.zeros(N*N);L=d*.8+U*.6+R*-.3;L/=np.linalg.norm(L);g[ri]=40+200*(n@L).clip(0,1);return g.reshape(N,N)
A=trimesh.Trimesh(v,f,process=False);B=trimesh.Trimesh(bv,bt,process=False);o=[]
for az in(0,90,180): a,c=view(A,az),view(B,az);o.append(np.dstack([a,a*.5+c*.5,c]))
cv2.imwrite('/tmp/z.jpg',np.hstack(o))
