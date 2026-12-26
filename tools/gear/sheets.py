"""Make one preview sheet per weapon type from the saved pieces."""
import os, subprocess, sys, glob
from PIL import Image, ImageDraw, ImageFont
ROOT = sys.argv[1] if len(sys.argv) > 1 else '/home/user/gear/out'
OUT = os.path.join(ROOT, '_previews'); os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
TIER = ['Common', 'Magical', 'Arcane', 'Mythical']
#        name, spacing, detail z0, z1, view, title
TYPES = [('ShortSword', 0.26, -0.17, 0.21, None, 'Short sword'), ('LongSword', 0.30, -0.21, 0.25, None, 'Long sword'),
         ('GreatSword', 0.44, -0.30, 0.42, None, 'Great sword'), ('HandAxe', 0.30, 0.10, 0.40, None, 'Hand axe'),
         ('BattleAxe', 0.42, 0.36, 0.74, None, 'Battle axe'), ('Hammer', 0.30, 0.31, 0.62, None, 'Hammer'),
         ('Spear', 0.26, 0.70, 1.33, None, 'Spear'), ('Bow', 0.36, -0.22, 0.22, None, 'Bow'),
         ('Shield', 0.80, None, None, None, 'Shield')]
only = sys.argv[2:] 
try: F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 34); FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 44)
except Exception: F = FB = ImageFont.load_default()

def view(out, W, H, box, files, dx, env=None):
    args = [f'{f}@{i * dx}' for i, f in enumerate(files)]
    e = dict(os.environ); e.update(env or {})
    subprocess.run([sys.executable, os.path.join(HERE, 'view.py'), out, str(W), str(H), box] + args, env=e, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

for name, dx, z0, z1, vw, title in TYPES:
    if only and name not in only: continue
    files = [glob.glob(f'{ROOT}/{name}_T{t}_*/{name}_T{t}_*.blend')[0] for t in (1, 2, 3, 4)]
    env = {'VIEW': vw} if vw else {}
    if name == 'Bow': env['TURN'] = '12'
    W = 1600
    a, b = os.path.join(OUT, f'_{name}_a.jpg'), os.path.join(OUT, f'_{name}_b.jpg')
    if name == 'Shield':
        view(a, W, 1000, 'auto', files, dx, {'SPP': '16'})
        view(b, W, 1000, 'auto', files, dx, {'TURN': '202', 'SPP': '16'})
        cap = ['Front', 'Back']
    else:
        Hfull = 1300 if name in ('GreatSword', 'Spear', 'BattleAxe', 'Bow', 'LongSword') else 1000
        view(a, W, Hfull, 'auto', files, dx, dict(env, SPP='16'))
        x0, x1 = -dx * 0.5, dx * 3.5
        view(b, W, int(W * (z1 - z0) / (x1 - x0)), f'{x0},{z0},{x1},{z1}', files, dx, dict(env, SPP='16'))
        cap = ['Whole', 'Close up']
    A, B = Image.open(a), Image.open(b)
    sheet = Image.new('RGB', (W, A.height + B.height + 90), (24, 23, 22))
    d = ImageDraw.Draw(sheet)
    d.text((30, 20), f'{title}: Common, Magical, Arcane, Mythical (left to right)', font=FB, fill=(235, 230, 220))
    sheet.paste(A, (0, 90)); sheet.paste(B, (0, 90 + A.height))
    d.text((30, 100), cap[0], font=F, fill=(200, 195, 185)); d.text((30, 100 + A.height), cap[1], font=F, fill=(200, 195, 185))
    sheet.save(os.path.join(OUT, f'{name}.jpg'), quality=90)
    os.remove(a); os.remove(b)
    print('sheet', name)
