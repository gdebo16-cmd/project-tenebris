from PIL import Image,ImageDraw,ImageFont
import os
F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',22);C=[('Approved picture (a painting)',),('3D model, Magical',),('from behind',),('Common',),('Arcane',),('Mythical',)];W,H=560,640
R=Image.new('RGB',(W*6,40+H*4),(24,24,26));d=ImageDraw.Draw(R)
for i,c in enumerate(C): d.text((W*i+14,8),c[0],font=F,fill=(235,235,235))
for r,(k,o) in enumerate((('HelmetClosed','h1b_slit'),('HelmetOpen','h2b_barbute'),('HelmetCrown','h3_diadem'),('HelmetMail','h5b_coif'))):
    a=Image.open(f'/home/user/look/o/{o}.png').convert('RGB').crop((190,0 if k=='HelmetCrown' else 40,560,423 if k=='HelmetCrown' else 463));t=f'/tmp/hp/{k}_T2_Magical.jpg';b=Image.open(t if os.path.exists(t) else f'/tmp/{k}.jpg');s=[a,b.crop((0,0,700,800)),b.crop((700,0,1400,800))]+[Image.open(f'/tmp/hp/{k}_{q}.jpg') for q in ('T1_Common','T3_Arcane','T4_Mythical')]
    for i,x in enumerate(s): R.paste(x.resize((W,H),Image.LANCZOS),(W*i,40+H*r))
R.save('/tmp/helmets_sheet.jpg',quality=92)
