P=/home/user/look/v/bin/python; cd /tmp/cf
$P flat.py w4w.npz lab4.npy w4f.npz; $P attr.py w4w.npz w4 lab4.npy /home/user/look/o/ox_nohair.png /home/user/look/o/l1b_layered.png w4a.npz|grep -v part && $P paint.py w4f.npz w4a.npz p1 8192 2>&1|grep -v "00000" && python3 bl2.py p1,t1 /tmp/r1.jpg qb 1.5 2>&1|grep -iE "error|line"
