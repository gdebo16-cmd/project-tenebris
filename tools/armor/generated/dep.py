import sys;sys.path.insert(0,'/tmp/cf')
import numpy as np
from place import *
from scipy.spatial import cKDTree as T
z=np.load('/tmp/cf/s/nh_sh_mesh.npz');F=frame('/tmp/cf/nh.txt');v=to_world(z['v'][::25].astype('f8'),F);b=np.load('/home/user/w/body.npz');bv=b['body_v'];fv=b['face_v']
sel=dict(face=fv[(fv[:,1]<-.03)&(fv[:,2]>1.58)],handL=bv[bv[:,0]>.45],handR=bv[bv[:,0]<-.45],torso=bv[(bv[:,2]>1.0)&(bv[:,2]<1.35)&(abs(bv[:,0])<.2)],shin=bv[(bv[:,2]>.15)&(bv[:,2]<.4)])
for d in np.arange(.06,.17,.01):
    w=F['C']+(v-F['C'])*(1-d/9.2);t=T(w);print(round(d,3),{k:round(float(np.median(t.query(p[::5])[0])*1000),1) for k,p in sel.items()})
