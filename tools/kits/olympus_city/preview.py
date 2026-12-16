"""Contact sheet of pieces: python preview.py <out.jpg> <name or prefix*> ... (rowmax / lens via env ROWMAX, LENS)."""
import os, sys
from common import *
import bpy
import build                      # ours first, so the kit's sheet.py picks it up
import sheet
names = sys.argv[2:]
sheet.run(sys.argv[1], names, rowmax=float(os.environ.get('ROWMAX', 46)), lens=float(os.environ.get('LENS', 40)),
          res=tuple(int(v) for v in os.environ.get('RES', '1800,1000').split(',')), samples=int(os.environ.get('SAMPLES', 32)),
          view=tuple(float(v) for v in os.environ.get('VIEW', '0.5,-1.0,0.42').split(',')))
