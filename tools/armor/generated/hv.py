import sys,numpy as np,trimesh,cv2
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
rows=[]
for N in ['h1b_slit','h2b_barbute','h3_diadem','h5b_coif']:
    L=f'/tmp/cf/looks/{N}/';z=np.load(L+'mesh.npz');v=z['pos16'].astype('f8')/65535*float(z['scale'].ravel()[0])+z['offset'];v=np.c_[v[:,0],-v[:,2],v[:,1]];f=z['faces'].astype('i4');uv=z['uv16'].astype('f4')/65535;print(N,v.min(0).round(3),v.max(0).round(3));np.savez(L+'r.npz',v=v,f=f,uv=uv);C=cv2.imread(L+'color.jpg');h,w=C.shape[:2];m=trimesh.Trimesh(v,f,process=False);R=RR(m);row=[]
    for az,el in ((20,5),(0,0),(90,0),(180,0),(20,-70)):
        a,e=np.radians(az),np.radians(el);d=np.array([np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),np.sin(e)]);x=np.array([np.cos(a),np.sin(a),0]);u=np.cross(d,x);U,Z=np.meshgrid(np.linspace(-.55,.55,380),np.linspace(.55,-.55,380));o=U.ravel()[:,None]*x+Z.ravel()[:,None]*u+d*3
        loc,ri,t=R.intersects_location(o,np.tile(-d,(len(o),1)),multiple_hits=False);bc=trimesh.triangles.points_to_barycentric(v[f[t]],loc);q=(uv[f[t]]*bc[...,None]).sum(1);I=np.full((len(o),3),128,'u1');c=C[(q[:,1]*h).astype(int).clip(0,h-1),(q[:,0]*w).astype(int).clip(0,w-1)];n=(m.face_normals[t]*d).sum(1);I[ri]=(c*(.35+.65*np.abs(n)[:,None])).astype('u1');I[ri[n<0]]=I[ri[n<0]]//2+np.array([0,0,110],'u1');row.append(I.reshape(380,380,3))
    rows.append(np.hstack(row))
cv2.imwrite('/tmp/hv.jpg',np.vstack(rows))
