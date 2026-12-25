# skirt.py look : replaces the torn parts of a generated skirt by clean modelled ones laid on the same shape.
# reads looks/<look>/hwA.npz (kept original), writes looks/<look>/hw.npz with new parts marked 'new' and their light meshes in lv, lf
import sys,os,shutil,numpy as np,trimesh,cv2
os.chdir('/tmp/cf')
from scipy.ndimage import maximum_filter,minimum_filter,gaussian_filter,map_coordinates
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
import helm;helm.LS=.0065;from helm import plate,bead,stud,loft,curve,line3,s01,D
LK=sys.argv[1];DD=f'looks/{LK}/';os.path.exists(DD+'hwA.npz') or shutil.copy(DD+'hw.npz',DD+'hwA.npz')
H=dict(np.load(DD+'hwA.npz'));v,f,lab,mat=H['v'].astype(float),H['f'],H['lab'].copy(),H['mat'].copy();N0=len(v);CY=.02
TH=np.degrees(np.arctan2(v[:,0],-(v[:,1]-CY)));AT=np.abs(TH);Zv=v[:,2];dele=np.zeros(N0,bool)
class Skirt:
    Z0,H=9.,1.
    def __init__(s,sm=(9,7),close=(31,31),fit=None,ex=None,labs=(1,),cx=0.,cy=CY,top=None,reach=.8,rmin=.03,zmax=1.2,zhi=1.16,open_=None):
        s.c=np.array([cx,cy]);s.top=top;F=f[np.isin(lab[f],labs).all(1)&(v[f][:,:,2].min(1)<zmax)&(np.abs(v[f][:,:,0].mean(1)-cx)<reach)];F=F if ex is None else F[~ex[F].any(1)];s.Z=np.arange(.20,zhi,.002);s.n=720;T=np.arange(s.n)*2*np.pi/s.n-np.pi;t,z=np.meshgrid(T,s.Z);d=np.stack([np.sin(t),-np.cos(t),0*t],-1).reshape(-1,3);o=np.c_[d[:,:2]*reach+s.c,z.ravel()];m=trimesh.Trimesh(v,F,process=False)
        l,ri,ti=RR(m).intersects_location(o,-d,multiple_hits=False);k=((m.face_normals[ti]*d[ri]).sum(1)>-.1)&(((l[:,:2]-s.c)*d[ri][:,:2]).sum(1)>0);r=np.zeros(len(o));r[ri[k]]=np.linalg.norm(l[k][:,:2]-s.c,axis=1);r=r.reshape(t.shape);w=(r>rmin).astype(float);W=lambda a,fn,*x,**q:fn(a,*x,mode=('nearest','wrap'),**q)
        a=r*w
        for g in (4,10,25,60): b=W(w,gaussian_filter,g);fl=W(r*w,gaussian_filter,g)/np.maximum(b,1e-6);a=np.where((a<=0)&(b>.05),fl,a)
        if close: a=W(W(a,maximum_filter,size=close),minimum_filter,size=close)
        if open_: a=np.minimum(a,W(W(W(a,gaussian_filter,(3,3)),minimum_filter,size=open_),maximum_filter,size=open_))
        a=W(a,gaussian_filter,sm)
        if fit: # below this height the hem is torn: carry the slope on
            z0,z1,z2=fit;i0,i1=[int((q-.2)/.002) for q in (z0,z1)];zz=s.Z[i0:i1];A=np.c_[zz,np.ones(len(zz))];c=np.linalg.lstsq(A,a[i0:i1],rcond=None)[0];c=gaussian_filter(c,(0,16),mode='wrap');e=s.Z[:,None]*c[0]+c[1];k=s01((s.Z-z2)/(z0+.03-z2))[:,None];a=a*k+e*(1-k)
        s.r=a;s.off=0.;s.disp=None
    def at(s,th,z,off=0.):
        th,z=np.broadcast_arrays(np.asarray(th,float),np.asarray(z,float));t=(th+np.pi)%(2*np.pi);r=map_coordinates(s.r,[np.atleast_1d((z-.20)/.002),np.atleast_1d(t/(2*np.pi)*s.n)],order=1,mode="grid-wrap").reshape(t.shape);o_=off+s.off;r=r+(o_ if s.top is None else np.where(o_>.001,.001+(o_-.001)*s01((s.top-z)/.06),o_))
        if s.disp is not None: r=r+s.disp(t-np.pi,z,r)
        return np.stack([s.c[0]+np.sin(t-np.pi)*r,s.c[1]-np.cos(t-np.pi)*r,z],-1)
def low_of(V,F,n,th=.0022):
    import fast_simplification as fs
    c=V.mean(0);x,g=((V-c)*1000).astype('f4'),F.astype('i4')
    for q in (1,2,3,3.6,4,4.4,4.8,5.2):
        if len(g)>n*1.05: x,g=fs.simplify(x,g,target_count=n,agg=q)
    x=x/1000.+c;g=g.astype('i8');fn=np.cross(x[g[:,1]]-x[g[:,0]],x[g[:,2]]-x[g[:,0]]);N=np.zeros_like(x);[np.add.at(N,g[:,i],fn) for i in range(3)];N/=np.linalg.norm(N,axis=1)[:,None]+1e-12
    e=np.r_[g[:,:2],g[:,1:],g[:,[2,0]]];es=set(map(tuple,e.tolist()));bd=np.array([q for q in es if (q[1],q[0]) not in es]).reshape(-1,2);k=len(x);print('  sheet',len(F),'->',len(g));return np.r_[x,x-N*th],np.r_[g,g[:,::-1]+k,np.c_[bd[:,1],bd[:,0],bd[:,0]+k],np.c_[bd[:,1],bd[:,0]+k,bd[:,1]+k]]
LAB={};EDGE={};CUR=[1];TINT={};TN={}
P=[]  # parts: v, f, mat, low, color source
def add(p,src=None): P.append((p[0],p[1],p[2],p[3],src or p[2]));LAB[id(p[0])]=CUR[0]
def sheet(S,polys,mat,off=0.,n=900,src=None,zr=(.22,1.155),holes=(),step=.0010): V,F,_=plate(S,polys,holes,off,mat,zr,step);P.append((V,F,mat,low_of(V,F,n),src or mat));LAB[id(V)]=CUR[0]
def trim(S,q,r,mat,off=0.,src=None,**k): add(bead(S,q,r,off,mat=mat,**k),src)
def nail(S,a,z,r,h,mat,off=0.,src=None): add(stud(S,np.radians(a),z,r,h,off,mat,(20,7)),src)
M=lambda q:q*[-1,1]
def cut(k,labs=(1,)): dele[k&np.isin(lab,labs)]=1
def dagger(S,th,z,L=.036,w=.0068,off=.0035,mat=2):
    zz=np.array([0,.10,.16,.42,.72,1.]);ww=np.array([.30,.34,.55,1.,.62,.04])*w;R=[]
    for a,b in zip(zz,ww):
        p=S.at(th,z-a*L,off);X=np.array([np.cos(th),np.sin(th),0]);Y=np.array([np.sin(th),-np.cos(th),0]);R.append([p-X*b,p+Y*b*.50,p+X*b,p-Y*b*.50])
    V,F,m,lo=loft(np.array(R),mat);add((V,F,m,loft(np.array(R),mat,2,True)));q=S.at(th,z+.0005,off);add(stud(S,th,z+.0015,.0026,.0022,off,mat,(14,6)))
def evenly(S,a0,a1,z,step): # angles at equal distances along a hem
    t=np.linspace(a0,a1,2000);p=S.at(t,np.full(2000,z) if np.isscalar(z) else z(t));L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];n=max(round(L[-1]/step),1);return np.interp((np.arange(n)+.5)/n*L[-1],L,t)
rs=np.random.RandomState(5)
def feather(S,th,ztip,L,W,o0,o1,tilt,mat=6,gold=0.):
    """one feather: root up, pointed tip down, raised quill, slanted barbs"""
    def grid(ns,nu,fine):
        s=np.linspace(0,1,ns)[:,None];u=np.linspace(-1,1,nu)[None];u=np.sin(u*np.pi/2) if fine and gold else u;w=W*(.50+.50*s01(s/.45))*np.maximum(1-np.clip((s-.50)/.50,0,1)**2.1,.02);x=w*u;y=L*(1-s)+.16*W*np.abs(u)**2*(s<.98)
        c=.0028*(1-u**2)+(o0+(o1-o0)*s**1.15);
        if fine: c=c+.0016*np.exp(-(x/.0013)**2)*(1-.6*s)+.00045*np.sin((y*1.0+np.abs(x)*1.25)*2*np.pi/.0072)*np.clip(np.abs(x)/.002,0,1);nt=sum(np.exp(-((s-a)/.02)**2)*np.clip((np.abs(u)-.45)/.55,0,1)*(np.sign(u)==sg) for a,sg in spl);y=y+nt*.005;x=x*(1-.10*nt)
        if fine and gold: g_=(np.abs(u)>.895)|(s>.985);TN['e']=(g_*np.ones_like(y)).astype(bool).ravel();c=np.where(g_,.0028*(1-u**2)+(o0+(o1-o0)*s**1.15)+.0008,c)
        zt=ztip+y;r=S.at(np.full_like(zt,th),zt)[...,:2]-[0,CY];r=np.hypot(r[...,0],r[...,1]);t=th+(x+tilt*(y-L))/r;p=S.at(t,zt,0.);d=np.stack([np.sin(t),-np.cos(t),0*t],-1);V=(p+d*c[...,None]).reshape(-1,3);x=x+0*y;G=np.exp(-(np.abs(np.abs(x)-.0019)/.0008)**2);bl=np.sin((y+np.abs(x)*1.25)*2*np.pi/.0072);tn=(.60+.40*s01(s/.62))*(1-.42*G*(1-.4*s))*(1-.13*(bl>.55)*(np.abs(x)>.003))*(1-.18*np.abs(u)**6);tn=np.where(np.abs(x)<.0011,1.12*(.75+.25*s),tn);TN[fine]=(tn*np.ones_like(y)).ravel();i=np.arange(ns*nu).reshape(ns,nu);q=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4);return V,np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]
    spl=[(rs.uniform(.45,.85),rs.choice([-1,1])) for _ in range(2)];V,F=grid(150,61 if gold else 45,True);lv,lf=grid(8,5,False);k=len(lv);n=np.array([np.sin(th),-np.cos(th),0]);fn=np.cross(lv[lf[0,1]]-lv[lf[0,0]],lv[lf[0,2]]-lv[lf[0,0]])@n
    if fn<0: F=F[:,::-1];lf=lf[:,::-1]
    P.append((V,F,mat,(np.r_[lv,lv-n*.0014],np.r_[lf,lf[:,::-1]+k]),mat));TINT[id(V)]=TN[True]
    if gold: EDGE[id(V)]=TN['e'];TINT[id(V)]=np.where(TN['e'],1.,TN[True])
class Ball:
    """a surface seen from an inner point: direction (turn, angle from the pole) to distance"""
    def __init__(s,c,pole,mask,x0=(0,-1.,0),sm=5):
        s.c=np.array(c,float);w=np.array(pole,float);w/=np.linalg.norm(w);x=np.array(x0,float);x-=w*(x@w);x/=np.linalg.norm(x);s.R=np.stack([x,np.cross(w,x),w]);s.n,s.m=720,360
        F=f[mask[f].all(1)];m=trimesh.Trimesh(v,F,process=False);az=np.arange(s.n)*2*np.pi/s.n-np.pi;ph=(np.arange(s.m)+.5)*np.pi/s.m;A,H_=np.meshgrid(az,ph);d=s.dir(A,H_).reshape(-1,3);o=s.c+d*.6;l,ri,ti=RR(m).intersects_location(o,-d,multiple_hits=False);r=np.zeros(len(o));r[ri]=((l-s.c)*d[ri]).sum(1);r=r.reshape(A.shape);g_=np.zeros(len(o),bool);g_[ri]=mat[F[ti,0]]==3;w_=(r>.02).astype(float);W=lambda a,fn,*x,**q:fn(a,*x,mode=('nearest','wrap'),**q)
        a=r*w_
        for g in (3,8,20,60): b=W(w_,gaussian_filter,g);a=np.where((a<=0)&(b>.05),W(r*w_,gaussian_filter,g)/np.maximum(b,1e-6),a)
        a=W(W(a,maximum_filter,size=(9,9)),minimum_filter,size=(9,9));s.r=np.maximum(W(a,gaussian_filter,sm),.02);q=W(g_.reshape(A.shape).astype(float),gaussian_filter,3);s.gold=q
    def dir(s,az,ph): return np.stack([np.sin(ph)*np.cos(az),np.sin(ph)*np.sin(az),np.cos(ph)],-1)@s.R
    def look(s,M,az,ph): return map_coordinates(M,[np.atleast_1d(ph/np.pi*s.m-.5),np.atleast_1d(((az+np.pi)%(2*np.pi))/(2*np.pi)*s.n)],order=1,mode='grid-wrap').reshape(np.shape(az))
    def at(s,az,ph,off=0.): az,ph=np.broadcast_arrays(np.asarray(az,float),np.asarray(ph,float));return s.c+s.dir(az,ph)*(s.look(s.r,az,ph)+off)[...,None]
    def back(s,p): d=(p-s.c)@s.R.T;r=np.linalg.norm(d,axis=1);return np.arctan2(d[:,1],d[:,0]),np.arccos(np.clip(d[:,2]/np.maximum(r,1e-9),-1,1)),r
def scale(S,az,ph,W,L,mat=3):
    def grid(ns,nu,fine):
        t=np.linspace(0,1,ns)[:,None];u=np.linspace(-1,1,nu)[None];w=W/2*np.sqrt(np.maximum(1-np.clip((t-.45)/.55,0,1)**2.4,.0009));x=w*u;y=L*(t-.75);c=-.0015+.0062*t+.0017*(1-u**2)
        if fine: e=np.minimum((w-np.abs(x)),(1-t)*L);c=c+.0011*np.exp(-((e-.0011)/.0008)**2)*(t>.2)-.0004*np.clip(1-np.abs(x)/.0009,0,1)*(t>.3)
        r=S.look(S.r,np.float64(az),np.float64(ph));P_=ph+y/r;A_=az+x/(r*np.sin(np.clip(P_,.12,3.)));x=x+0*y;q=S.at(A_+0*x,P_+0*x,c+0*x).reshape(-1,3);i=np.arange(ns*nu).reshape(ns,nu);k=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4);F=np.r_[k[:,[0,1,2]],k[:,[0,2,3]]];n=np.cross(q[F[:,1]]-q[F[:,0]],q[F[:,2]]-q[F[:,0]]).sum(0);F=F if n@S.dir(np.float64(az),np.float64(ph))>0 else F[:,::-1]
        if fine: tn=(.45+.55*s01(t/.55))*(1-.35*np.clip(1-e/.0006,0,1));TN[True]=(tn+0*x).ravel()
        return q,F
    V,F=grid(34,31,True);l=grid(5,5,False);P.append((V,F,mat,l,mat));LAB[id(V)]=CUR[0];TINT[id(V)]=TN[True]
def scales(S,mask,W=.021,L=.027,row=.0125,lim=(.15,2.6),rim=.0028):
    k=np.where(mask&(mat==3))[0];a,p,r=S.back(v[k]);g=S.look(S.gold,a,p);R=S.look(S.r,a,p);q=(g>.5)&(np.abs(r-R)<.02);v[k[q]]=S.at(a[q],p[q],np.where(r[q]<R[q]-.0035,-.0062,-.0022));n0=len(P);j=0;ph=lim[0]
    while ph<lim[1]:
        # rows follow the shape: the same step along the surface everywhere
        rr=np.median(S.look(S.r,np.linspace(-np.pi,np.pi,60),np.full(60,ph))[S.look(S.gold,np.linspace(-np.pi,np.pi,60),np.full(60,ph))>.5]) if (S.look(S.gold,np.linspace(-np.pi,np.pi,60),np.full(60,ph))>.5).any() else .15
        n=max(int(round(2*np.pi*rr*np.sin(ph)/(W*.90))),5)
        for i in range(n):
            az=-np.pi+(i+.5*(j%2)+.25)*2*np.pi/n;y=L*.22/rr
            if S.look(S.gold,np.float64(az),np.float64(ph))>.55 and S.look(S.gold,np.float64(az),np.float64(ph+y))>.45: scale(S,az,ph,W,L)
        ph+=row/rr;j+=1
    # clean gold rim along the edge of the gold part
    G=np.tile((S.gold>.5).astype('u1'),(1,3));G=cv2.morphologyEx(G,cv2.MORPH_CLOSE,np.ones((9,9),'u1'));G=cv2.morphologyEx(G,cv2.MORPH_OPEN,np.ones((11,11),'u1'));cs,_=cv2.findContours(G,cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE);print('scales',len(P)-n0,'edges',sorted([len(c) for c in cs])[-6:]);return cs
KEY={0:'leather',1:'cloth',2:'steel',3:'gold',4:'mail',6:'white'}
def finish(srcs=None):
    """old faces out, new parts in, colors from a typical sound spot of the same material"""
    srcs=srcs or {};from pntL import L_;T=cv2.cvtColor(cv2.imread(DD+'color.jpg'),cv2.COLOR_BGR2RGB);h,w=T.shape[:2];q=H['uv'];tx=L_[T[(q[:,1]*h).astype(int).clip(0,h-1),(q[:,0]*w).astype(int).clip(0,w-1)]];tb=cv2.GaussianBlur(T,(0,0),6);tx2=L_[tb[(q[:,1]*h).astype(int).clip(0,h-1),(q[:,0]*w).astype(int).clip(0,w-1)]];col=tx*np.clip(H['rat'],.05,9)
    def pick(s):
        k=srcs.get(s);k=k if k is not None else (mat==s)&(lab==1)&~dele
        if k.sum()<50: k=(mat==s)&(np.isin(lab,(1,3,4)))
        if k.sum()<50: k=(lab==1)&~dele
        i=np.where(k)[0];md=np.median(col[i],0);e=np.abs(np.log((col[i]+.003)/(md+.003))).sum(1)+3*np.abs(np.log((tx2[i]+.003)/(tx[i]+.003))).sum(1);return i[e.argmin()]
    F=f[~dele[f].any(1)];o=N0;app={k:[] for k in H if k!='f' and len(H[k])==N0};FF=[F];new=[];lv=[];lf=[];lo=0
    for V,G,m,l,s in P:
        i=pick(s) if s not in pick.__dict__ else pick.__dict__[s];pick.__dict__[s]=i;n=len(V)
        for k in app: app[k].append(np.repeat(H[k][i:i+1],n,0))
        app['v'][-1]=V;app['rat'][-1]=app['rat'][-1]*TINT[id(V)][:,None] if id(V) in TINT else app['rat'][-1];app['lab'][-1]=np.full(n,LAB.get(id(V),1));app['mat'][-1]=np.full(n,m)
        if id(V) in EDGE:
            e=EDGE[id(V)];j=pick.__dict__.setdefault('gold_i',pick(3))
            for k in app:
                if k not in ('v','lab'): app[k][-1]=np.array(app[k][-1]);app[k][-1][e]=H[k][j]
            app['mat'][-1][e]=3
        app['wp'][-1]=np.zeros(n);app['brass'][-1]=np.zeros(n,bool);FF.append(np.asarray(G)+o);o+=n;lv.append(l[0]);lf.append(np.asarray(l[1])+lo);lo+=len(l[0]);new.append(app['lab'][-1])
    Q=dict(H);Q['v'],Q['lab'],Q['mat']=v,lab,mat
    for k in app: Q[k]=np.concatenate([Q[k]]+app[k]).astype(H[k].dtype)
    Q['f']=np.concatenate(FF).astype(H['f'].dtype);Q['new']=np.r_[np.zeros(N0,int),np.ones(o-N0,int)];ll=np.concatenate([np.full(len(x[0]),y[0]) for x,y in zip([p[3] for p in P],new)])
    Q['lv'],Q['lf'],Q['ll']=np.concatenate(lv),np.concatenate(lf),ll;np.savez(DD+'hw.npz',**Q);print(LK,'removed',int(dele.sum()),'new',o-N0,'light triangles',len(Q['lf']))
def strays(S,z0): # bits of the old coat that were sorted to the trousers
    k=(lab==10)&(Zv>z0)&(Zv<1.1);i=np.where(k)[0];p=S.at(np.radians(TH[i]),Zv[i]);out=np.hypot(v[i,0],v[i,1]-CY)>np.hypot(p[:,0],p[:,1]-CY)-.012;dele[i[out]]=1;print('strays',int(out.sum()),'of',len(i))
def l3_scout():
    cut((AT>85)&(Zv<1.098));cut((Zv<.856)&(AT>66));cut((Zv<.835)&(AT>50));S=Skirt(sm=(14,14),close=None,fit=(.90,1.0,.88),top=1.10);S.off=.002
    h=D((78,1.106),(180,1.106),(180,.990),(178.2,.985),(173.5,.846),(150,.8465),(120,.851),(78,.860));q=np.r_[h[:4],curve(h[4:])]
    sheet(S,[q,M(q)],0,n=1500)
    e=curve(h[3:],sharp=(1,))
    for s in (1,-1):
        E=e*[s,1];trim(S,E[:-6],.0021,0);hem=curve(h[4:]);trim(S,(hem+[0,.0125])[8:]*[s,1],.0008,0,twist=.0045)
        trim(S,D((136,1.10),(137,.95),(139,.852))*[s,1],.0016,0);trim(S,D((133.6,1.10),(134.6,.95),(136.6,.866))*[s,1],.0007,0,twist=.0045);trim(S,D((81.5,1.10),(81.5,.95),(81.5,.866))*[s,1],.0022,0)
        for a in evenly(S,np.radians(87),np.radians(170),.862,.030): z=np.interp(np.degrees(a),[90,120,150,175],[.8620,.851,.8465,.846]);nail(S,s*np.degrees(a),z+.021,.0036,.0024,2)
    finish({2:np.isin(mat,(2,))})
def l4b_white():
    edge=np.interp(Zv,[.25,.28,.50,.66,.80,1.0],[90,88,68,54,42,30]);pan=np.interp(AT,[33,60,78,90,104,116,124,131],[1.,.905,.825,.80,.82,.87,.93,1.05]);hi=TH>0;pan=np.where(hi,np.interp(TH,[36,60,75,84,100,112,117.5,118],[.99,.90,.82,.80,.83,.90,.97,1.2]),np.interp(-TH,[36,60,80,94,110,125,131,131.5],[.99,.91,.83,.80,.82,.88,.95,1.2]))
    from scipy.interpolate import PchipInterpolator as PI;eR=PI([.0,.27,.42,.55,.70,.85,1.0,1.3],[104,91,76,62,48,37,30,28]);eL=eR;edge=np.where(hi,eR(Zv),eL(Zv));cut((Zv<1.114)&(AT>126)|(Zv<.93)&(AT>edge-3.5)&(Zv<pan-.004));g=(mat==3)&(lab==1)&(AT>58)&(Zv>.78);mat[g]=6
    S=Skirt(sm=(12,10),close=(21,81),fit=(.60,.92,.52),top=1.12)
    for s_,e_ in ((1,eR),(-1,eL)):
        zz=np.linspace(.985,.262,60);aa=e_(zz);from_=aa+np.interp(zz,[.262,.34,.5,.985],[0,9,17,15]);pol=np.radians(np.r_[aa,from_[::-1]])*s_;pol=np.c_[pol,np.r_[zz,zz[::-1]]];sheet(S,[pol],6,.0075,500);trim(S,np.c_[np.radians(aa)*s_,zz],.0032,3,.0078)
    rows=[(.915,.125,.046),(.835,.150,.052),(.745,.165,.056),(.650,.175,.060),(.555,.185,.062),(.460,.195,.064),(.365,.205,.066),(.275,.215,.068)]
    for j,(z,L,W) in enumerate(rows):
        a0=np.radians((eR(z+L*.45) if z<.9 else 112)+8);A=evenly(S,a0,2*np.pi-a0,z+L*.4,W*.82);A=A+(j%2)*(A[1]-A[0])*.5
        for i,a in enumerate(A[:-1] if j%2 else A): dn=.008 if j<3 and abs(np.degrees(a)-180)>50 else 0.;feather(S,a,z+rs.uniform(-.018,.014)+(.035*(1-np.abs((a-np.pi)/(np.pi-a0)))*-1 if j>5 else 0),L*rs.uniform(.98,1.16),W*.5*rs.uniform(1.08,1.30),-.0050+(i%2)*.0016-dn,.0070+(i%2)*.0026+rs.uniform(-.001,.001)-dn,rs.uniform(-.05,.05),gold=.0021)
    lap=curve(D((122,1.125),(137,.985),(152,.915),(167,.855),(180,.800)));q=np.r_[lap,((lap*[-1,1]+[2*np.pi,0])[::-1])[1:]]
    pol=np.r_[lap,[[np.pi,1.125]]];sheet(S,[pol,M(pol)],6,.0125,1100);trim(S,q,.0026,3,.0125);lp2=curve(D((136,1.122),(148,.995),(160,.93),(171,.885),(180,.850)));trim(S,np.r_[lp2,((lp2*[-1,1]+[2*np.pi,0])[::-1])[1:]],.0013,3,.0125)
    R=Skirt(sm=(2,2),close=(5,5))
    for q,tl in ((D((34,.992),(50,.945),(68,.86),(84,.80),(100,.825),(112,.89),(118,.96),(119,1.052)),((95,1.016),(68,1.030),(48,1.000))),(D((-34,.992),(-52,.945),(-73,.86),(-92,.80),(-108,.82),(-122,.88),(-130,.95),(-131,1.052)),((-105,1.014),(-72,1.030),(-50,1.000)))): c=curve(q);PP=np.r_[c,np.radians(np.array(tl)) *[1,0]+np.array(tl)*[0,1]];sheet(S,[PP],6,.0085,700);trim(S,c,.0034,3,.0090)
    for q in (D((119,1.050),(95,1.016),(68,1.030),(48,1.000),(35,.992)),D((-131,1.050),(-105,1.014),(-72,1.030),(-50,1.000),(-35,.992))): trim(S,curve(q),.0026,3,.0088)
    B=Skirt(sm=(14,12),close=None,zmax=1.45,zhi=1.46,reach=.30,open_=(9,171));k=(lab==1)&(Zv>1.115)&(Zv<1.425)&(AT>94)&(mat!=0);i=np.where(k)[0];p=B.at(np.radians(TH[i]),Zv[i]);dr=np.hypot(v[i,0],v[i,1]-CY)-np.hypot(p[:,0],p[:,1]-CY);w=(s01((dr-.002)/.003)*s01((1.425-Zv[i])/.02)*s01((AT[i]-94)/6))[:,None];v[i]=v[i]*(1-w)+B.at(np.radians(TH[i]),Zv[i],-.001)*w;z_=(lab==3)&(Zv<1.425)&(np.abs(v[:,0])<.185)&(v[:,1]>.02);z_|=(lab==1)&(Zv>1.115)&(Zv<1.42)&(np.abs(v[:,0])>.165)&(v[:,1]>.02);pu=np.zeros(N0,bool);pu[i]=(w[:,0]>.3);dele[z_|pu]=1;print('back flaps',pu.sum(),z_.sum())
    B=Skirt(sm=(12,12),close=None,zmax=1.45,zhi=1.46,reach=.30,ex=dele)
    dele[(lab==1)&(Zv>1.20)&(Zv<1.408)&(AT>95)&(AT<np.where(TH<0,167,157))]=1
    for s_,m_ in ((1,162),(-1,173)): sheet(B,[np.radians(np.array([[82,0],[m_,0],[m_,0],[84,0]])*s_)+np.array([[0,1.185],[0,1.185],[0,1.415],[0,1.415]])],6,-.0012,420,zr=(1.12,1.43))
    for a,z,L,W,o in ((119,1.215,.215,.044,.003),(131,1.180,.255,.050,.006),(144,1.140,.303,.058,.009)):
        for s_ in (1,-1): feather(B,np.radians(a)*s_,z,L,W*.5,o-.004,o+.003,.10*s_,gold=.0024)
    finish({6:(mat==6)&(lab==1)&(Zv>.85)&(AT<60)&~dele})
def m2b_black():
    fl=(TH>-41)&(TH<29.5);cut((Zv<.955)&~(fl&(Zv>.862)&(mat==4)));cut((Zv<1.095)&(AT>52));S=Skirt(sm=(14,14),close=None,fit=(.86,1.0,.83),top=1.10);strays(S,.70);B=.803
    hz=lambda t:B+.004*np.cos(2*t)
    sl=D((-46,.962),(-39.5,.885),(-39,.862));front=np.r_[D((-40.5,.905),(-39,B)),curve(D((-39,B),(-6,B-.004),(27,B))),D((29,.905))];sheet(S,[front],4,.0016,700)
    bk=lambda s:np.r_[D((s*50,1.103),(s*47,.945),(s*55,.86),(s*61,B)),D((s*100,B),(s*140,B-.004),(s*180,B-.006)),D((s*180,1.103))];sheet(S,[bk(1),bk(-1)],4,.0016,2600)
    for s in (1,-1):
        c=curve(D((41,.975),(45,.90),(50,.82),(57,.750),(70,.700),(95,.662),(128,.618),(163,.608)));vt=curve(D((163,.608),(165,.70),(169,.80)));pol=np.r_[c,vt[1:],D((169,.96))]*[s,1];sheet(S,[pol],1,-.0035,1300);trim(S,np.r_[c,vt[1:]]*[s,1],.0026,0,-.0035)
    sheet(S,[D((-78,.803),(78,.803),(70,.985),(-70,.985))],1,-.011,500)
    for a in evenly(S,np.radians(-38),np.radians(26),B-.004,.0225): dagger(S,a,B-.002)
    for a in evenly(S,np.radians(62),np.radians(298),B-.004,.0235): dagger(S,a,np.interp(abs((np.degrees(a)+180)%360-180),[60,100,140,180],[B,B,B-.004,B-.006])+.001)
    finish({1:(mat==1)&(lab==1)&(AT>110)&(Zv<.75),2:(mat==2)&np.isin(lab,(1,3,4))&(Zv>.9)})
def quilt(S,L=.046,h=.0030,z0=.70):
    def d(t,z,r):
        x=t*.20;a=np.abs(np.sin((x+z*.95)*np.pi/L));b=np.abs(np.sin((x-z*.95)*np.pi/L));return h*(np.minimum(a,b)**.55-.75)*s01((z-z0-.004)/.010)
    S.disp=d
def m3b_plain():
    cut(Zv<1.088);S=Skirt(sm=(16,16),close=None,fit=(.76,.95,.72),ex=(mat==0),top=1.098);strays(S,.60)
    G=Skirt.__new__(Skirt);G.__dict__.update(S.__dict__);quilt(G)
    o=D((0,1.10),(180,1.10),(180,.692),(120,.692),(0,.697));sheet(G,[o,M(o)],1,.0005,4200,step=.0009);tr=curve(D((0,.697),(120,.692),(180,.692)))
    for s in (1,-1): trim(G,tr*[s,1],.0022,1,.001)
    L=Skirt.__new__(Skirt);L.__dict__.update(S.__dict__);L.disp=lambda t,z,r:-.006+(.0045*np.sin(t*17+.8*np.sin(t*3))+.0025*np.sin(t*29+1))*s01((.700-z)/.09)
    h=D((2,.715),(180,.715),(180,.576),(90,.579),(6,.583));sheet(L,[h,M(h)],1,-.002,2000,src='linen')
    for s in (1,-1): trim(L,np.r_[curve(h[2:]),D((2.2,.712))]*[s,1],.0013,1,-.002,src='linen')
    m=np.r_[curve(D((-33,1.10),(-36,1.0),(-41.5,.90),(-46.5,.700))),curve(D((-46.5,.700),(-5,.697),(36,.700)))[1:],curve(D((36,.700),(30,.90),(27.5,1.0),(27,1.10)))[1:]];sheet(S,[m],4,.0050,1500)
    sheet(S,[D((36,1.10),(77,1.10),(78,.847),(40,.847)),D((-45,1.10),(-82,1.10),(-83.5,.847),(-52,.845))],4,.0050,900)
    # quilted sleeves: the padding is pressed into the shape itself
    import pntL;k=(lab==2)&(mat==1);p=v[k];s=np.sign(p[:,0]);A=np.abs(p[:,[0]])*[1,0,0]+p*[0,1,1];EL,UA,fd,ud=pntL.EL,pntL.UA,pntL.fd,pntL.ud;t=(A-EL)@fd;isf=t>0;o_=np.where(isf[:,None],EL,UA);d_=np.where(isf[:,None],fd,ud);al=((A-o_)*d_).sum(1);r=A-o_-al[:,None]*d_;up=np.cross(d_,[0,1.,0]);up/=np.linalg.norm(up,axis=1)[:,None];an=np.arctan2(r@np.array([0,1.,0]),(r*up).sum(1));al=al+isf*np.linalg.norm(EL-UA);n_=8;x=an/(2*np.pi)*n_;y=al/.046;a=np.abs(np.sin(np.pi*(x+y)));b=np.abs(np.sin(np.pi*(x-y)));hh=.0038*(np.minimum(a,b)**.55-.62)
    Fk=f[k[f].all(1)];fn=np.cross(v[Fk[:,1]]-v[Fk[:,0]],v[Fk[:,2]]-v[Fk[:,0]]);R_=r/(np.linalg.norm(r,axis=1)[:,None]+1e-9);wr=np.linalg.norm(r,axis=1);R3=R_*np.stack([s,s*0+1,s*0+1],1);v[k]=p+R3*(hh*s01((wr-.030)/.01))[:,None]
    c=(mat==1)&(lab==1)&(AT>100)&(Zv>.8);finish({1:c,'linen':(mat==1)&(lab==1)&(Zv<.68)})
def boottops(zb,r=.0032):
    """cut the torn top of the boots along a level line, give it a gold rim, take out torn trouser bits (the hose underneath shows instead)"""
    dele[(lab==1)&(Zv<.675)&(np.abs(v[:,0])<.25)&((mat==1)&~((v[:,1]<-.172)|(np.abs(v[:,0])<.045))|(v[:,1]>-.055))]=1;CUR[0]=11
    for s in (1,-1):
        k=(np.sign(v[:,0])==s)&(lab==11)&(Zv>.46);c=(v[k].min(0)+v[k].max(0))/2;G=Skirt(sm=(5,12),close=(9,81),labs=(11,),cx=c[0],cy=c[1],reach=.12,rmin=.02,zmax=.8)
        dele[(np.sign(v[:,0])==s)&(lab==11)&(Zv>zb)]=1;a=np.linspace(-np.pi,np.pi,181)[:-1];trim(G,np.c_[a,0*a+zb],r,3,.0008,closed=True)
    CUR[0]=1
def bracer():
    """plain white cuff with a ridge and two gold rims, modelled round the axis of the forearm (made on one side, mirrored later)"""
    global v,Zv
    k=(lab==4)&(v[:,0]>0);q=v[k&(mat==6)];c=q.mean(0);d=np.linalg.svd(q-c,full_matrices=False)[2][0];d*=np.sign(d[2]);X=np.array([1.,0,0]);X-=d*(X@d);X/=np.linalg.norm(X);R=np.stack([X,np.cross(d,X),d]);v0,Z0_,n0=v,Zv,len(P)
    v=(v-c)@R.T+[0,CY,.6];Zv=v[:,2];ex=~k|(mat!=6);G=Skirt(sm=(10,16),close=None,labs=(4,),reach=.10,rmin=.022,zmax=.8,ex=ex);G.r=np.clip(G.r,.026,.056);G.r=gaussian_filter(np.where(np.abs(G.Z[:,None]-.6)>.082,G.r[np.clip(np.searchsorted(G.Z,np.clip(G.Z,.518,.682)),0,len(G.Z)-1)],G.r),(12,10),mode=('nearest','wrap'))
    G.disp=lambda t,z,r:.0015+.008*s01((z-.655)/.05)+.003*s01((.535-z)/.03)+.0022*np.maximum(1-np.abs(((t-RD+np.pi)%(2*np.pi))-np.pi)/.55,0)
    out=np.array([1.,0,0])+np.array([0,-.6,.2]);w=R@out;RD=np.arctan2(w[0],-w[1]);CUR[0]=4;v,Zv=v0,Z0_;dele[lab==4]=1
    sheet(G,[D((-180,.706),(180,.706),(180,.506),(-180,.506))],6,0.,2600,zr=(.49,.72),step=.0008);a=np.linspace(-np.pi,np.pi,121)[:-1]
    for z_,r_ in ((.704,.0040),(.508,.0036)): trim(G,np.c_[a,0*a+z_],r_,3,.0004,closed=True)
    for z_ in (.692,.521): trim(G,np.c_[a,0*a+z_],.0013,3,.0004,closed=True)
    for p in P[n0:]:
        for A in (p[0],p[3][0]): A[:]=(np.asarray(A)-[0,CY,.6])@R+c
    CUR[0]=1
def gold_scales():
    from pntL import UA,EL
    up=(lab==1)&(Zv>1.24);col=(lab==1)&(Zv>1.482)&(np.hypot(v[:,0],v[:,1])<.095);S=Ball((0,-.012,1.27),(0,.10,1),up&~col)
    def rims(S,cs,r,mn=150):
        for c in cs:
            if len(c)<mn or (S.c[2]<1.3 and (S.at((c[:,0,0]/S.n*2-1)*np.pi,(c[:,0,1]+.5)*np.pi/S.m)[:,2].mean()<1.32)): continue
            c=c[:,0,:].astype(float)
            if c[:,0].min()<=S.n*.98 and c[:,0].max()>=S.n*2.02:                 # a band all the way round: keep one turn of its outer edge
                c=np.roll(c,-c[:,0].argmin(),0);k=c[:,0].argmax();e=max((c[:k+1],c[k:][::-1]),key=lambda q:q[:,1].mean())
                i=np.where(e[:,0]<=S.n)[0].max();j=i+np.where(e[i:,0]>=2*S.n)[0].min();e=e[i:j];d=np.r_[e-[S.n,0],e,e+[S.n,0]]
                e=np.stack([gaussian_filter(d[:,q],9) for q in (0,1)],1)[len(e):2*len(e)][::3];trim(S,np.c_[e[:,0]/S.n*2*np.pi-np.pi,(e[:,1]+.5)*np.pi/S.m],r,3,.0025,closed=True);continue
            if c[:,0].mean()<S.n or c[:,0].mean()>=S.n*2: continue
            if (c[:,0].max()-c[:,0].min())>S.n*1.2: continue
            c=np.stack([gaussian_filter(c[:,i],9,mode='wrap') for i in (0,1)],1)[::3];trim(S,np.c_[c[:,0]/S.n*2*np.pi-np.pi,(c[:,1]+.5)*np.pi/S.m],r,3,.0025,closed=True)
    rims(S,scales(S,up&~col,lim=(.16,1.75)),.0030)
    CUR[0]=3;c=UA*[1,1,1];m=(lab==3)&(v[:,0]>0);T=Ball(c+np.array([-.012,0,-.035]),(-.62,0,.80),m,x0=(0,-1,0));scales(T,m,W=.024,L=.030,row=.0145,lim=(.12,2.7));g=T.gold>.5;last=np.where(g.any(0),T.m-1-g[::-1].argmax(0),0).astype(float)
    from scipy.ndimage import median_filter,gaussian_filter1d
    last=gaussian_filter1d(median_filter(last,41,mode='wrap'),7,mode='wrap');az=np.arange(T.n)*2*np.pi/T.n-np.pi;trim(T,np.c_[az,(last+.5)*np.pi/T.m],.0034,3,.0020,closed=True);CUR[0]=1
def m4_gold():
    sash=(mat==1)&(AT<32)&(Zv>.60);tab=(mat==3)&(TH>7)&(TH<25)&(Zv>.78)&(Zv<.86);belt=Zv>1.122
    cut(np.isin(mat,(3,4))&~tab&~belt&(Zv>.50));cut((mat==1)&~sash&~belt&(Zv>.60));S=Skirt(sm=(16,16),close=(21,141),ex=(mat==1)|(mat==3)|(mat==6),fit=(.68,.92,.65),top=1.13)
    n=22;t=np.linspace(0,2*np.pi,2*n+1);zz=np.where(np.arange(2*n+1)%2==0,.553,.607)-.018*np.cos(t)*0;zz=zz-np.where(np.arange(2*n+1)%2==0,.018*(1+np.cos(t))/2,0);t=np.where(t>np.pi+1e-6,t-2*np.pi,t);hem=np.c_[t,zz];i=n
    ev=evenly(S,0,2*np.pi,.60,.0005);full=np.c_[np.interp(np.linspace(0,1,2*n+1),np.linspace(0,1,len(ev)),ev),zz];full[0,0]=0;full[n,0]=np.pi;full[-1,0]=2*np.pi;hp=full[:n+1];hm=np.c_[full[n:,0]-2*np.pi,full[n:,1]]
    sheet(S,[np.r_[hp,D((180,1.135),(0,1.135))],np.r_[hm,D((0,1.135),(-180,1.135))]],4,.0005,3400)
    fine=lambda q:np.concatenate([q[j]+(q[j+1]-q[j])*np.linspace(0,1,12,endpoint=False)[:,None] for j in range(len(q)-1)])
    c=fine(full);trim(S,c,.0033,3,.0015,closed=True);up=fine(np.c_[full[:,0],np.where(np.arange(2*n+1)%2==0,zz+.030,zz+.021)]);trim(S,up,.0015,3,.0010,closed=True)
    for q in (D((21,1.13),(26,1.0),(33,.90),(40,.80),(52,.72),(74,.665)),D((-24,1.13),(-33,1.0),(-40,.92),(-50,.82),(-62,.74),(-82,.675))): e=curve(q);trim(S,e,.0036,3,.0010);trim(S,e+[np.radians(4.0)*np.sign(e[-1,0]),0],.0014,3,.0008,twist=.007)
    for q in (D((63,1.13),(70,1.03),(74,.95),(75.5,.85),(77,.70)),D((-62,1.13),(-72,1.03),(-77,.95),(-79,.85),(-82,.70))): trim(S,curve(q),.0026,3,.0010)
    mat[(lab==2)&(mat==3)&(v[:,0]<-.28)]=4;boottops(.519);bracer();gold_scales()
    finish({3:(mat==3)&np.isin(lab,(1,3,4))&(Zv>.9)})
def m1c_hauberk():
    top=np.where((TH>30)&(TH<72),1.028,1.114);side=(TH>33.5)|(TH<-32.5);cut(side&(mat!=4)&(Zv<top)&(Zv>.772));S=Skirt(sm=(14,14),close=(21,101),fit=(.84,.98,.81),top=1.12);mat[(mat==2)&(lab==1)&(Zv<.81)]=4
    hr=D((32,.811),(60,.808),(90,.803),(130,.797),(180,.790));hl=D((-30.5,.811),(-60,.810),(-90,.808),(-130,.798),(-180,.790));a,b=curve(hr),curve(hl)
    sheet(S,[np.r_[a,D((180,1.122),(74,1.122),(70,1.034),(32,1.034))],np.r_[b,D((-180,1.122),(-29,1.122))]],1,.0035,2600)
    for c in (a,b):
        band=np.r_[c,(c+[0,.0085])[::-1]];sheet(S,[band],3,.0052,500);trim(S,c+[0,.0088],.0011,3,.0050);trim(S,c+[0,.034],.0010,1,.0035);trim(S,c+[0,.0375],.0010,1,.0035)
    for a_ in (37,46,-36,-45,150,165,180,195,210,120,-120): nail(S,a_,np.interp(abs((a_+180)%360-180),[30,90,130,180],[.811,.805,.7975,.790])+.021,.0034,.0024,3,.0035)
    U=Skirt(sm=(12,14),close=(21,101));cut(Zv<.80);strays(U,.67);lo=curve(D((0,.643),(45,.655),(90,.662),(180,.654)))
    for s in (1,-1): sheet(U,[np.r_[lo,(lo+[0,.033])[::-1]]*[s,1]],3,.0032,700)
    sheet(U,[D((0,.650),(180,.659),(180,.86),(0,.86)),D((0,.650),(-180,.659),(-180,.86),(0,.86))],4,-.0030,1500)
    rg=np.r_[lo,(lo*[-1,1]+[2*np.pi,0])[::-1][1:-1]];trim(U,rg,.0016,3,.003,closed=True);trim(U,rg+[0,.033],.0016,3,.003,closed=True)
    for a_ in np.arange(0,360,15): nail(U,a_+7.5,np.interp(abs((a_+187.5)%360-180),[0,45,90,180],[.643,.655,.662,.654])+.0165,.0045,.0034,3,.0030)
    for s in (1,-1): trim(U,D((s*80,.690),(s*80,.80)),.0036,3,.002)
    knees()
    finish({0:(lab==11)&(mat==0)&(Zv<.40)})
def knees():
    CUR[0]=10
    for s in (1,-1):
        k=(np.sign(v[:,0])==s)&np.isin(lab,(10,11))&(Zv>.41)&(Zv<.60);c=(v[k].min(0)+v[k].max(0))/2;st=k&(mat==2);print('knee',s,c.round(3),np.bincount(lab[st]),Zv[st].min() if st.any() else 0)
        G=Skirt(sm=(7,20),close=(41,121),labs=(10,11),cx=c[0],cy=c[1],reach=.11,rmin=.02,zmax=.8);sh=G.at(np.radians(np.arange(0,360,30)),np.full(12,.50));dele[k&(mat==2)&(Zv>.40)&(Zv<.62)]=1;mat[k&(mat==2)]=0;dele[(np.sign(v[:,0])==s)&(lab==10)&(Zv>.40)&(Zv<.592)]=1
        T=Skirt.__new__(Skirt);T.__dict__.update(G.__dict__);T.disp=lambda t,z,r:-.0045*s01((.452-z)/.022);ring=D((-180,.600),(180,.600),(180,.416),(-180,.416));sheet(T,[ring],4,.0002,900,zr=(.40,.64),step=.0009)
        K=Skirt.__new__(Skirt);K.__dict__.update(G.__dict__);a0=np.radians(-4*s)
        def dome(t,z,r,a0=a0): x=(((t-a0+np.pi)%(2*np.pi))-np.pi)*.062;y=z-.508;q=np.clip(np.abs(x)/.066+np.abs(y)/.060,0,1);return .013*(1-q**1.6)+.0035*np.maximum(1-np.abs(x)/.03,0)*(1-q)
        K.disp=dome;q=np.degrees(a0)+np.array([0,60*s,6*s,-60*s]);P4=np.c_[np.radians(q),[.571,.506,.444,.522]];cor=[]
        for i in range(4): cor+=[P4[i]+(P4[(i+1)%4]-P4[i])*u+np.array([0,0]) for u in np.linspace(0,1,14,endpoint=False)]
        cor=np.array(cor);sheet(K,[cor],2,.0040,500,zr=(.40,.64),step=.0008);trim(K,cor,.0030,2,.0040,closed=True)
    CUR[0]=1
if __name__=='__main__': globals()[LK]()
