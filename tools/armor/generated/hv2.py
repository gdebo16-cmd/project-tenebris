import sys,numpy as np,trimesh,cv2
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
B=np.load('/home/user/w/body.npz');fv,ft=B['face_v'],B['face_t'];bv,bt=B['body_v'],B['body_t'];rows=[];col=np.array([[70,100,190],[200,120,60],[205,205,205],[40,170,220],[120,120,120]])
for N in sys.argv[2:]:
    z=np.load(f'/tmp/cf/looks/{N}/hh.npz');V=np.r_[z['v'],fv,bv];nh=len(z['f']);F=np.r_[z['f'],ft+len(z['v']),bt+len(z['v'])+len(fv)];m=trimesh.Trimesh(V,F,process=False);R=RR(m);row=[]
    for az in (0,20,90,180,-150):
        a=np.radians(az);d=np.array([np.sin(a),-np.cos(a),0]);x=np.array([np.cos(a),np.sin(a),0]);n=360;S=.21;U,Z=np.meshgrid(np.linspace(-S,S,n),np.linspace(S,-S,n));o=np.array([0,0,1.66])+U.ravel()[:,None]*x+Z.ravel()[:,None]*[0,0,1]+d*2;l,ri,t=R.intersects_location(o,np.tile(-d,(len(o),1)),multiple_hits=False);nn=m.face_normals[t];li=d*.6+x*-.4+np.array([0,0,.65]);sh=.2+.8*np.clip((nn*li).sum(1),0,1);im=np.full((n*n,3),60,'u1');c=np.where((t<nh)[:,None],col[z['mat'][z['f'][np.minimum(t,nh-1),0]]],np.array([110,130,190]));im[ri]=(c*sh[:,None]).astype('u1');bk=((nn*d).sum(1)<0)&(t<nh);im[ri[bk]]=[60,30,160];row.append(im.reshape(n,n,3))
    rows.append(np.hstack(row))
cv2.imwrite(sys.argv[1],np.vstack(rows))
