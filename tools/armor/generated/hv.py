# hv.py names : quick shiny look at modelled helmets beside their picture (picture angle, front, side, back)
import sys,numpy as np,trimesh,cv2
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
B=np.load('/home/user/w/body.npz');fv,ft=B['face_v'],B['face_t'];C=np.array([[0,0,0],[0,0,0],[.75,.75,.76],[.25,.55,.80],[.35,.35,.36]])*1.
box={'h1b_slit':(190,50,590,530),'h2b_barbute':(190,50,590,530),'h3_diadem':(190,0,590,480),'h5b_coif':(150,40,616,600)}
rows=[]
for nme in sys.argv[1:]:
    z=np.load(f'/tmp/cf/looks/{nme}/hh.npz');v,f,m=z['v'],z['f'],z['mat'];n0=len(f);V=np.r_[v,fv];F=np.r_[f,ft+len(v)];g=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]);vn=np.zeros_like(V);[np.add.at(vn,F[:,i],g) for i in range(3)];vn/=np.linalg.norm(vn,axis=1)[:,None]+1e-12;tm=trimesh.Trimesh(V,F,process=False);r=RR(tm);b=box[nme];im=cv2.imread(f'/home/user/look/o/{nme}.png')[b[1]:b[3],b[0]:b[2]];row=[cv2.resize(im,(460,int(460*im.shape[0]/im.shape[1])))[:560]]
    if row[0].shape[0]<560: row[0]=np.pad(row[0],((0,560-row[0].shape[0]),(0,0),(0,0)))
    for a in (-22,0,-90,-158):
        a=np.radians(a);d=np.array([np.sin(a),-np.cos(a),.04]);d/=np.linalg.norm(d);x=np.array([np.cos(a),np.sin(a),0]);up=np.cross(d,x)*1.;up*=np.sign(up[2]);s=.17;U,Z=np.meshgrid(np.linspace(-s*.82,s*.82,460),np.linspace(s,-s,560));o=np.array([0,-.02,1.68])+U.ravel()[:,None]*x+Z.ravel()[:,None]*up+d*2;l,ri,ti=r.intersects_location(o,np.tile(-d,(len(o),1)),multiple_hits=False);q=np.full((460*560,3),.35)
        w=trimesh.triangles.points_to_barycentric(V[F[ti]],l);n=(vn[F[ti]]*w[...,None]).sum(1);n/=np.linalg.norm(n,axis=1)[:,None]+1e-9;R=2*(n@d)[:,None]*n-d;rx,ry,rz=R@x,R@d,R@up
        e=.12+1.1*np.exp(-((rx+.62)/.20)**2)*(np.abs(rz-.2)<.55)+.7*np.exp(-((rx-.75)/.13)**2)+.5*np.clip(rz-.4,0,1);dif=.4+.5*np.clip(n@(d*.6-x*.4+up*.5),0,1);h=ti<n0;c=np.where(h[:,None],C[m[F[np.minimum(ti,n0-1),0]]]*e[:,None],np.array([.45,.55,.72])*dif[:,None]);mm=h&(m[F[np.minimum(ti,n0-1),0]]==4);c[mm]=(np.array([.4,.4,.4])*dif[mm][:,None]);q[ri]=c;row.append((np.clip(q,0,1)**.7*255).astype('u1').reshape(560,460,3))
    rows.append(np.hstack(row))
cv2.imwrite('/tmp/hv.png',np.vstack(rows))
