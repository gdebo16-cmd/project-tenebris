import sys
from PIL import Image
a=Image.open('/home/user/look/o/l1b_layered.png').convert('RGB');b=Image.open(sys.argv[1]).crop((0,0,int(Image.open(sys.argv[1]).height*2/3),Image.open(sys.argv[1]).height));s=b.height/1152
B=[eval(x) for x in sys.argv[3:]];k=820
R=Image.new('RGB',(2*k,k*len(B)))
for j,x in enumerate(B):
    R.paste(a.resize((b.width,b.height),3).crop([int(q*s) for q in x]).resize((k,k),3),(0,j*k));R.paste(b.crop([int(q*s) for q in x]).resize((k,k),3),(k,j*k))
R.save(sys.argv[2],quality=93)
