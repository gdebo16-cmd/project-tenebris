# clean.py : hammers the generator's crumpled plate flat. Creases sharper than about 20 degrees stay, mail is left alone
import numpy as np,scipy.sparse as sp,fast_simplification as fs
from scipy.spatial import cKDTree
def weld(v,f):
    _,i,j=np.unique(np.round(v*1e5).astype('i8'),axis=0,return_index=True,return_inverse=True);j=j.ravel();g=j[f];return v[i],g[(g[:,0]!=g[:,1])&(g[:,1]!=g[:,2])&(g[:,0]!=g[:,2])],j
def smoothed(v,f,free,it,T,vit=40):
    v=v.copy();m=len(f);T=np.broadcast_to(T,m);e=np.sort(np.r_[f[:,:2],f[:,1:],f[:,[2,0]]],1);t=np.tile(np.arange(m),3);o=np.lexsort((e[:,1],e[:,0]));e=e[o];t=t[o];s=(e[1:]==e[:-1]).all(1);a,b=t[:-1][s],t[1:][s];a,b=np.r_[a,b],np.r_[b,a]
    q=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);A=np.linalg.norm(q,axis=1);n=q/(A[:,None]+1e-15);n0=n.copy()
    for _ in range(it):
        w=np.clip((n[a]*n[b]).sum(1)-T[a],0,None)**2*A[b];W=sp.csr_matrix((w,(a,b)),shape=(m,m));r=W@n+n*((1-T)**2*A)[:,None]*.5;n=r/(np.linalg.norm(r,axis=1)[:,None]+1e-15)
    V=len(v);I=f.ravel();fi=np.repeat(np.arange(m),3);cnt=np.maximum(np.bincount(I,minlength=V),1)
    for _ in range(vit):
        c=v[f].mean(1);d=((c[fi]-v[I])*n[fi]).sum(1)[:,None]*n[fi];D=np.stack([np.bincount(I,d[:,k],V) for k in range(3)],1)/cnt[:,None];v+=D*free[:,None]
    return v
def clean(v,f,mat):
    w,g,j=weld(v,f);st=np.ones(len(w));st[j]=np.isin(mat,(2,3));P,F=fs.simplify(w.astype('f4'),g.astype('i4'),target_count=min(70000,len(g)//2));P=P.astype(float);d,i=cKDTree(w).query(P);fr=st[i]
    S=smoothed(P,F,fr,220,.945,60);dl=S-P;print('moved mm',np.percentile(np.linalg.norm(dl,axis=1)*1e3,[50,95,99]).round(2))
    d,i=cKDTree(P).query(w,k=6);W=1/(d+3e-4)**2;W/=W.sum(1)[:,None];w=w+(dl[i]*W[...,None]).sum(1)*st[:,None];w=smoothed(w,g,st,25,.93,15);return w[j]

if __name__=='__main__': # a whole look: plates get flat, the sheet under the mail loses its ledges
    import sys,os;L=f'/tmp/cf/looks/{sys.argv[1]}/';os.path.exists(L+'hw0.npz') or os.rename(L+'hw.npz',L+'hw0.npz');z=dict(np.load(L+'hw0.npz'));v,f,mat=z['v'].astype(float),z['f'],z['mat']
    w,g,j=weld(v,f);st=np.ones(len(w));st[j]=np.isin(mat,(2,3,4));ml=np.zeros(len(w));ml[j]=mat==4;P,F=fs.simplify(w.astype('f4'),g.astype('i4'),target_count=130000);P=P.astype(float);t=cKDTree(w);i=t.query(P)[1];fr=st[i];T=np.where(ml[i][F].min(1)>0,0.,.945)
    S=smoothed(P,F,fr*(ml[i]<.5),160,.945,60);dl=S-P;m_=np.linalg.norm(dl,axis=1);dl*=np.minimum(1,.006/np.maximum(m_,1e-9))[:,None];print('moved mm',(m_.max()*1e3).round(2))
    d,i=cKDTree(P).query(w,k=6,workers=2);W=1/(d+3e-4)**2;W/=W.sum(1)[:,None];w=w+(dl[i]*W[...,None]).sum(1)*st[:,None];w=smoothed(w,g,st*(1-ml),12,.93,10);
    e=np.r_[g[:,:2],g[:,1:],g[:,[2,0]]];e=np.r_[e,e[:,::-1]];M_=sp.csr_matrix((np.ones(len(e),'f4'),(e[:,0],e[:,1])),shape=(len(w),)*2);M_=sp.diags(1/np.maximum(np.asarray(M_.sum(1)).ravel(),1))@M_;q=ml.copy()
    for _ in range(8): q=np.minimum(q,.5*q+.5*(M_@q)) # soft edge beside trims
    q=q[:,None]
    for _ in range(int(os.environ.get('IT',130))): w=w+q*.7*(M_@w-w)
    q=np.zeros(len(w));q[j]=mat==1
    for _ in range(4): q=np.minimum(q,.5*q+.5*(M_@q))
    for _ in range(40): w=w+q[:,None]*.6*(M_@w-w) # cloth only loses the generator's flat facets
    z['v']=w[j].astype(z['v'].dtype);np.savez(L+'hw.npz',**z)
