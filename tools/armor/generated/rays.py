# ray.py mesh.npz out.jpg [az,az..] : plain shaded views, z up; model coords from Pixal3D (y up, z toward viewer)
import sys,numpy as np,trimesh,cv2
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
z=np.load(sys.argv[1]);v=z['v'];f=z['f'];print(v.min(0),v.max(0),len(f))
az=[float(x) for x in (sys.argv[3] if len(sys.argv)>3 else '0,90,180,270').split(',')];N=int(sys.argv[4]) if len(sys.argv)>4 else 900
box=[float(x) for x in sys.argv[5].split(',')] if len(sys.argv)>5 else [0,0,.55]
m=trimesh.Trimesh(v,f,process=False);r=RR(m);o=[]
for a in az:
    a=np.radians(a);d=np.array([-np.sin(a),0,-np.cos(a)]);R=np.array([np.cos(a),0,-np.sin(a)]);U=np.array([0,1.,0])
    y,x=np.mgrid[0:N,0:N];x=(x+.5)/N*2-1;y=1-(y+.5)/N*2;s=box[2];P=(x.ravel()*s+box[0])[:,None]*R+(y.ravel()*s+box[1])[:,None]*U-d*3
    t,ri,_=r.intersects_id(P,np.tile(d,(len(P),1)),multiple_hits=False,return_locations=True);n=(m.vertex_normals[m.faces[t]]*trimesh.triangles.points_to_barycentric(m.triangles[t],_)[:,:,None]).sum(1);n/=np.linalg.norm(n,axis=1)[:,None]+1e-9;n*=np.sign(-(n@d))[:,None]
    g=np.full(N*N,40.)
    for L,k in(((R*-.6+U*.7-d*.8),170),((R*.9+U*.1-d*.3),60)): L=L/np.linalg.norm(L);g[ri]+=k*(n@L).clip(0,1)
    o.append(g.reshape(N,N).clip(0,255).astype('u1'))
cv2.imwrite(sys.argv[2],np.hstack(o))
