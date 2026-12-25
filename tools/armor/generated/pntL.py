# pntL.py : color, metal, roughness and fine surface for any generated look
import numpy as np,cv2
from pnt import vol,sm,s2l
TX=None;LK='';PROF=None
L_=np.where(np.arange(256)/255<=.04045,np.arange(256)/255/12.92,((np.arange(256)/255+.055)/1.055)**2.4).astype('f4')
STEEL,GOLD=np.array([.50,.49,.48]),np.array([.62,.44,.20])
def tex(uv,blur=0):
    h,w=TX.shape[:2];p=np.stack([uv[:,0]*w-.5,uv[:,1]*h-.5],1).astype('f4');T=TX if not blur else TB;o=[cv2.remap(T,p[i:i+30000,0:1],p[i:i+30000,1:2],cv2.INTER_LINEAR).reshape(-1,3) for i in range(0,len(p),30000)];return L_[np.concatenate(o)] if o else np.zeros((0,3),'f4')
BA=np.load('/home/user/w/body.npz');BN=[str(x) for x in BA['bones']];HD=lambda b:BA['rest'][BN.index(b)][:3,3];UA,EL,HA=HD('upperarm_l'),HD('lowerarm_l'),HD('hand_l');ud=(EL-UA)/np.linalg.norm(EL-UA);fd=(HA-EL)/np.linalg.norm(HA-EL)
def rings(): # one repeat of riveted mail, 4 in 1: two rows, one ring each; height 0..1 and how much is wire
    N=96;U,V=np.meshgrid((np.arange(N)+.5)/N*2,(np.arange(N)+.5)/N*2);h=np.zeros((N,N));  # in units of half pitch
    for row in range(-3,6):
        for c in range(-2,4):
            cx=c*2+(row%2);cy=row*1.0;x=U-cx;y=(V-cy)*1.0;r=np.hypot(x,y*.80);w=np.clip(1-((r-1.02)/.18)**2,0,None)**.5;tilt=.5+.45*(y if row%2 else -y)+.05*x*(1 if row%2 else -1);h=np.maximum(h,np.where(w>0,w*.35+tilt*.65,0))
    return h.astype('f4')
RI=rings();RG=np.gradient(np.pad(RI,1,mode='wrap'));RGv,RGu=RG[0][1:-1,1:-1],RG[1][1:-1,1:-1]
def setup(T,lk,H,lab,pm):
    global TX,TB,LK,PROF,PMC;PMC=pm;TX,LK=T,lk;TB=cv2.GaussianBlur(cv2.resize(T,(1024,1024),interpolation=cv2.INTER_AREA),(0,0),2.2);TB=cv2.resize(TB,(4096,4096))
    k=(lab==1)&(H['v'][:,2]<1.40);v=H['v'][k];th=np.arctan2(v[:,0],-(v[:,1]+.02));b=((th+np.pi)/(2*np.pi)*180).astype(int).clip(0,179);r=np.hypot(v[:,0],v[:,1]+.02);R=np.array([np.median(r[b==i]) if (b==i).any() else .15 for i in range(180)]);R=np.convolve(np.r_[R[-8:],R,R[:8]],np.ones(9)/9,'same')[8:-8];a=(np.arange(180)+.5)/180*2*np.pi-np.pi;p=np.c_[np.sin(a)*R,-np.cos(a)*R];s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.r_[p,p[:1]],axis=0),axis=1))];PROF=(np.r_[a,a[0]+2*np.pi],s)
PMC=None;PITCH=(.0100,.0114)
def typical(H,k):
    k=np.where(k&(H['mat']!=2)&(H['mat']!=3))[0][::7];c=tex(H['uv'][k])*H['rat'][k];return np.median(c,0)
def shade(a,n,T,w):
    v=a['v'];I=lambda x:(x[T]*(w if x.ndim==1 else w[...,None])).sum(1);P=(v[T]*w[...,None]).sum(1);n_=I(n);n_/=np.linalg.norm(n_,axis=1)[:,None]+1e-9;j=T[np.arange(len(T)),w.argmax(1)];lab=a['lab'][j];flat='flat' in a;M=np.stack([I((a['mat']==k).astype('f4')) for k in range(7)],1);m=M.argmax(1);wp=I(a['wp'])
    no,gn=vol('no',P,240);gr,gg=vol('gr',P,17);cr,gc=vol('cr',P+no[:,None]*.004,150);sp,gs=vol('sp',P,60);wear=np.clip(no*.5,-1,1);cm=1-cr
    if flat: base=a['flat'][j].astype('f8')*(1+.12*wear)[:,None]
    else:
        u=I(a['uv']);wq=np.clip(wp,0,1)[:,None];base=np.exp(np.log(np.maximum(tex(u),.002))*(1-wq)+np.log(np.maximum(tex(u,1),.002))*wq)*np.clip(I(a['rat']),.05,9)
    uvs=a['uv'][T];
    if not flat: # a triangle across a seam of the picture sheet: take its nearest corner
        bad=(np.abs(uvs-uvs[:,:1]).max((1,2))>.02)
        if bad.any(): base[bad]=(tex(a['uv'][j[bad]])*np.clip(a['rat'][j[bad]],.05,6))
    if not flat: # out of the picture's sight the generator's tints wander: hold each material to its approved color
        pm=PMC[a['tag'][j]];l0=(base@[.3,.6,.1])[:,None];fl=(.85*(1-.45*np.clip(wp,0,1))*np.isin(m,(0,1,4)))[:,None];base=base*(1-fl)+l0*pm/(pm@[.3,.6,.1])[:,None]*fl
        base=np.where((m==0)[:,None],base*{'m1c_hauberk':.45}.get(LK,.70),base)
    if LK=='m4_gold' and not flat: base=np.where((m==1)[:,None],base*[.30,.22,.50],base)
    C=base.copy();ro=np.full(len(T),.6);me=np.zeros(len(T));gH=np.zeros((len(T),3));lum=base@[.3,.6,.1]
    k=m==0; C[k]=(base*(1+.07*wear)[:,None]*(1+.14*cm*(1-wp*.7))[:,None]*(1-.13*(1-gr))[:,None])[k];ro[k]=(.43+.08*wear+.10*cm+.06*(1-gr))[k];gH[k]=(gg*.00008+gc*.00008+gn*.0002)[k]
    # cloth: plain weave, thread about 1.7 mm so it still shows at full body distance
    k=(m==1)|(m==5);ax=np.abs(n_).argmax(1);u_=np.where(ax==0,P[:,1],P[:,0]);w_=np.where(ax==2,P[:,1],P[:,2]);e=np.zeros((len(T),3));e[np.arange(len(T)),np.where(ax==0,1,0)]=1;e2=np.zeros((len(T),3));e2[np.arange(len(T)),np.where(ax==2,1,2)]=1
    q=2*np.pi/.0034;h=np.sin(u_*q)*np.sin(w_*q);C[k]=(base*(1+.13*h+.10*np.clip(sp*.5,-1,1))[:,None]*(1+.06*wear)[:,None])[k];ro[k]=.9
    gH[k]=((np.cos(u_*q)*np.sin(w_*q)*q*.00016)[:,None]*e+(np.sin(u_*q)*np.cos(w_*q)*q*.00016)[:,None]*e2+gs*.00005)[k]
    # steel and gold: one clean metal, only light and dark from the picture
    for q_,col in ((2,STEEL),(3,GOLD)):
        k=m==q_
        if k.any():
            t=np.median(lum[k]);d=np.clip(lum/max(t,1e-3),.35,1.9)**.45;c_=col*{'m2b_black':.42,'m1c_hauberk':np.array([.21,.18,.165])/.5,'m4_gold':1.05}.get(LK,1) if q_==2 else col*{'m4_gold':1.05,'l4b_white':1.0,'m1c_hauberk':.40}.get(LK,.8);dk=np.where((LK=='m2b_black')&((lab==3)|(P[:,2]>1.44)),.42,1.)[:,None];C[k]=(c_*dk*d[:,None]*(1+.05*wear)[:,None])[k];ro[k]=(.30+(.10 if q_==3 and LK=='m4_gold' else 0)+{'m2b_black':.13,'m1c_hauberk':.05}.get(LK,0)+.06*wear+.05*(1-d))[k];me[k]=1;gH[k]=(gn*.00008+gs*.000012)[k]
    k=m==6
    if k.any(): C[k]=(np.clip(base,0,.86)*(1-.05*cm)[:,None])[k];ro[k]=(.46 if LK!='m4_gold' else .27);gH[k]=(gc*.00004)[k];me[k]=0
    k=m==4
    if k.any():
        pu,pv={'m4_gold':(.0125,.0140),'m3b_plain':(.0128,.0144)}.get(LK,PITCH);p=P[k];nk=n_[k];lb=lab[k];s=np.sign(p[:,0]);A=np.abs(p[:,[0]])*[1,0,0]+p*[0,1,1];t=(A-EL)@fd;isf=t>0;o=np.where(isf[:,None],EL,UA);d=np.where(isf[:,None],fd,ud);al=((A-o)*d).sum(1);r=A-o-al[:,None]*d;side=np.array([0,1.,0]);up=np.cross(d,side);up/=np.linalg.norm(up,axis=1)[:,None];an=np.arctan2(r@side,(r*up).sum(1));uarm=an*.058;varm=al+isf*np.linalg.norm(EL-UA)
        th=np.arctan2(p[:,0],-(p[:,1]+.02));N_=round(PROF[1][-1]/pu)*pu;ut=np.interp(th,PROF[0],PROF[1],period=2*np.pi)*N_/PROF[1][-1] if False else np.interp(np.where(th<PROF[0][0],th+2*np.pi,th),PROF[0],PROF[1])*N_/PROF[1][-1];vt=p[:,2]
        arm=np.isin(lb,(2,3));leg=lb==10;ul=np.arctan2(np.abs(p[:,0])-.10,-(p[:,1]))*.066;top=(~arm)&(~leg)&(nk[:,2]>.62)
        U=np.where(arm,uarm,np.where(leg,ul,np.where(top,p[:,0],ut)));V=np.where(arm,varm,np.where(top,p[:,1],vt));N=RI.shape[0]
        from scipy.ndimage import map_coordinates as mc
        co=np.stack([V/pv*N,U/pu*N]);H_=mc(RI,co,order=1,mode='grid-wrap');gu=mc(RGu,co,order=1,mode='grid-wrap')*N/pu;gv=mc(RGv,co,order=1,mode='grid-wrap')*N/pv
        eu=np.where(arm[:,None],np.cross(d,r)/(np.linalg.norm(r,axis=1)[:,None]+1e-6)*np.stack([s,s*0+1,s*0+1],1),np.where((top)[:,None],[1.,0,0],np.stack([np.cos(th),np.sin(th),0*th],1)));ev=np.where(arm[:,None],d*np.stack([s,s*0+1,s*0+1],1),np.where(top[:,None],[0,1.,0],[0,0,1.]))
        gH[k]=(gu[:,None]*eu+gv[:,None]*ev)*(.0011 if LK!='m4_gold' else .0017)
        b=(tex(I(a['uv'])[k],1)*np.clip(I(a['rat'])[k],.05,6)) if not flat else base[k];tone=PM_M.get(LK,np.array([.33,.33,.34]));bl=b@[.3,.6,.1];d_=np.clip(bl/max(np.median(bl),1e-3),.6,1.5)**.5;wi=sm(H_,.10,.45)
        C[k]=tone*(.018+1.0*wi*(.16+1.18*np.clip(H_,0,1.1)**2.2))[:,None]*d_[:,None]*(1+.10*wear[k])[:,None];me[k]=np.clip(.25+.75*wi,0,1);ro[k]=.80-.40*wi+.06*wear[k]
    g=gH-(gH*n_).sum(1)[:,None]*n_;g/=np.maximum(np.linalg.norm(g,axis=1)/np.where(m==4,1.1,.5),1)[:,None];nn=n_-g;nn/=np.linalg.norm(nn,axis=1)[:,None]+1e-9
    return np.clip(C,0,1),me,np.clip(ro,.05,1),nn,P
PM_M={'m1c_hauberk':np.array([.18,.18,.19]),'m2b_black':np.array([.085,.085,.095]),'m3b_plain':np.array([.27,.27,.28]),'m4_gold':np.array([.68,.70,.74])}
