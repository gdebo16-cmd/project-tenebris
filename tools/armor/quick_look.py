"""Quick clay look at whole sets: block.py out.jpg tiers views [pieces]"""
import sys,os; sys.path.insert(0,'gsrc')
from lib import *
import armor, fit, time, helmets
for _m in ('leather','mailwork','arming'):
    import os
    if os.path.exists(f'gsrc/{_m}.py'): __import__(_m)
from armor import *
out, tiers, views = sys.argv[1], [int(x) for x in sys.argv[2]], sys.argv[3].split(',')
only = sys.argv[4].split(',') if len(sys.argv)>4 else list(PIECES)
sc=reset()
def sm(n,c,r,m):
    x=D.materials.new(n); x.use_nodes=True; b=next(k for k in x.node_tree.nodes if k.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r; b.inputs['Metallic'].default_value=m; return x
PL=[(.25,.25,.26),(.6,.6,.62),(.16,.19,.30),(.78,.77,.72)]; TR=[(.12,.12,.12),(.8,.55,.22),(.78,.79,.82),(.95,.66,.2)]; LE=[(.10,.05,.025),(.09,.02,.015),(.02,.02,.025),(.02,.04,.13)]
GL=[(1,1,1),(.3,.7,1),(.5,.2,1),(1,.4,.05)]
skin=sm('skin',(.35,.27,.23),.6,0); cloth=sm('cloth',(.05,.045,.04),.9,0)
bvn=np.zeros_like(bv); f=np.cross(bv[bt[:,1]]-bv[bt[:,0]],bv[bt[:,2]]-bv[bt[:,0]])
for k in range(3): np.add.at(bvn,bt[:,k],f)
bvn=norm(bvn)
objs=[]
for i,T in enumerate(tiers):
    M=dict(quilt=sm('aq',[(.21,.155,.085),(.115,.016,.018),(.028,.029,.036),(.018,.034,.14)][T-1],.9,0),cloth=sm('ac',(.05,.04,.035),.95,0),plate=sm('p',PL[T-1],.38,1),inner=sm('i',(.05,.045,.04),.7,.3),trim=sm('t',TR[T-1],.3,1),rivet=sm('r',TR[T-1],.35,1),leather=sm('l',LE[T-1],.55,0),strap=sm('s',LE[T-1],.55,0),sole=sm('so',(.03,.02,.015),.7,0),glove=sm('g',LE[T-1],.6,0),gem=sm('gm',GL[T-1],.1,0))
    if only[0].startswith('Leather'):
        LB=[(.215,.105,.045),(.12,.034,.022),(.07,.045,.032),(.6,.555,.47)][T-1]; BL=(.016,.03,.105); SH=[(.55,.49,.37),(.04,.045,.055),(.13,.13,.14),(.02,.034,.115)][T-1]; CL=[(.085,.055,.028),(.034,.036,.042),(.1,.1,.108),BL][T-1]
        M.update(leather=sm('l',LB,.55,0),tooled=sm('l2',LB,.5,0),feather=sm('l3',LB,.5,0),strap=sm('s',BL if T==4 else tuple(q*.5 for q in LB),.5,0),boot=sm('bo',LB if T!=1 else (.105,.046,.022),.5,0),glove=sm('g',BL if T==4 else tuple(q*.5 for q in LB),.55,0),shirt=sm('sh',SH,.9,0),cloth=sm('cl',CL,.95,0),cord=M['trim'],cord2=sm('c2',(.42,.32,.18),.9,0))
    if any(q.startswith('Mail') or q in ('HelmetMail','HelmetHood') for q in only):
        LB=[(.105,.05,.024),(.08,.042,.024),(.03,.029,.03),(.6,.555,.47)][T-1]; BL=(.016,.03,.105); CL=[(.115,.08,.045),(.15,.01,.014),(.06,.062,.07),(.014,.03,.15)][T-1]; mm=sm('mm',[(.2,.19,.185),(.33,.33,.34),(.05,.05,.055),(.5,.51,.53)][T-1],.5,.8)
        M.update(mail=mm,scale=sm('sc',(.83,.56,.2),.3,1),leather=sm('l',LB,.55,0),strap=sm('s',BL if T==4 else tuple(q*.6 for q in LB),.5,0),boot=sm('bo',LB,.5,0),glove=sm('g',BL if T==4 else tuple(q*.7 for q in LB),.55,0),quilt=[sm('q',(.5,.44,.33),.9,0),mm,sm('q',(.05,.05,.06),.9,0),mm][T-1],cloth=sm('cl',CL,.95,0),wrap=sm('w',(.34,.29,.21),.95,0),cord=M['trim'],cord2=sm('c2',(.42,.32,.18),.9,0))
    x=i*1.15
    obs=[]
    for nm in only:
        fn,mir=PIECES[nm]; pc=Piece(M); t0=time.time()
        try: fn(pc,T)
        except Exception:
            import traceback; print('FAIL',T,nm,''.join(traceback.format_exc().splitlines(True)[-7:]))
        print(T,nm,'parts',len(pc.obs),'tris',sum(tri_count(o) for o in pc.obs)*(2 if mir else 1),round(time.time()-t0,1))
        obs+=pc.obs
        if mir: obs+=[mirror(o) for o in pc.obs]
    hf=np.array([('hand' in x or 'foot' in x or 'toe' in x or 'ball' in x or x.startswith(('index','middle','ring','pinky','thumb','wrist','ankle'))) for x in DOM]); b=new_obj('b',bv+bvn*np.where(hf,-.003,.006 if not only[0].startswith(('Leather','Mail','Arming')) else -.0005)[:,None],bt.tolist()); set_mat(b,cloth); f_=new_obj('f',fv,ft.tolist()); set_mat(f_,skin)
    from poses import make, skin as sk_, groups
    from fit import bj,bw
    G=make(os.environ.get('POSE','raised')).solve()
    for o in obs:
        J,W=groups(o); v=np.array([q.co[:] for q in o.data.vertices]); o.data.vertices.foreach_set('co',sk_(v,J,W,G).ravel()); o.data.update()
    v=np.array([q.co[:] for q in b.data.vertices]); b.data.vertices.foreach_set('co',sk_(v,bj,bw,G).ravel()); f_.data.vertices.foreach_set('co',sk_(fv,B['face_j'],B['face_w'],G).ravel()); b.data.update(); f_.data.update()
    for o in obs+[b,f_]: o.location.x+=x
studio(sc,back_y=1.4,span=2.2); sc.render.use_persistent_data=True
mx=(len(tiers)-1)*1.15/2
from PIL import Image
ims=[]
import os; TMP=f'/tmp/_b{os.getpid()}.jpg'
V={'neckb':((.35,1,.3),(mx,0,1.46),.42,1),'neckf':((-.35,-1,.2),(mx,-.02,1.43),.42,1),'front':((-.25,-1,.08),(mx,0,.88),1.86,1),'back':((.35,1,.1),(mx,0,.88),1.86,1),'side':((-1,-.25,.08),(mx,0,.88),1.86,1),
 'chest':((-.45,-1,.15),(mx,-.02,1.2),.85,.9),'head':((-.6,-1,.1),(mx,-.02,1.66),.46,1),'headb':((.7,1,.2),(mx,0,1.66),.46,1),'heads':((-1,-.05,.05),(mx,0,1.66),.46,1),'arm':((.5,-.8,.3),(mx+.33,-.05,1.2),.62,1),'hand':((.8,-.2,.75),(mx+.46,-.2,1.0),.34,1),'leg':((-.35,-1,.1),(mx+.12,0,.35),.85,.8),'legb':((.9,.8,.1),(mx+.12,0,.35),.85,.8),'foot':((.5,-1,.6),(mx+.15,-.08,.08),.4,1)}
wall=D.objects.get('Wall'); 
for o in D.objects:
    if o.type=='LIGHT' and len(views)and views[0] in('front','back','side'): o.data.energy*=3.2
LI=[(o,o.matrix_world.copy()) for o in D.objects if o.type=='LIGHT']; bpy.context.view_layer.update(); LI=[(o,o.matrix_world.copy()) for o,_ in LI]
for v in views:
    d,t,h,asp=V[v]
    d=np.array(d)/np.linalg.norm(d)
    wall.location=Vector(t)-Vector(d)*1.4; wall.rotation_euler=Vector(d).to_track_quat('Z','Y').to_euler()
    yaw=math.atan2(d[0],-d[1])
    for o,m in LI: o.matrix_world=Matrix.Translation(Vector(t))@Matrix.Rotation(yaw,4,'Z')@m
    camera(sc,t,h*4.72,85,d); c=sc.camera.data; c.sensor_fit='VERTICAL'; c.sensor_height=18*1; c.lens=85
    W=int((h*asp*.55+(len(tiers)-1)*1.15)/h*1000) if len(tiers)>1 else int(1000*asp*.8)
    render(sc,TMP,W,1000,10); ims.append(Image.open(TMP).copy())
R=Image.new('RGB',(sum(i.width for i in ims),1000)); x=0
for i in ims: R.paste(i,(x,0)); x+=i.width
R.save(out,quality=90)
