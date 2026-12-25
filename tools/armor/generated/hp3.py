# hp3.py : the mail hood. The generated net of rings is closed into one sheet; the rings come back as a mail pattern in the maps
import numpy as np,trimesh,cv2
from scipy import ndimage as nd
from skimage.measure import marching_cubes as mcubes
from scipy.spatial import cKDTree
from hp import save,comps
from hp2 import join
z=np.load('looks/h5b_coif/c.npz');v,f,uv=z['v'],z['f'].astype('i8'),z['uv'];w=v*[.43,.475,.40]+[0,-.006,1.648]
w=np.r_[w,w*[-1,1,1]] if 0 else w;P=w[w[:,0]>-.004];P=np.r_[P,P*[-1,1,1]]
VX=.0016;lo=P.min(0)-.03;sh=np.ceil((P.max(0)+.03-lo)/VX).astype(int);g=np.zeros(sh,bool);g[tuple(((P-lo)/VX).round().astype(int).T)]=True
R=int(.0115/VX);d=nd.distance_transform_edt(~g);big=d<=R;e=nd.distance_transform_edt(big);sheet=np.maximum(R+1.0-e,0) # closing by distance
fld=nd.gaussian_filter((R-1.3-e).astype('f4'),1.4);V,F,_,_=mcubes(fld,0.0);V=V*VX+lo
m=trimesh.Trimesh(V,F,process=False);print('closed',len(F),m.volume)
if m.volume<0: F=F[:,::-1]
# only what can be seen from outside, or in front of the face
fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]);fn/=np.linalg.norm(fn,axis=1)[:,None]+1e-15;c=V[F].mean(1);ax=np.c_[c[:,0],c[:,1]+.02,np.maximum(c[:,2]-1.70,0)];ax/=np.linalg.norm(ax,axis=1)[:,None];o=(fn*ax).sum(1)>-.25;F=F[o];cn=comps(F,len(V));k=np.bincount(cn[F[:,0]]);F=F[k[cn[F[:,0]]]==k.max()]
u=np.unique(F);mm=np.full(len(V),-1);mm[u]=np.arange(len(u));V=V[u];F=mm[F]
G=trimesh.Trimesh(V,F,process=False);G=trimesh.smoothing.filter_taubin(G,iterations=40);V=np.array(G.vertices)
# brow band stands 2 mm proud
zt=np.interp(V[:,1],[-.167,-.088,.003,.082],[1.772,1.758,1.737,1.732]);zb=np.interp(V[:,1],[-.17,0],[1.714,1.714]);inb=(V[:,2]<zt)&(V[:,2]>zb);dist=np.minimum(zt-V[:,2],V[:,2]-zb);N=np.array(G.vertex_normals);V=V+N*(np.clip(dist/.0012,0,1)*.0016)[:,None]
mat=np.where(inb,2,4);print(V.min(0),V.max(0),len(F));save('h5b_coif',V,F,np.zeros((len(V),2)),mat)
