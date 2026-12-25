# edge.py looks... : smooths the ragged border lines between materials, last step on hw.npz
import sys,numpy as np,scipy.sparse as sp
from clean import weld
for N in sys.argv[1:]:
    L=f'/tmp/cf/looks/{N}/hw.npz';H=dict(np.load(L));v,f,mat,tag=H['v'].astype(float),H['f'],H['mat'],H['tag'];w,g,j=weld(v,f);first=np.zeros(len(w),int);first[j]=np.arange(len(j));m0,t0,l0=mat[first],tag[first],H['lab'][first]
    e=np.r_[g[:,:2],g[:,1:],g[:,[2,0]]];e=e[l0[e[:,0]]==l0[e[:,1]]];e=np.r_[e,e[:,::-1]];M=sp.csr_matrix((np.ones(len(e),'f4'),(e[:,0],e[:,1])),shape=(len(w),)*2);M=sp.diags(1/np.maximum(np.asarray(M.sum(1)).ravel(),1))@M;O=np.eye(7,dtype='f4')[np.clip(m0,0,6)]
    for _ in range(9): O=.4*O+.6*(M@O)
    m1=O.argmax(1);ch=(m1!=m0)&(l0!=0)&(O.max(1)>.5);m1=np.where(ch,m1,m0);C=M.tocoo();nt=t0.copy();ok=ch[C.row]&(m0[C.col]==m1[C.row]);nt[C.row[ok]]=t0[C.col[ok]]
    H['mat']=m1[j].astype(mat.dtype);H['tag']=nt[j].astype(tag.dtype);np.savez(L,**H);print(N,'smoothed',ch.sum())
