"""Put the castle renders beside the approved references: python compose_sheet.py <render_dir> <out.png>"""
import sys, os
from PIL import Image, ImageDraw
R, OUT = sys.argv[1], sys.argv[2]
REF_V = "/mnt/project-files/uron/uron_preview_v6.png"
REF_O = "/mnt/project-files/interiors/orc/orc_interior_room.jpg"
rows = [("castle_wide.png", "castle_gate_tower.png"), ("keep_front.png", "stairs.png"), ("hall.png", "hall_gallery.png")]
W, H = 1200, 800
sheet = Image.new("RGB", (2 * W, (len(rows) + 1) * H), (20, 20, 20))
for r, (a, b) in enumerate(rows):
    for c, n in enumerate((a, b)):
        sheet.paste(Image.open(os.path.join(R, n)).convert("RGB").resize((W, H)), (c * W, r * H))
for c, (p, label) in enumerate(((REF_V, "REFERENCE: approved Uron village v6"), (REF_O, "REFERENCE: approved orc interior"))):
    im = Image.open(p).convert("RGB")
    im.thumbnail((W, H))
    sheet.paste(im, (c * W, len(rows) * H))
    ImageDraw.Draw(sheet).text((c * W + 12, len(rows) * H + 8), label, fill=(255, 255, 255))
sheet.save(OUT)
