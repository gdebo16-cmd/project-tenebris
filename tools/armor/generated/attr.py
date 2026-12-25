# attr.py mesh.npz texprefix lab.npy picture.png approved.png out.npz : what every point is made of, its color from the approved picture, and where the stitches run
import sys;sys.path.insert(0,'/tmp/cf')
import numpy as np,cv2,trimesh,scipy.sparse as sp
from scipy.spatial import cKDTree
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
from place import project
A=sys.argv[1:];z=np.load(A[0]);v0=z['v'].astype('f8');f0=z['f'];l0=np.load(A[2]);uv=z['uv']
def tex(i,bl): t=cv2.imread(f'{A[1]}_{i}.png');return cv2.GaussianBlur(t,(bl,bl),0) if bl else t
def samp(t): h,w=t.shape[:2];return t[(uv[:,1]*h).astype(int)%h,(uv[:,0]*w).astype(int)%w].astype('f4')
al,orm=samp(tex(0,3)),samp(tex(1,5))
_,ix,inv=np.unique(np.round(v0*2e4).astype('i8'),axis=0,return_index=True,return_inverse=True);inv=inv.ravel();P=v0[ix];F=inv[f0];F=F[(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2])];al=al[ix];orm=orm[ix];lab=l0[ix]

pale=cv2.cvtColor(np.uint8(al)[None],cv2.COLOR_BGR2LAB)[0].astype(int);lab=lab.copy()
lab[np.isin(lab,(2,12))&(P[:,2]>1.12)&(P[:,2]<1.26)&(np.abs(P[:,0])<.155)]=1
lab[(lab==1)&(P[:,2]>1.45)&(np.hypot(P[:,0],P[:,1]-.03)<.075)&(pale[:,0]>125)&(orm[:,0]<110)]=0
lab[lab==9]=0
an=np.degrees(np.arctan2(P[:,0],P[:,1]+.02));lab[np.isin(lab,(12,10,8,2))&(an>-28)&(an<34)&(P[:,2]>.79)&(P[:,2]<1.09)&(P[:,1]>0)]=0;lab[(lab==12)&(an>-33)&(an<50)&(P[:,2]>.78)&(P[:,1]>0)]=0;lab[(lab==12)&(P[:,2]<.803)&(P[:,1]>.0)&(np.abs(P[:,0])>.08)]=0
bf=(lab==8)&(P[:,1]>.03)&(P[:,0]>.06);lab[bf&(P[:,2]<.848)&(P[:,0]>.168)]=12;bf&=lab==8;lab[bf&((P[:,2]<.848)|((P[:,2]<.955)&(P[:,0]<np.interp(P[:,2],[.87,.96],[.150,.122]))))]=0
lab[(lab==12)&(P[:,2]>.853)&(P[:,2]<.90)&(P[:,1]>.0)&(np.abs(P[:,0])>.10)&(np.abs(P[:,0])<.215)&(np.hypot(P[:,0],P[:,1]+.02)>.19)]=8;lab[bf&(P[:,2]<.857)]=0;lab[(lab==12)]=0;keep=lab[F].min(1)>0;F=F[keep];us=np.unique(F);m_=np.full(len(P),-1);m_[us]=np.arange(len(us));MAP=m_[inv];F=m_[F];P,al,orm,lab=P[us],al[us],orm[us],lab[us];n=len(P);print(n,len(F))
E=np.unique(np.sort(np.r_[F[:,:2],F[:,1:],F[:,[2,0]]],1),axis=0);a,b=E.T;W=sp.coo_matrix((np.ones(len(E)*2,'f4'),(np.r_[a,b],np.r_[b,a])),shape=(n,n)).tocsr();W=sp.diags((1/np.maximum(np.asarray(W.sum(1)).ravel(),1)).astype('f4'))@W
el=np.median(np.linalg.norm(P[a]-P[b],axis=1));print('edge mm',el*1000)
def sm(x,mm):
    for _ in range(max(1,int((mm/1000/el)**2))): x=.5*x+.5*(W@x)
    return x
LAB=cv2.cvtColor(np.uint8(al)[None],cv2.COLOR_BGR2LAB)[0].astype('f4');lab[np.isin(lab,(2,10,12))&(P[:,2]<.06)]=11;wool=np.isin(lab,(2,10,12))
from scipy.sparse.csgraph import connected_components as CC0
def despeck(t,mn,ok):
    e=(t[a]==t[b])&ok[a]&ok[b];g=sp.coo_matrix((np.ones(e.sum()),(a[e],b[e])),shape=(n,n));c=CC0(g,False)[1];k=np.bincount(c)[c];return np.where((k<mn)&ok,~t,t)
w1=despeck(wool,700,np.ones(n,bool))|((P[:,2]>.80)&(P[:,2]<.848)&(P[:,1]>.0)&(np.abs(P[:,0])>.165)&(P[:,2]<.842)&(lab!=5)&(lab!=4));lab[w1&~wool]=12;lab[~w1&wool]=8;print('patches moved',(w1!=wool).sum());wool=w1
q=LAB[:,0]+1.2*(LAB[:,2]-128);le=~wool;brass=sm(((orm[:,0]>110)&(LAB[:,2]>140)).astype('f4'),1.5)>.45
bk=(lab==6)&(np.abs(P[:,0]-.003)<.053)&(P[:,2]>1.076)&(P[:,2]<1.152)&(P[:,1]<P[(lab==6)&(np.abs(P[:,0])<.05),1].min()+.022);brass|=bk
qq=sm(q,1.2);loc=np.zeros(n)
for k in np.unique(lab[le]):
    s=(lab==k)&~brass;x=qq[s];t=cv2.threshold(np.clip(x,0,255).astype('u1'),0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)[0];sep=np.median(x[x>t])-np.median(x[x<=t]);print('part',k,'cut',t,'gap',round(sep,1),'trim share',(x>t).mean().round(2));loc[s]=(x-t)/max(sep,12)
trimf=np.where(le&~brass,loc,-1);
from scipy.sparse.csgraph import connected_components as CC0
def despeck(t,mn,ok):
    e=(t[a]==t[b])&ok[a]&ok[b];g=sp.coo_matrix((np.ones(e.sum()),(a[e],b[e])),shape=(n,n));c=CC0(g,False)[1];k=np.bincount(c)[c];return np.where((k<mn)&ok,~t,t)
t0=trimf>0;t1=despeck(t0,260,le&~brass);fl=t1!=t0;trimf=np.where(fl,np.where(t1,.3,-.3),trimf);sole=(lab==11)&(P[:,2]<.032)&(LAB[:,0]<62)
trim=(trimf>0)&~sole
np.savez('/tmp/cf/cls.npz',P=P,F=F,trim=trim,brass=brass,wool=wool,sole=sole)
# --- color from the picture, its painted light taken out class by class
m=trimesh.Trimesh(P,F,process=False);N=m.vertex_normals;px,_=project(P);H,Wd=1152,768
cam=np.array((-.35,-1,.10));cam=cam/np.linalg.norm(cam)*1.95*4.72+[0,-.03,.90];d=cam-P;D=np.linalg.norm(d,axis=1);d/=D[:,None];fac=(N*d).sum(1)
hit=RR(m).intersects_any(P+N*.0015+d*.002,d);vis=(~hit)&(fac>.15)
pic=cv2.imread(A[3]).astype('f4')/255;app=cv2.imread(A[4]).astype('f4')/255;S=pic.shape[1]/Wd;lin=lambda x:np.where(x<.04045,x/12.92,((x+.055)/1.055)**2.4);pic=lin(pic);app=lin(app)
cl=np.where(brass,3,np.where(wool,2,np.where(sole,4,np.where(trim,1,0))))
ids=np.zeros((H,Wd),int)-1;o=np.argsort(-D);oo=o[vis[o]];pi=px.astype(int).clip([0,0],[Wd-1,H-1]);ids[pi[oo,1],pi[oo,0]]=cl[oo]
idk=cv2.resize(ids.astype('f4'),(pic.shape[1],pic.shape[0]),interpolation=cv2.INTER_NEAREST);lum=pic@np.array([.07,.72,.21],'f4');de=np.zeros_like(pic);mean={}
for k in range(5):
    M=(ids==k);Mk=(idk==k).astype('f4')
    if M.sum()<30: mean[k]=np.array([.02,.02,.02]);continue
    e=cv2.erode(M.astype('u1'),np.ones((3,3)))>0;e=e if e.sum()>100 else M;md=np.median(app[e],0);mean[k]=md;g=lambda x:cv2.GaussianBlur(x,(0,0),9*S)
    b_=g(lum*Mk)/(g(Mk)+1e-3);tl=float(np.median(lum[Mk>0]));r=(tl/np.maximum(b_,1e-4))**.85;x=pic*r[...,None];xl=x@np.array([.07,.72,.21],'f4')
    x=x/np.maximum(xl,1e-5)[...,None]*np.minimum(xl,tl*2.2)[...,None];hi=np.clip(lum/(tl*3)-.5,0,1)[...,None];x=x*(1-hi)+md*tl/ (md@np.array([.07,.72,.21]))*hi
    md2=np.median(x[Mk>0],0);x*=md/np.maximum(md2,1e-5);de[Mk>0]=x[Mk>0]
    print('class',k,'pixels',int(M.sum()),'color',(md[::-1]*255).round(1))
# points on class edges sample beside themselves, so take the nearest filled pixel of the same class
sx=(px*S).astype(int).clip([0,0],[pic.shape[1]-1,pic.shape[0]-1]);C=de[sx[:,1],sx[:,0]];same=idk[sx[:,1],sx[:,0]]==cl;wp=np.where(vis&same,np.clip((fac-.25)/.3,0,1),0);wp=np.minimum(wp,sm(wp,3))
mean=np.array([mean[k] for k in range(5)]);aL=lin(al/255)@np.array([.07,.72,.21],'f4');own=np.zeros((n,3))
for k in range(5):
    s=cl==k
    if s.any(): r=np.clip(aL[s]/np.median(aL[s]),.5,1.9)**.7;own[s]=mean[k]*r[:,None]
col=C*wp[:,None]+own*(1-wp[:,None])
# --- stitches: a line 3.2 mm inside the leather from every trim edge
tf=sm(np.where(le&~brass,np.clip(trimf,-1,1),0),2.4);sg=tf>0;sg=despeck(sg,260,le&~brass);tf=np.where(sg,np.maximum(tf,1e-3),np.minimum(tf,-1e-3));cr=(sg[a]!=sg[b])&le[a]&le[b]&~brass[a]&~brass[b];t=tf[a]/(tf[a]-tf[b]+1e-9);Q=(P[a]+(P[b]-P[a])*t[:,None])[cr];ed=np.full(n,.05);al_=np.zeros(n)
T=cKDTree(Q);dd,j=T.query(P,distance_upper_bound=.012,workers=4);ok=np.isfinite(dd);ed[ok]=dd[ok]*np.where(tf[ok]>0,-1,1)
G=T.sparse_distance_matrix(T,.0028,output_type='coo_matrix').tocsr()
from scipy.sparse.csgraph import dijkstra,connected_components
nc,cc=connected_components(G,False);cnt=np.bincount(cc);s=np.zeros(len(Q))
first=np.unique(cc,return_index=True)[1];first=first[cnt>12];dist=dijkstra(G,indices=first,min_only=True);s=np.where(np.isfinite(dist),dist,0)
al_[ok]=s[j[ok]];ed[ok]=np.where(cnt[cc[j[ok]]]>25,ed[ok],.05)

dp=np.where((ed<0)&(ed>-.02),-ed,0);
for _ in range(4): dp=np.maximum(dp,np.asarray((sp.diags(dp)@(W>0)).max(0).todense()).ravel())
dp=sm(dp,4)
nm_=lambda r,mm,k:(lambda l:np.exp(l-k*sm(l,mm)))(np.log(np.clip(r,.25,3)))
rL=np.array([.07,.72,.21]);wpic=nm_((C/np.maximum(mean[cl],1e-4))@rL,20,.85);owna=nm_((own/np.maximum(mean[cl],1e-4))@rL,20,.7)
np.savez(A[5],tf=np.where(le&~brass,trimf,0).astype('f4'),dp=dp.astype('f4'),map=MAP.astype('i4'),brass=brass,wpic=wpic.astype('f4'),own=owna.astype('f4'),v=P.astype('f4'),f=F.astype('i4'),lab=lab.astype('i4'),cl=cl.astype('i4'),col=col[:,::-1].astype('f4'),wp=wp.astype('f4'),ed=ed.astype('f4'),al=al_.astype('f4'),trim=np.clip(tf*2,-1,1).astype('f4'));print('ok')
