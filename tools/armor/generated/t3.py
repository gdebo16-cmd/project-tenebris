import os,sys;os.environ['LOOK']='l3_scout';sys.argv=['x','looks/l3_scout/hw.npz','/tmp/t3','T1','Shoulders,Forearms']
exec(open('gameL.py').read().split("if __name__=='__main__'")[0])
for l in (3,4):
    p=half(PC[l],-1);np.savez(f'/tmp/t3/a{l}.npz',v=p['v'],f=p['f'],lab=np.full(len(p['v']),l))
    q=part([l]);q=half(q,-1);
    for nm,Q in (('seen',p),('all',q)):
        v,f=shell(Q,13000);np.savez(f'/tmp/t3/{nm}{l}.npz',v=v,f=f,lab=np.full(len(v),l));print(nm,l,len(f))
