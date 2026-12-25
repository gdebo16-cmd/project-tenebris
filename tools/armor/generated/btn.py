# brass buttons and a clean back strap for the tooled coat
import numpy as np
from scipy.spatial import cKDTree
L='looks/l2b_ranger/hw.npz';H=dict(np.load(L));v,mat,tag,lab=H['v'].astype(float),H['mat'],H['tag'],H['lab'];f=H['f']
def raised(c,r,R,h,s):
    d=np.hypot(v[:,0]-c[0],v[:,2]-c[1]);k=(s*v[:,1]>0)&np.isin(lab,(1,));ring=k&(d<R)&(d>r*1.15);A=np.c_[v[ring][:,[0,2]],np.ones(ring.sum())];q=np.linalg.lstsq(A,s*v[ring,1],rcond=None)[0];up=s*v[:,1]-(np.c_[v[:,[0,2]],np.ones(len(v))]@q);return k&(d<r)&(up>h)
gt=0
import pntL
names=[str(x) for x in H['tagname']];print(names,np.unique(mat,return_counts=True))
for z in (1.290,1.221,1.149,1.094,1.004):
    for x in (-.016,.017):
        k=raised((x,z),.0125,.021,.0012,-1);print(z,x,k.sum());mat[k]=3
b=(np.hypot(v[:,0]-.081,v[:,2]-1.240)<.042)&(v[:,1]>0)&(lab==1);o=np.where((v[:,1]>0)&(lab==1)&~b&(np.abs(v[:,2]-1.24)<.10))[0];j=o[cKDTree(v[o]).query(v[b]*[-1,1,1])[1]]
for k in('uv','rat','wp','wn'): H[k][b]=H[k][j]
print('blob',b.sum());np.savez(L,**H)
