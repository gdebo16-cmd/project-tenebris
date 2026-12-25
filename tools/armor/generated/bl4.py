# bl3.py folder out.jpg views scale [pose] [lod] : finished game pieces on Umbria's body in a bright studio like the approved picture's
import sys;sys.path.insert(0,'/home/user/w/gsrc');A=sys.argv[1:];sys.argv=['x']
from lib import *
from PIL import Image
sc=reset();S=float(A[3]);w=D.worlds.new('W');sc.world=w;w.use_nodes=True;bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=(.75,.8,.9,1);bg.inputs[1].default_value=.13

import glob,os;A[0]=os.path.abspath(A[0]);os.chdir('/home/user/w');import on_body as OB;from fit import bv,bt,fv,ft,bj,bw;from poses import make,skin
POSE=A[4] if len(A)>4 else 'stand';LOD=int(A[5]) if len(A)>5 else 0;SKIP=os.environ.get('SKIP','').split(',')
po=make(POSE);G=po.solve() if POSE!='stand' else None
k=D.materials.new('sk');k.use_nodes=True;p=next(n for n in k.node_tree.nodes if n.type=='BSDF_PRINCIPLED');p.inputs['Base Color'].default_value=(.62,.45,.38,1);p.inputs['Roughness'].default_value=.55
bo=new_obj('body',bv if G is None else skin(bv,bj,bw,G),bt.tolist());bo.data.polygons.foreach_set('use_smooth',np.ones(len(bt),bool));bo.data.materials.append(k)
for f_ in sorted(glob.glob(A[0]+'/*/*.blend')):
    if any(x and x in f_ for x in SKIP): continue
    q=OB.Part(f_,LOD)
    if G is not None:q.pose(G)
    else:OB.place(q.ob,q.v)
if G is None and not os.environ.get('NOHEAD'): # the generated head, only so the picture has a wearer
    if os.environ.get('LOOK'):
        LK='/tmp/cf/looks/'+os.environ['LOOK'];h=dict(np.load(LK+'/h.npz'));f=h['f'][(h['lab'][h['f']]==0).all(1)];f=f[h['v'][f][:,:,2].min(1)>1.40];ho=new_obj('h',h['v'],f.tolist());u=ho.data.uv_layers.new(name='uv');q=h['uv'][f.ravel()].copy();q[:,1]=1-q[:,1];u.data.foreach_set('uv',q.astype('f4').ravel());ho.data.polygons.foreach_set('use_smooth',np.ones(len(f),bool));k=D.materials.new('hd');k.use_nodes=True;t=k.node_tree.nodes.new('ShaderNodeTexImage');t.image=D.images.load(LK+'/color.jpg');p=next(n for n in k.node_tree.nodes if n.type=='BSDF_PRINCIPLED');k.node_tree.links.new(t.outputs[0],p.inputs['Base Color']);p.inputs['Roughness'].default_value=.5;ho.data.materials.append(k)
if G is None and not os.environ.get('NOHEAD') and not os.environ.get('LOOK'):
    h=np.load('/tmp/cf/w4w.npz');mp=np.load('/tmp/cf/w4a.npz')['map'];f=h['f'][(mp[h['f']]<0).any(1)];f=f[h['v'][f][:,:,2].min(1)>1.40];ho=new_obj('h',h['v'],f.tolist());u=ho.data.uv_layers.new(name='uv');q=h['uv'][f.ravel()].copy();q[:,1]=1-q[:,1];u.data.foreach_set('uv',q.astype('f4').ravel());ho.data.polygons.foreach_set('use_smooth',np.ones(len(f),bool));k=D.materials.new('hd');k.use_nodes=True;t=k.node_tree.nodes.new('ShaderNodeTexImage');t.image=D.images.load('/tmp/cf/w4_0.png');p=next(n for n in k.node_tree.nodes if n.type=='BSDF_PRINCIPLED');k.node_tree.links.new(t.outputs[0],p.inputs['Base Color']);p.inputs['Roughness'].default_value=.5;ho.data.materials.append(k)
if os.environ.get('FACE'): bo2=new_obj('fc',fv,ft.tolist());bo2.data.polygons.foreach_set('use_smooth',np.ones(len(ft),bool));bo2.data.materials.append(D.materials['sk'])
bpy.ops.mesh.primitive_plane_add(size=14);W=bpy.context.object;wm=D.materials.new('w');wm.use_nodes=True;p=next(n for n in wm.node_tree.nodes if n.type=='BSDF_PRINCIPLED');p.inputs['Base Color'].default_value=(.19,.19,.195,1);p.inputs['Roughness'].default_value=1;W.data.materials.append(wm)
LI=[]
for loc,size,pw in (((-1.7,-1.9,2.1),(.7,1.3),120),((1.9,-1.5,1.5),(.5,1.7),42),((.2,-2.6,1.0),(2.2,1.6),7),((0,-.2,3.0),(1.8,1.),36)):
    l=D.lights.new('l','AREA');l.shape='RECTANGLE';l.size,l.size_y=size;l.energy=pw;x=D.objects.new('l',l);link(x);x.location=loc;x.rotation_euler=(Vector((0,0,1.0))-Vector(loc)).to_track_quat('-Z','Y').to_euler();bpy.context.view_layer.update();LI.append((x,x.matrix_world.copy()))
V={'Z':((-.35,-1,-.05),(0,-.05,1.55),.26,700,800),'N':((1,-.12,.08),(0,-.03,1.64),.48,700,800),'F':((-.35,-1,.08),(0,-.03,1.64),.48,700,800),'B':((.6,1,.12),(0,-.03,1.64),.48,700,800),'C':((-.35,-1,.08),(0,-.03,1.68),.55,700,800),'M':((1,-.12,.08),(0,-.03,1.68),.55,700,800),'D':((.6,1,.12),(0,-.03,1.68),.55,700,800),'X':((-.35,-1,.08),(0,-.03,1.58),.62,700,800),'Y':((.6,1,.12),(0,-.03,1.58),.62,700,800),'K':((-.35,-1,.08),(0,-.03,1.655),.52,700,800),'L':((.6,1,.12),(0,-.03,1.655),.52,700,800),'H':((-.35,-1,.08),(0,-.03,1.62),.44,700,800),'J':((.6,1,.12),(0,-.03,1.62),.44,700,800),'w':((-.12,-1,.10),(-.02,-.05,1.09),.30,1000,1000),'W':((.1,1,.12),(0,-.03,.95),.5,1000,1000),'q':((-.35,-1,.10),(0,-.03,.90),1.95,768,1152),'b':((.35,1,.12),(0,-.03,.90),1.95,768,1152),'l':((1,-.35,.1),(0,-.03,.90),1.95,768,1152),'c':((-.35,-1,.10),(0,-.05,1.28),.72,1000,1000),'s':((-.35,-1,.10),(0,-.05,.75),.72,1000,1000),'t':((-.35,-1,.10),(0,-.05,.28),.62,1000,1000),'h':((-.35,-1,.10),(-.17,-.05,1.4),.3,1000,1000)}
ims=[];TMP=f'/tmp/_b{os.getpid()}.jpg'
for k in A[2]:
    d,t,h,w_,H=V[k];t=tuple(np.array(t)+(po.move*.5 if G is not None else 0));d=np.array(d)/np.linalg.norm(d);yaw=math.atan2(d[0],-d[1])
    for x,M in LI:x.matrix_world=Matrix.Rotation(yaw,4,'Z')@M
    W.location=Vector(t)-Vector(d)*2.2;W.rotation_euler=Vector(d).to_track_quat('Z','Y').to_euler();camera(sc,t,h*4.72,85,d);g=sc.camera.data;g.sensor_fit='VERTICAL';g.sensor_height=18;render(sc,TMP,int(w_*S),int(H*S),24);ims.append(Image.open(TMP).copy())
R=Image.new('RGB',(sum(i.width for i in ims),ims[0].height));x=0
for i in ims:R.paste(i,(x,0));x+=i.width
R.save(A[1],quality=94)
