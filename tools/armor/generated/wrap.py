# wrap.py in.npz out.npz : bends the whole dense set, as one soft body, until every inner layer clears her skin; detail is untouched
import sys,numpy as np,trimesh
from scipy.spatial import cKDTree
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
B=np.load('/home/user/w/body.npz');bv=B['body_v'].astype('f8');bt=B['body_t'].astype('i8');bn=np.array(trimesh.Trimesh(bv,bt,process=False).vertex_normals)
H=dict(np.load(sys.argv[1]));v=H['v'].astype('f8');f=H['f'].astype('i8');lab=H['lab'];v0=v.copy();KT=cKDTree(bv)
ROOM={1:.0075,2:.0055,3:.009,4:.006,6:.013,12:.0085,10:.0055,11:.0035};S={l:f[lab[f[:,0]]==l] for l in ROOM}
BN=np.array([str(x) for x in B['bones']]);DOM=BN[B['body_j'][np.arange(len(bv)),B['body_w'].argmax(1)]];is_=lambda *p:np.array([d.startswith(p) for d in DOM]);Z=bv[:,2];leg=is_('thigh','calf','knee');tor=is_('spine','pelvis','clavicle','breast','neck')
HD=lambda b:B['rest'][list(BN).index(b)][:3,3]
EL,HA=HD('lowerarm_l'),HD('hand_l');AT=((np.abs(bv[:,:1])*[1,0,0]+bv*[0,1,1])-EL)@((HA-EL)/np.linalg.norm(HA-EL))
DOMS={1:tor&(Z>1.12)&(Z<1.46),2:is_('upperarm','lowerarm','clavicle')&(Z>1.13)&(AT<.07),3:is_('clavicle','upperarm'),4:is_('lowerarm')&(AT>.075)&(AT<.225),6:tor&(Z>1.03)&(Z<1.16),12:(tor|leg)&(Z>.84)&(Z<1.1),10:leg&(Z<.86)&(Z>.42),11:is_('calf','foot','ball','ankle')&(Z<.46)}
nb,ni=KT.query(bv,k=min(400,len(bv)),workers=4);g=np.exp(-(nb/.022)**2)*(np.einsum('ij,ikj->ik',bn,bn[ni])>.2);g/=g.sum(1)[:,None]
from scipy.ndimage import gaussian_filter as gf,map_coordinates as mc
VX=.010;lo=v.min(0)-.05;sh=np.ceil((v.max(0)+.05-lo)/VX).astype(int);near=np.zeros(sh,bool);near[tuple(((v-lo)/VX).round().astype(int).T)]=True
from scipy.ndimage import binary_dilation as bd
near=bd(near,iterations=5);gi=np.argwhere(near);gp=lo+gi*VX;q,qi=KT.query(gp,k=60,workers=4);w=np.exp(-((q-q[:,:1])/.03)**2);w/=w.sum(1)[:,None]
den={s_:gf(near.astype('f4'),s_)+1e-6 for s_ in (1.6,4.0)};free=np.isin(lab,(3,6,7,8,9,12))
_,ix,inv=np.unique(np.round(v*1e5).astype('i8'),axis=0,return_index=True,return_inverse=True);import scipy.sparse as sp,scipy.sparse.csgraph as cg
bf=f[H['brass'][f].all(1)];gg=inv.ravel()[bf];E_=np.r_[gg[:,:2],gg[:,1:]];co=cg.connected_components(sp.coo_matrix((np.ones(len(E_)),(E_[:,0],E_[:,1])),shape=(len(ix),len(ix))),False)[1][inv.ravel()];BR=np.where(H['brass'])[0];cb=np.unique(co[BR],return_inverse=True)[1]
def field(D,x):
    out=np.zeros((len(x),3))
    for k in range(3):
        a=np.zeros(sh,'f4');a[near]=(w*D[qi,k]).sum(1)
        for s_,m in ((1.6,~free),(4.0,free)): out[m,k]=mc(gf(a,s_)/den[s_],((x[m]-lo)/VX).T,order=3,mode='nearest')
    m=np.stack([np.bincount(cb,out[BR,k])/np.bincount(cb) for k in range(3)],1);out[BR]=m[cb];return out
for it in range(8):
    e=np.zeros(len(bv))
    for l,F in S.items():
        if not len(F): continue
        r=RR(trimesh.Trimesh(v,F,process=False));dn=np.full(len(bv),9.);up=dn.copy()
        for sg,a in ((-1,dn),(1,up)):
            o=bv+bn*sg*1e-5;loc,ri,ti=r.intersects_location(o,bn*sg,multiple_hits=False);c=np.cross(v[F[ti,1]]-v[F[ti,0]],v[F[ti,2]]-v[F[ti,0]]);out=(c*bn[ri]).sum(1)>0;d=np.linalg.norm(loc-o[ri],axis=1);a[ri]=np.where(out|(sg<0)|(l==12),d,9.)
        x=DOMS[l]*np.where((dn<(.014 if l==11 else .036))&(dn<up),ROOM[l]+dn,np.where(up<ROOM[l],ROOM[l]-up,0));e=np.maximum(e,x);C_=x>.002;it in(0,7) and print('  part',l,'verts',C_.sum(),'of',DOMS[l].sum(),'mm',(np.percentile(x[C_],[50,95])*1000).round(1) if C_.any() else 0)
    print(it,'needs moving',(e>.001).mean().round(3),'95% mm',(np.percentile(e[e>.001],95)*1000).round(1))
    if it==7: break
    s=(g*e[ni]).sum(1);s=np.maximum(s,.75*np.sqrt((g*e[ni]**2).sum(1)));D=bn*s[:,None];D=(g[...,None]*D[ni]).sum(1)
    v+=field(D,v)
# bracers keep their round shape: only shifted, widened and tapered evenly
for sg in (1,-1):
    m=(lab==4)&(v0[:,0]*sg>0)
    if not m.any(): continue
    ax=(HA-EL)/np.linalg.norm(HA-EL)*[sg,1,1];o=EL*[sg,1,1];a=v0[m]-o;t=a@ax;r=a-t[:,None]*ax;t_=(t-t.mean())/t.std();D=v[m]-v0[m];D-=(D@ax)[:,None]*ax
    c=np.stack([np.full(len(t),1.),t_],1);cen=c@np.linalg.lstsq(c,r,rcond=None)[0];q_=r-cen;X=np.zeros((len(t)*3,8));X[:,:3]=np.repeat(c[:,0],3)[:,None]*np.tile(np.eye(3),(len(t),1));X[:,3:6]=np.repeat(t_,3)[:,None]*np.tile(np.eye(3),(len(t),1));X[:,6]=q_.ravel();X[:,7]=(q_*t_[:,None]).ravel();z=np.linalg.lstsq(X,D.ravel(),rcond=None)[0];print('bracer',sg,'shift mm',(z[:3]*1000).round(1),'widen',z[6:].round(3));z[6]=min(z[6],.14);z[7]=np.clip(z[7],-.05,.05);v[m]=v0[m]+(X@z).reshape(-1,3)
# apron hangs from under the belt
keep=np.ones(len(v),bool);b=v[lab==6];b=b[~H['brass'][lab==6]];fb=b[(b[:,1]<-.02)&(b[:,2]>1.03)&(b[:,2]<1.16)];ang=lambda p:np.arctan2(p[:,0],-p[:,1]);tb=np.arange(-1.2,1.2,.05);bz=np.array([np.percentile(fb[np.abs(ang(fb)-q)<.06][:,2],3) if (np.abs(ang(fb)-q)<.06).sum()>20 else np.nan for q in tb]);bt_=np.array([np.percentile(np.hypot(*fb[np.abs(ang(fb)-q)<.06][:,:2].T),90)-.0065 if (np.abs(ang(fb)-q)<.06).sum()>20 else np.nan for q in tb]);k=~np.isnan(bz);print('belt bottom',bz[k].round(3))
for _ in range(4):
    c_=np.polyfit(tb[k],bz[k],2);e_=bz-np.polyval(c_,tb);k&=np.abs(e_)<max(.004,1.5*np.nanstd(e_[k]))
bz=np.polyval(c_,tb);print('belt bottom, smooth',bz[::8].round(3));c2=np.polyfit(tb[k],bt_[k],4);bt_=np.where(k,bt_,np.nan);m6=(lab==6)&~H['brass']&(v[:,1]<-.02)&(np.abs(ang(v))<1.2);keep[m6&(v[:,2]<np.polyval(c_,ang(v))-.006)]=False;print('stray belt bits dropped',(~keep).sum())
for l in (7,8):
    m=np.where((lab==l)&(v[:,1]<-.02))[0];th=ang(v[m]);zb=np.interp(th,tb,bz);rb=np.interp(th,tb[k],bt_[k]);r=np.hypot(v[m,0],v[m,1]);z=v[m,2]
    if l==7: keep[m[z>zb+.016]]=False;w_=np.clip((z-zb+.035)/.035,0,1);w_=w_*w_*(3-2*w_);rn=np.minimum(r,r*(1-w_)+(rb-.002)*w_);v[m,:2]*=(rn/r)[:,None]
# buckle sits on the strap
bk=H['brass']&(lab==6);c_=v[bk].mean(0);dr=c_*[1,1,0];dr/=np.linalg.norm(dr);v[bk]+=dr*.0045
# sleeves tuck in under the shoulder plates
def tuck(a,outer,gap,most):
    t3=cKDTree(v[np.isin(lab,outer)]);m=np.where(lab==a)[0]
    if not len(m): return
    d,_=t3.query(v[m],workers=4);dd,ii=KT.query(v[m],k=3,workers=4);n_=bn[ii].mean(1);n_/=np.linalg.norm(n_,axis=1)[:,None]
    if a==12: n_=n_*[1,1,0];n_/=np.linalg.norm(n_,axis=1)[:,None]+1e-9
    hgt=((v[m]-bv[ii].mean(1))*n_).sum(1);x=np.clip(gap-d,0,most);x=np.minimum(x,np.maximum(hgt-.004,0));tm=cKDTree(v[m][::4]);dq,jq=tm.query(v[m],k=24,workers=4);x=x[::4][jq].mean(1);v[m]-=n_*x[:,None]
tuck(2,(3,),.016,.014);tuck(12,(7,8,9),.012,.012);tuck(10,(12,),.007,.006)
# scraps of trousers standing out at the coat hem
rr=np.hypot(v[:,0],v[:,1]);keep[(lab==10)&((v[:,2]>.80)|(v[:,2]>.775)&(rr>.185))]=False
f=f[keep[f].all(1)];H['f']=f.astype(H['f'].dtype)
m=np.linalg.norm(v-v0,axis=1);print('moved mm median, 95%, most',(np.percentile(m,[50,95,100])*1000).round(1));H['v']=v.astype(H['v'].dtype);np.savez(sys.argv[2],**H)
