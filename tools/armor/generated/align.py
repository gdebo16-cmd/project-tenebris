# align.py look : lays the generated arms and legs exactly on hers (the generator bends limbs a little), before anything is pushed
import sys,numpy as np
from scipy.ndimage import gaussian_filter1d as g1
N=sys.argv[1];D=f'/tmp/cf/looks/{N}/';H=dict(np.load(D+'h.npz'));v=H['v'].astype('f8');lab=H['lab'];B=np.load('/home/user/w/body.npz');BN=[str(x) for x in B['bones']];bv=B['body_v'].astype('f8');HD=lambda b:B['rest'][BN.index(b)][:3,3];DOM=np.array(BN)[B['body_j'][np.arange(len(bv)),B['body_w'].argmax(1)]]
LEGS=[]
s01=lambda x:(lambda t:t*t*(3-2*t))(np.clip(x,0,1))
def ring(P,e1,e2,o): # middle of a cross-section: halfway between its extremes, in 12 directions
    x=np.c_[(P-o)@e1,(P-o)@e2]
    a=np.arange(12)*np.pi/12;d=np.c_[np.cos(a),np.sin(a)];q=x@d.T;m=(np.percentile(q,97,0)+np.percentile(q,3,0))/2;return np.linalg.lstsq(d,m,rcond=None)[0]
out=v.copy()
for sg in (1,-1):
    M=np.array([sg,1,1]);UA,EL,HA=HD('upperarm_l')*M,HD('lowerarm_l')*M,HD('hand_l')*M
    arm=np.isin(lab,(2,4))&(v[:,0]*sg>0);barm=np.array([d.startswith(('upperarm','lowerarm','hand')) for d in DOM])&(bv[:,0]*sg>0)
    ud=(EL-UA)/np.linalg.norm(EL-UA);fd=(HA-EL)/np.linalg.norm(HA-EL);LU=np.linalg.norm(EL-UA);sh=[];st=[]
    def frame(d): a=np.cross(d,[0,1.,0]);a/=np.linalg.norm(a);return a,np.cross(d,a)
    for o,d,ts,off in ((UA,ud,np.arange(.16,LU-.02,.02),0),(EL,fd,np.arange(.03,np.linalg.norm(HA-EL)-.005,.015),LU)):
        e1,e2=frame(d);tg=(v-o)@d;tb=(bv-o)@d
        for t in ts:
            a=v[arm&(np.abs(tg-t)<.010)];b=bv[barm&(np.abs(tb-t)<.010)]
            if len(a)<150 or len(b)<8: continue
            w=ring(b,e1,e2,o)-ring(a,e1,e2,o);sh.append(w[0]*e1+w[1]*e2);st.append(off+t)
    sh,st=np.array(sh),np.array(st);S=np.stack([np.polyval(np.polyfit(np.r_[.0,.05,st],np.r_[0,0,sh[:,k]],3,w=np.r_[8,8,np.ones(len(st))]),np.linspace(0,.60,61)) for k in range(3)],1);print(N,'arm',sg,'shift mm along the arm',(np.linalg.norm(S,axis=1)[::10]*1000).round())
    m=np.isin(lab,(2,3,4))&(v[:,0]*sg>0);p=v[m];tu=(p-UA)@ud;tf=(p-EL)@fd;k=s01((tf+.03)/.06);a_=tu*(1-k)+(LU+tf)*k;a_=np.clip(a_,0,.60);out[m]+=np.stack([np.interp(a_,np.linspace(0,.60,61),S[:,j]) for j in range(3)],1)
    # legs
    leg=np.isin(lab,(10,11))&(v[:,0]*sg>0);bl=np.array([d.startswith(('thigh','calf','foot','ball','ankle')) or 'toe' in d for d in DOM])&(bv[:,0]*sg>0);zs=[];ss=[]
    for z in np.arange(.13,.72,.02):
        a=v[leg&(np.abs(v[:,2]-z)<.010)];b=bv[bl&(np.abs(bv[:,2]-z)<.010)]
        if len(a)<250 or len(b)<8 or np.ptp(a[:,1])<np.ptp(b[:,1])*.85 or np.ptp(a[:,0])<np.ptp(b[:,0])*.85: continue
        zs.append(z);ss.append(ring(b,np.array([1.,0,0]),np.array([0,1.,0]),np.zeros(3))-ring(a,np.array([1.,0,0]),np.array([0,1.,0]),np.zeros(3)))
    a=v[leg&(v[:,2]<.09)];b=bv[bl&(bv[:,2]<.09)];ex=lambda q,k:np.percentile(q[:,k],[1,99]);ay,by=ex(a,1),ex(b,1);fx=ring(b,np.array([1.,0,0]),np.array([0,1.,0]),np.zeros(3))[0]-ring(a,np.array([1.,0,0]),np.array([0,1.,0]),np.zeros(3))[0]
    scy=max((by[1]+.010-(by[0]-.008))/(ay[1]-ay[0]),1.);fy=by[1]+.010-ay[1];ss,zs=np.array(ss),np.array(zs);
    ss=np.stack([g1(np.interp(np.arange(.13,.72,.01),zs,ss[:,k]),4) for k in (0,1)],1);zz=np.arange(.13,.72,.01);print(N,'leg',sg,'shift mm',(ss[::8]*1000).round().tolist(),'foot',(fx*1000).round(),(fy*1000).round(),'longer',round(scy,3))
    LEGS.append(ss);m=leg;z=v[m,2];Sx=np.stack([np.interp(z,zz,ss[:,k]) for k in (0,1)],1);k=(1-s01((z-.07)/.10))[:,None];ftx=np.stack([np.full(len(z),fx),fy+(v[m,1]-ay[1])*(scy-1)],1);w=1-s01((z-.62)/.20)[:,None] if True else 1;out[m,:2]+=(Sx*(1-k)+ftx*k)*w
m=lab==1;z=v[m,2];S=np.mean(LEGS,0);w=1-s01((z-.66)/.30);out[m,:2]+=np.stack([np.interp(z,np.arange(.13,.72,.01),S[:,k]) for k in (0,1)],1)*w[:,None] # skirts go along
f=H['f'];L=lambda x:np.stack([np.linalg.norm(x[f[:,a]]-x[f[:,b]],axis=1) for a,b in ((0,1),(1,2),(2,0))]).max(0);l0,l1=L(v),L(out);lf=lab[f];mix=(lf!=lf[:,:1]).any(1);bad=mix&(l1>2.2*l0)&(l1>.0035)|(l1>4*l0)&(l1>.006);print('bridging faces dropped',bad.sum());H['f']=f[~bad]
H['v']=out.astype('f4');np.savez(D+'h.npz',**H);print('moved most mm',np.linalg.norm(out-v,axis=1).max()*1000)
