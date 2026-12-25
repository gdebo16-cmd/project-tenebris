# gL.sh look [steps] : one look from sorted set to picture. steps: lab wrap game out
cd /tmp/cf; P=/home/user/look/v/bin/python; N=$1; D=looks/$N; T=$($P -c "from looks import LOOKS as L;print(L['$N']['tier'])"); K=$($P -c "from looks import LOOKS as L;print(L['$N']['kind'])"); S=${2:-lab wrap game out}; G=g/$N; mkdir -p $G/s $G/p; export LOOK=$N
case "$S" in *lab*) ($P lab.py $N && $P align.py $N) > $D/lab.log 2>&1 || tail -4 $D/lab.log;; esac
case "$S" in *wrap*) $P wrapL.py $D/h.npz $D/hw.npz > $D/wrap.log 2>&1 || tail -4 $D/wrap.log;; esac
case "$S" in *game*) ($P gameL.py $D/hw.npz $G/s $T Chest > $G/s/c.log 2>&1 || tail -5 $G/s/c.log) & ($P gameL.py $D/hw.npz $G/s $T Shoulders,Forearms,Gloves > $G/s/a.log 2>&1 || tail -5 $G/s/a.log) & ($P gameL.py $D/hw.npz $G/s $T Legs,Boots > $G/s/b.log 2>&1 || tail -5 $G/s/b.log) & wait; grep -hE "triangles|under|found" $G/s/*.log;; esac
case "$S" in *out*) for s in ${K}Chest_$T "${K}Shoulders_$T ${K}Forearms_$T ${K}Gloves_$T" "${K}Legs_$T ${K}Boots_$T"; do (python3 game2.py /tmp/cf/$G/s /tmp/cf/$G/p $s 2>&1 | grep -E "LODS|Error|error|line") & done; wait
(python3 bl3.py $G/p /tmp/${N}_a.jpg q 1.5 2>&1 | grep -iE "error|line") & (python3 bl3.py $G/p /tmp/${N}_b.jpg b 1.5 2>&1 | grep -iE "error|line") & (python3 bl3.py $G/p /tmp/${N}_c.jpg cs 1 2>&1 | grep -iE "error|line") & wait
python3 -c "
from PIL import Image
a,b=Image.open('/tmp/${N}_a.jpg'),Image.open('/tmp/${N}_b.jpg');r=Image.new('RGB',(a.width*2,a.height));r.paste(a);r.paste(b,(a.width,0));r.save('/tmp/${N}_ab.jpg',quality=95)"
python3 sheet.py /home/user/look/o/$N.png /tmp/${N}_ab.jpg /tmp/${N}_sheet.jpg;; esac
