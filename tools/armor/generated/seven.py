# seven.py : all seven sets beside their approved pictures, and all of them moving
from PIL import Image
L=['l3_scout','l2b_ranger','l4b_white','m3b_plain','m1c_hauberk','m2b_black','m4_gold']
S=[Image.open(f'/tmp/{k}_sheet.jpg').convert('RGB') for k in L];h=900;w=round(S[0].width*h/S[0].height);R=Image.new('RGB',(w*2,h*4),(24,24,26))
for i,s in enumerate(S): R.paste(s.resize((w,h),3),(w*(i%2),h*(i//2)))
R.save('/tmp/seven_sets_sheet.jpg',quality=90);print(R.size)
S=[Image.open(f'/tmp/{k}_poses.jpg').convert('RGB') for k in L];w=2304;h=round(S[0].height*w/S[0].width);R=Image.new('RGB',(w,h*7))
for i,s in enumerate(S): R.paste(s.resize((w,h),3),(0,h*i))
R.save('/tmp/seven_sets_moving.jpg',quality=90);print(R.size)
