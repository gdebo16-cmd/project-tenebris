cd /tmp/cf;P=/home/user/look/v/bin/python;($P game1.py $1 g/$2/s $3 ${4}Chest 2>&1|grep -E "Error|line|triang")&($P game1.py $1 g/$2/s $3 ${4}Legs 2>&1|grep -E "Error|line|triang") & wait
for s in ${4}Chest ${4}Legs; do (python3 game2.py /tmp/cf/g/$2/s /tmp/cf/g/$2/p ${s}_$3 2>&1 | grep -E "Error|error|line") & done; wait; bash poses.sh g/$2/p /tmp/$2_poses.jpg;python3 -c "
from PIL import Image
a=Image.open('/tmp/ps_raised.jpg').crop((100,0,1100,420)).resize((1600,672));b=Image.open('/tmp/ps_crouch.jpg').crop((150,180,1150,780)).resize((1600,960));r=Image.new('RGB',(1600,1632));r.paste(a);r.paste(b,(0,672));r.save('/tmp/z.jpg')"
