cd /tmp/cf; P=/home/user/look/v/bin/python; bash gL.sh $1 lab; $P - $1 <<'X'
import numpy as np,sys
D=f'looks/{sys.argv[1]}/';a=dict(np.load(D+'h.npz'));b=dict(np.load(D+'hw.npz'))
assert len(a['v'])==len(b['v'])
for k in ('rat','wp','mat','tag','pm','tagname'): b[k]=a[k]
np.savez(D+'hw.npz',**b);print('ok',sys.argv[1])
X
