# pnt.py : what a point on the dense set looks like. shade(set, n, T, w) -> linear color, metal, roughness, normal, place
import numpy as np
from scipy.ndimage import map_coordinates as mc
VO=dict(np.load('/tmp/cf/vols.npz'))
# colors as painted in the approved picture, in daylight (linear)
s2l=lambda c:np.array([((x/255+.055)/1.055)**2.4 for x in c],'f4');LEA,TRI,STI,WOO,WO2,BRA,SOL=map(s2l,[(59,29,22),(80,49,29),(150,112,72),(31,32,38),(72,76,88),(116,95,54),(40,30,26)])
def vol(q,P,mm):  # value and gradient (per metre) of a tiling volume of size mm
    W=VO[q];N=W.shape[0];s=N/(mm/1000);p=(P*s).T;h=mc(W,p,order=1,mode='grid-wrap');e=.8;g=np.stack([(mc(W,p+e*np.eye(3)[[i]].T,order=1,mode='grid-wrap')-h)/e*s for i in range(3)],-1);return h,g
sm=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def edge(ed,al,gE,gA):pass
def shade(a,n,T,w):
    v=a['v']
    M=T;q=T;I=lambda x:(x[M]*(w if x.ndim==1 else w[...,None])).sum(1)
    P=(v[T]*w[...,None]).sum(1);n_=I(n);n_/=np.linalg.norm(n_,axis=1)[:,None]+1e-9;n0_=n_.copy();j=M[np.arange(len(M)),w.argmax(1)];wool=a['cl'][j]==2;sole=a['cl'][j]==4;br=I(a['brass'].astype('f4'))>.5;ed=I(a['ed'])*1000;al=I(a['al'])*1000;wp=I(a['wp'])
    pic=np.nan_to_num(I(a['wpic']),nan=1);own=I(a['own']);det=np.exp(wp*np.log(np.clip(pic,.35,2.6))+(1-wp)*np.log(np.clip(own,.4,2.2)))
    lea=~wool&~br&~sole;dp=I(a['dp'])*1000;z_=np.minimum(dp*.5,2.4);tr=lea*sm(-ed-z_,-.25,.25)*(ed<11.9)+lea*(ed>=49)*(a['cl'][j]==1);lace=(a['lab'][j]==11)&(P[:,2]<.395);ed=ed+z_*0
    no,gn=vol('no',P,240);gr,gg=vol('gr',P,17);cr,gc=vol('cr',P+no[:,None]*.004,150);sp,gs=vol('sp',P,60)
    C=np.zeros((len(T),3),'f4');ro=np.zeros(len(T),'f4');me=np.zeros(len(T),'f4');gH=np.zeros((len(T),3),'f4')
    # leather: picture color, faint pale crease lines, satin, pebbled grain
    cm=1-cr;wear=np.clip(no*.5,-1,1);x=LEA*(det**.9)[:,None]*(1+.10*wear)[:,None]*(1+.22*cm*(1-wp*.7))[:,None]*(1-.16*(1-gr))[:,None]
    y=np.where(lace[:,None],TRI*.62,TRI)*(np.clip(det,.6,1.7)**.55)[:,None]*(1+.10*wear)[:,None]*(1-.2*(1-gr))[:,None]
    C[lea]=(x*(1-tr[:,None])+y*tr[:,None])[lea];ro[lea]=(.375+.08*wear+.11*cm+.06*(1-gr)+.09*tr)[lea];gH[lea]=(gg*.00009+gc*.0001*(1-.6*tr)[:,None]+gn*.00025)[lea]
    m1,m2=vol('no',P+.031,95)[0],vol('cr',P*[1,1.0,.8]+.017+gn*0+no[:,None]*.006,95)[0];sc_=sm(1-m2,.80,.97)*sm(m1,.35,1.1)*lea*(1-tr)*~lace;C=C*(1-.55*sc_[:,None])+s2l((132,62,44))*(.55*sc_[:,None])
    # stitches: pale thread 2.4 mm inside every edge, 4 mm long, pressed into a shallow groove
    d=np.abs(ed-1.5);ph=np.mod(al,4.6);cap=np.maximum(np.abs(ph-2.3)-1.15,0);r_=np.hypot(d,cap);st=(1-sm(r_,.36,.62))*lea*~lace*(ed>0)*(ed<6);gv=(1-sm(d,.6,1.6))*lea*~lace*(ed>0)*(ed<6)
    C=C*(1-.42*gv*(1-st))[:,None];C=C*(1-st[:,None])+STI*(1+.12*sp*.5)[:,None]*st[:,None];ro=ro*(1-st)+.75*st
    # wool: blue grey with paler fibres, twill
    ax=np.abs(n_).argmax(1);u_=np.where(ax==0,P[:,1],P[:,0]);w_=np.where(ax==2,P[:,1],P[:,2]);tw=np.sin((u_+w_)*2*np.pi/.0040);t2=np.sin((u_-w_*.35)*2*np.pi/.0027);h=.6*tw+.4*t2
    sv=np.clip(sp*.5+h*.35,-1,1.6);y=WOO*(np.clip(det,.65,1.6)**.5)[:,None]+(WO2-WOO)*(sm(sv,.3,1.2)*.9)[:,None]
    C[wool]=(y*(1+.20*h)[:,None]*(1+.08*wear)[:,None])[wool];ro[wool]=.93
    e=np.zeros((len(T),3));e[np.arange(len(T)),np.where(ax==0,1,0)]=1;e2=np.zeros((len(T),3));e2[np.arange(len(T)),np.where(ax==2,1,2)]=1;k=2*np.pi/.0040
    gH[wool]=((np.cos((u_+w_)*k)*k*.00017)[:,None]*(e+e2)+gs*.00006)[wool]
    C[br]=(BRA*(1+.25*wear-.25*(1-gr)*0)[:,None]*(np.clip(own,.5,1.6)**.7)[:,None])[br];ro[br]=(.38+.14*wear)[br];me[br]=1;gH[br]=(gn*.0009+gs*.00002)[br]
    C[sole]=(SOL*(1+.2*wear)[:,None])[sole];ro[sole]=.7
    g=gH-(gH*n_).sum(1)[:,None]*n_;g/=np.maximum(np.linalg.norm(g,axis=1)/.55,1)[:,None];nn=n_-g
    if st.any() or gv.any(): # thread is round, groove slopes: gradient of ed over the surface from the triangle
        Eg=v[T];e1=Eg[:,1]-Eg[:,0];e2_=Eg[:,2]-Eg[:,0];x=a['ed'][M];d1=x[:,1]-x[:,0];d2=x[:,2]-x[:,0];a11=(e1*e1).sum(1);a22=(e2_*e2_).sum(1);a12=(e1*e2_).sum(1);D_=a11*a22-a12**2+1e-18;gE=e1*((d1*a22-d2*a12)/D_)[:,None]+e2_*((d2*a11-d1*a12)/D_)[:,None];gE/=np.maximum(np.linalg.norm(gE,axis=1),1)[:,None]
        sd=ed-1.5;sl=np.where(st>.4,-np.clip(sd/.8,-1,1)*.7,np.clip(sd/1.4,-1,1)*.45*(np.abs(sd)<1.7)*(gv>.02));nn=nn-gE*sl[:,None]*((ed>0)&(ed<6)&lea)[:,None]
        bev=np.exp(-((ed+z_)/.7)**2)*lea*(ed<11);C*=(1-.45*bev)[:,None]
    nn/=np.linalg.norm(nn,axis=1)[:,None]+1e-9
    return np.clip(C,0,1),me,np.clip(ro,.05,1),nn,P
