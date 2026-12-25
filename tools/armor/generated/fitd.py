import sys;sys.path.insert(0,'/tmp/cf')
import numpy as np
from place import *
from scipy.spatial import cKDTree as T
from scipy.optimize import minimize_scalar
z=np.load(sys.argv[1]);F=frame('/tmp/cf/nh.txt');v=to_world(z['v'].astype('f8'),F);b=np.load('/home/user/w/body.npz');bv=b['body_v'];fv=b['face_v']
sel=[fv[(fv[:,1]<-.03)&(fv[:,2]>1.55)][::20],bv[bv[:,0]>.42][::20],bv[bv[:,0]<-.42][::20],bv[(bv[:,2]>1.0)&(bv[:,2]<1.35)&(abs(bv[:,0])<.2)][::20],bv[(bv[:,2]>.05)&(bv[:,2]<.4)][::20]]
c=lambda d:[float(np.median(T(F['C']+(v[::20]-F['C'])*(1-d/9.2)).query(p)[0])*1000) for p in sel]
r=min(np.arange(-.3,.31,.02),key=lambda d:sum(c(d)));r=min(np.arange(r-.02,r+.021,.005),key=lambda d:sum(c(d)));print('shift',round(r,3),'mm face,L hand,R hand,torso,shin',np.round(c(r),1))
np.savez(sys.argv[2],v=(F['C']+(v-F['C'])*(1-r/9.2)).astype('f4'),f=z['f'],uv=z['uv'])
