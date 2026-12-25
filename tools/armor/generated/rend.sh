cd /tmp/cf; G=g/$3; T=$1
for s in $4; do (python3 game2.py /tmp/cf/$G/s /tmp/cf/$G/p ${s}_$T 2>&1 | grep -E "Error|error|line") & done; wait
(python3 bl3.py $G/p /tmp/$3_a.jpg q 1.5 2>&1 | grep -iE "error|line") & (python3 bl3.py $G/p /tmp/$3_b.jpg b 1.5 2>&1 | grep -iE "error|line") & (python3 bl3.py $G/p /tmp/$3_c.jpg wWcs 1 2>&1 | grep -iE "error|line") & wait
python3 -c "
from PIL import Image
a,b=Image.open('/tmp/$3_a.jpg'),Image.open('/tmp/$3_b.jpg');r=Image.new('RGB',(a.width*2,a.height));r.paste(a);r.paste(b,(a.width,0));r.save('/tmp/$3_ab.jpg',quality=95)"
python3 sheet.py $2 /tmp/$3_ab.jpg /tmp/$3_sheet.jpg
