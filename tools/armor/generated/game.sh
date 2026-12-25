# game.sh h.npz tier approved out  : cut, bake, export, render beside the picture
cd /tmp/cf; G=g/$4; mkdir -p $G/s $G/p; T=$2
bash g1.sh $1 $G/s $T 2>&1 | grep -vE "libf|libio|Qt|^$|Cannot"
for s in LeatherChest_$T "LeatherShoulders_$T LeatherForearms_$T LeatherGloves_$T" "LeatherLegs_$T LeatherBoots_$T"; do (python3 game2.py /tmp/cf/$G/s /tmp/cf/$G/p $s 2>&1 | grep -E "LODS|Error|error|line") & done; wait
(python3 bl3.py $G/p /tmp/$4_a.jpg q 1.5 2>&1 | grep -iE "error|line") & (python3 bl3.py $G/p /tmp/$4_b.jpg b 1.5 2>&1 | grep -iE "error|line") & (python3 bl3.py $G/p /tmp/$4_c.jpg cs 1 2>&1 | grep -iE "error|line") & wait
python3 -c "
from PIL import Image
a,b=Image.open('/tmp/$4_a.jpg'),Image.open('/tmp/$4_b.jpg');r=Image.new('RGB',(a.width*2,a.height));r.paste(a);r.paste(b,(a.width,0));r.save('/tmp/$4_ab.jpg',quality=95)"
python3 sheet.py $3 /tmp/$4_ab.jpg /tmp/$4_sheet.jpg
