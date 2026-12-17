from PIL import Image, ImageDraw, ImageFont
import sys
plan = Image.open(sys.argv[1]).convert('RGB')
H = plan.height
# schematic of the real plan, metres -> pixels at the same scale as the model render (model 144 m tall ~ enceinte span in render)
W, Hm = 175, 330
img = Image.new('RGB', (int(H * 0.62), H), (52, 74, 38))
d = ImageDraw.Draw(img)
s = H * 0.78 / Hm
ox, oy = (img.width - W * s) / 2, H * 0.11
def R(x0, y0, x1, y1, **k):  # y measured from the north edge
    d.rectangle([ox + x0 * s, oy + y0 * s, ox + x1 * s, oy + y1 * s], **k)
R(-14, -14, W + 14, Hm + 14, fill=(40, 58, 70))                 # moat
R(0, 0, W, Hm, fill=(150, 135, 110), outline=(70, 66, 60), width=6)
for (x, y) in ((0, 0), (W, 0), (0, Hm), (W, Hm), (0, Hm * 0.5), (W, Hm * 0.45)):
    R(x - 7, y - 7, x + 7, y + 7, fill=(140, 60, 40))           # towers
for (x, y) in ((W / 2, 0), (W / 2, Hm)):
    R(x - 10, y - 9, x + 10, y + 9, fill=(170, 70, 45))         # gate towers N, S
R(-9, Hm * 0.75 - 9, 9, Hm * 0.75 + 9, fill=(170, 70, 45))      # third gate (west)
R(12, 60, 62, 110, outline=(80, 74, 66), width=5)               # keep enclosure ~50 m
R(29, 77, 45, 93, fill=(120, 110, 95), outline=(40, 38, 36), width=3)  # keep 16.5 m
R(100, 70, 155, 82, fill=(190, 185, 170))                       # Sainte-Chapelle
R(12, 230, 30, 310, fill=(150, 80, 60)); R(W - 30, 230, W - 12, 310, fill=(150, 80, 60))  # pavilions
f = ImageFont.load_default()
try:
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', max(18, H // 40))
except Exception: pass
d.text((20, 18), "Vincennes, real plan (schematic)", fill=(255, 255, 255), font=f)
d.text((20, 18 + H // 32), "330 x 175 m, from published sizes", fill=(230, 230, 230), font=f)
pd = ImageDraw.Draw(plan); pd.text((20, 18), "Our model (78 x 144 m)", fill=(255, 255, 255), font=f)
out = Image.new('RGB', (img.width + plan.width + 20, H), (30, 30, 30))
out.paste(img, (0, 0)); out.paste(plan, (img.width + 20, 0))
out.save(sys.argv[2], quality=90)
