# Corner towers: like the wall towers, with a doorway on all four sides so any turn can pass.
#   blender -b -P corner_kit.py -- <fbx out> <preview dir>
import os
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "wall_kit.py")).read().split("\nPIECES = {}")[0])
for h in (3, 6, 9):
    build("Wall_Corner_%dm" % h, lambda h=h: tower(float(h), (0, 1, 2, 3)))
print("DONE")
