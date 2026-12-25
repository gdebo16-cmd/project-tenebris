# part.sh look "Legs,Boots" : bakes only some pieces again and renders the sheet and poses
cd /tmp/cf; P=/home/user/look/v/bin/python; N=$1; T=$($P -c "from looks import LOOKS as L;print(L['$N']['tier'])"); K=$($P -c "from looks import LOOKS as L;print(L['$N']['kind'])"); G=g/$N; export LOOK=$N
for p in ${2//;/ }; do ($P gameL.py looks/$N/hw.npz $G/s $T $p > $G/s/p.log 2>&1 || tail -5 $G/s/p.log; for q in ${p//,/ }; do python3 game2.py /tmp/cf/$G/s /tmp/cf/$G/p ${K}${q}_$T 2>&1 | grep -E "LODS|rror"; done) & [ -n "$SEQ" ] && wait; done; wait
rm -f $G/s/*.np?; sed 's/^case "\$S" in \*game.*$//; s/for s in .*done; wait//' gL.sh > gLr.sh; bash gLr.sh $N out; bash poses.sh $G/p /tmp/${N}_poses.jpg; echo part done $N
