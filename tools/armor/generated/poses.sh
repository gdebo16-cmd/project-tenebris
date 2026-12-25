# poses.sh pieces out : crouch, run, raised, reach; front and back
cd /tmp/cf; for p in crouch run raised reach; do (NOHEAD=1 python3 bl3.py $1 /tmp/ps_$p.jpg qb .75 $p 2>&1 | grep -iE "error|line") & done; wait
python3 -c "
from PIL import Image
I=[Image.open(f'/tmp/ps_{p}.jpg') for p in ('crouch','run','raised','reach')];w,h=I[0].size;r=Image.new('RGB',(w*4//1,h));[r.paste(i,(k*w,0)) for k,i in enumerate(I)];r.save('$2',quality=93)"
