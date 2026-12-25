# tileable 3D reliefs: leather grain (pebbles) and creases, soft noise. Saved once.
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter as G
r=np.random.RandomState(3);N=160;g=(np.stack(np.meshgrid(*[np.arange(N)]*3,indexing='ij'),-1).reshape(-1,3)+.5)/N
def cells(n):
    p=r.rand(n,3);o=np.stack(np.meshgrid([-1,0,1],[-1,0,1],[-1,0,1]),-1).reshape(-1,3);q=(p[None]+o[:,None]).reshape(-1,3);q=q[((q>-.25)&(q<1.25)).all(1)]
    d,_=cKDTree(q).query(g,k=2,workers=4);return (d[:,1]-d[:,0]).reshape(N,N,N)*n**(1/3)
gr=np.clip(cells(14**3)/.35,0,1)**.6;gr=G(gr,.8,mode='wrap')
cr=np.minimum(np.clip(cells(5**3)/.07,0,1),np.clip(cells(9**3)/.05,0,1)*.5+.5);cr=G(cr,.9,mode='wrap')
no=sum(G(r.randn(N,N,N),s,mode='wrap')*s**1.5*w for s,w in((12,1),(6,.6),(3,.35)));no=(no-no.mean())/no.std();sp=G(r.randn(N,N,N),.7,mode='wrap');sp/=sp.std()
np.savez('/tmp/cf/vols.npz',gr=gr.astype('f4'),cr=cr.astype('f4'),no=no.astype('f4'),sp=sp.astype('f4'))
