import sys;sys.path.insert(0,'/home/user/w/gsrc');import glob,os
from lib import *;reset();os.chdir('/home/user/w');import on_body as OB;from fit import bv,bt,fv,ft,bj,bw,B;from poses import make,skin
A='/mnt/project-files/gear/armor/';S={'scout':('l3_scout','Leather'),'oxblood':('ox','Leather'),'longcoat':('l2b_ranger','Leather'),'feathers':('l4b_white','Leather'),'iron':('m3b_plain','Mail'),'red':('m1c_hauberk','Mail'),'black':('m2b_black','Mail'),'goldmail':('m4_gold','Mail')}
L={k:[glob.glob(f'/tmp/cf/g/{d}/p/{p}{q}_T*/*.blend')[0] for q in ('Chest','Shoulders')] for k,(d,p) in S.items()}
L['plate']=[glob.glob(f'{A}{q}_T2_*/{q}_T2_*.blend')[0] for q in ('Chest','Shoulders','ArmingJacket')]
for h in ('Closed','Open','Crown','Mail'): L['H_'+h]=glob.glob(f'/tmp/cf/g/helm/p/Helmet{h}_T2_*/*.blend')
L['H_Hood']=glob.glob(f'{A}HelmetHood_T2_*/HelmetHood_T2_*.blend')
P={}
for po in ('stand','run'): P[po]=None if po=='stand' else make(po).solve()
for po,G in P.items(): np.savez(f'/tmp/hc/body_{po}.npz',v=np.r_[bv,fv] if G is None else np.r_[skin(bv,bj,bw,G),skin(fv,B['face_j'],B['face_w'],G)],f=np.r_[bt,ft+len(bv)])
for k,fs in L.items():
    V={p:[] for p in P};F=[];n=0
    for q in fs:
        p=OB.Part(q,0);me=p.ob.data;me.calc_loop_triangles();t=np.zeros(len(me.loop_triangles)*3,int);me.loop_triangles.foreach_get('vertices',t);F.append(t.reshape(-1,3)+n);n+=len(p.v)
        for a,G in P.items(): V[a].append(p.v if G is None else skin(p.v,p.J,p.W,G))
    for a in P: np.savez(f'/tmp/hc/{k}_{a}.npz',v=np.concatenate(V[a]),f=np.concatenate(F))
    print(k,n,flush=True)
