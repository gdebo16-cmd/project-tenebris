# bl2.py texprefix out.jpg views scale : painted set in a bright studio like the approved picture's
import sys;sys.path.insert(0,'/home/user/w/gsrc');A=sys.argv[1:];sys.argv=['x']
from lib import *
from PIL import Image
sc=reset();S=float(A[3]);w=D.worlds.new('W');sc.world=w;w.use_nodes=True;bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=(.75,.8,.9,1);bg.inputs[1].default_value=.13

for pre in A[0].split(','):
    z=np.load(pre+'.npz');o=new_obj('a',z['v'],z['f'].tolist());u=o.data.uv_layers.new(name='uv');uv=z['uv'][z['f'].ravel()].copy();uv[:,1]=1-uv[:,1];u.data.foreach_set('uv',uv.astype('f4').ravel());o.data.polygons.foreach_set('use_smooth',np.ones(len(z['f']),bool))
    m=D.materials.new('m');m.use_nodes=True;N=m.node_tree;L=N.links;b=next(n for n in N.nodes if n.type=='BSDF_PRINCIPLED')
    def im(i,cs):
        t=N.nodes.new('ShaderNodeTexImage');t.image=D.images.load(f'{pre}_{i}.png');t.image.colorspace_settings.name=cs;return t
    c,r,n=im(0,'sRGB'),im(1,'Non-Color'),im(2,'Non-Color');L.new(c.outputs[0],b.inputs['Base Color']);s=N.nodes.new('ShaderNodeSeparateColor');L.new(r.outputs[0],s.inputs[0]);L.new(s.outputs[2],b.inputs['Metallic']);L.new(s.outputs[1],b.inputs['Roughness'])
    nm=N.nodes.new('ShaderNodeNormalMap');nm.space='OBJECT';L.new(n.outputs[0],nm.inputs[1]);L.new(nm.outputs[0],b.inputs['Normal']);o.data.materials.append(m)
    
if 1: # the generated head, only so the picture has a wearer
    h=np.load('/tmp/cf/w4w.npz');mp=np.load('/tmp/cf/w4a.npz')['map'];f=h['f'][(mp[h['f']]<0).any(1)];f=f[h['v'][f][:,:,2].min(1)>1.40];ho=new_obj('h',h['v'],f.tolist());u=ho.data.uv_layers.new(name='uv');q=h['uv'][f.ravel()].copy();q[:,1]=1-q[:,1];u.data.foreach_set('uv',q.astype('f4').ravel());ho.data.polygons.foreach_set('use_smooth',np.ones(len(f),bool));k=D.materials.new('hd');k.use_nodes=True;t=k.node_tree.nodes.new('ShaderNodeTexImage');t.image=D.images.load('/tmp/cf/w4_0.png');p=next(n for n in k.node_tree.nodes if n.type=='BSDF_PRINCIPLED');k.node_tree.links.new(t.outputs[0],p.inputs['Base Color']);p.inputs['Roughness'].default_value=.5;ho.data.materials.append(k)
import os
B='/tmp/cf/body.npz'
if os.path.exists(B):
    q=np.load(B);bo=new_obj('body',q['v'],q['f'].tolist());bo.data.polygons.foreach_set('use_smooth',np.ones(len(q['f']),bool));k=D.materials.new('sk');k.use_nodes=True;p=next(n for n in k.node_tree.nodes if n.type=='BSDF_PRINCIPLED');p.inputs['Base Color'].default_value=(.62,.45,.38,1);p.inputs['Roughness'].default_value=.55;bo.data.materials.append(k)
bpy.ops.mesh.primitive_plane_add(size=14);W=bpy.context.object;wm=D.materials.new('w');wm.use_nodes=True;p=next(n for n in wm.node_tree.nodes if n.type=='BSDF_PRINCIPLED');p.inputs['Base Color'].default_value=(.19,.19,.195,1);p.inputs['Roughness'].default_value=1;W.data.materials.append(wm)
LI=[]
for loc,size,pw in (((-1.7,-1.9,2.1),(.7,1.3),120),((1.9,-1.5,1.5),(.5,1.7),42),((.2,-2.6,1.0),(2.2,1.6),7),((0,-.2,3.0),(1.8,1.),36)):
    l=D.lights.new('l','AREA');l.shape='RECTANGLE';l.size,l.size_y=size;l.energy=pw;x=D.objects.new('l',l);link(x);x.location=loc;x.rotation_euler=(Vector((0,0,1.0))-Vector(loc)).to_track_quat('-Z','Y').to_euler();bpy.context.view_layer.update();LI.append((x,x.matrix_world.copy()))
V={'q':((-.35,-1,.10),(0,-.03,.90),1.95,768,1152),'b':((.35,1,.12),(0,-.03,.90),1.95,768,1152),'l':((1,-.35,.1),(0,-.03,.90),1.95,768,1152),'c':((-.35,-1,.10),(0,-.05,1.28),.72,1000,1000),'s':((-.35,-1,.10),(0,-.05,.75),.72,1000,1000),'t':((-.35,-1,.10),(0,-.05,.28),.62,1000,1000),'h':((-.35,-1,.10),(-.17,-.05,1.4),.3,1000,1000)}
ims=[]
for k in A[2]:
    d,t,h,w_,H=V[k];d=np.array(d)/np.linalg.norm(d);yaw=math.atan2(d[0],-d[1])
    for x,M in LI:x.matrix_world=Matrix.Rotation(yaw,4,'Z')@M
    W.location=Vector(t)-Vector(d)*2.2;W.rotation_euler=Vector(d).to_track_quat('Z','Y').to_euler();camera(sc,t,h*4.72,85,d);g=sc.camera.data;g.sensor_fit='VERTICAL';g.sensor_height=18;render(sc,'/tmp/_b2.jpg',int(w_*S),int(H*S),24);ims.append(Image.open('/tmp/_b2.jpg').copy())
R=Image.new('RGB',(sum(i.width for i in ims),ims[0].height));x=0
for i in ims:R.paste(i,(x,0));x+=i.width
R.save(A[1],quality=94)
