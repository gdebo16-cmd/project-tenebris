# solid.py raw.npz out.npz faces [res] : outer skin of a generated mesh as one closed clean surface
# voxels -> flood from outside -> marching cubes -> points pulled back on the generated surface -> reduce
import sys,numpy as np,time,fast_simplification as fs
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
z=np.load(sys.argv[1]);v,f=z['v'].astype('f4'),z['f'];N=int(sys.argv[4]) if len(sys.argv)>4 else 1536;h=1/N;t=time.time()
lo=v.min(0)-6*h;dim=np.ceil((v.max(0)-lo)/h).astype(int)+6;occ=np.zeros(dim,bool)
def put(p): i=((p-lo)/h+.5).astype('i4');occ[i[:,0],i[:,1],i[:,2]]=True
put(v);A,B,C=v[f[:,0]],v[f[:,1]],v[f[:,2]];L=np.max([np.linalg.norm(A-B,axis=1),np.linalg.norm(B-C,axis=1),np.linalg.norm(A-C,axis=1)],0)
for k in(4,):
    for a in range(k+1):
        for b in range(k+1-a): put((A*a+B*b+C*(k-a-b))/k)
print('grid',dim,occ.sum(),'long edges',(L>3*h).sum(),round(time.time()-t),flush=True)
K=int(sys.argv[5]) if len(sys.argv)>5 else 3
thick=nd.binary_dilation(occ,iterations=K);lab,n=nd.label(~thick);out=lab==lab[0,0,0];del lab,thick
wall=nd.binary_dilation(occ,iterations=1);out=nd.binary_dilation(out,iterations=K,mask=~wall);del wall
out=nd.binary_dilation(out,iterations=1)&~occ;s=(~out);del out;print('solid',s.sum(),round(time.time()-t),flush=True)
g=nd.gaussian_filter(s.astype('f4'),.8);del s,occ
V,F,_,_=marching_cubes(g,.5);del g;V=(V*h+lo).astype('f4');F=F.astype('i4');print('mc',len(F),round(time.time()-t),flush=True)
n=np.cross(B-A,C-A);vn=np.zeros_like(v)
for i in range(3): np.add.at(vn,f[:,i],n)
vn/=np.linalg.norm(vn,axis=1)[:,None]+1e-20;T=cKDTree(v);d,i=T.query(V,workers=4);off=((V-v[i])*vn[i]).sum(1);off=np.where(np.abs(off)<1.6*h,off,0)
D=-vn[i]*off[:,None]
# even out the pull so neighbours agree
import scipy.sparse as sp
E=np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]];W=sp.coo_matrix((np.ones(len(E),'f4'),(E[:,0],E[:,1])),shape=(len(V),)*2).tocsr();W=W+W.T+sp.eye(len(V),dtype='f4');W=sp.diags((1/np.asarray(W.sum(1)).ravel()).astype('f4'))@W
for _ in range(2): D=W@D
V=(V+D).astype('f4')
for _ in range(1): V=(W@V).astype('f4')
v2,f2=fs.simplify(V,F,target_count=int(sys.argv[3]));print('done',len(f2),round(time.time()-t));np.savez(sys.argv[2],v=v2,f=f2)
