# hs.py name side : finds the helmet's own middle plane, keeps its better half and mirrors it. Result faces -y, z up.
import sys,numpy as np,trimesh
from scipy.spatial import cKDTree as T
from scipy.optimize import minimize
N,side=sys.argv[1],int(sys.argv[2]);L=f'/tmp/cf/looks/{N}/';z=dict(np.load(L+'r.npz'));v=z['v'];f=z['f'];rs=np.random.RandomState(0);A=trimesh.Trimesh(v,f,process=False);p,fi=trimesh.sample.sample_surface(A,9000,seed=1);nr=A.face_normals[fi]
t=T(p)
def refl(x): a,b,d=x;n=np.array([np.cos(a)*np.cos(b),np.sin(a)*np.cos(b),np.sin(b)]);return n,d
def cost(x):
    n,d=refl(x);q=p-2*((p@n)-d)[:,None]*n;r=t.query(q,workers=4)[0];return np.minimum(r,.03).mean()
best=min((minimize(cost,[a0,0,0],method='Nelder-Mead',options=dict(xatol=1e-4,fatol=1e-6,maxiter=220)) for a0 in np.radians([0,15,30,-20])),key=lambda r:r.fun);n,d=refl(best.x);print(N,'yaw',np.degrees(best.x[0]).round(1),'roll',np.degrees(best.x[1]).round(1),'d',best.x[2].round(3),'fit',best.fun.round(4))
n=n if n[0]>0 else -n;d=d if n[0]>0 else d
x=n/np.linalg.norm(n);zz=np.array([0,0,1.])-x[2]*x;zz/=np.linalg.norm(zz);y=np.cross(zz,x);R=np.stack([x,y,zz]);w=(v-n*(n@v.mean(0)*0+d))@R.T
np.savez(L+'c.npz',v=w,f=f,uv=z['uv'])
