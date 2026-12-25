# skv.py look... : quick grey-and-color look at new skirts, front and back
import sys,numpy as np,trimesh,cv2
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
C=np.array([[60,90,150],[130,150,150],[235,235,235],[40,170,230],[110,110,110],[150,170,230],[245,245,245]])/255.
for k in sys.argv[1:]:
    z=np.load(f'/tmp/cf/looks/{k}/hw.npz');v,f,m=z['v'],z['f'],z['mat'];f=f[v[f][:,:,2].max(1)<1.2];V=v;g=np.cross(V[f[:,1]]-V[f[:,0]],V[f[:,2]]-V[f[:,0]]);n=np.zeros_like(V);[np.add.at(n,f[:,i],g) for i in range(3)];n/=np.linalg.norm(n,axis=1)[:,None]+1e-12;r=RR(trimesh.Trimesh(V,f,process=False));row=[]
    for a in (-20,-90,160,200):
        a=np.radians(a);d=np.array([np.sin(a),-np.cos(a),.08]);d/=np.linalg.norm(d);x=np.array([np.cos(a),np.sin(a),0]);up=np.cross(d,x);up*=np.sign(up[2]);U,Z=np.meshgrid(np.linspace(-.34,.34,520),np.linspace(.47,-.47,720));o=np.array([0,0,.68])+U.ravel()[:,None]*x+Z.ravel()[:,None]*up+d*2;l,ri,ti=r.intersects_location(o,np.tile(-d,(len(o),1)),multiple_hits=False);w=trimesh.triangles.points_to_barycentric(V[f[ti]],l);N=(n[f[ti]]*w[...,None]).sum(1);N/=np.linalg.norm(N,axis=1)[:,None]+1e-9;s=.22+.75*np.clip(N@(d*.55-x*.6+up*.55),0,1);s[N@d<-.05]*=.35;q=np.full((520*720,3),.3);q[ri]=C[m[f[ti,0]]]*s[:,None];row.append((np.clip(q,0,1)**.75*255).astype('u1').reshape(720,520,3))
    cv2.imwrite(f'/tmp/skv_{k}.png',np.hstack(row))
