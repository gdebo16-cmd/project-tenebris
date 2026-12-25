# paint.py mesh.npz attr.npz outprefix R : every texel gets its material: color, roughness/metal, and a fine-relief normal (object space, 16 bit)
import sys,numpy as np,cv2,torch,trimesh
from scipy.ndimage import map_coordinates as mc
A=sys.argv[1:];z=np.load(A[0]);a=np.load(A[1]);R=int(A[3]);v=z['v'];f=z['f'];mp=a['map'];ok=(mp[f]>=0).all(1);f=f[ok];uv=z['uv'];V=dict(np.load('/tmp/cf/vols.npz'))
n=np.zeros((len(a['v']),3));t=v[f];fn=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
for k in range(3):np.add.at(n,mp[f[:,k]],fn)
n/=np.linalg.norm(n,axis=1)[:,None]+1e-12
# which triangle covers which texel (ids drawn by z-free scan, small triangles: OpenCV per triangle is slow, so sample densely)
import ctypes,subprocess,os
if not os.path.exists('/tmp/cf/ras.so'):
    open('/tmp/cf/ras.c','w').write('''#include <math.h>
void ras(int R,int n,const float*u,int*id,float*b){for(int t=0;t<n;t++){const float*p=u+t*6;float x0=p[0]*R-.5,y0=p[1]*R-.5,x1=p[2]*R-.5,y1=p[3]*R-.5,x2=p[4]*R-.5,y2=p[5]*R-.5;float d=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0);if(fabsf(d)<1e-9)continue;
int a=floorf(fminf(x0,fminf(x1,x2))-1),B=ceilf(fmaxf(x0,fmaxf(x1,x2))+1),c=floorf(fminf(y0,fminf(y1,y2))-1),e=ceilf(fmaxf(y0,fmaxf(y1,y2))+1);if(a<0)a=0;if(c<0)c=0;if(B>=R)B=R-1;if(e>=R)e=R-1;
for(int y=c;y<=e;y++)for(int x=a;x<=B;x++){float w1=((x-x0)*(y2-y0)-(x2-x0)*(y-y0))/d,w2=((x1-x0)*(y-y0)-(x-x0)*(y1-y0))/d,w0=1-w1-w2;float m=fminf(w0,fminf(w1,w2));long q=(long)y*R+x;
float ed=m*fabsf(d)/ (fmaxf(hypotf(x1-x0,y1-y0),fmaxf(hypotf(x2-x0,y2-y0),hypotf(x2-x1,y2-y1)))+1e-6);if(ed<-1.0)continue;if(id[q]<0||ed>b[q*3+2]){id[q]=t;b[q*3]=w1;b[q*3+1]=w2;b[q*3+2]=ed;}}}}''')
    subprocess.check_call('gcc -O3 -shared -fPIC -o /tmp/cf/ras.so /tmp/cf/ras.c -lm',shell=True)
L=ctypes.CDLL('/tmp/cf/ras.so');ID=np.full(R*R,-1,'i4');BB=np.zeros((R*R,3),'f4');U=uv[f].astype('f4').copy(order='C')
L.ras(R,len(f),U.ctypes.data_as(ctypes.c_void_p),ID.ctypes.data_as(ctypes.c_void_p),BB.ctypes.data_as(ctypes.c_void_p));idx=np.where(ID>=0)[0];print('texels',len(idx)/R/R,'mm per texel',round(float(np.sqrt(np.linalg.norm(fn,axis=1).sum()/2/len(idx))*1000),3))
col=np.zeros((R*R,3),'u1');orm=np.zeros((R*R,3),'u1');nor=np.full((R*R,3),32768,'u2')
# colors as painted in the approved picture, in daylight (linear)
s2l=lambda c:np.array([((x/255+.055)/1.055)**2.4 for x in c],'f4');LEA,TRI,STI,WOO,WO2,BRA,SOL=map(s2l,[(59,29,22),(92,58,34),(190,150,100),(31,32,38),(104,108,120),(128,108,66),(40,30,26)])
def vol(q,P,mm):  # value and gradient (per metre) of a tiling volume of size mm
    W=V[q];N=W.shape[0];s=N/(mm/1000);p=(P*s).T;h=mc(W,p,order=1,mode='grid-wrap');e=.8;g=np.stack([(mc(W,p+e*np.eye(3)[[i]].T,order=1,mode='grid-wrap')-h)/e*s for i in range(3)],-1);return h,g
sm=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def edge(ed,al,gE,gA):pass
for c0 in range(0,len(idx),2500000):
    q=idx[c0:c0+2500000];T=f[ID[q]];b=BB[q];w=np.stack([1-b[:,0]-b[:,1],b[:,0],b[:,1]],1);M=mp[T];I=lambda x:(x[M]*(w if x.ndim==1 else w[...,None])).sum(1)
    P=(v[T]*w[...,None]).sum(1);n_=I(n);n_/=np.linalg.norm(n_,axis=1)[:,None]+1e-9;j=M[np.arange(len(M)),w.argmax(1)];wool=a['cl'][j]==2;sole=a['cl'][j]==4;br=I(a['brass'].astype('f4'))>.5;ed=I(a['ed'])*1000;al=I(a['al'])*1000;wp=I(a['wp'])
    pic=np.nan_to_num(I(a['wpic']),nan=1);own=I(a['own']);det=np.exp(wp*np.log(np.clip(pic,.35,2.6))+(1-wp)*np.log(np.clip(own,.4,2.2)))
    lea=~wool&~br&~sole;dp=I(a['dp'])*1000;z_=np.minimum(dp*.5,2.4);tr=lea*sm(-ed-z_,-.25,.25)*(ed<11.9)+lea*(ed>=49)*(a['cl'][j]==1);lace=(a['lab'][j]==11)&(P[:,2]<.395);ed=ed+z_*0
    no,gn=vol('no',P,240);gr,gg=vol('gr',P,17);cr,gc=vol('cr',P+no[:,None]*.004,150);sp,gs=vol('sp',P,60)
    C=np.zeros((len(q),3),'f4');ro=np.zeros(len(q),'f4');me=np.zeros(len(q),'f4');gH=np.zeros((len(q),3),'f4')
    # leather: picture color, faint pale crease lines, satin, pebbled grain
    cm=1-cr;wear=np.clip(no*.5,-1,1);x=LEA*(det**.9)[:,None]*(1+.10*wear)[:,None]*(1+.22*cm*(1-wp*.7))[:,None]*(1-.16*(1-gr))[:,None]
    y=np.where(lace[:,None],TRI*.62,TRI)*(np.clip(det,.6,1.7)**.55)[:,None]*(1+.10*wear)[:,None]*(1-.2*(1-gr))[:,None]
    C[lea]=(x*(1-tr[:,None])+y*tr[:,None])[lea];ro[lea]=(.43+.08*wear+.12*cm+.06*(1-gr)+.09*tr)[lea];gH[lea]=(gg*.00009+gc*.0001*(1-.6*tr)[:,None]+gn*.00025)[lea]
    # stitches: pale thread 2.4 mm inside every edge, 4 mm long, pressed into a shallow groove
    d=np.abs(ed-1.5);ph=np.mod(al,5.2);cap=np.maximum(np.abs(ph-2.6)-1.35,0);r_=np.hypot(d,cap);st=(1-sm(r_,.45,.75))*lea*~lace*(ed>0)*(ed<6);gv=(1-sm(d,.6,1.6))*lea*~lace*(ed>0)*(ed<6)
    C=C*(1-.42*gv*(1-st))[:,None];C=C*(1-st[:,None])+STI*(1+.12*sp*.5)[:,None]*st[:,None];ro=ro*(1-st)+.75*st
    # wool: blue grey with paler fibres, twill
    ax=np.abs(n_).argmax(1);u_=np.where(ax==0,P[:,1],P[:,0]);w_=np.where(ax==2,P[:,1],P[:,2]);tw=np.sin((u_+w_)*2*np.pi/.0026);t2=np.sin((u_-w_*.35)*2*np.pi/.0017);h=.6*tw+.4*t2
    sv=np.clip(sp*.5+h*.35,-1,1.6);y=WOO*(np.clip(det,.65,1.6)**.5)[:,None]+(WO2-WOO)*(sm(sv,.3,1.2)*.9)[:,None]
    C[wool]=(y*(1+.12*h)[:,None]*(1+.08*wear)[:,None])[wool];ro[wool]=.93
    e=np.zeros((len(q),3));e[np.arange(len(q)),np.where(ax==0,1,0)]=1;e2=np.zeros((len(q),3));e2[np.arange(len(q)),np.where(ax==2,1,2)]=1;k=2*np.pi/.0026
    gH[wool]=((np.cos((u_+w_)*k)*k*.00009)[:,None]*(e+e2)+gs*.00006)[wool]
    C[br]=(BRA*(1+.25*wear-.25*(1-gr)*0)[:,None]*(np.clip(own,.5,1.6)**.7)[:,None])[br];ro[br]=(.38+.14*wear)[br];me[br]=1;gH[br]=(gn*.0009+gs*.00002)[br]
    C[sole]=(SOL*(1+.2*wear)[:,None])[sole];ro[sole]=.7
    g=gH-(gH*n_).sum(1)[:,None]*n_;g/=np.maximum(np.linalg.norm(g,axis=1)/.55,1)[:,None];nn=n_-g
    if st.any() or gv.any(): # thread is round, groove slopes: gradient of ed over the surface from the triangle
        Eg=v[T];e1=Eg[:,1]-Eg[:,0];e2_=Eg[:,2]-Eg[:,0];x=a['ed'][M];d1=x[:,1]-x[:,0];d2=x[:,2]-x[:,0];a11=(e1*e1).sum(1);a22=(e2_*e2_).sum(1);a12=(e1*e2_).sum(1);D_=a11*a22-a12**2+1e-18;gE=e1*((d1*a22-d2*a12)/D_)[:,None]+e2_*((d2*a11-d1*a12)/D_)[:,None];gE/=np.maximum(np.linalg.norm(gE,axis=1),1)[:,None]
        sd=ed-1.5;sl=np.where(st>.4,-np.clip(sd/.8,-1,1)*.7,np.clip(sd/1.4,-1,1)*.45*(np.abs(sd)<1.7)*(gv>.02));nn=nn-gE*sl[:,None]*((ed>0)&(ed<6)&lea)[:,None]
        bev=np.exp(-((ed+z_)/.7)**2)*lea*(ed<11);C*=(1-.45*bev)[:,None]
    nn/=np.linalg.norm(nn,axis=1)[:,None]+1e-9
    C=np.clip(C,0,1);col[q]=np.clip(np.where(C<.0031308,C*12.92,1.055*C**(1/2.4)-.055)*255+.5,0,255)[:,::-1];orm[q]=np.stack([me*255,np.clip(ro,.05,1)*255,np.full(len(q),255.)],1);nor[q]=np.clip((nn*.5+.5)*65535,0,65535)[:,::-1]
    print(c0,flush=True)
em=(ID<0).reshape(R,R).astype('u1')
def grow(x):
    x=x.reshape(R,R,3)
    for _ in range(1):
        k=cv2.dilate(x,np.ones((5,5)));x[em>0]=k[em>0]
    return x
s=[1,1,1]
cv2.imwrite(A[2]+'_0.png',grow(col));cv2.imwrite(A[2]+'_1.png',grow(orm));cv2.imwrite(A[2]+'_2.png',nor.reshape(R,R,3))
g=ok;np.savez(A[2]+'.npz',v=v,f=f,uv=uv,n=n[np.maximum(mp,0)].astype('f4'));print('done')
