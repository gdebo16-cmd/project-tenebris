cd /tmp/cf; while pgrep -f sb.sh >/dev/null; do sleep 2; done
for k in "$@"; do for v in "a q 1.5" "b b 1.5"; do set -- $v; echo $k $v; done; done | xargs -P 2 -L 1 bash -c 'LOOK=$0 python3 bl3.py g/$0/p /tmp/$0_$1.jpg $2 $3 >/dev/null 2>&1; echo ok $0 $1'
for N in "$@"; do python3 -c "
from PIL import Image
a,b=Image.open('/tmp/${N}_a.jpg'),Image.open('/tmp/${N}_b.jpg');r=Image.new('RGB',(a.width*2,a.height));r.paste(a);r.paste(b,(a.width,0));r.save('/tmp/${N}_ab.jpg',quality=95)"; python3 sheet.py /home/user/look/o/$N.png /tmp/${N}_ab.jpg /tmp/${N}_sheet.jpg; done; echo SHEETS
