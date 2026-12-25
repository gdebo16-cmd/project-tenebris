from PIL import Image,ImageDraw,ImageFont
import sys
a=Image.open(sys.argv[1]).convert('RGB').resize((1152,1728),3);b=Image.open(sys.argv[2]);R=Image.new('RGB',(3456,1800),(24,24,26));R.paste(a,(0,72));R.paste(b,(1152,72));d=ImageDraw.Draw(R);f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',34)
for i,t in enumerate(('Approved picture (a painting)','3D model, same angle (Blender)','3D model, back')):d.text((i*1152+30,16),t,(230,230,230),f)
R.save(sys.argv[3],quality=93)
