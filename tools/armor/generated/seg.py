# seg.py mesh.npz texprefix seeds.py out.npy : parts of a generated set, grown from hand-set seeds; growth is dear across creases and color changes
import sys,numpy as np,trimesh,cv2,scipy.sparse as sp
from scipy.sparse.csgraph import dijkstra
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
A=sys.argv[1:];z=np.load(A[0]);v=z['v'].astype('f8');f=z['f'];exec(open(A[2]).read())
T=cv2.cvtColor(cv2.GaussianBlur(cv2.imread(A[1]+'_0.png'),(5,5),0),cv2.COLOR_BGR2LAB).astype('f4');h,w=T.shape[:2];C=T[(z['uv'][:,1]*h).astype(int)%h,(z['uv'][:,0]*w).astype(int)%w]
_,ix,inv=np.unique(np.round(v*2e4).astype('i8'),axis=0,return_index=True,return_inverse=True);inv=inv.ravel();P=v[ix];F=inv[f];F=F[(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2])];c=C[ix]
m=trimesh.Trimesh(P,F,process=False);n=m.vertex_normals;E=np.unique(np.sort(np.r_[F[:,:2],F[:,1:],F[:,[2,0]]],1),axis=0);a,b=E.T
W=sp.coo_matrix((np.ones(len(E)*2),(np.r_[a,b],np.r_[b,a])),shape=(len(P),)*2).tocsr();W=sp.diags(1/np.maximum(np.asarray(W.sum(1)).ravel(),1))@W
nn=n.copy()
for _ in range(2): nn=W@nn
nn/=np.linalg.norm(nn,axis=1)[:,None]+1e-9
d=P[b]-P[a];L=np.linalg.norm(d,axis=1)+1e-9;conc=((nn[b]-nn[a])*d).sum(1)/L     # below 0: a crease going in
wool=(np.hypot(c[:,1]-128,c[:,2]-128)<9)&(c[:,0]<130)
wf=wool.astype('f4')
for _ in range(12): wf=W@wf
wool=wf>.5;pale=(c[:,0]>150)&(np.hypot(c[:,1]-128,c[:,2]-128)<22);wall=wool[a]!=wool[b]
cost=L*(1+260*np.clip(-conc-.02,0,.6))+50*wall+.03*(pale[a]!=pale[b])
G=sp.coo_matrix((np.r_[cost,cost],(np.r_[a,b],np.r_[b,a])),shape=(len(P),)*2).tocsr()
r=RR(m);S=[];LB=[]
for az,u,zz,l in SEEDS:
    q=np.radians(az);dd=np.array([np.sin(q),-np.cos(q),0]);o=np.array([np.cos(q)*u,np.sin(q)*u,zz])+dd*3;t,_,_l=r.intersects_id([o],[-dd],multiple_hits=False,return_locations=True)
    if len(t)==0: print('miss',az,u,zz,l);continue
    S.append(F[t[0],0]);LB.append(l)
S=np.array(S);LB=np.array(LB);ok=np.array([(l in WOOL)==bool(wool[i]) for i,l in zip(S,LB)]);print('dropped seeds',[SEEDS[i] for i in np.nonzero(~ok)[0]] if len(ok)==len(SEEDS) else (~ok).sum());S=S[ok];LB=LB[ok];D,_,src=dijkstra(G,indices=S,min_only=True,return_predecessors=True);lut=np.zeros(len(P),int);lut[S]=LB;lab=np.where(D<50,lut[np.maximum(src,0)],-1);print('unreached',(lab<0).sum())
if 'RULES' in globals(): lab=RULES(P,lab,wool,c)
# loose bits take the label of the nearest reached point
from scipy.spatial import cKDTree
bad=lab<0
if bad.any(): lab[bad]=lab[~bad][cKDTree(P[~bad]).query(P[bad])[1]]
print({k:int((lab==k).sum()) for k in np.unique(lab)});np.save(A[3],lab[inv])
