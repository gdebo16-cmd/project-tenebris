import sys; sys.path.insert(0,'.')
import sheet
names=sys.argv[1].split(',')
kw={}
if len(sys.argv)>3: kw['rowmax']=float(sys.argv[3])
if len(sys.argv)>4: kw['view']=tuple(map(float,sys.argv[4].split(',')))
if len(sys.argv)>5: kw['lens']=float(sys.argv[5])
sheet.run(sys.argv[2], names, res=(1700,950), samples=28, **kw)
