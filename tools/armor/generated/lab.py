# lab.py look : sorts a generated look into worn parts and materials; writes looks/<look>/h.npz and a check picture
import sys;sys.path.insert(0,'/tmp/cf')
import numpy as np,cv2,trimesh,scipy.sparse as sp,scipy.sparse.csgraph as cg
from looks import LOOKS;from place import project
from scipy.spatial import cKDTree
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
N=sys.argv[1];K=LOOKS[N];D='/tmp/cf/looks/'+N+'/';z=np.load(D+'w.npz');v=z['v'].astype('f8');f=z['f'].astype('i8');uv=z['uv'];B=np.load('/home/user/w/body.npz');BN=[str(x) for x in B['bones']];HD=lambda b:B['rest'][BN.index(b)][:3,3]
_,ix,inv=np.unique(np.round(v*2e4).astype('i8'),axis=0,return_index=True,return_inverse=True);inv=inv.ravel();F=inv[f];ok=(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2]);f=f[ok];F=F[ok];P=v[ix];E=np.r_[F[:,:2],F[:,1:],F[:,[2,0]]];n=len(P);W=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(n,n)).tocsr();W.data[:]=1;W=sp.diags(1/np.maximum(np.asarray(W.sum(1)).ravel(),1))@W
I=cv2.imread(D+'color.jpg');h,w=I.shape[:2];MR=cv2.imread(D+'metal_rough.jpg');J=cv2.cvtColor(cv2.GaussianBlur(I,(0,0),2.5),cv2.COLOR_BGR2LAB).astype('f4');px=lambda a:a[(uv[:,1]*h).astype(int).clip(0,h-1),(uv[:,0]*w).astype(int).clip(0,w-1)]
def back(x): c=np.zeros((n,)+x.shape[1:]);np.add.at(c,inv,x);k=np.bincount(inv,minlength=n);return c/k.reshape((-1,)+(1,)*(x.ndim-1))
ME=back(px(cv2.GaussianBlur(MR[...,0],(0,0),2)).astype('f4'))/255;C=np.c_[back(px(J)),ME*(0 if N=='l4b_white' else 90)];m=trimesh.Trimesh(P,F,process=False);R=RR(m);pal=[]
for az,u,zz,mat,tag in K['pal']:
    a=np.radians(az);d=np.array([np.sin(a),-np.cos(a),0]);o=np.array([np.cos(a)*u,np.sin(a)*u,zz])+d*2;t,_,l=R.intersects_id([o],[-d],multiple_hits=False,return_locations=True)
    if not len(t): print('miss',az,u,zz);pal.append([0,0,0,999]);continue
    q=np.linalg.norm(P-l[0],axis=1)<.008;pal.append(np.median(C[q],axis=0));print(tag,mat,pal[-1].round())
pal=np.array(pal);mats=np.array([p[3] for p in K['pal']]);tags=[p[4] for p in K['pal']];S=C.copy()
for _ in range(10): S=.5*S+.5*(W@S)
cost=np.linalg.norm((S[:,None]-pal[None])*[.55,1.3,1.3,1],axis=2)
# where a material can be
EL,HA,UA=HD('lowerarm_l'),HD('hand_l'),HD('upperarm_l');fd=(HA-EL)/np.linalg.norm(HA-EL);FL=np.linalg.norm(HA-EL);ud=(EL-UA)/np.linalg.norm(EL-UA);A=np.abs(P[:,[0]])*[1,0,0]+P*[0,1,1];t=(A-EL)@fd;tu=(A-UA)@ud;ra=np.where(t>0,np.linalg.norm(A-EL-np.clip(t,0,None)[:,None]*fd,axis=1),np.linalg.norm(A-UA-tu[:,None]*ud,axis=1));arm=(np.abs(P[:,0])>.20)&(ra<.12+.05*(t>.2))&(P[:,2]>.70)
kn,an,th=HD('calf_l'),HD('foot_l'),HD('thigh_l');ax=lambda zz:np.stack([np.interp(zz,[an[2],kn[2],th[2]],[a,b,c]) for a,b,c in zip(an[:2],kn[:2],th[:2])],-1);rl=np.linalg.norm(A[:,:2]-ax(P[:,2]),axis=1);low=P[:,2]
for j,(tg,ma) in enumerate(zip(tags,mats)):
    bad=np.zeros(n,bool)
    if tg=='skin': bad=(low<1.47)|(np.hypot(P[:,0],P[:,1]+.01)>.13)&(low<1.62)
    elif tg=='leg' and N!='l4b_white': bad=(low>1.02)
    elif tg=='boot' and N not in('m4_gold','m3b_plain'): bad=(low>.62)
    elif tg=='bracer': bad=~arm
    cost[bad,j]+=200
j=cost.argmin(1);O=np.zeros((n,len(pal)));O[np.arange(n),j]=1
for _ in range(14): O=.4*O+.6*(W@O)
j=O.argmax(1);mat=mats[j];tag=np.array(tags)[j]
lab=np.ones(n,int);isarm=(np.abs(P[:,0])>K['armx'])&(P[:,2]>1.0)&(tu>-.02)&arm|((np.abs(P[:,0])>K['armx']+.012*0)&(P[:,2]>1.36)&(P[:,2]<1.62))
bt_=cKDTree(B['body_v']);bd_=np.array([str(x).startswith(('upperarm','lowerarm','hand','index','middle','ring','pinky','thumb')) for x in BN])[B['body_j'][np.arange(len(B['body_v'])),B['body_w'].argmax(1)]]&(B['body_v'][:,2]>.7)
nb=bd_[bt_.query(P,k=5,workers=2)[1]].mean(1).astype('f4')
for _ in range(20): nb=.5*nb+.5*(W@nb)
u_=(P[:,2]<1.36)&(P[:,2]>.95)&(np.abs(P[:,0])>.11)&(np.abs(P[:,0])<.30);isarm=np.where(u_,(nb>.5)&(tu>.03),isarm)
sl={'l3_scout':['sleeve'],'l2b_ranger':['sleeve','leg'],'l4b_white':['leg'],'m1c_hauberk':['mail'],'m2b_black':['sleeve','leg'],'m3b_plain':['sleeve'],'m4_gold':['mail']}[N];cl=np.isin(tag,sl)
# mantle hem: shoulder pieces of the mail looks end where the sleeve begins
hem={'m1c_hauberk':.115,'m4_gold':.15,'m3b_plain':.19,'m2b_black':.21}.get(N)
sh=isarm&(tu<.24)&(~cl if hem is None or N in('m4_gold',) else ((tu<hem)|~cl))&(t<-.02)
if N=='m2b_black': sh=isarm&(tu<.20)
lab[isarm]=2;lab[sh]=3
a0=K['bracer'][0]
br=arm&(t>a0-.05)&(t<FL+.02)&~cl&(ra<.095);br|=arm&(t>a0+.03)&(t<FL+.02)
if N=='m3b_plain': br=arm&(t>FL*.52)
lab[br]=4;lab[arm&(t>FL-.03)&(np.isin(tag,['skin','boot','bracer','leg','belt','coat']) if N!='l4b_white' else np.isin(tag,['leg']))]=5;lab[arm&(t>FL+.012)]=5
bt,br_=K['boot'];leg=(low<K['leg'])&(rl<.135)&np.isin(tag,['leg'])
if N=='m1c_hauberk': leg=(low<.645)&(low>.43)&(rl<.13)&((mat==4)|(mat==1)|(mat==3)&(low>.56))
if N=='l2b_ranger': leg=(low<.95)&(rl<.13)&np.isin(tag,['leg','sleeve'])
if N=='m3b_plain': leg|=(low<.46)&(rl<.13)&(low>.29)
if N=='m2b_black': leg=(low<.80)&(rl<.112)&(mat!=2)&(mat!=3)&(low<.78)|(low<.60)
if N=='l3_scout': leg=(low<.95)&(tag=='leg')&(rl<.2)
boot=(low<bt)&(rl<br_)&~np.isin(tag,['leg','sleeve'])&~((mat==4)&(low>.45))
if N=='m1c_hauberk': boot&=~((mat==3)&(low>.62));boot|=(low<.45)
if N in('m3b_plain','m2b_black'): boot=low<bt
if N=='l3_scout': boot=(low<bt)&~(tag=='leg')
if N in('l3_scout','m3b_plain','m2b_black','m1c_hauberk','m4_gold'): boot|=low<.27
if N=='m4_gold': boot=(low<.6)&(rl<br_)&(mat==6)|(low<.53)&(rl<.10)|(low<.45)
boot|=(low<.23)
lab[leg&~arm]=10;lab[boot&~arm]=11
if N=='m4_gold': lab[(np.abs(P[:,0])>.30)&((low<.97)|(low<1.05)&(tag=='sash'))]=5
sk=(mat==5)&(low>1.40);O=np.zeros((n,13))
head=(low>1.45)&((tag=='skin')|(low>1.60)&(np.hypot(P[:,0],P[:,1])<.14)|(low>1.66));lab[head]=0
O[np.arange(n),lab]=1
for _ in range(8): O=.4*O+.6*(W@O)
lab=O.argmax(1)
LOOKFIX=True
fa_=(lab==4)
if N=='m1c_hauberk':
    b_=(lab==11)&(low<.425);j[b_]=tags.index('boot');b_=(lab==11)&(low>=.425);j[b_]=tags.index('steel')
    e_=(t<a0+.028)|(t>FL-.022);j[fa_&e_]=tags.index('gold');j[fa_&~e_]=tags.index('steel')
    b_=(lab==1)&(low>1.105)&(low<1.185)&(np.isin(mat,(2,3)))&((np.abs(P[:,0]-.01)>.05)|(P[:,1]>0));j[b_]=tags.index('belt')
mat=mats[j];tag=np.array(tags)[j]
# crumbs join what is around them
for _ in range(2):
    same=lab[E[:,0]]==lab[E[:,1]];G=sp.coo_matrix((np.ones(same.sum()),(E[same,0],E[same,1])),shape=(n,n));nc,co=cg.connected_components(G,False);cnt=np.bincount(co);small=cnt[co]<1500;big=~small;lb=lab.copy();e=E[small[E[:,0]]&big[E[:,1]]];cand=np.zeros((nc,13));np.add.at(cand,(co[e[:,0]],lab[e[:,1]]),1);e=E[small[E[:,1]]&big[E[:,0]]];np.add.at(cand,(co[e[:,1]],lab[e[:,0]]),1);has=cand.sum(1)>0;lb[small&has[co]]=cand.argmax(1)[co[small&has[co]]];lb[small&~has[co]&(cnt[co]<400)]=0;lab=lb
print(N,{k:int((lab==k).sum()) for k in np.unique(lab)})
# picture weights: which points the approved picture sees
pic=cv2.imread(f'/home/user/look/o/{K["pic"]}.png');q,dep=project(P);cam=np.array([-.35,-1,.10]);cam/=np.linalg.norm(cam);eye=np.array([0,-.03,.90])+cam*1.95*4.72;vn=m.vertex_normals;d=eye-P;d/=np.linalg.norm(d,axis=1)[:,None];face=(vn*d).sum(1);hid=R.intersects_any(P+vn*.0015+d*.002,d);wp=np.clip((face-.30)/.3,0,1)*~hid*(lab!=0)
for _ in range(6): wp=np.minimum(wp,W@wp)
s2=lambda x:np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4);pp=(q/2).astype('f4') if pic.shape[0]<1100 else q.astype('f4');sam=lambda im:cv2.remap(im,pp[:,0].reshape(-1,1).repeat(1,1)[:,:1],pp[:,1].reshape(-1,1),cv2.INTER_LINEAR)[:,0]
import itertools
def rm(im,p): # remap in strips, OpenCV limits the size
    return np.concatenate([cv2.remap(im,p[i:i+30000,0].reshape(-1,1),p[i:i+30000,1].reshape(-1,1),cv2.INTER_LINEAR).reshape(-1,3) for i in range(0,len(p),30000)])
print('picture',pic.shape);PC=s2(rm(pic,(q*pic.shape[0]/1152).astype('f4')).astype('f4')[:,::-1]/255);GC=s2(back(px(cv2.GaussianBlur(I,(0,0),1)).astype('f4'))[:,::-1]/255);GB=s2(back(px(cv2.GaussianBlur(I,(0,0),9)).astype('f4'))[:,::-1]/255);GC=np.exp(np.log(np.maximum(GC,.002))*(1-wp[:,None])+np.log(np.maximum(GB,.002))*wp[:,None]);gain=np.ones((n,3));tot={}
TG=np.array(tags);PM={t:np.median(PC[k],0) for t in set(tags) for k in [np.isin(j,np.where(TG==t)[0])&(wp>.7)&(lab!=0)] if k.sum()>300}
for a in np.unique(j):
    k=(j==a)&(lab!=0)
    if k.sum()>50 and tags[a] in PM: gain[j==a]=np.clip(PM[tags[a]]/np.maximum(np.median(GC[k],0),1e-3),.12,4)
tot={t:x.round(3).tolist() for t,x in PM.items()}
print(tot)
for _ in range(12): gain=.5*gain+.5*(W@gain)
lr=np.log(np.maximum(PC,.002))-np.log(np.maximum(GC*gain,.002));num=lr*wp[:,None];den=wp[:,None]+1e-4
G_=sp.csr_matrix(W)
for _ in range(400): num=.5*num+.5*(G_@num);den=.5*den+.5*(G_@den)
low3=(num/den)@np.array([.3,.6,.1]);rat=gain*np.exp(np.clip(wp[:,None]*(lr-.75*low3[:,None]),-2.2,2.2));gl=lab==5;print('metal by generator',{int(a):round(float(back(px(MR).astype('f4'))[mat==a,0].mean()/255),2) for a in np.unique(mat)})
np.savez(D+'h.npz',v=v.astype('f4'),f=f,uv=uv,lab=lab[inv],mat=mat[inv].astype('i1'),pm=np.array([PM.get(t,np.array([.1,.1,.1])) for t in tags]),tagname=np.array(tags),wp=wp[inv].astype('f4'),wn=vn[inv].astype('f4'),rat=rat[inv].astype('f4'),tag=j[inv].astype('i1'),brass=np.zeros(len(v),bool))
COL=np.array([[200]*3,[60,60,160],[90,90,90],[0,160,255],[0,255,255],[0,0,0],[0,200,0],[255,80,0],[200,0,200],[40,120,200],[160,160,60],[0,80,80],[230,230,120]],'u1');CM=np.array([[40,70,130],[190,120,60],[200,200,200],[0,200,255],[90,90,90],[150,170,240],[255,255,255]],'u1');ims=[]
for pal_,val in ((COL,lab),(CM,mat)):
    for az in (0,180,90):
        a=np.radians(az);d=np.array([np.sin(a),-np.cos(a),0]);x=np.array([np.cos(a),np.sin(a),0]);U,Z=np.meshgrid(np.linspace(-.55,.55,400),np.linspace(1.68,-.03,622));o=U.ravel()[:,None]*x+Z.ravel()[:,None]*[0,0,1]+d*2;l,ri,ti=R.intersects_location(o,np.tile(-d,(len(o),1)),multiple_hits=False);im=np.full((len(o),3),128,'u1');im[ri]=(pal_[val[F[ti,0]]]*(.4+.6*np.abs((m.face_normals[ti]*d).sum(1)))[:,None]).astype('u1');ims.append(im.reshape(U.shape+(3,)))
cv2.imwrite(D+'lab.jpg',np.hstack(ims))
