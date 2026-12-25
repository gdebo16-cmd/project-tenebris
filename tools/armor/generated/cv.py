import sys,numpy as np,trimesh,cv2
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
rows=[]
for N in sys.argv[3:]:
    L=f'/tmp/cf/looks/{N}/';z=np.load(L+sys.argv[2]);v,f,uv=z['v'],z['f'],z['uv'];C=cv2.imread(L+'color.jpg');h,w=C.shape[:2];m=trimesh.Trimesh(v,f,process=False);R=RR(m);row=[];c0=(v.max(0)+v.min(0))/2;S=(v.max(0)-v.min(0)).max()*.56
    for az,el in ((0,0),(45,5),(-45,5),(90,0),(-90,0),(180,0)):
        a,e=np.radians(az),np.radians(el);d=np.array([np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),np.sin(e)]);x=np.array([np.cos(a),np.sin(a),0]);u=np.cross(d,x);n=330;U,Z=np.meshgrid(np.linspace(-S,S,n),np.linspace(S,-S,n));o=c0+U.ravel()[:,None]*x+Z.ravel()[:,None]*u+d*3
        loc,ri,t=R.intersects_location(o,np.tile(-d,(len(o),1)),multiple_hits=False);bc=trimesh.triangles.points_to_barycentric(v[f[t]],loc);q=(uv[f[t]]*bc[...,None]).sum(1);I=np.full((len(o),3),128,'u1');c=C[(q[:,1]*h).astype(int).clip(0,h-1),(q[:,0]*w).astype(int).clip(0,w-1)];nn=(m.face_normals[t]*d).sum(1);I[ri]=(c*(.35+.65*np.abs(nn)[:,None])).astype('u1');I[ri[nn<0]]=I[ri[nn<0]]//2+np.array([0,0,110],'u1');I=I.reshape(n,n,3)
        for k in np.arange(-1,1.01,.1):
            for q_,vert in ((k-c0@x if az in(0,180,90,-90) else 9,1),(k-c0@u,0)):
                i=int((q_+S)/(2*S)*n) if vert else int((S-q_)/(2*S)*n)
                if 0<=i<n: (cv2.line(I,(i,0),(i,6),(0,255,255),1) if vert else cv2.line(I,(0,i),(6,i),(0,255,255),1));cv2.putText(I,f'{k:.1f}',(i,16) if vert else (8,i+3),0,.28,(0,255,255),1)
        row.append(I)
    rows.append(np.hstack(row))
cv2.imwrite(sys.argv[1],np.vstack(rows))
