# gH.py look kind : bakes one helmet in the four metals
import os,sys,numpy as np
N,KIND=sys.argv[1],sys.argv[2];z=np.load(f'/tmp/cf/looks/{N}/hh.npz');n=len(z['v']);v=z['v'].astype(float);f=z['f']
hv=dict(v=v,f=f,uv=np.zeros((n,2)),lab=z['lab'],mat=z['mat'],rat=np.ones((n,3)),wp=np.zeros(n),wn=np.zeros((n,3)),tag=np.zeros(n,int),brass=np.zeros(n,bool),flat=np.ones((n,3)),pm=np.ones((1,3)),tagname=np.array(['x']));np.savez(f'/tmp/{N}_h.npz',**hv)
import looks;looks.LOOKS[N]=dict(kind='',tier='',glove=(0,0,0),boot=(.3,.1));os.environ['LOOK']=N
OUT=f'/tmp/cf/g/helm/s';sys.argv=['x',f'/tmp/{N}_h.npz',OUT,'T','Gloves']
s=open('/tmp/cf/gameL.py').read().split("if __name__=='__main__'")[0]
s=s.replace("occ=trimesh.util.concatenate(occ)","occ=[trimesh.Trimesh(*decim(part([14]),20000),process=False)];occ=trimesh.util.concatenate(occ)")
s=s.replace("def shell(P,n,th=.0024):","""def soft(x,F,n):
    import fast_simplification as fs
    _,ix,inv=np.unique(np.round(x*2e5).astype('i8'),axis=0,return_index=True,return_inverse=True);g=inv.ravel()[F];g=g[(g[:,0]!=g[:,1])&(g[:,1]!=g[:,2])&(g[:,0]!=g[:,2])];u=np.unique(g);m=np.full(len(ix),-1);m[u]=np.arange(len(u));c=x[ix][u];g=m[g];o=c.mean(0);v,f=((c-o)*1000).astype('f4'),g.astype('i4')
    for q in (1,2,2.5,3,3.3,3.6,3.9,4.1,4.3,4.5):
        if len(f)>n*1.03: v,f=fs.simplify(v,f,target_count=n,agg=q)
    print('plate',len(F),n,len(f));return v.astype('f8')/1000+o,f.astype('i8')
def hshell(P,n,th=.0015):
    assert len(P['v'])==len(HZ['v']);x=P['v'];F=HZ['f'];V=[HZ['lv']];O=[HZ['lf']];k0=len(V[0]);pl=[i for i in range(len(HZ['solid'])) if not HZ['solid'][i]];ar={i:trimesh.Trimesh(x,F[HZ['pid']==i],process=False).area for i in pl};tot=sum(ar.values())
    for i in pl:
        o=F[HZ['pid']==i];v,f=soft(x,o,max(int(9500*ar[i]/tot),1500));N=smooth(vnorm(v,f),graph(v,f),2);N/=np.linalg.norm(N,axis=1)[:,None]+1e-9
        vi,fi=v-N*th,f[:,::-1];e=np.r_[f[:,:2],f[:,1:],f[:,[2,0]]];es=set(map(tuple,e.tolist()));bd=np.array([q for q in es if (q[1],q[0]) not in es]).reshape(-1,2);k=len(v);side=np.r_[np.c_[bd[:,1],bd[:,0],bd[:,0]+k],np.c_[bd[:,1],bd[:,0]+k,bd[:,1]+k]];V.append(np.r_[v,vi]);O.append(np.r_[f,fi+k,side]+k0);k0+=2*k
    V=np.concatenate(V);F2=np.concatenate(O);print('low',len(F2));return V,F2
def shell(P,n,th=.0024):""").replace("def decim(P,n):\n","def decim(P,n):\n    if len(P['lab']) and P['lab'][P['f'][0,0]]==14 and n<60000: return hshell(P,n)\n",1)
s=s.replace("    if l==1:\n","""    if l==14:      # turns with the head; a neck ring or the hood's lower part bends with the neck
        # her own neck is shared between spine_04 and head only, so these follow the same numbers
        rr=np.hypot(v[:,0],v[:,1]+.004);t=(rr<.12)*1. if N0=='h5b_coif' else ((rr<.069)&(z<1.5835))*1. if N0=='h1b_slit' else 0*z;a=t*(1-np.interp(z,[1.46,1.49,1.52,1.55],[.08,.37,.71,1.]));R[:,BI['spine_04']]=a;R[:,BI['head']]=1-a
    elif l==1:\n""",1)
N0=N;HZ={k:z[k] for k in ('v','f','lv','lf','pid','solid')};exec(s)
import pntL
k=(v[:,2]<1.74);th=np.arctan2(v[k][:,0],-(v[k][:,1]+.02));a=np.linspace(-np.pi,np.pi,181);r=np.array([np.median(np.hypot(v[k][:,0],v[k][:,1]+.02)[np.abs(th-q)<.06]) if (np.abs(th-q)<.06).any() else .11 for q in a]);p=np.c_[np.sin(a)*r,-np.cos(a)*r];S=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];pntL.PROF=(a,S);pntL.LK=N;pntL.PITCH=(.0074,.0084)
P=part([14]);nt={'HelmetClosed':26000,'HelmetOpen':26000,'HelmetCrown':22000,'HelmetMail':26000}[KIND]
v_,f_=decim(P,nt);decim=lambda P,n:(v_,f_)
for T,st,go,ma,rg in (('T1_Common',(.105,.103,.102),(.155,.140,.120),(.15,.15,.15),.20),('T2_Magical',(.54,.54,.545),(.60,.45,.22),(.22,.22,.23),0.),('T3_Arcane',(.115,.127,.185),(.36,.37,.42),(.15,.155,.19),.04),('T4_Mythical',(.72,.71,.68),(.66,.50,.24),(.74,.75,.76),0.)):
    pntL.STEEL,pntL.GOLD,pntL.PM_M[N]=map(np.array,(st,go,ma));o=pntL.shade
    def sh(a,n,T_,w,o=o,rg=rg):
        C,me,ro,nn,P_=o(a,n,T_,w);return C,me,np.clip(ro+rg,0,1),nn,P_
    pnt.shade=sh;build(f'{KIND}_{T}',[(14,P,nt)],2048,False);pnt.shade=o
