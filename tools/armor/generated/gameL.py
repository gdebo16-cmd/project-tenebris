# game1.py high.npz outdir name : cuts the dense set into the six worn pieces, reduces, unwraps, bakes maps, gives bone weights
import sys,os,ctypes,time,numpy as np,cv2,trimesh,xatlas,scipy.sparse as sp
from scipy.spatial import cKDTree
from trimesh.ray.ray_pyembree import RayMeshIntersector as RR
from sheetlib import *;import pntL as pnt;from looks import LOOKS;LK=os.environ['LOOK'];K_=LOOKS[LK];KD=K_['kind']
A=sys.argv[1:];OUT=A[1];os.makedirs(OUT,exist_ok=True);only=A[3].split(',') if len(A)>3 else None;t0=time.time()
H={k:v for k,v in np.load(A[0]).items()};H['v']=H['v'].astype('f8');H['f']=H['f'].astype('i8')
B=np.load('/home/user/w/body.npz');BN=[str(x) for x in B['bones']];BI={b:i for i,b in enumerate(BN)};HD=lambda b:B['rest'][BI[b]][:3,3];s01=lambda x:(lambda t:t*t*(3-2*t))(np.clip(x,0,1))
bv=B['body_v'].astype('f8');bt=B['body_t'].astype('i8');bW=np.zeros((len(bv),len(BN)),'f4')
for k in range(B['body_j'].shape[1]):np.add.at(bW,(np.arange(len(bv)),B['body_j'][:,k]),B['body_w'][:,k])
DOM=np.array(BN)[bW.argmax(1)]
def vnorm(v,f):
    t=v[f];g=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);n=np.zeros_like(v)
    for k in range(3):np.add.at(n,f[:,k],g)
    return n/(np.linalg.norm(n,axis=1)[:,None]+1e-15)
def graph(v,f):
    _,ix,inv=np.unique(np.round(v*1e5).astype('i8'),axis=0,return_index=True,return_inverse=True);inv=inv.ravel();g=inv[f];e=np.r_[g[:,:2],g[:,1:],g[:,[2,0]]];m=len(ix);G=sp.coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(m,m)).tocsr();G.data[:]=1;G=sp.diags(1/np.maximum(np.asarray(G.sum(1)).ravel(),1))@G;return G,ix,inv,np.median(np.linalg.norm(v[f[:,0]]-v[f[:,1]],axis=1))
def smooth(x,g,mm):
    G,ix,inv,el=g;y=x[ix]
    for _ in range(max(1,int(2*(mm/1000/el)**2))):y=.5*y+.5*(G@y)
    return y[inv]
bn=vnorm(bv,bt);KT=cKDTree(bv)
# --- nothing of hers may stick through: push the dense set out where it dips under her skin
lab=H['lab'];lab[lab==5]=0;need=np.select([np.isin(lab,(1,)),np.isin(lab,(2,10)),lab==11,lab==4,lab==3],[.0065,.0085 if LK=='m4_gold' else .0050,.0042,.0055,.0075],0);need=need+(np.where(lab==10,.0065,0)+np.where(lab==11,.0125,0))*s01((H['v'][:,2]-.38)/.05)*s01((.70-H['v'][:,2])/.08)*s01((.03-H['v'][:,1])/.05);dd,ii=KT.query(H['v'],k=3,workers=4);w=1/(dd+1e-4);w/=w.sum(1)[:,None];nn=(bn[ii]*w[...,None]).sum(1);nn/=np.linalg.norm(nn,axis=1)[:,None];sd=((H['v']-(bv[ii]*w[...,None]).sum(1))*nn).sum(1);push=np.where((need>0)&(dd[:,0]<.045)&(sd<need)&(sd>-.03),need-sd,0)
n0=len(H['v']);HV=('ed','al','dp');nv=len(H['v']);[H.__setitem__(k,np.zeros(nv)) for k in HV];H['cl']=np.zeros(nv,int);PMAT={k:H.pop(k) for k in ('pm','tagname')};f0=H['f'][(H['f']<n0).all(1)];g=graph(H['v'][:n0],f0);e_=smooth(push[:n0],g,5);
for _ in range(3): e_=smooth(np.maximum(e_,push[:n0]),g,4)
H['v'][:n0]+=nn[:n0]*e_[:,None];
_b=np.where(lab==11)[0];_t=np.where(lab==10)[0]
if len(_b) and len(_t): # trousers inside the boots lie close to the leg, so they never show through
    zt=np.percentile(H['v'][_b][:,2],99.5)-.02;_t=_t[H['v'][_t][:,2]<zt];_t=_t[H['new'][_t]==0] if 'new' in H else _t;q=cKDTree(H['v'][_b]).query(H['v'][_t],distance_upper_bound=.016,workers=4)[0];_t=_t[np.isfinite(q)];H['v'][_t]-=nn[_t]*np.maximum(sd[_t]+np.where(_t<n0,e_[np.minimum(_t,n0-1)],0)-.0012,0)[:,None];print('trousers tucked',len(_t))
print('pushed out: share',(push>0).mean().round(3),'most mm',(push.max()*1000).round(1),'median of pushed',np.median(push[push>0]*1000).round(1))
def part(sel): f=H['f'][np.isin(lab[H['f'][:,0]],sel)];u=np.unique(f);m=np.full(len(lab),-1);m[u]=np.arange(len(u));P={k:H[k][u] for k in H if k!='f' and len(H[k])==len(lab)};P['f']=m[f];return P
_bt=H['v'][lab==11];KB=cKDTree(_bt) if len(_bt) else None
def skin(keep,off,cl,it=2,soft=0,own=1.,FC=(.1,.1,.1),MT=1):
    f=bt[keep(bv)[bt].all(1)];u=np.unique(f);m=np.full(len(bv),-1);m[u]=np.arange(len(u));v=bv[u]+bn[u]*np.where((bv[u][:,2]<1.24)&(bv[u][:,2]>1.03)&(np.abs(bv[u][:,0])<.2),.002,off+.0022*((np.abs(bv[u][:,0])>.09)&(bv[u][:,2]>1.17)&(bv[u][:,2]<1.44)&(np.abs(bv[u][:,0])<.25)))[:,None];f=m[f];
    if KB is not None and MT==1: kn=s01((v[:,2]-.40)/.05)*s01((.66-v[:,2])/.08)*s01((.02-v[:,1])/.04);q=(v[:,2]<np.percentile(_bt[:,2],99.5)-.01)&(KB.query(v)[0]<.02)&(kn<.3);hip=(np.median(v[:,2])<.9)*(LK=='m4_gold')*s01((v[:,2]-.74)/.06);v=v-bn[u]*(np.maximum(q,hip)*(off-.0008)-kn*.004)[:,None]
    if soft: v=v+0;g=graph(v,f);v=smooth(v,g,soft)
    for _ in range(it): v,f=trimesh.remesh.subdivide(v,f)
    k=len(v);one=np.ones(k);return dict(v=v,f=f,lab=np.full(k,13),cl=np.where((v[:,2]>1.05)&(v[:,2]<1.27)&(np.abs(v[:,0])<.22),0,cl),ed=one*.05,al=one*0,dp=one*0,wp=one*0,rat=np.ones((k,3)),uv=np.zeros((k,2)),mat=np.full(k,MT),tag=np.zeros(k,int),wn=np.zeros((k,3)),flat=np.tile(FC,(k,1)),brass=np.zeros(k,bool))
def sleeve(P):
    d,i=KT.query(P['v'],k=4,workers=4);tor=np.array([b.startswith(('spine','pelvis','clavicle')) for b in BN]);s=bW[i].mean(1)[:,tor].sum(1)*(P['v'][:,2]<1.42);p_=mx(P['v'])-UA;q_=np.linalg.norm(p_-np.clip(p_@ud,0,np.linalg.norm(EL-UA))[:,None]*ud,axis=1);s=np.maximum(s,np.clip((q_-.094)/.02,0,1)*((p_@ud)<.20)*(P['v'][:,2]<1.42));s=smooth(s,graph(P['v'],P['f']),14);f=P['f'][(s[P['f']]<.38).all(1)];Q=dict(P);Q['f']=f
    n=(bn[i]).mean(1);n/=np.linalg.norm(n,axis=1)[:,None];h=((P['v']-bv[i].mean(1))*n).sum(1);k=s01((s-.12)/.28);Q['v']=P['v']-n*(k*np.maximum(h-.0045,0))[:,None];return Q
def lip(a,bs,reach=.024,deep=.0035):
    F=H['f'];la=lab[F[:,0]];fa=F[la==a];Va=np.unique(fa);out=[fa];pos=H['v'].copy()
    for b in bs:
        fb=F[la==b]
        if not len(fb): continue
        Vb=np.unique(fb);dv,_=cKDTree(H['v'][Va]).query(H['v'][Vb],distance_upper_bound=reach*1.2,workers=4);near=np.full(len(lab),9.);near[Vb]=dv;k=(near[fb]<reach).all(1);fb=fb[k];u=np.unique(fb);pos[u]=pos[u]-HN[u]*(deep*s01(near[u]/.006))[:,None];out.append(fb)
    f=np.concatenate(out);u=np.unique(f);m=np.full(len(lab),-1);m[u]=np.arange(len(u));P={k:H[k][u] for k in H if k!='f' and len(H[k])==len(lab)};P['v']=pos[u];P['f']=m[f];P['lab']=np.full(len(u),a);return P
def mirrorp(P): Q=dict(P);Q['v']=P['v']*[-1,1,1];Q['f']=P['f'][:,::-1];return Q
def half(P,sg):
    k=(P['v'][P['f']][:,:,0]*sg>.0).all(1);f=P['f'][k];u=np.unique(f);m=np.full(len(P['v']),-1);m[u]=np.arange(len(u));Q={q:P[q][u] for q in P if q!='f'};Q['f']=m[f];return mirrorp(Q) if sg<0 else Q
SK=1.05
def shell(P,n,th=.0024): # plates and bracers: only the outer side is reduced; the inner side is its copy, so thin plates never tear
    F=P['f'];x=P['v'];fn=np.cross(x[F[:,1]]-x[F[:,0]],x[F[:,2]]-x[F[:,0]]);l=P['lab'][F[0,0]];c=x[F].mean(1);a=mx(c);sg=np.where(c[:,[0]]<0,-1.,1.)*[1,0,0]+[0,1,1]
    if l==3: t0_=(a-UA)@ud;o_=a-(UA+ud*np.clip(t0_,.03,9)[:,None]-np.array([.03,0,.03])*(1-s01((t0_-.04)/.08))[:,None])
    else: o_=a-EL;o_-=(o_@fd)[:,None]*fd
    o_=o_*sg;q=(fn*o_).sum(1)/(np.linalg.norm(fn,axis=1)*np.linalg.norm(o_,axis=1)+1e-15);o=F[q>-.12]
    if l==4: d_=np.linalg.norm(o_[q>-.12],axis=1);t_=((a-EL)@fd)[q>-.12];b=(t_*100).astype(int).clip(0,40);md=np.array([np.percentile(d_[b==i],60) if (b==i).sum()>20 else 0 for i in range(41)]);o=o[d_>.62*md[b]]
    G,ix,inv,_=graph(x,o);_,co=sp.csgraph.connected_components(G);fc=co[inv[o[:,0]]];cnt=np.bincount(fc);o=o[cnt[fc]>400]
    v,f=decim(dict(v=x,f=o,lab=[]),n*6//11);N=smooth(vnorm(v,f),graph(v,f),2);N/=np.linalg.norm(N,axis=1)[:,None]+1e-9;e=np.r_[f[:,:2],f[:,1:],f[:,[2,0]]];es=set(map(tuple,e.tolist()));bd=np.array([z for z in es if (z[1],z[0]) not in es]);k=len(v);side=np.r_[np.c_[bd[:,1],bd[:,0],bd[:,0]+k],np.c_[bd[:,1],bd[:,0]+k,bd[:,1]+k]];return np.r_[v,v-N*th],np.r_[f,f[:,::-1]+k,side]
def plug(v,f,most=14,wide=.03): # closes the pinholes the reduction leaves
    e=np.r_[f[:,:2],f[:,1:],f[:,[2,0]]];es=set(map(tuple,e.tolist()));nx={}
    for a,b in es:
        if (b,a) not in es: nx.setdefault(b,[]).append(a)
    add=[];used=set()
    for s0 in list(nx):
        if s0 in used: continue
        L=[s0];c=s0
        while len(L)<=most and len(nx.get(c,()))==1:
            c=nx[c][0]
            if c==s0: break
            L.append(c)
        if c==s0 and 3<=len(L)<=most and np.ptp(v[L],0).max()<wide: add+=[(L[0],L[i],L[i+1]) for i in range(1,len(L)-1)];used|=set(L)
    print('pinholes closed',len(add));return v,np.r_[f,np.array(add,f.dtype).reshape(-1,3)]
def LOW(l): f=H['lf'][(H['ll'][H['lf']]==l).all(1)];return H['lv'],f
def decim(P,n):
    if 'new' in P and len(P['lab']) and (P['new'][P['f'][:,0]]>0).any(): # modelled parts bring their own light mesh
        Q={k:P[k] for k in P if k!='new'};Q['f']=P['f'][P['new'][P['f'][:,0]]==0];a,b=decim0(Q,n) if len(Q['f'])>50 else (np.zeros((0,3)),np.zeros((0,3),int));c,d=LOW(P['lab'][P['f'][0,0]]);u=np.unique(d)
        if P['lab'][P['f'][0,0]] in (3,4) and abs(c[u][:,0].mean())>.05 and c[u][:,0].mean()*(a[:,0].mean() if len(a) else P['v'][:,0].mean())<0: c=c*[-1,1,1];d=d[:,::-1]   # the shoulder is made once and mirrored
        if P['lab'][P['f'][0,0]] in (3,4,11): d=d[(c[d][:,:,0].mean(1)*(a[:,0].mean() if len(a) else P['v'][:,0].mean()))>0];u=np.unique(d)   # these pieces are made as one half
        m=np.full(len(c),-1);m[u]=np.arange(len(u));return np.r_[a,c[u]],np.r_[b,m[d]+len(a)]
    return decim0({k:P[k] for k in P if k!='new'},n)
def decim0(P,n):
    if len(P['lab']) and P['lab'][P['f'][0,0]] in (3,4) and n<60000: return shell(P,n)
    if len(P['lab']) and P['lab'][P['f'][0,0]]==1 and n<60000:
        F=P['f'];x=P['v'];F=F[P['new'][F[:,0]]==0] if 'new' in P else F;fn=np.cross(x[F[:,1]]-x[F[:,0]],x[F[:,2]]-x[F[:,0]]);c=x[F].mean(1);zz=c[:,2];c=c*[1,1,0]+[0,.02,0];q=(fn*c).sum(1)/(np.linalg.norm(fn,axis=1)*np.linalg.norm(c,axis=1)+1e-15);o=F[(q>-.15)|(zz>SK)];G,ix,inv,_=graph(x,o);_,co=sp.csgraph.connected_components(G);fc=co[inv[o[:,0]]];cnt=np.bincount(fc);o=o[cnt[fc]>250]
        v,f=plug(*decim(dict(v=x,f=o,lab=[]),n));N=vnorm(v,f);lo=(v[f][:,:,2]<SK).all(1);fi=f[lo];e=np.r_[f[:,:2],f[:,1:],f[:,[2,0]]];es=set(map(tuple,e.tolist()));bd=np.array([z for z in es if (z[1],z[0]) not in es and v[z[0],2]<SK and v[z[1],2]<SK]);k=len(v);side=np.r_[np.c_[bd[:,1],bd[:,0],bd[:,0]+k],np.c_[bd[:,1],bd[:,0]+k,bd[:,1]+k]] if len(bd) else np.zeros((0,3),'i8');V=np.r_[v,v-N*.0024];F=np.r_[f,fi[:,::-1]+k,side];
        if 'new' in P: q_=LOW(1);F=np.r_[F,q_[1]+len(V)];V=np.r_[V,q_[0]]   # P.get('new'): modelled parts bring their own light mesh
        u=np.unique(F);m=np.full(len(V),-1);m[u]=np.arange(len(u));return V[u],m[F]
    if len(P['lab']) and P['lab'][P['f'][0,0]] in (7,9,12) and n<len(P['f']): # thin two-sided sheets: the outer side is reduced, the inner side is its copy, so they can never cross
        F=P['f'];x=P['v'];fn=np.cross(x[F[:,1]]-x[F[:,0]],x[F[:,2]]-x[F[:,0]]);c=x[F].mean(1)*[1,1,0]+[0,.02,0];q=(fn*c).sum(1)/(np.linalg.norm(fn,axis=1)*np.linalg.norm(c,axis=1)+1e-15);br=P['brass'][F[:,0]];o=F[(q>-.15)|br];G,ix,inv,_=graph(x,o);_,co=sp.csgraph.connected_components(G);fc=co[inv[o[:,0]]];cnt=np.bincount(fc);o=o[(cnt[fc]>.02*len(o))|(P['brass'][o[:,0]]&(cnt[fc]>60))]
        v,f=decim(dict(v=x,f=o,lab=[]),n//2);N=vnorm(v,f);e=np.r_[f[:,:2],f[:,1:],f[:,[2,0]]];es=set(map(tuple,e.tolist()));bd=np.array([z for z in es if (z[1],z[0]) not in es]);k=len(v);side=np.r_[np.c_[bd[:,1],bd[:,0],bd[:,0]+k],np.c_[bd[:,1],bd[:,0]+k,bd[:,1]+k]] if len(bd) else np.zeros((0,3),'i8');return np.r_[v,v-N*.0024],np.r_[f,f[:,::-1]+k,side]
    if n>=len(P['f']): return P['v'],P['f']
    import fast_simplification as fs
    _,ix,inv=np.unique(np.round(P['v']*2e5).astype('i8'),axis=0,return_index=True,return_inverse=True);g=inv.ravel()[P['f']];g=g[(g[:,0]!=g[:,1])&(g[:,1]!=g[:,2])&(g[:,0]!=g[:,2])];c=P['v'][ix];o=c.mean(0)
    v,f=((c-o)*1000).astype('f4'),g.astype('i4')
    for q in (3.6,3.9,4.1,4.3,4.5,4.7,4.9,5.1,5.4,5.7,6,6.5,7,8,10):
        if len(f)>n*1.02: v,f=fs.simplify(v,f,target_count=int(n*float(os.environ.get('NM',1))),agg=q)
    return v.astype('f8')/1000+o,f.astype('i8')
UA,EL,HA=HD('upperarm_l'),HD('lowerarm_l'),HD('hand_l');ud=(EL-UA)/np.linalg.norm(EL-UA);fd=(HA-EL)/np.linalg.norm(HA-EL);FL=np.linalg.norm(HA-EL);mx=lambda p:np.abs(p[:,[0]])*[1,0,0]+p*[0,1,1]
small=np.array([d.startswith(('hand','index','middle','ring','pinky','thumb','wrist')) for d in DOM])
def weights(v,f,l,sleeve=0):
    n=len(v);d,i=KT.query(v,k=4,workers=4);w=1/(d+1e-4)**2;w/=w.sum(1)[:,None];W=np.zeros((n,len(BN)),'f4')
    for k in range(4): W+=bW[i[:,k]]*w[:,[k]]
    g=graph(v,f);S=np.array(BN)
    def only(fn,mm):
        k=np.array([fn(b) for b in BN]);Q=W*k;s=Q.sum(1);bad=s<.02;Q/=np.maximum(s,1e-6)[:,None]
        if bad.any(): Q[bad]=Q[~bad][cKDTree(v[~bad]).query(v[bad])[1]]
        return smooth(Q,g,mm)
    z=v[:,2];R=np.zeros_like(W);side=s01((v[:,0]+.07)/.14)
    if l==1:
        R=only(lambda b:b.startswith(('spine','pelvis','clavicle','neck')),22);t=s01((z-1.485)/.04)[:,None]*(np.hypot(v[:,0],v[:,1])<.10)[:,None];C=np.zeros_like(R);C[:,BI['spine_05']]=.75;C[:,BI['neck_01']]=.25;R=R*(1-t)+C*t
        T=np.zeros_like(R);fr=s01((.10-v[:,1])/.14);s=fr*s01((1.075-z)/.24)*.97+(1-fr)*s01((1.09-z)/.50)*(.95 if LK=='m4_gold' else .72);sd_=s01((v[:,0]+.075)/.15);T[:,BI['pelvis']]=1-s;T[:,BI['thigh_l']]=s*sd_;T[:,BI['thigh_r']]=s*(1-sd_);q=s01((1.12-z)/.09)[:,None];R=R*(1-q)+T*q
    elif l==13: R=W.copy()
    elif l==2: R=only(lambda b:b.startswith(('upperarm','lowerarm','clavicle','hand')),9)
    elif l==10: R=only(lambda b:True,7)
    elif l==11: R=only(lambda b:b.startswith(('calf','foot','ball','ankle')) or 'toe' in b,9)
    elif l==5: R=W
    elif l==3:
        t=(mx(v)-UA)@ud;x=s01((t+.03)/.17)
        for q,m in (('l',v[:,0]>0),('r',v[:,0]<=0)): R[m,BI['clavicle_'+q]]=1-x[m];R[m,BI['upperarm_'+q]]=x[m]
    elif l==4:
        for q,m in (('l',v[:,0]>0),('r',v[:,0]<=0)): R[m,BI['lowerarm_'+q]]=.55;R[m,BI['lowerarm_twist_01_'+q]]=.45
    elif l==6: R=only(lambda b:b in('pelvis','spine_01','spine_02'),35)
    elif l in(7,8,9,12):
        s={7:s01((1.08-z)/.55)*.62,9:s01((1.08-z)/.52)*.68,8:s01((1.07-z)/.33)*.80,12:s01((1.07-z)/.34)*.86}[l];sd_=s01((v[:,0]+(.09 if l in(7,9) else .05))/(.18 if l in(7,9) else .10));R[:,BI['pelvis']]=1-s;R[:,BI['thigh_l']]=s*sd_;R[:,BI['thigh_r']]=s*(1-sd_)
    return R/np.maximum(R.sum(1),1e-6)[:,None]
HN=smooth(vnorm(H['v'],H['f']),graph(H['v'],H['f']),3);HN/=np.linalg.norm(HN,axis=1)[:,None]+1e-9
LIPS={1:(3,2),2:(3,4),10:(11,1) if LK not in('l3_scout','m3b_plain') else (1,),11:(10,) if LK in('l3_scout','m3b_plain') else ()}
LN=sum([{'Chest':[1,2],'Shoulders':[3],'Forearms':[4],'Gloves':[],'Legs':[10],'Boots':[11]}[q] for q in (only or ['Chest','Shoulders','Forearms','Legs','Boots'])],[])
NT={1:36000,2:9000,3:22000,4:16000,10:12000,11:24000}
def seen(P,l):  # leave out surfaces nobody can ever see: insides of the generated lumps
    v,f=decim(P,min(len(P['f']),90000));c=v[f].mean(1);n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);n/=np.linalg.norm(n,axis=1)[:,None]+1e-15;r=RR(trimesh.util.concatenate([trimesh.Trimesh(v,f,process=False),trimesh.Trimesh(bv-bn*.004,bt,process=False)]));ok=np.zeros(len(f),bool);R_=np.random.RandomState(3)
    for s in range(36):
        k=np.where(~ok)[0];d=R_.normal(size=(len(k),3));d/=np.linalg.norm(d,axis=1)[:,None];d=n[k]+d*.97;d/=np.linalg.norm(d,axis=1)[:,None];ok[k[~r.intersects_any(c[k]+n[k]*4e-4,d)]]=True
    ok|=cKDTree(c[ok]).query(c,distance_upper_bound=.007)[0]<.007
    N=vnorm(P['v'],P['f'])[P['f']].mean(1);C=P['v'][P['f']].mean(1);q,j=cKDTree(np.c_[c,n*.004]).query(np.c_[C,N/(np.linalg.norm(N,axis=1)[:,None]+1e-15)*.004],k=6,workers=4);keep=ok[j].any(1);f2=P['f'][keep]
    G,ix,inv,_=graph(P['v'],f2);nc,co=sp.csgraph.connected_components(G);fc=co[inv[f2[:,0]]];cnt=np.bincount(fc,minlength=nc);brass=P['brass'][f2[:,0]];f2=f2[(cnt[fc]>900)|(brass&(cnt[fc]>60))];Q=dict(P);Q['f']=f2;print('part',l,'seen',round(keep.mean(),2),'kept',len(f2),'of',len(P['f']));return Q
PC={}
for l in NT:
    if (lab==l).any() and (not only or l in LN): PC[l]=seen(lip(l,LIPS.get(l,())),l)
occ=[]
for l in NT:
    if (lab==l).any(): occ.append(trimesh.Trimesh(*decim(PC.get(l) or part([l]),NT[l]),process=False))
occ=trimesh.util.concatenate(occ);OF=np.array(occ.face_normals);occ=RR(occ);print('ready',round(time.time()-t0));sys.stdout.flush()
L=ctypes.CDLL('/tmp/cf/ras.so');rs=np.random.RandomState(1)
def raster(uv,f,R):
    ID=np.full(R*R,-1,'i4');BB=np.zeros((R*R,3),'f4');U=uv[f].astype('f4').copy(order='C');q=lambda x:x.ctypes.data_as(ctypes.c_void_p);L.ras(R,len(f),q(U),q(ID),q(BB));i=np.where(ID>=0)[0];b=BB[i];return i,ID[i],np.stack([1-b[:,0]-b[:,1],b[:,0],b[:,1]],1)
def build(name,parts,R,mirrored,res_ao=1024):
    """parts: (label, dense part, triangles)"""
    VV,FF,LL,WW,SRC,o=[],[],[],[],[],0;at=xatlas.Atlas();pieces=[]
    for l,P,n in parts:
        v,f=decim(P,n);W=weights(v,f,l);N=vnorm(v,f);fnn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);c=v[f].mean(1);rad=c*[1,1,0]+[0,.02,0];back=((fnn*rad).sum(1)<0)&(c[:,2]<SK) if l==1 else np.arange(len(f))>=(len(f)*6//13) if False else np.zeros(len(f),bool)
        for s,k in ((1.,~back),(.42,back)):
            if k.sum()==0: continue
            g=f[k];u=np.unique(g);m=np.full(len(v),-1);m[u]=np.arange(len(u));pieces.append((l,P,v[u],m[g],N[u],W[u],s))
    for l,P,v,f,N,W,s in pieces: at.add_mesh((v*s*100).astype('f4'),f.astype('u4'))
    co=xatlas.ChartOptions();co.max_iterations=2;co.max_cost=3.;po=xatlas.PackOptions();po.resolution=R;po.padding=4 if R<4000 else 6;po.bilinear=True;po.bruteForce=False;at.generate(co,po);sx=max(at.width,at.height);print(name,'atlas',at.width,at.height,'charts',at.chart_count,round(time.time()-t0));sys.stdout.flush()
    col=np.zeros((R*R,3),'f4');me=np.zeros(R*R,'f4');ro=np.ones(R*R,'f4');nor=np.zeros((R*R,3),'f4');hitn=0;tot=0;posn=np.zeros((R*R,3),'f4');cov=np.zeros(R*R,bool)
    for q,(l,P,v,f,N,W,s) in enumerate(pieces):
        vm,g,uv=at.get_mesh(q);uv=uv*[at.width/sx,at.height/sx];v=v[vm];N=N[vm];W=W[vm];g=g.astype('i8');VV.append(v);FF.append(g+o);LL.append(np.full(len(v),l));WW.append(W);SRC.append((uv,N));o+=len(v)
        i,t,b=raster(uv,g,R);p=(v[g[t]]*b[...,None]).sum(1);n=(N[g[t]]*b[...,None]).sum(1);n/=np.linalg.norm(n,axis=1)[:,None]+1e-12
        mh=trimesh.Trimesh(P['v'],P['f'],process=False);r=RR(mh);nh=vnorm(P['v'],P['f']);T=np.zeros((len(p),3),'i8');w=np.zeros((len(p),3));done=np.zeros(len(p),bool);reach={1:.008,5:.0035,13:.0035}.get(l,.006)
        for up in ((reach,.0012,.022) if l in (1,9) else (reach,.0012)):
            k=np.where(~done)[0]
            if not len(k): break
            loc,ri,ti=r.intersects_location(p[k]+n[k]*up,-n[k],multiple_hits=False);dist=np.linalg.norm(loc-(p[k[ri]]+n[k[ri]]*up),axis=1);ok=(dist<up+reach)&((nh[P['f'][ti]].mean(1)*n[k[ri]]).sum(1)>.2);kk=k[ri[ok]];ti=ti[ok];T[kk]=P['f'][ti];w[kk]=trimesh.triangles.points_to_barycentric(P['v'][P['f'][ti]],loc[ok]);done[kk]=True
        hitn+=done.sum();tot+=len(p)
        if (~done).any():
            k=np.where(~done)[0];j=cKDTree(P['v']).query(p[k],workers=4)[1];T[k]=j[:,None];w[k]=[1,0,0]
        w=np.clip(w,0,1);w/=w.sum(1)[:,None]
        for c in range(0,len(p),2000000):
            z=slice(c,c+2000000);C,m_,r_,nn_,_=pnt.shade(P,nh,T[z],w[z]);a=~done[z];nn_[a]=n[z][a];ii_=i[z];col[ii_]=C;me[ii_]=m_;ro[ii_]=r_;nor[ii_]=nn_
        posn[i]=p;cov[i]=True
    print(name,'surface found for',round(hitn/tot,4),round(time.time()-t0));sys.stdout.flush()
    # contact shade, coarse
    r2=R//res_ao*res_ao//res_ao;k=np.where(cov.reshape(R,R)[::r2,::r2].ravel())[0];pp=posn.reshape(R,R,3)[::r2,::r2].reshape(-1,3)[k].astype('f8');nn=nor.reshape(R,R,3)[::r2,::r2].reshape(-1,3)[k];ao=np.zeros(len(k));S=24
    for s in range(S):
        d=rs.normal(size=(len(k),3));d/=np.linalg.norm(d,axis=1)[:,None];d=nn+d*.98;d/=np.linalg.norm(d,axis=1)[:,None];loc,ri,ti=occ.intersects_location(pp+nn*.0025,d,multiple_hits=False);h=np.linalg.norm(loc-pp[ri],axis=1);h=np.where((OF[ti]*d[ri]).sum(1)>0,9,h);x=np.zeros(len(k));x[ri]=np.clip(1-h/.07,0,1);ao+=x/S
    am=np.zeros((R//r2)**2,'f4');am[k]=ao;mk=np.zeros_like(am);mk[k]=1;am=am.reshape(R//r2,-1);mk=mk.reshape(am.shape);am=cv2.GaussianBlur(am,(0,0),1.6)/np.maximum(cv2.GaussianBlur(mk,(0,0),1.6),1e-3);AO=cv2.resize(am,(R,R),interpolation=cv2.INTER_LINEAR)
    from scipy.ndimage import distance_transform_edt as E_
    idx=E_(~cov.reshape(R,R),return_distances=False,return_indices=True);fl=(idx[0]*R+idx[1]).ravel();c8=lambda x:(np.where(x<.0031308,x*12.92,1.055*np.clip(x,1e-6,1)**(1/2.4)-.055)*255+.5).clip(0,255).astype('u1')
    BC=c8(col)[fl].reshape(R,R,3);cv2.imwrite(f'{OUT}/T_{name}_BC.png',BC[...,::-1]);ORM=np.stack([(1-AO.ravel()*.8)*255,ro[fl]*255,me[fl]*255],1).clip(0,255).astype('u1').reshape(R,R,3);cv2.imwrite(f'{OUT}/T_{name}_ORM.png',ORM[...,::-1]);np.save(f'{OUT}/{name}_objn.npy',nor[fl].reshape(R,R,3).astype('f2'))
    half=R==4096 and 'Legs' in name;ed_=np.zeros((R,R,3),'u1');ed_[...,1]=(AO*255).clip(0,255);cv2.imwrite(f'{OUT}/T_{name}_Mask.png',ed_[...,::-1])
    if half: # baked twice as fine, then averaged, so the weave does not turn into spots
        for q in ('BC','ORM','Mask'): p_=f'{OUT}/T_{name}_{q}.png';cv2.imwrite(p_,cv2.resize(cv2.imread(p_),(R//2,R//2),interpolation=cv2.INTER_AREA))
        o_=np.load(f'{OUT}/{name}_objn.npy').astype('f4');np.save(f'{OUT}/{name}_objn.npy',cv2.resize(o_,(R//2,R//2),interpolation=cv2.INTER_AREA).astype('f2'))
    V=np.concatenate(VV);F=np.concatenate(FF);np.savez(f'{OUT}/{name}.npz',v=V.astype('f4'),f=F.astype('i4'),uv=np.concatenate([u for u,_ in SRC]).astype('f4'),n=np.concatenate([n for _,n in SRC]).astype('f4'),lab=np.concatenate(LL),W=np.concatenate(WW),mirrored=mirrored);print(name,'triangles',len(F),'done',round(time.time()-t0));sys.stdout.flush()
if __name__=='__main__':
    T=A[2];arm=lambda p:(mx(p)-EL)@fd
    TX=cv2.cvtColor(cv2.imread(f'/tmp/cf/looks/{LK}/color.jpg'),cv2.COLOR_BGR2RGB);pnt.setup(TX,LK,H,lab,PMAT['pm'])
    slv=pnt.typical(H,lab==2);trs=pnt.typical(H,lab==10) if (lab==10).any() else np.array([.012,.022,.075]);print('under-layer colors',slv.round(3),trs.round(3));GL=K_['glove'];has=lambda l:l in PC
    SL=[('Chest',lambda:[(1,PC[1],26000 if 'new' in H else 40000),(2,sleeve(PC[2]),11000),(13,skin(lambda p:(p[:,2]>1.0)&((p[:,2]<1.40)|(np.hypot(p[:,0],p[:,1])>.075))&(arm(p)<FL-.02)&((np.abs(p[:,0])>.10)|(p[:,2]<1.40)),.0035,2,1,3,FC=slv),6500)],4096,False),
        ('Shoulders',lambda:[(3,half(PC[3],K_.get('sh',-1)),13000)],2048,True),('Forearms',lambda:[(4,half(PC[4],K_.get('fa',-1)),9500)],2048,True),
        ('Gloves',lambda:[(5,skin(lambda p:small[KT.query(p)[1]]&(p[:,0]>0)&(p[:,2]>.6)|((arm(p)>FL-.055)&(p[:,0]>0)&(p[:,0]>.3)),.0024,0,2,1.2,FC=GL,MT=0),10000)],2048,True),
        ('Legs',lambda:([(10,PC[10],13000)] if has(10) else [])+[(13,skin(lambda p:(p[:,2]<1.04)&(p[:,2]>K_.get('hose',max(K_['boot'][0]-.07,.115)))&(np.abs(p[:,0])<.35)&~small[KT.query(p)[1]],.0032,2,1,3,FC=trs),6000)],4096,False),('Boots',lambda:[(11,half(PC[11],-1),14000)],2048,True)]
    for nm,fn,R,mi in SL:
        if only and nm not in only: continue
        build(f'{KD}{nm}_{T}',fn(),R,mi)
