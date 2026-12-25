# prep.py look : unpack a generated look, lay it on Umbria through the picture's camera, write w.npz and four flat views with a ruler
import sys;sys.path.insert(0,'/tmp/cf')
import numpy as np,re,trimesh,cv2
from place import *
from scipy.spatial import cKDTree as T
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
L='/tmp/cf/looks/'+sys.argv[1]+'/';z=np.load(L+'mesh.npz');v=z['pos16'].astype('f8')/65535*float(z['scale'].ravel()[0])+z['offset'] if 1 else 0
s=open(L+'box.txt').read();S=float(re.search(r'px\) = ([\d.]+)',s)[1]);c=re.search(r'\(([\d.]+), ([\d.]+)\)',s).groups();open(L+'nh.txt','w').write(f'S {S} center {c[0]} {c[1]}');print(sys.argv[1],'size',v.max(0)-v.min(0),open(L+'info.txt').read().strip())
f=z['faces'].astype('i4');uv=z['uv16'].astype('f4')/65535;F=frame(L+'nh.txt');v=to_world(v,F);b=np.load('/home/user/w/body.npz');bv=b['body_v'];fv=b['face_v']
sel=[fv[(fv[:,1]<-.03)&(fv[:,2]>1.55)][::20],bv[bv[:,0]>.42][::20],bv[bv[:,0]<-.42][::20],bv[(bv[:,2]>1.0)&(bv[:,2]<1.35)&(abs(bv[:,0])<.2)][::20],bv[(bv[:,2]>.05)&(bv[:,2]<.4)][::20]]
cc=lambda d:[float(np.median(T(F['C']+(v[::20]-F['C'])*(1-d/9.2)).query(p)[0])*1000) for p in sel]
r=min(np.arange(-.3,.31,.02),key=lambda d:sum(cc(d)));r=min(np.arange(r-.02,r+.021,.005),key=lambda d:sum(cc(d)));print('shift',round(r,3),'mm face,L hand,R hand,torso,shin',np.round(cc(r),1));v=F['C']+(v-F['C'])*(1-r/9.2);np.savez(L+'w.npz',v=v.astype('f4'),f=f,uv=uv)
C=cv2.imread(L+'color.jpg');h,w=C.shape[:2];m=trimesh.Trimesh(v,f,process=False);R=RR(m);ims=[]
for az in (0,180,90,-90):
    a=np.radians(az);d=np.array([np.sin(a),-np.cos(a),0]);x=np.array([np.cos(a),np.sin(a),0]);U,Z=np.meshgrid(np.linspace(-.6,.6,600),np.linspace(1.7,-.05,875));o=U.ravel()[:,None]*x+Z.ravel()[:,None]*[0,0,1]+d*2
    loc,ri,t=R.intersects_location(o,np.tile(-d,(len(o),1)),multiple_hits=False);bc=trimesh.triangles.points_to_barycentric(v[f[t]],loc);q=(uv[f[t]]*bc[...,None]).sum(1);I=np.full((len(o),3),128,'u1');I[ri]=C[(q[:,1]*h).astype(int).clip(0,h-1),(q[:,0]*w).astype(int).clip(0,w-1)];n=np.abs((m.face_normals[t]*d).sum(1));I[ri]=(I[ri]*(.55+.45*n[:,None])).astype('u1');I=I.reshape(U.shape+(3,))
    for k in np.arange(-.5,.51,.1): cv2.line(I,(int((k+.6)*500),0),(int((k+.6)*500),874),(0,200,255) if abs(k)<.01 else (170,170,170),1)
    for k in np.arange(0,1.7,.1):
        y=int((1.7-k)*500);cv2.line(I,(0,y),(599,y),(0,200,255) if abs(k-1)<.01 else (170,170,170),1);cv2.putText(I,f'{k:.1f}',(2,y-2),0,.4,(0,255,255),1)
    ims.append(I)
cv2.imwrite(L+'views.jpg',np.hstack(ims),[1,92])
