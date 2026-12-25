# gH.py look kind : bakes one helmet in the four metals
import os,sys,numpy as np
N,KIND=sys.argv[1],sys.argv[2];z=np.load(f'/tmp/cf/looks/{N}/hh.npz');n=len(z['v']);v=z['v'].astype(float);f=z['f']
from clean import clean;v=clean(v,f,z['mat'])
hv=dict(v=v,f=f,uv=np.zeros((n,2)),lab=z['lab'],mat=z['mat'],rat=np.ones((n,3)),wp=np.zeros(n),wn=np.zeros((n,3)),tag=np.zeros(n,int),brass=np.zeros(n,bool),flat=np.ones((n,3)),pm=np.ones((1,3)),tagname=np.array(['x']));np.savez(f'/tmp/{N}_h.npz',**hv)
import looks;looks.LOOKS[N]=dict(kind='',tier='',glove=(0,0,0),boot=(.3,.1));os.environ['LOOK']=N
OUT=f'/tmp/cf/g/helm/s';sys.argv=['x',f'/tmp/{N}_h.npz',OUT,'T','Gloves']
s=open('/tmp/cf/gameL.py').read().split("if __name__=='__main__'")[0]
s=s.replace("occ=trimesh.util.concatenate(occ)","occ=[trimesh.Trimesh(*decim(part([14]),20000),process=False)];occ=trimesh.util.concatenate(occ)")
s=s.replace("def shell(P,n,th=.0024):","""def hshell(P,n,th=.0022):
    F=P['f'];x=P['v'];fn=np.cross(x[F[:,1]]-x[F[:,0]],x[F[:,2]]-x[F[:,0]]);c=x[F].mean(1);ax=np.c_[c[:,0],c[:,1]+.03,np.maximum(c[:,2]-1.70,-.0)];q=(fn*ax).sum(1)/(np.linalg.norm(fn,axis=1)*np.linalg.norm(ax,axis=1)+1e-15);horn=(c[:,2]>1.748) if KIND=='HelmetCrown' else np.zeros(len(F),bool);o=F[(q>-.2)|horn];G,ix,inv,_=graph(x,o);_,co=sp.csgraph.connected_components(G);fc=co[inv[o[:,0]]];cnt=np.bincount(fc);o=o[cnt[fc]>150]
    v,f=decim(dict(v=x,f=o,lab=[]),n*6//11);Q=smooth(vnorm(v,f),graph(v,f),2);Q/=np.linalg.norm(Q,axis=1)[:,None]+1e-9;fi=f[~((v[f][:,:,2]>1.748).all(1))] if KIND=='HelmetCrown' else f;e=np.r_[f[:,:2],f[:,1:],f[:,[2,0]]];es=set(map(tuple,e.tolist()));bd=np.array([z for z in es if (z[1],z[0]) not in es]).reshape(-1,2);k=len(v);side=np.r_[np.c_[bd[:,1],bd[:,0],bd[:,0]+k],np.c_[bd[:,1],bd[:,0]+k,bd[:,1]+k]];V=np.r_[v,v-Q*th];F2=np.r_[f,fi[:,::-1]+k,side];u=np.unique(F2);m=np.full(len(V),-1);m[u]=np.arange(len(u));return V[u],m[F2]
def shell(P,n,th=.0024):""").replace("def decim(P,n):\n","def decim(P,n):\n    if len(P['lab']) and P['lab'][P['f'][0,0]]==14 and n<60000: return hshell(P,n)\n",1)
s=s.replace("    if l==1:\n","    if l==14: R[:,BI['head']]=1\n    elif l==1:\n",1)
exec(s)
import pntL
k=(v[:,2]<1.74);th=np.arctan2(v[k][:,0],-(v[k][:,1]+.02));a=np.linspace(-np.pi,np.pi,181);r=np.array([np.median(np.hypot(v[k][:,0],v[k][:,1]+.02)[np.abs(th-q)<.06]) if (np.abs(th-q)<.06).any() else .11 for q in a]);p=np.c_[np.sin(a)*r,-np.cos(a)*r];S=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];pntL.PROF=(a,S);pntL.LK=N;pntL.PITCH=(.0074,.0084)
P=part([14]);nt={'HelmetClosed':26000,'HelmetOpen':26000,'HelmetCrown':22000,'HelmetMail':26000}[KIND]
v_,f_=decim(P,nt);decim=lambda P,n:(v_,f_)
for T,st,go,ma,rg in (('T1_Common',(.105,.103,.102),(.155,.140,.120),(.15,.15,.15),.20),('T2_Magical',(.54,.54,.545),(.60,.45,.22),(.22,.22,.23),0.),('T3_Arcane',(.115,.127,.185),(.36,.37,.42),(.15,.155,.19),.04),('T4_Mythical',(.72,.71,.68),(.66,.50,.24),(.74,.75,.76),0.)):
    pntL.STEEL,pntL.GOLD,pntL.PM_M[N]=map(np.array,(st,go,ma));o=pntL.shade
    def sh(a,n,T_,w,o=o,rg=rg):
        C,me,ro,nn,P_=o(a,n,T_,w);return C,me,np.clip(ro+rg,0,1),nn,P_
    pnt.shade=sh;build(f'{KIND}_{T}',[(14,P,nt)],2048,False);pnt.shade=o
