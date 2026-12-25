# fix.py look : last repairs on hw.npz: one good boot for both feet, torn trousers closed, material crumbs joined to what surrounds them
import sys,numpy as np,trimesh,scipy.sparse as sp,scipy.sparse.csgraph as cg
from scipy.spatial import cKDTree
from scipy.ndimage import label,maximum_filter as MX,minimum_filter as MN
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
from clean import weld
N=sys.argv[1];L=f'/tmp/cf/looks/{N}/hw.npz';H=dict(np.load(L));B=np.load('/home/user/w/body.npz');bv=B['body_v'].astype(float);bn=np.array(trimesh.Trimesh(bv,B['body_t'],process=False).vertex_normals)
def add(p,Q,src,fac):
    n=len(H['v'])
    for a in list(H):
        if a not in('v','f') and H[a].ndim and len(H[a])==n: H[a]=np.concatenate([H[a],H[a][src]])
    H['v']=np.r_[H['v'],p.astype(H['v'].dtype)];H['f']=np.r_[H['f'][fac],(Q+n).astype(H['f'].dtype)]
# boots
v,f,lab=H['v'],H['f'],H['lab'];fb=(lab[f]==11).all(1);cx=v[f].mean(1)[:,0];k=(bv[:,2]<.12)&(bv[:,2]>.004)&(bn[:,2]>-.55);r=RR(trimesh.Trimesh(v,f[fb],process=False));bad=~r.intersects_any(bv[k]+bn[k]*1e-4,bn[k]);c=[(bad&(bv[k][:,0]*s>0)).sum() for s in (1,-1)];s=1 if c[0]<=c[1] else -1;print('bare points right/left',c)
if max(c)>40 and '-boot' not in sys.argv:
    g=f[fb&(cx*s>0)];u=np.unique(g);m=np.zeros(len(v),int);m[u]=np.arange(len(u));add(v[u]*[-1,1,1],m[g][:,::-1],u,~(fb&(cx*s<=0)));print('boot mirrored from side',s)
# torn trousers
LEG=.022
if N in('m2b_black','l4b_white'): LEG=9
if N=='m2b_black': # the right leg is whole, the left one torn: use the right one twice
    v,f,lab=H['v'],H['f'],H['lab'];fb=(lab[f]==10).all(1);cm=v[f].mean(1);cx=cm[:,0];fb=fb&(cm[:,1]<.0);g=f[fb&(cx<0)];u=np.unique(g);m=np.zeros(len(v),int);m[u]=np.arange(len(u));add(v[u]*[-1,1,1],m[g][:,::-1],u,~(fb&(cx>=0)))
for s in (1,-1):
    v,f,lab,mat=H['v'].astype(float),H['f'],H['lab'],H['mat'];F=f[(lab[f]==10).all(1)&(v[f].mean(1)[:,0]*s>0)]
    if not len(F): break
    p=v[np.unique(F)];Z=np.arange(max(np.percentile(p[:,2],1)+.01,.40),min(p[:,2].max(),.80),.0025);T=np.arange(-np.pi,np.pi,2*np.pi/300);b=bv[(bv[:,0]*s>0)&(bv[:,2]<.9)];C=np.array([np.median(b[np.abs(b[:,2]-z)<.012][:,:2],0) for z in Z]);C=np.stack([np.convolve(np.pad(C[:,i],12,mode='edge'),np.ones(25)/25,'valid') for i in (0,1)],1);t,z=np.meshgrid(T,Z);d=np.stack([np.sin(t),-np.cos(t),0*t],-1);o=np.concatenate([C[:,None]+d[...,:2]*0.0+0,z[...,None]],-1)
    o=np.dstack([np.repeat(C[:,None],len(T),1),z]);R=RR(trimesh.Trimesh(v,F,process=False));l,ri,ti=R.intersects_location((o+d*.25).reshape(-1,3),-d.reshape(-1,3),multiple_hits=False);r_=np.zeros(z.size);r_[ri]=np.maximum(0,((l-o.reshape(-1,3)[ri])*d.reshape(-1,3)[ri]).sum(1));r_=r_.reshape(z.shape);M=('nearest','wrap');cl=MN(MX(r_,size=(29,25),mode=M),size=(29,25),mode=M);hole=((cl-r_)>LEG)&(cl<.135);g,n=label(hole);keep=np.zeros_like(hole);cnt=0
    for i in range(1,n+1):
        q=g==i
        if q.sum()>=6 and np.ptp(z[q])<.12 and np.ptp(t[q])<1.8: keep|=q;cnt+=1
    print('leg',s,'holes',cnt,int(keep.sum()))
    if cnt:
        k=MX(keep.astype(int),size=(5,5),mode=M)>0;P=(o+d*(cl-.002)[...,None]).reshape(-1,3);i=np.arange(k.size).reshape(k.shape);j=np.roll(i,-1,1);q=np.stack([i[:-1],j[:-1],j[1:],i[1:]],-1)[k[:-1]&k[1:]&np.roll(k,-1,1)[:-1]].reshape(-1,4);Q=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]];u=np.unique(Q);m=np.zeros(len(P),int);m[u]=np.arange(len(u));p=P[u];Q=m[Q];nn=np.cross(p[Q[:,1]]-p[Q[:,0]],p[Q[:,2]]-p[Q[:,0]]);Q=Q if (nn*d.reshape(-1,3)[u][Q[:,0]]).sum()>0 else Q[:,::-1];sk=np.unique(F);add(p,Q,sk[cKDTree(v[sk]).query(p)[1]],np.ones(len(f),bool))
# materials
v,f,lab,mat,tag=H['v'].astype(float),H['f'],H['lab'],H['mat'].copy(),H['tag'].copy()
def give(k,m,src=None):
    q=np.where((mat==m)&(lab==1 if src is None else np.isin(lab,src)))[0]
    if not len(q): q=np.where(mat==m)[0]
    if len(q) and k.any(): vals,cn=np.unique(tag[q],return_counts=True);mat[k]=m;tag[k]=vals[cn.argmax()]
if N=='m2b_black':
    x=np.abs(v[:,0]);z=v[:,2];give((lab==3)&(z<1.386+(x-.18)*.3),4);give((lab==10)&np.isin(mat,(0,4)),1,(10,))
    SEAL=(lab==1)&(z>1.106)&(z<1.151)&(mat!=2);SEAL|=(lab==1)&(z>.99)&(z<=1.106)&(v[:,1]<-.10)&(v[:,0]>.06)&(v[:,0]<.17)&np.isin(tag,np.unique(tag[mat==0]));S2=(v[:,0]>-.125)&(v[:,0]<-.075)&(z>1.385)&(z<1.428)&(v[:,1]<0)&(lab==1)&np.isin(mat,(1,4));SEAL|=S2;give(SEAL,0);give((lab==11)&(mat==4),0,(11,))
if N=='m4_gold':
    give((lab==11)&np.isin(mat,(0,1,5)),6,(11,))
    # the skirt's gold: only what stands out from the sheet, not the color that bled beside it
    w,g,j=weld(v,f);e=np.r_[g[:,:2],g[:,1:],g[:,[2,0]]];e=np.r_[e,e[:,::-1]];M=sp.csr_matrix((np.ones(len(e),'f4'),(e[:,0],e[:,1])),shape=(len(w),)*2);M=sp.diags(1/np.maximum(np.asarray(M.sum(1)).ravel(),1))@M;s_=w.copy()
    for _ in range(260): s_=.35*s_+.65*(M@s_)
    n_=np.zeros_like(w);fn=np.cross(w[g[:,1]]-w[g[:,0]],w[g[:,2]]-w[g[:,0]]);[np.add.at(n_,g[:,a],fn) for a in range(3)]
    for _ in range(30): n_=M@n_
    n_/=np.linalg.norm(n_,axis=1)[:,None]+1e-15;up=((w-s_)*n_).sum(1);first=np.zeros(len(w),int);first[j]=np.arange(len(j));reg=(lab[first]==1)&(mat[first]==3)&(w[:,2]<1.09)&(w[:,2]>.60);hi=reg&(up>.0010);d=cKDTree(w[hi]).query(w,distance_upper_bound=.0028)[0];dr=reg&~np.isfinite(d);print('gold bled',dr.sum(),'of',reg.sum());give(dr[j],4)
SEAL=SEAL if N=='m2b_black' else np.zeros(len(v),bool)
w,g,j=weld(v,f);first=np.zeros(len(w),int);first[j]=np.arange(len(j));mw,tw=mat[first],tag[first];hold=SEAL[first]
for rnd in range(3):
    e=np.r_[g[:,:2],g[:,1:],g[:,[2,0]]];sm=mw[e[:,0]]==mw[e[:,1]];co=cg.connected_components(sp.coo_matrix((np.ones(sm.sum()),(e[sm,0],e[sm,1])),shape=(len(w),)*2),False)[1];n=np.bincount(co);small=(n[co]<1800)&~hold&np.isin(mw,(0,1,4));x=e[~sm];x=np.r_[x,x[:,::-1]];x=x[small[x[:,0]]&~small[x[:,1]]]
    if not len(x): break
    key=co[x[:,0]]*8+mw[x[:,1]];uq,cn=np.unique(key,return_counts=True);o=np.lexsort((-cn,uq//8));uq=uq[o];a,i=np.unique(uq//8,return_index=True);best=np.full(co.max()+1,-1);best[a]=uq[i]%8;to=best[co];ch=(to>=0)&small;tg=np.zeros(8,int)
    for m in range(7):
        q=tw[mw==m]
        if len(q): vals,cn_=np.unique(q,return_counts=True);tg[m]=vals[cn_.argmax()]
    nb=np.zeros(len(w),int);nb[x[:,0]]=tw[x[:,1]];mw=np.where(ch,to,mw);tw=np.where(ch,tg[mw],tw);print('crumbs joined',ch.sum())
H['mat']=mw[j].astype(H['mat'].dtype);H['tag']=tw[j].astype(H['tag'].dtype);np.savez(L,**H)
if N=='m3b_plain': # rags under the arms go, the buckle gets the frame the picture shows
    from sheetlib import tube
    H=dict(np.load(L));v,f=H['v'].astype(float),H['f'];c=v[f].mean(1);x=np.abs(c[:,0]);k=np.isin(H['lab'][f[:,0]],(1,3))&(x>.158)&(c[:,2]>1.19)&(c[:,2]<1.285)&(x<.176+(1.289-c[:,2])*.36);print('rags dropped',k.sum());fk=~k
    a=np.linspace(0,2*np.pi,96,endpoint=False);cx,cz=.0,1.131;p=np.c_[np.sign(np.cos(a))*np.abs(np.cos(a))**.35*.021+cx,0*a,np.sign(np.sin(a))*np.abs(np.sin(a))**.35*.0225+cz];q=(H['lab'][f]==1).all(1);l,ri,ti=RR(trimesh.Trimesh(v,f[q],process=False)).intersects_location(np.c_[p[:,0],np.full(96,-1.),p[:,2]],np.tile([0,1.,0],(96,1)),multiple_hits=False);y=np.zeros(96);y[ri]=l[:,1];p[:,1]=np.median(y)+.6*(np.minimum(y,np.median(y)+.004)-np.median(y))-.002
    tv,tf=tube(p,np.tile([0,-1.,0],(96,1)),.0030,.0024,k=10,closed=True);s2=np.where((H['mat']==2)&(H['lab']==1))[0];add(np.array(tv),np.array(tf),np.full(len(tv),s2[0]),fk);np.savez(L,**H)
if N=='m4_gold': # loose shards of cloth between the knees
    H=dict(np.load(L));v,f=H['v'].astype(float),H['f'];w,g,j=weld(v,f);g=j[f];e=np.r_[g[:,:2],g[:,1:]];co=cg.connected_components(sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(w),)*2),False)[1];cf=co[g[:,0]];n=np.bincount(cf,minlength=co.max()+1);z=v[f].mean(1)[:,2];k=(z<.66)&(H['mat'][f[:,0]]==1)&((n[cf]<4000)|(H['lab'][f[:,0]]!=1));print('shards dropped',k.sum());H['f']=f[~k];np.savez(L,**H)
