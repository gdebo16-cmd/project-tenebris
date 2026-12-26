#!/bin/sh
# Build all 36 pieces of set 1, plus daggers, their sheaths and both staffs, into ./out, two at a time. Needs: pip install bpy==5.3.1 pillow
cd "$(dirname "$0")" && mkdir -p out logs
for t in 1 2 3 4; do
  for k in short long great; do echo "sword.py $k $t"; done
  echo "axe.py hand $t"; echo "axe.py battle $t"
  for p in hammer spear bow shield; do echo "$p.py $t"; done
  echo "sword.py dagger $t"; echo "scabbard.py dagger $t"; echo "staff.py magic $t"; echo "staff.py monk $t"
done | THREADS=2 xargs -P 2 -L 1 sh -c 'python3 $0 $1 $2 > "logs/$0_$1_$2.log" 2>&1'
