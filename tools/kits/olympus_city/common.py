"""Shared setup for the Olympus city set. Reuses the white marble kit's code (lib, walls, hmap, pieces_ext, pieces_olympus) by path."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
WM = os.path.join(HERE, '..', 'white_marble')
for p in (WM, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)
sys.path.remove(HERE)
sys.path.insert(0, HERE)      # our build.py / sheet wrappers win over the kit's
import math
import numpy as np
import lib
from lib import *
from walls import *
import pieces_ext as E
import pieces_olympus as O
import pieces_int as I

# city pieces add two material slots on top of the kit's nine
lib.MATS['leaf'] = ('M_WhiteMarble_Foliage', (0.16, 0.26, 0.10), 0.8, 0.0)
lib.MATS['terracotta'] = ('M_WhiteMarble_Terracotta', (0.62, 0.30, 0.17), 0.6, 0.0)
lib.MAT_ORDER[:] = list(lib.MATS)
lib.MID.clear()
lib.MID.update({k: i for i, k in enumerate(lib.MAT_ORDER)})

REG = []


def city(name, group):
    def deco(fn):
        REG.append((name, group, fn))
        return fn
    return deco
