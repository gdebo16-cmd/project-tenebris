# helm.py : the four helmets as clean plates, traced from their approved pictures. Writes looks/<name>/hh.npz for gH.py
import sys,os,numpy as np,cv2
from scipy.ndimage import map_coordinates,gaussian_filter1d,distance_transform_edt as edt
from scipy.interpolate import PchipInterpolator as PI
os.chdir('/tmp/cf')
LS=.0030;PX=2700.;YAW=np.radians(22);EYE=1.665
s01=lambda x:(lambda t:t*t*(3-2*t))(np.clip(x,0,1))
class Surf:
    """one smooth sheet around the head: section by height (half width, front, back), dome above Z0, crease in front"""
    def __init__(s,rows,Z0=1.715,H=.088,crease=None,p=2.15,off=0.):
        r=np.array(sorted(rows));s.Z0,s.H,s.p,s.off=Z0,H,p,off;s.a,s.f,s.b=[PI(r[:,0],r[:,i]) for i in (1,2,3)];s.lo,s.hi=r[0,0],r[-1,0];s.cr=crease or (lambda z:0*z)
    def at(s,th,z,off=0.):
        th,z=np.broadcast_arrays(np.asarray(th,float),np.asarray(z,float));th=(th+np.pi)%(2*np.pi)-np.pi;zz=np.clip(z,s.lo,s.Z0);ph=np.clip((z-s.Z0)/s.H,0,1);k=np.sqrt(np.maximum(1-ph**2.05,0));a,f,b=s.a(zz),s.f(zz),s.b(zz);cy=-.022+0*a;S,C=np.sin(th),-np.cos(th);d=np.where(C<0,-(f-cy),b-cy)
        r=(np.abs(S/a)**s.p+np.abs(C/d)**s.p)**(-1/s.p);r=r*k+s.cr(z)*np.maximum(1-np.abs(th)/.55,0)**1.6*np.where(z>s.Z0,k,1);r=r+(s.off+off)*np.where(z>s.Z0,k,1)
        return np.stack([S*r,cy+C*r,z+(s.off+off)*np.where(z>s.Z0,ph**2,0)],-1)
    def pic(s,u,y,px0,eye):
        """picture pixels to (angle, height): the visible left half, seen 22 degrees from the side"""
        z=EYE+(eye-np.asarray(y,float))/PX;t=np.linspace(-.25,2.1,1200);o=[]
        for ui,zi in zip(np.atleast_1d(u),z):
            p=s.at(t,np.full(1200,zi));q0=s.at(0.,zi);U=-(p[:,0]*np.cos(YAW)+(p[:,1]+.14)*np.sin(YAW));k=np.argmax(-U);w=(ui-px0)/PX;m=np.arange(k+1);o.append(np.interp(-w,-U[:k+1],t[:k+1]))
        return np.c_[np.array(o),z]
def curve(p,n=None,step=.0012,closed=False,sharp=()):
    """smooth line through points; 'sharp' points stay corners"""
    p=np.asarray(p,float);cut=[0]+sorted(i for i in sharp if 0<i<len(p)-1)+[len(p)-1];o=[]
    for a,b in zip(cut[:-1],cut[1:]):
        q=p[a:b+1];d=np.r_[0,np.cumsum(np.sqrt(np.linalg.norm(np.diff(q*[.11,1],axis=0),axis=1))+1e-6)];t=np.linspace(0,d[-1],60)
        o.append(np.stack([PI(d,q[:,i])(t) for i in range(2)],1) if len(q)>2 else q[0]+(q[1]-q[0])*np.linspace(0,1,60)[:,None])
    return np.concatenate([x if i==0 else x[1:] for i,x in enumerate(o)])
sym=lambda h:np.r_[h,(h*[-1,1])[::-1]]     # half outline from the front middle, back to the front middle
ringc=lambda h:np.r_[h[:-1],(h*[-1,1]+[2*np.pi,0])[::-1][:-1]]   # closed line round the head
RS=.00025
def plate(S,polys,holes=(),off=0.,mat=2,zr=(1.45,1.83),step=.0011,edge=0.,ew=.004):
    """the part of a sheet inside an outline (angle, height); polys None = whole ring"""
    nt=int(2*np.pi*.11/step);TH=np.linspace(-np.pi,np.pi,nt+1);z1=min(zr[1],S.Z0+S.H);lo=np.arange(zr[0],min(S.Z0,z1),step);ph=np.arange(0,np.arcsin(np.clip((z1-S.Z0)/S.H,0,1))+1e-9,step/.1) if z1>S.Z0 else np.zeros(0);Z=np.r_[lo,S.Z0+S.H*np.sin(ph)] if len(ph) else lo
    if z1>=S.Z0+S.H-1e-9: Z=np.r_[Z[Z<S.Z0+S.H*.99995],S.Z0+S.H*.99995]
    t,z=np.meshgrid(TH,Z);W=int(2*np.pi*.11/RS);Hh=int((zr[1]-zr[0])/RS)+1;m=np.zeros((Hh,W),'u1')
    g=lambda q:np.round(np.c_[(q[:,0]+np.pi)/(2*np.pi)*W,(q[:,1]-zr[0])/RS]*16).astype('i4')
    if polys is None: m[:]=1
    else: [cv2.fillPoly(m,[g(q)],1,shift=4) for q in polys]
    [cv2.fillPoly(m,[g(q)],0,shift=4) for q in holes];M=np.pad(m,((8,8),(200,200)),mode='wrap');M[:8]=0 if polys is not None else 1;M[-8:]=0 if polys is not None else 1
    sd=cv2.GaussianBlur((edt(M)-edt(1-M)).astype('f4'),(0,0),1.2)*RS;val=map_coordinates(sd,[(z-zr[0])/RS+8,(t+np.pi)/(2*np.pi)*W+200],order=1,mode='nearest')
    V=S.at(t,z,off-(edge*(1-s01(val/ew))*s01((z-1.52)/.03) if edge else 0)).reshape(-1,3);n0,n1=t.shape;i=np.arange(n0*n1).reshape(n0,n1);q=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4);F=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]];d=val.ravel()
    # cut the triangles along the outline
    k=(d[F]>0).sum(1);keep=[F[k==3]];Vn=[V];o=len(V)
    for c in (1,2):
        T=F[k==c]
        if not len(T): continue
        w=(d[T]>0);lone=(w if c==1 else ~w).argmax(1);T=np.take_along_axis(T,(lone[:,None]+np.arange(3))%3,1);da,db,dc=d[T].T;A,B,C=V[T[:,0]],V[T[:,1]],V[T[:,2]];pb=A+(B-A)*(da/(da-db))[:,None];pc=A+(C-A)*(da/(da-dc))[:,None];n=len(T);ib=o+np.arange(n);ic=ib+n;Vn+=[pb,pc];o+=2*n
        keep.append(np.c_[T[:,0],ib,ic] if c==1 else np.r_[np.c_[ib,T[:,1],T[:,2]],np.c_[ib,T[:,2],ic]])
    V=np.concatenate(Vn);F=np.concatenate(keep);_,ix,inv=np.unique(np.round(V*2e6).astype('i8'),axis=0,return_index=True,return_inverse=True);V=V[ix];F=inv.ravel()[F];F=F[(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2])];u=np.unique(F);mm=np.full(len(V),-1);mm[u]=np.arange(len(u));return V[u],mm[F],mat
def line3(S,q,off=0.,step=.0007,closed=False):
    """outline (angle, height) to evenly spaced points on the sheet, with the sheet's normal"""
    q=np.asarray(q,float);q=np.r_[q,q[:1]+([[2*np.pi,0]] if np.ptp(q[:,0])>5 else 0)] if closed else q;t=np.linspace(0,1,len(q));t2=np.linspace(0,1,len(q)*12);q=np.stack([np.interp(t2,t,q[:,i]) for i in (0,1)],1);p=S.at(q[:,0],q[:,1],off);L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];n=max(int(L[-1]/step),8);l=np.linspace(0,L[-1],n,endpoint=not closed);q=np.stack([np.interp(l,L,q[:,i]) for i in (0,1)],1);p=S.at(q[:,0],q[:,1],off);e=1e-3;a=S.at(q[:,0]+e,q[:,1],off)-S.at(q[:,0]-e,q[:,1],off);b=S.at(q[:,0],q[:,1]+e*.1,off)-S.at(q[:,0],q[:,1]-e*.1,off);N=np.cross(a,b);N/=np.linalg.norm(N,axis=1)[:,None]+1e-12;return p,N
def bead(S,q,r=.0021,off=0.,twist=0.,closed=False,mat=3,k=14,lift=.3,step=.0007,low=False):
    """round trim along an outline; twist = length of one strand of rope"""
    if not low: r=r*.75
    q0=q;p,N=line3(S,q,off,step,closed);T=np.roll(p,-1,0)-np.roll(p,1,0) if closed else np.gradient(p,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]+1e-12
    if not closed: N=gaussian_filter1d(N,3,axis=0,mode='nearest')
    B=np.cross(T,N);B/=np.linalg.norm(B,axis=1)[:,None]+1e-12;N=np.cross(B,T);a=np.arange(k)*2*np.pi/k;L=np.arange(len(p))*step;R=np.full((len(p),k),r)
    if twist: n=round(L[-1]/twist);R=r*(.80+.30*np.abs(np.cos((a[None]+2*np.pi*L[:,None]/L[-1]*n)/1.)));
    p=p+N*r*lift;V=(p[:,None]+B[:,None]*(np.cos(a)*R)[...,None]+N[:,None]*(np.sin(a)*R)[...,None]).reshape(-1,3);m=len(p);i=np.arange(m*k).reshape(m,k);j=np.roll(i,-1,1);A,D=(i,np.roll(i,-1,0)) if closed else (i[:-1],i[1:]);Bq,C=(j,np.roll(j,-1,0)) if closed else (j[:-1],j[1:]);F=np.r_[np.stack([A,Bq,C],-1).reshape(-1,3),np.stack([A,C,D],-1).reshape(-1,3)]
    if not closed: V=np.r_[V,p[[0,-1]]];F=np.r_[F,np.c_[np.full(k,m*k),j[0],i[0]],np.c_[np.full(k,m*k+1),i[-1],j[-1]]]
    if low: return V,outw(V,F)
    return V,outw(V,F),mat,bead(S,q0,r*(.97 if twist else 1),off,0,closed,mat,6,lift,LS,True)
def outw(V,F): t=V[F];return F if np.einsum('ij,ij->i',t[:,0]-V.mean(0),np.cross(t[:,1]-V.mean(0),t[:,2]-V.mean(0))).sum()>0 else F[:,::-1]
def stud(S,th,z,r=.0042,h=.0028,off=0.,mat=3,km=(28,9),low=False):
    r,h=(r,h) if low else (r*.85,h*.75);p,N=S.at(th,z,off),None;e=1e-3;a=S.at(th+e,z,off)-S.at(th-e,z,off);b=S.at(th,z+e*.1,off)-S.at(th,z-e*.1,off);N=np.cross(a,b);N/=np.linalg.norm(N);X=a/np.linalg.norm(a);Y=np.cross(N,X);k,m=km;ph=np.linspace(0,np.pi/2,m);an=np.arange(k)*2*np.pi/k;V=[p-N*.001+(X*np.cos(an)[:,None]+Y*np.sin(an)[:,None])*r]
    for f in ph[:-1]: V.append(p+N*(h*np.sin(f))+(X*np.cos(an)[:,None]+Y*np.sin(an)[:,None])*r*np.cos(f))
    V=np.r_[np.concatenate(V),[p+N*h]];n=len(V)-1;i=np.arange(n).reshape(-1,k);j=np.roll(i,-1,1);F=np.r_[np.stack([i[:-1],j[:-1],j[1:]],-1).reshape(-1,3),np.stack([i[:-1],j[1:],i[1:]],-1).reshape(-1,3),np.c_[i[-1],j[-1],np.full(k,n)]];return (V,F) if low else (V,F,mat,stud(S,th,z,r,h,off,mat,(10,4),True))
def loft(R,mat=2,up_=6,low=False):
    """rings (n, k, 3) to a closed body"""
    R=np.asarray(R,float);n,k=R.shape[:2]
    def up(R,f,ax,per): 
        m=R.shape[ax];R=np.concatenate([R,np.take(R,[0],ax)],ax) if per else R;x=np.arange(R.shape[ax]);t=np.arange(0,(m if per else m-1)*f+(0 if per else 1))/f;i=np.minimum(t.astype(int),R.shape[ax]-2);w=(t-i).reshape([-1 if a==ax else 1 for a in range(3)]);return np.take(R,i,ax)*(1-w)+np.take(R,i+1,ax)*w
    R0=R;R=up(R,up_,1,True);n,k=R.shape[:2];V=np.r_[R.reshape(-1,3),R[[0,-1]].mean(1)];i=np.arange(n*k).reshape(n,k);j=np.roll(i,-1,1);F=np.r_[np.stack([i[:-1],j[:-1],j[1:]],-1).reshape(-1,3),np.stack([i[:-1],j[1:],i[1:]],-1).reshape(-1,3),np.c_[np.full(k,n*k),j[0],i[0]],np.c_[np.full(k,n*k+1),i[-1],j[-1]]];return (V,outw(V,F)) if low else (V,outw(V,F),mat,loft(R0[np.unique(np.linspace(0,len(R0)-1,min(len(R0),44)).round().astype(int))],mat,1,True))
def fin(S,ta,tb,hgt,wid,off=0.,mat=2,n=260):
    """the comb over the skull, from the front (ta = height in front) over the top to the back"""
    A=np.c_[np.zeros(200),S.Z0+S.H*np.sin(np.linspace(np.arcsin(max((ta-S.Z0)/S.H,0)),np.pi/2,200))];
    if ta<S.Z0: A=np.r_[np.c_[np.zeros(60),np.linspace(ta,S.Z0,60)],A]
    Bk=np.c_[np.full(200,np.pi),S.Z0+S.H*np.sin(np.linspace(np.pi/2,np.arcsin(max((tb-S.Z0)/S.H,0)),200))]
    if tb<S.Z0: Bk=np.r_[Bk,np.c_[np.full(60,np.pi),np.linspace(S.Z0,tb,60)]]
    p=np.r_[S.at(A[:,0],A[:,1],off),S.at(Bk[:,0],Bk[:,1],off)[1:]];p[:,0]=0;L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];l=np.linspace(0,L[-1],n);p=np.stack([np.interp(l,L,p[:,i]) for i in range(3)],1);p=np.c_[p[:,0],gaussian_filter1d(p[:,1:],3,axis=0,mode='nearest')];T=np.gradient(p,axis=0);T/=np.linalg.norm(T,axis=1)[:,None];N=np.cross([1.,0,0],T);N*=np.sign((N*(p-[0,-.02,1.68])).sum(1))[:,None];u=l/L[-1];h=np.interp(u,*hgt)*.85;w=np.interp(u,*wid)*.8;h=gaussian_filter1d(h,6,mode='nearest');X=np.array([1.,0,0])
    sec=[(-1,-.0025,0),(-.55,0,.10),(-.25,0,.34),(-.12,0,.70),(-.09,0,.94),(0,0,1.),(.09,0,.94),(.12,0,.70),(.25,0,.34),(.55,0,.10),(1,-.0025,0)]
    R=np.stack([p+X*(a*w)[:,None]+N*(b+c*h)[:,None] for a,b,c in sec],1);return loft(R,mat)
def neck():
    """her neck as distance from its middle line, by angle and height, evened out"""
    import trimesh;from trimesh.ray.ray_pyembree import RayMeshIntersector as RR;from scipy.ndimage import gaussian_filter
    b=np.load('/tmp/hc/body_stand.npz');R=RR(trimesh.Trimesh(b['v'],b['f'],process=False));a=np.radians(np.arange(-180,180,4));z=np.arange(1.490,1.600,.003);A,Z=np.meshgrid(a,z);n=A.size;l,ri,_=R.intersects_location(np.c_[np.zeros(n),np.full(n,-.004),Z.ravel()],np.c_[np.sin(A.ravel()),-np.cos(A.ravel()),np.zeros(n)],multiple_hits=False);g=np.full(n,np.nan);g[ri]=np.hypot(l[:,0],l[:,1]+.004);g=g.reshape(A.shape);g=np.where(np.isfinite(g)&(g<.090),g,np.nan)
    for j in range(g.shape[1]): k=np.isfinite(g[:,j]);g[:,j]=np.interp(z,z[k],g[k,j])
    g=gaussian_filter(g,(1.5,2),mode=('nearest','wrap'));return lambda th,zz:map_coordinates(np.c_[g,g[:,:1]],[(np.clip(zz,z[0],z[-1])-z[0])/.003,(np.degrees(th)+180)%360/4],order=1,mode='nearest')
NECK=neck()
def tuck(v,d,gap,w):
    """lays points round her neck: 'gap' off the skin plus their own offset d, by share w"""
    x,y=v[:,0],v[:,1]+.004;r=np.hypot(x,y);k=1+w*((NECK(np.arctan2(x,-y),v[:,2])+gap+d)/r-1);return np.c_[x*k,y*k-.004,v[:,2]]
def slim(v,name,i):
    """moves the finished helmet in towards the head: sides, front, back (metres) and the crown of the skull down"""
    if name=='h5b_coif' and i==0:      # the mail: down to the neck, so its hem tucks inside every collar
        v=v.copy();th=np.arctan2(v[:,0],-(v[:,1]+.022));r=lambda S,z:np.linalg.norm(S.at(th,z)[:,:2]-[0,-.022],axis=1);k=r(NEW,v[:,2])/r(Surf(HOOD,H=.090,p=2.05),v[:,2]);v[:,0]*=k;v[:,1]=-.022+(v[:,1]+.022)*k;v[:,2]-=.012*s01((v[:,2]-1.70)/.1)
        a=np.abs(np.arctan2(v[:,0],-(v[:,1]+.004)));lo=1.583-.050*s01((1.45-a)/.7);return tuck(v,0,.0042,s01((lo-v[:,2])/.030))      # under the chin the mail starts to hug lower down
    if name=='h1b_slit' and i in GORGET: th=np.arctan2(v[:,0],-(v[:,1]+.022));q=CL.at(th,v[:,2]);return tuck(v,np.hypot(v[:,0],v[:,1]+.004)-np.hypot(q[:,0],q[:,1]+.004),.0032,1)
    dx,df,db,dz=SLIM[name];x,y,z=v.T;t=y+.022;return np.stack([x-np.sign(x)*dx*np.minimum(np.abs(x)/.085,1),y+np.where(t<0,df*np.minimum(-t/.10,1),-db*np.minimum(t/.09,1)),z-dz*s01((z-1.70)/.1)*(z<1.83)],1)
SLIM={'h2b_barbute':(.015,.009,.014,.013),'h1b_slit':(.0165,.014,.014,.013),'h3_diadem':(.0110,.009,.0105,0.),'h5b_coif':(.0135,.012,.0095,.012)};GORGET=()
HOOD=[(1.462,.168,-.098,.118),(1.490,.156,-.0985,.112),(1.52,.132,-.105,.103),(1.55,.107,-.119,.097),(1.58,.0965,-.1255,.094),(1.62,.0965,-.1325,.094),(1.67,.1020,-.1385,.097),(1.715,.1055,-.140,.098)]
NEW=Surf([(1.462,.0645,-.056,.066),(1.500,.0640,-.056,.0635),(1.522,.0625,-.060,.0610),(1.536,.0610,-.084,.0580),(1.550,.0620,-.1175,.0560),(1.58,.0655,-.1225,.0580),(1.595,.0700,-.1240,.0640),(1.62,.0800,-.126,.0750),(1.67,.0875,-.128,.083),(1.715,.0905,-.128,.084)],H=.090,p=2.1)
def save(name,parts):
    parts=[(slim(q[0],name,i),)+tuple(q[1:3])+(((slim(q[3][0],name,i),q[3][1]),) if len(q)>3 else ()) for i,q in enumerate(parts)]
    V=[];F=[];M=[];o=0
    for v,f,m in [q[:3] for q in parts]: V.append(v);F.append(np.asarray(f)+o);M.append(np.full(len(v),m));o+=len(v)
    v,f,m=map(np.concatenate,(V,F,M));pid=np.concatenate([np.full(len(x),i) for i,x in enumerate(F)]);lv=[];lf=[];lo=0
    for q in parts:
        if len(q)>3: lv.append(q[3][0]);lf.append(np.asarray(q[3][1])+lo);lo+=len(q[3][0])
    solid=np.array([len(q)>3 for q in parts]);os.makedirs(f'looks/{name}',exist_ok=True);np.savez(f'looks/{name}/hh.npz',v=v,f=f,uv=np.zeros((len(v),2)),lab=np.full(len(v),14),mat=m,pid=pid,solid=solid,lv=np.concatenate(lv),lf=np.concatenate(lf));print('low',lo,sum(map(len,lf)));print(name,len(v),len(f),v.min(0).round(3),v.max(0).round(3))
D=lambda *p:np.array([(np.radians(a),z) for a,z in p])
# --- B, open face
def open_face():
    S=Surf([(1.53,.062,-.122,.05),(1.552,.071,-.130,.06),(1.58,.083,-.1375,.07),(1.62,.094,-.143,.082),(1.66,.101,-.1455,.092),(1.70,.1045,-.146,.097),(1.715,.105,-.1455,.098)],Z0=1.715,H=.090,crease=lambda z:.004*s01((z-1.58)/.05))
    p=lambda *q:S.pic([a for a,_ in q],[b for _,b in q],1550-900,495)
    h=np.r_[D((0,1.624)),D((5.2,1.624)),p((1508-900,560),(1500-900,500),(1482-900,466),(1440-900,452),(1380-900,452),(1292-900,464)),p((1300-900,500),(1330-900,545),(1385-900,590),(1410-900,640),(1440-900,715),(1475-900,782)),D((0,1.5605))];hole=sym(curve(h,sharp=(1,7,11,12)))
    rim=D((0,1.7135),(25,1.7125),(55,1.706),(85,1.697),(120,1.690),(180,1.687));rimc=sym(curve(rim));
    low=np.r_[D((0,1.7165)),D((40,1.7125)),D((78,1.7020)),D((85,1.692)),p((1185-900,470),(1212-900,560),(1240-900,640),(1300-900,720),(1390-900,778)),D((0,1.5515))];face=sym(curve(low,sharp=(2,3)))
    dome=np.r_[rimc[:len(rimc)//2],[[np.pi,1.83],[-np.pi,1.83]],rimc[len(rimc)//2:]]
    out=curve(low,sharp=(2,3));k=out[:,1]<1.697
    P=[plate(S,[dome],off=.0016),plate(S,[face],[hole],off=0.),fin(S,1.690,1.700,([0,.12,.35,.62,.85,1],[.0005,.004,.012,.015,.006,.0005]),([0,.35,.6,1],[.004,.0085,.0095,.004]),off=.0016)]
    P+=[bead(S,ringc(curve(rim)),.0024,.0016,twist=.0050,closed=True),bead(S,np.r_[out[k],(out[k]*[-1,1])[::-1][1:]],.0020,.0,twist=.0045)]
    half=curve(h,sharp=(1,7,11,12))[60-1:];P+=[bead(S,np.r_[half,(half*[-1,1])[::-1][1:]],.0022,0,twist=.0046)]
    for s in (1,-1): P+=[stud(S,s*np.radians(a),z,.0034,.0022,0,2) for a,z in ((68,1.692),(78,1.688))]
    N=Surf([(1.53,.062,-.122,.05),(1.58,.083,-.1375,.07),(1.62,.094,-.143,.082),(1.66,.101,-.1455,.092),(1.70,.1045,-.146,.097),(1.715,.105,-.1455,.098)],crease=lambda z:.0065+0*z)
    P+=[plate(N,[sym(D((0,1.7125),(2.6,1.7125),(2.9,1.67),(3.6,1.6225),(0,1.6225)))],off=.0008)]
    return 'h2b_barbute',P
# --- A, closed
def closed():
    S=Surf([(1.50,.075,-.12,.075),(1.60,.092,-.135,.088),(1.66,.1005,-.1435,.096),(1.70,.104,-.1455,.099),(1.715,.1045,-.1455,.099)],H=.088,crease=lambda z:.004+0*z)
    Vz=Surf([(1.60,.0985,-.1725,.09),(1.636,.105,-.1635,.0945),(1.672,.1097,-.1545,.10),(1.715,.112,-.153,.104)],H=.093,crease=lambda z:.010*s01((1.70-z)/.06)+.002,p=2.1)
    Bv=Surf([(1.528,.074,-.106,.072),(1.548,.080,-.124,.078),(1.575,.088,-.1455,.084),(1.60,.095,-.163,.088),(1.618,.099,-.1685,.090),(1.63,.10,-.1685,.09)],crease=lambda z:.009+0*z,p=2.0)
    Cl=Surf([(1.500,.0635,-.0530,.0635),(1.520,.0620,-.0535,.0615),(1.540,.0595,-.0560,.0575),(1.562,.0585,-.0580,.0545),(1.59,.0585,-.0580,.0535)],p=2.08)
    brow=D((0,1.6835),(30,1.6825),(58,1.6795),(64,1.679));nape=D((66,1.655),(80,1.626),(100,1.605),(135,1.594),(180,1.592));edge=sym(curve(np.r_[brow,nape],sharp=(3,)));h_=len(edge)//2;dome=np.r_[edge[:h_],[[np.pi,1.83],[-np.pi,1.83]],edge[h_:]]
    p=lambda *q:Vz.pic([a for a,_ in q],[b for _,b in q],605,480)
    v=np.r_[D((0,1.6705),(30,1.6695)),p((400,478),(342,486),(326,466),(330,430),(346,412)),p((300,355),(236,288)),D((103,1.728),(107,1.700),(99,1.655),(88,1.622),(70,1.6125),(35,1.6125),(0,1.6130))];cv=curve(v,sharp=(6,8));vis=sym(cv)
    b=D((0,1.6165),(60,1.6165),(92,1.630),(112,1.622),(108,1.598),(85,1.576),(45,1.547),(0,1.5365));bev=sym(curve(b,sharp=(2,3)))
    c=D((0,1.505),(60,1.514),(95,1.531),(125,1.532),(155,1.521),(180,1.517));t=D((0,1.535),(12,1.540),(60,1.553),(120,1.572),(180,1.580));ring=np.r_[sym(curve(c))[:60],curve(t)[::-1]];ring=[ring,ring*[-1,1]]
    P=[plate(S,[dome],off=0.),plate(Vz,[vis],off=0),plate(Bv,[bev],off=-.001),plate(Cl,ring,off=0)]
    P+=[fin(S,1.700,1.66,([0,.10,.30,.60,.85,1],[.0005,.003,.012,.017,.007,.0005]),([0,.35,.6,1],[.004,.009,.010,.004]))]
    q=edge[:-1];P+=[bead(S,sym(curve(brow)[::-1])*[1,1] if 0 else np.r_[(curve(brow)*[-1,1])[::-1],curve(brow)[1:]],.0019,0,mat=2),bead(Vz,vis[:-1],.0017,0,closed=True,mat=2)]
    be=curve(b,sharp=(2,3));P+=[bead(Bv,np.r_[be[90:],(be[90:]*[-1,1])[::-1][1:]],.0016,-.001,mat=2),bead(Cl,ringc(curve(c)),.0017,closed=True,mat=2),bead(Cl,ringc(curve(t)),.0017,closed=True,mat=2)]
    ne=curve(np.r_[brow,nape],sharp=(3,));ne=ne[ne[:,1]<1.655];P+=[bead(S,np.r_[ne,((2*np.pi-ne[:,0])[:,None]*[1,0]+ne*[0,1])[::-1][1:]],.0018,mat=2)]
    for s in (1,-1): P+=[stud(Cl,s*np.radians(9),1.521,.0036,.0022,mat=2),stud(Cl,s*np.radians(80),1.538,.0034,.0022,mat=2),stud(Vz,s*np.radians(97),1.708,.0065,.0032,mat=2)]
    global GORGET,CL;CL=Cl;GORGET=[i for i,q in enumerate(P) if q[0][:,2].max()<1.583 and np.abs(q[0][:,1]).max()<.07];print('ring parts',GORGET);return 'h1b_slit',P
# --- C, war crown
def crown():
    S=Surf([(1.56,.076,-.128,.07),(1.60,.084,-.133,.078),(1.65,.093,-.138,.088),(1.69,.099,-.1415,.095),(1.72,.1015,-.143,.097),(1.76,.1015,-.143,.097)],Z0=1.76,crease=lambda z:.007*s01((z-1.66)/.03))
    p=lambda *q:S.pic([a for a,_ in q],[b-950 for _,b in q],627,1545-950)
    top=np.r_[D((0,1.7445)),p((560,1322),(490,1312),(418,1306)),p((350,1337),(290,1362)),D((78,1.7180),(100,1.7135),(140,1.7120),(180,1.7120))];bot=np.r_[D((0,1.6885)),p((600,1455),(570,1428),(520,1420),(420,1422),(330,1440)),D((80,1.6975),(100,1.691),(140,1.6880),(180,1.6880))]
    print(np.degrees(top[:,0]).round(),np.degrees(bot[:,0]).round());tc,bc=curve(top,sharp=(3,)),curve(bot);w=np.r_[tc,bc[::-1]];P=[plate(S,[w,w*[-1,1]])]
    P+=[bead(S,ringc(c),.0017,0,closed=True) for c in (tc,bc)]
    cg=np.r_[p((288,1430),(292,1500),(302,1545),(345,1605),(405,1655),(420,1690),(410,1722),(378,1746),(455,1770),(493,1700),(465,1628),(415,1600),(368,1548),(350,1500),(350,1430))];cc=curve(cg,sharp=(7,8,9,10));P+=[plate(S,[cc,cc*[-1,1]],off=-.0012)]
    tr=cc[59:];P+=[bead(S,tr*[s,1],.0014,-.0012) for s in (1,-1)]
    # side blades: flat, with a raised middle, growing out of the band's upper edge
    A,B=S.at(*p((421,1310))[0]),S.at(*p((288,1372))[0])
    for s in (1,-1):
        a,b=A*[s,1,1]-[0,0,.004],B*[s,1,1]-[0,0,.006];tip=np.array([.150*s,.026,1.862]);n=np.cross(b-a,tip-a);n/=np.linalg.norm(n);u=np.linspace(0,1,60);L=a+(tip-a)*u[:,None];R=b+(tip-b)*u[:,None];mid=(L+R)/2;half=np.linalg.norm(R-L,axis=1)[:,None];th=np.minimum(.0042,half*.12+.0004)
        P.append(loft(np.stack([L-n*.0006,mid-n*th,R-n*.0006,R+n*.0006,mid+n*th,L+n*.0006],1)))
        e=a+(tip-a)*np.linspace(0,.30,40)[:,None]
    H=np.linspace(0,1,60);wd=.0240*np.interp(H,[0,.42,1],[.62,1.,.012]);th=.0105*PI([0,.5,1],[1,.95,.04])(H);zc=1.731+.137*H;y0=S.at(0.,1.738)[1];yc=y0+.0115+.020*H**1.4;eg=.0010
    P.append(loft(np.stack([np.c_[-wd,yc-eg,zc],np.c_[0*wd,yc-th,zc],np.c_[wd,yc-eg,zc],np.c_[wd,yc+eg,zc],np.c_[0*wd,yc+th*.5,zc],np.c_[-wd,yc+eg,zc]],1)))
    for s in (1,-1): P+=[stud(S,s*np.radians(a),z,r,.0032) for a,z,r in ((57,1.7175,.0046),(84,1.7065,.0040),(118,1.7010,.0040),(152,1.7000,.0040))]
    return 'h3_diadem',P
# --- D, mail hood
def hood():
    fold=lambda th,z:1+0*th
    class Mail(Surf):
        def at(s,th,z,off=0.):
            p=Surf.at(s,th,z,off);g=s01((1.62-np.asarray(z))/.12);f=.0055*g*(np.sin(np.asarray(th)*9+.6)+.5*np.sin(np.asarray(th)*15+2))*s01((np.abs(th)-.35)/.5);d=np.stack([np.sin(th),-np.cos(th),0*np.asarray(th)],-1);return p+d*np.asarray(f)[...,None]
    S=Mail([(1.462,.168,-.098,.118),(1.490,.156,-.0985,.112),(1.52,.132,-.105,.103),(1.55,.107,-.119,.097),(1.58,.0965,-.1255,.094),(1.62,.0965,-.1325,.094),(1.67,.1020,-.1385,.097),(1.715,.1055,-.140,.098)],H=.090,p=2.05)
    p=lambda *q:S.pic([a-900 for a,_ in q],[b-950 for _,b in q],1555-900,1385-950)
    hole=sym(curve(np.r_[D((0,1.700)),D((30,1.700)),p((1300,1372)),p((1284,1420),(1286,1490),(1318,1560),(1385,1625)),D((14,1.5530)),D((0,1.5515))],sharp=(2,)))
    hem=D((0,1.503),(25,1.506),(60,1.516),(90,1.524),(125,1.523),(155,1.517),(180,1.512));hc=curve(hem);hc[:,1]+=.0005*np.sin(np.degrees(hc[:,0])/180*np.pi*46);e=sym(hc);dome=np.r_[e[:len(hc)],[[np.pi,1.83],[-np.pi,1.83]],e[len(hc):]]
    P=[plate(S,[dome],[hole*[.86,1]],mat=4,zr=(1.455,1.83),edge=.010,ew=.022)]
    Bd=Surf([(1.66,.1085,-.1435,.0995),(1.69,.1095,-.1455,.1005),(1.715,.109,-.1455,.1005),(1.75,.1045,-.1405,.0965)],Z0=1.75,crease=lambda z:.005+0*z,p=2.1)
    q=lambda *q:Bd.pic([a-900 for a,_ in q],[b-950 for _,b in q],1557-900,1385-950)
    top=np.r_[D((0,1.7425)),q((1500,1184),(1420,1212),(1330,1240),(1230,1262)),D((80,1.7025),(110,1.6995),(180,1.6990))];bot=np.r_[D((0,1.6835)),q((1480,1326),(1400,1316),(1320,1312),(1230,1318)),D((80,1.6800),(110,1.6765),(180,1.6760))]
    print(np.degrees(top[:,0]).round(),np.degrees(bot[:,0]).round());tc,bc=curve(top),curve(bot);w=np.r_[tc,bc[::-1]];P+=[plate(Bd,[w,w*[-1,1]])]+[bead(Bd,ringc(c),.0014,0,closed=True) for c in (tc,bc)]
    P+=[stud(Bd,0.,1.731,.0032,.0022,mat=2)]
    for s in (1,-1): P+=[stud(Bd,s*np.radians(a),z,.0048,.0036) for a,z in ((52,1.7045),(88,1.6910),(125,1.6880),(160,1.6875))]
    return 'h5b_coif',P
if __name__=='__main__':
    for n in sys.argv[1:] or ['open_face','closed','crown','hood']: save(*globals()[n]())
